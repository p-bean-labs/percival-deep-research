#!/usr/bin/env python3
"""Run the image directly against isolated synthetic HTTP services.

Requires Docker and the project's Python dependencies. The only mounted secret
is a synthetic file; the internal network has no external egress.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import tempfile
import time
import uuid
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], check=True, text=True, **kwargs)


async def exercise(command, container=None, expected_version=None):
    async with stdio_client(StdioServerParameters(command="docker", args=command)) as (
        reader,
        writer,
    ):
        async with ClientSession(
            reader, writer, read_timeout_seconds=timedelta(seconds=150)
        ) as client:
            init = await client.initialize()
            if expected_version:
                assert init.serverInfo.version == expected_version, init.serverInfo.version
                ports = json.loads(
                    subprocess.check_output(
                        [
                            "docker",
                            "inspect",
                            "--format",
                            "{{json .HostConfig.PortBindings}}",
                            container,
                        ],
                        text=True,
                    )
                )
                assert not ports, ports
            tools = {tool.name for tool in (await client.list_tools()).tools}
            assert tools == {
                "research_quick_search",
                "research_deep",
                "research_get_context",
                "research_get_sources",
                "research_write_report",
            }, tools
            quick = await client.call_tool("research_quick_search", {"query": "fixture search"})
            assert not quick.isError and quick.content[0].text.startswith("[SECURITY WARNING:")
            assert "fixture:8765/source" in quick.content[0].text
            deep = await client.call_tool(
                "research_deep", {"query": "fixture research", "include_context": True}
            )
            assert not deep.isError, deep
            text = deep.content[0].text
            assert "research_id: " in text, text
            assert "[SECURITY WARNING:" in text
            research_id = text.split("research_id: ")[1].splitlines()[0]
            context = await client.call_tool("research_get_context", {"research_id": research_id})
            sources = await client.call_tool("research_get_sources", {"research_id": research_id})
            report = await client.call_tool("research_write_report", {"research_id": research_id})
            assert not context.isError and context.content[0].text.startswith("[SECURITY WARNING:")
            assert not sources.isError and sources.content[0].text.startswith("[SECURITY WARNING:")
            assert "source_count: 1" in sources.content[0].text
            assert "fixture:8765/source" in sources.content[0].text
            assert not report.isError and "# Fixture report" in report.content[0].text
            resource = await client.read_resource("research://fixture%20research")
            assert resource.contents[0].text.startswith("[SECURITY WARNING:")
            if container and not expected_version:
                await measure(client, container, research_id)
            print(
                json.dumps(
                    {"version": init.serverInfo.version, "tools": len(tools), "pipeline": "passed"}
                )
            )


async def measure(client, container, research_id):
    """Sample cgroup memory and task count during concurrent synthetic work."""
    samples = []

    async def sample():
        while True:
            proc = await asyncio.create_subprocess_exec(
                "docker",
                "stats",
                "--no-stream",
                "--format",
                "{{json .}}",
                container,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            output, _ = await proc.communicate()
            if proc.returncode == 0:
                samples.append(json.loads(output))
            await asyncio.sleep(0.1)

    async def batch():
        return await asyncio.gather(
            *(client.call_tool("research_deep", {"query": f"load research {i}"}) for i in range(3)),
            *(
                client.call_tool("research_write_report", {"research_id": research_id})
                for _ in range(2)
            ),
            *(client.read_resource(f"research://load-resource-{i}") for i in range(2)),
        )

    monitor = asyncio.create_task(sample())
    try:
        results = await batch()
        assert all(not getattr(result, "isError", False) for result in results), results
        assert all("Error:" not in result.content[0].text for result in results[:5]), results
        assert all("SECURITY WARNING" in result.contents[0].text for result in results[5:]), results
        print(json.dumps({"samples": samples, "concurrent_calls": 7}), flush=True)
        # Stop during a second batch, after actual workers appear.
        pending = asyncio.create_task(batch())
        await asyncio.sleep(1)
        assert not pending.done(), "work completed before shutdown"
        start = time.monotonic()
        proc = await asyncio.create_subprocess_exec("docker", "stop", "-t", "10", container)
        await proc.wait()
        elapsed = round(time.monotonic() - start, 3)
        inspect = await asyncio.create_subprocess_exec(
            "docker",
            "inspect",
            "--format",
            "{{json .State}}",
            container,
            stdout=asyncio.subprocess.PIPE,
        )
        state, _ = await inspect.communicate()
        print(
            json.dumps(
                {"stop_seconds": elapsed, "stop_rc": proc.returncode, "state": json.loads(state)}
            ),
            flush=True,
        )
        await asyncio.gather(pending, return_exceptions=True)
    finally:
        monitor.cancel()
        await asyncio.gather(monitor, return_exceptions=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--expected-version")
    args = parser.parse_args()
    nonce = uuid.uuid4().hex[:12]
    network = "dr-fixture-" + nonce
    fixture = "dr-upstream-" + nonce
    scripts = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="dr-probe-") as temp:
        os.chmod(temp, 0o755)
        key = Path(temp) / "key"
        key.write_text("fixture-not-real\n")
        key.chmod(0o444)
        docker("network", "create", "--internal", network, stdout=subprocess.DEVNULL)
        try:
            docker(
                "run",
                "-d",
                "--rm",
                "--network",
                network,
                "--name",
                fixture,
                "--network-alias",
                "fixture",
                "--entrypoint",
                "python",
                "--mount",
                f"type=bind,src={scripts},dst=/fixture,readonly",
                args.image,
                "/fixture/direct_fixture.py",
                stdout=subprocess.DEVNULL,
            )
            command = [
                "run",
                "-i",
                "--init",
                "--pull=never",
                "--network",
                network,
                "--user",
                "1000:1000",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges",
                "--tmpfs",
                "/tmp:size=64m,noexec,nosuid,nodev",
                "--mount",
                f"type=bind,src={key},dst=/app/.secrets/inference_api_key,readonly",
            ]
            container = "dr-probe-" + nonce if args.measure or args.expected_version else None
            if container:
                command.extend(["--name", container, "--memory", "2g", "--pids-limit", "256"])
            if not args.measure:
                command.append("--rm")
            for env in (
                "INFERENCE_API_KEY_FILE=/app/.secrets/inference_api_key",
                "INFERENCE_BASE_URL=http://fixture:8765/v1",
                "INFERENCE_LLM=openai:fixture",
                "RETRIEVER=searx",
                "SEARX_URL=http://fixture:8765",
                "MCP_TRANSPORT=stdio",
            ):
                command.extend(["-e", env])
            asyncio.run(exercise([*command, args.image], container, args.expected_version))
        finally:
            if args.measure:
                subprocess.run(
                    ["docker", "rm", "-f", "dr-probe-" + nonce],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            subprocess.run(
                ["docker", "rm", "-f", fixture],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            subprocess.run(
                ["docker", "network", "rm", network],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )


if __name__ == "__main__":
    main()

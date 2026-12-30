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
import uuid
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], check=True, text=True, **kwargs)


async def exercise(command):
    async with stdio_client(StdioServerParameters(command="docker", args=command)) as (
        reader,
        writer,
    ):
        async with ClientSession(
            reader, writer, read_timeout_seconds=__import__("datetime").timedelta(seconds=150)
        ) as client:
            init = await client.initialize()
            tools = {tool.name for tool in (await client.list_tools()).tools}
            assert len(tools) == 5, tools
            quick = await client.call_tool("research_quick_search", {"query": "fixture search"})
            assert not quick.isError and "SECURITY WARNING" in quick.content[0].text
            deep = await client.call_tool("research_deep", {"query": "fixture research"})
            assert not deep.isError, deep
            text = deep.content[0].text
            assert "research_id: " in text, text
            research_id = text.split("research_id: ")[1].splitlines()[0]
            context = await client.call_tool("research_get_context", {"research_id": research_id})
            sources = await client.call_tool("research_get_sources", {"research_id": research_id})
            report = await client.call_tool("research_write_report", {"research_id": research_id})
            assert not context.isError and "SECURITY WARNING" in context.content[0].text
            assert not sources.isError and "source_count: 1" in sources.content[0].text
            assert not report.isError and "# Fixture report" in report.content[0].text
            resource = await client.read_resource("research://fixture%20research")
            assert "SECURITY WARNING" in resource.contents[0].text
            print(
                json.dumps(
                    {"version": init.serverInfo.version, "tools": len(tools), "pipeline": "passed"}
                )
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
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
                "--rm",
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
            for env in (
                "INFERENCE_API_KEY_FILE=/app/.secrets/inference_api_key",
                "INFERENCE_BASE_URL=http://fixture:8765/v1",
                "INFERENCE_LLM=openai:fixture",
                "RETRIEVER=searx",
                "SEARX_URL=http://fixture:8765",
                "MCP_TRANSPORT=stdio",
            ):
                command.extend(["-e", env])
            asyncio.run(exercise([*command, args.image]))
        finally:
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

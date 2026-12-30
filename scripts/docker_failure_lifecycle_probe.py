#!/usr/bin/env python3
"""Exercise failure recovery and lifecycle against isolated synthetic services."""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import tempfile
import time
import uuid
from datetime import timedelta
from pathlib import Path

from docker_direct_pipeline_probe import docker
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

SENSITIVE = ("fixture-not-real", "fixture-private-body-marker", "fixture-private-query-marker")


def mode(directory, value):
    (directory / "started").unlink(missing_ok=True)
    (directory / "mode").write_text(value)


async def started(directory):
    for _ in range(300):
        if (directory / "started").exists():
            return
        await asyncio.sleep(0.1)
    raise AssertionError("worker did not contact fixture")


async def reap(log, outcome):
    for _ in range(100):
        lines = log.read_text().splitlines()
        if any(f"outcome={outcome}" in line and "reaped=True" in line for line in lines):
            return
        await asyncio.sleep(0.1)
    raise AssertionError(f"no reaped worker recorded for {outcome}")


def command(image, network, key, name, timeout):
    result = [
        "run",
        "-i",
        "--init",
        "--pull=never",
        "--name",
        name,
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
    for item in (
        "INFERENCE_API_KEY_FILE=/app/.secrets/inference_api_key",
        "INFERENCE_BASE_URL=http://fixture:8765/v1",
        "INFERENCE_LLM=openai:fixture",
        "RETRIEVER=searx",
        "SEARX_URL=http://fixture:8765",
        "MCP_TRANSPORT=stdio",
        "PERCIVAL_MAX_CONCURRENT_RESEARCH=1",
        f"PERCIVAL_RESEARCH_TIMEOUT_S={timeout}",
    ):
        result.extend(["-e", item])
    return [*result, image]


async def cancel(client, request, directory):
    request_id = client._request_id
    task = asyncio.create_task(client.call_tool("research_deep", {"query": request}))
    await started(directory)
    await client.send_notification(
        types.ClientNotification(
            types.CancelledNotification(
                params=types.CancelledNotificationParams(
                    requestId=request_id, reason="fixture cancellation"
                )
            )
        )
    )
    result = await asyncio.gather(task, return_exceptions=True)
    assert result, "missing cancellation outcome"


async def run_scenarios(image, network, key, directory, name, log_path):
    with log_path.open("w+") as log:
        async with stdio_client(
            StdioServerParameters(command="docker", args=command(image, network, key, name, 12)),
            errlog=log,
        ) as (reader, writer):
            async with ClientSession(
                reader, writer, read_timeout_seconds=timedelta(seconds=75)
            ) as c:
                await c.initialize()
                mode(directory, "slow")
                t = time.monotonic()
                timeout = await c.call_tool("research_deep", {"query": "timeout fixture"})
                elapsed = time.monotonic() - t
                assert "internal limit" in timeout.content[0].text and 12 <= elapsed < 17, timeout
                await reap(log_path, "timeout")
                mode(directory, "slow")
                await cancel(c, "cancellation fixture", directory)
                await reap(log_path, "cancelled")
                mode(directory, "reject")
                rejected = await c.call_tool(
                    "research_deep", {"query": "fixture-private-query-marker"}
                )
                assert "HTTP 401" in rejected.content[0].text, rejected
                assert all(value not in rejected.content[0].text for value in SENSITIVE)
                mode(directory, "ok")
                success = await c.call_tool("research_deep", {"query": "recovery fixture"})
                assert "research_id: " in success.content[0].text, success
                rid = success.content[0].text.split("research_id: ")[1].splitlines()[0]
                mode(directory, "reject")
                report = await c.call_tool("research_write_report", {"research_id": rid})
                assert "Error:" in report.content[0].text, report
                assert all(value not in report.content[0].text for value in SENSITIVE)
                context = await c.call_tool("research_get_context", {"research_id": rid})
                assert "SECURITY WARNING" in context.content[0].text, context
                mode(directory, "ok")
                report = await c.call_tool("research_write_report", {"research_id": rid})
                assert "# Fixture report" in report.content[0].text, report
                quick = await c.call_tool(
                    "research_quick_search", {"query": "fixture-private-query-marker"}
                )
                assert "SECURITY WARNING" in quick.content[0].text, quick
                print(
                    json.dumps(
                        {
                            "timeout_seconds": round(elapsed, 3),
                            "cancellation_reaped": True,
                            "provider_rejection": 401,
                            "report_session_preserved": True,
                            "recovery_new_work": True,
                        }
                    ),
                    flush=True,
                )
        log.flush()
    diagnostics = log_path.read_text()
    assert all(value not in diagnostics for value in SENSITIVE), (
        "synthetic sensitive data leaked to stderr"
    )


async def saturation(image, network, key, directory, name, log_path):
    mode(directory, "slow")
    with log_path.open("w+") as log:
        async with stdio_client(
            StdioServerParameters(command="docker", args=command(image, network, key, name, 60)),
            errlog=log,
        ) as (reader, writer):
            async with ClientSession(
                reader, writer, read_timeout_seconds=timedelta(seconds=75)
            ) as c:
                await c.initialize()
                request_id = c._request_id
                first = asyncio.create_task(c.call_tool("research_deep", {"query": "queue owner"}))
                await started(directory)
                t = time.monotonic()
                second = await c.call_tool("research_quick_search", {"query": "queue waiter"})
                elapsed = time.monotonic() - t
                assert "Server is busy" in second.content[0].text and 29 <= elapsed < 35, second
                assert not first.done(), "worker deadline confused with queue admission"
                await c.send_notification(
                    types.ClientNotification(
                        types.CancelledNotification(
                            params=types.CancelledNotificationParams(
                                requestId=request_id, reason="end queue test"
                            )
                        )
                    )
                )
                await asyncio.gather(first, return_exceptions=True)
                await reap(log_path, "cancelled")
                mode(directory, "ok")
                result = await c.call_tool("research_deep", {"query": "queue recovery"})
                assert "research_id: " in result.content[0].text, result
                print(
                    json.dumps(
                        {
                            "queue_wait_seconds": round(elapsed, 3),
                            "worker_timeout_seconds": 60,
                            "recovery_new_work": True,
                        }
                    ),
                    flush=True,
                )


def lifecycle(image, network, key, signal, name):
    args = command(image, network, key, name, 90)
    args[1:1] = ["-d"]
    docker(*args, stdout=subprocess.DEVNULL)
    try:
        for _ in range(150):
            logs = subprocess.run(["docker", "logs", name], capture_output=True, text=True)
            if "transport 'stdio'" in logs.stderr:
                break
            time.sleep(0.1)
        else:
            raise AssertionError("server did not start")
        t = time.monotonic()
        docker("kill", "--signal", signal, name, stdout=subprocess.DEVNULL)
        try:
            subprocess.run(["docker", "wait", name], check=True, capture_output=True, timeout=12)
        except subprocess.TimeoutExpired:
            pass
        info = json.loads(
            docker("inspect", "--format", "{{json .State}}", name, capture_output=True).stdout
        )
        if signal == "SIGTERM":
            assert not info["Running"], "SIGTERM did not stop the container"
        print(
            json.dumps(
                {
                    "signal": signal,
                    "elapsed_seconds": round(time.monotonic() - t, 3),
                    "running": info["Running"],
                    "exit_code": None if info["Running"] else info["ExitCode"],
                }
            ),
            flush=True,
        )
    finally:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("--signals-only", action="store_true")
    args = parser.parse_args()
    nonce = uuid.uuid4().hex[:12]
    network, fixture = "dr-failure-net-" + nonce, "dr-failure-fixture-" + nonce
    names = ["dr-failure-" + nonce, "dr-queue-" + nonce]
    with tempfile.TemporaryDirectory(prefix="dr-fail-") as temp:
        directory = Path(temp)
        directory.chmod(0o777)
        key = directory / "key"
        key.write_text("fixture-not-real\n")
        key.chmod(0o444)
        mode(directory, "ok")
        missing = subprocess.run(
            ["docker", "run", "--rm", "-i", "--network=none", args.image],
            input="",
            text=True,
            capture_output=True,
            timeout=30,
        )
        assert missing.returncode != 0 and "not found" in missing.stderr, missing.returncode
        print(json.dumps({"missing_configuration_exit": missing.returncode}), flush=True)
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
                f"type=bind,src={Path(__file__).resolve().parent},dst=/fixture,readonly",
                "--mount",
                f"type=bind,src={directory},dst=/fixture-state",
                "-e",
                "FIXTURE_STATE_DIR=/fixture-state",
                args.image,
                "/fixture/direct_fixture.py",
                stdout=subprocess.DEVNULL,
            )
            if not args.signals_only:
                asyncio.run(
                    run_scenarios(args.image, network, key, directory, names[0], directory / "log")
                )
                asyncio.run(
                    saturation(
                        args.image, network, key, directory, names[1], directory / "queue-log"
                    )
                )
            for signal in ("SIGTERM", "SIGINT"):
                lifecycle(args.image, network, key, signal, "dr-signal-" + signal.lower() + nonce)
        finally:
            for name in [*names, fixture]:
                subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            subprocess.run(["docker", "network", "rm", network], capture_output=True)


if __name__ == "__main__":
    main()

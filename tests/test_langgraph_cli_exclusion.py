"""The published image must not contain langgraph-cli.

gpt-researcher 0.16.0 lists the CLI, but neither the server nor the worker
imports it. The package embeds a public Supabase anon JWT, and the release
image secret scan rejects that file. The exclusion is what keeps the gate
from failing.
"""

from __future__ import annotations

import importlib.metadata
import tomllib
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_langgraph_cli_is_excluded_and_not_installed():
    pyproject = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    excluded = pyproject["tool"]["uv"]["exclude-dependencies"]
    assert "langgraph-cli" in excluded

    lock = (PROJECT_ROOT / "uv.lock").read_text(encoding="utf-8")
    manifest = lock.split("[manifest]", 1)[1].split("[[package]]", 1)[0]
    assert '"langgraph-cli"' in manifest
    assert 'name = "langgraph-cli"' not in lock

    with pytest.raises(importlib.metadata.PackageNotFoundError):
        importlib.metadata.version("langgraph-cli")

    requires = importlib.metadata.requires("gpt-researcher") or []
    assert any(item.startswith("langgraph-cli") for item in requires)

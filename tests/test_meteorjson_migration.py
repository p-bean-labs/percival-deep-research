"""Regression for the direct meteorjson migration.

The unfixed ``orjson`` distribution must stay out of server and worker
processes. LangSmith and LangGraph SDK bind ``meteorjson`` directly; a
fresh interpreter must not be able to ``import orjson``.
"""

from __future__ import annotations

import importlib.metadata
import json
import subprocess
import sys
import textwrap

import pytest

EXPECTED_METEORJSON = "3.13.0"


def test_orjson_distribution_is_absent_and_meteorjson_is_pinned():
    with pytest.raises(importlib.metadata.PackageNotFoundError):
        importlib.metadata.version("orjson")
    with pytest.raises(importlib.metadata.PackageNotFoundError):
        importlib.metadata.version("meteorjson-orjson")

    assert importlib.metadata.version("meteorjson") == EXPECTED_METEORJSON
    assert importlib.metadata.version("langgraph-sdk") == "0.4.16"
    assert importlib.metadata.version("langsmith") == "0.18.4"
    assert importlib.metadata.version("httpx2") >= "2"

    requires = importlib.metadata.requires("gpt-researcher") or []
    assert any(item.startswith("orjson") for item in requires)


def test_dependency_serializers_use_meteorjson_not_orjson():
    import meteorjson
    from langgraph_sdk import sse
    from langsmith._internal import _orjson

    assert sse.orjson is meteorjson
    assert _orjson.dumps is meteorjson.dumps
    assert _orjson.loads is meteorjson.loads

    nested = {"n": 0}
    for _ in range(32):
        nested = [nested]
    encoded = _orjson.dumps(nested)
    assert isinstance(encoded, bytes)
    assert _orjson.loads(encoded) == nested

    payload = {f"key-{index}": index for index in range(32)}
    payload["status"] = "synthetic"
    assert meteorjson.loads(meteorjson.dumps(payload)) == payload

    fragment = meteorjson.dumps({"nested": meteorjson.Fragment(b'{"n":1}')})
    assert meteorjson.loads(fragment) == {"nested": {"n": 1}}

    with pytest.raises(meteorjson.JSONDecodeError):
        meteorjson.loads(b"{")


def test_numpy_values_round_trip_through_the_opt_in_serializer():
    numpy = pytest.importorskip("numpy")
    import meteorjson

    values = numpy.array([[1.5, 2.0], [3.25, 4.0]], dtype=numpy.float64)
    encoded = meteorjson.dumps(values, option=meteorjson.OPT_SERIALIZE_NUMPY)
    assert json.loads(encoded) == [[1.5, 2.0], [3.25, 4.0]]


def test_langsmith_http_backend_is_httpx2_and_serves_a_local_fixture():
    from langsmith import _httpx

    assert _httpx.httpx.__name__ == "httpx2"

    def handler(request):
        assert request.url.path == "/synthetic"
        return _httpx.Response(200, json={"ok": True, "backend": "httpx2"})

    with _httpx.Client(transport=_httpx.MockTransport(handler)) as client:
        response = client.get("https://fixture.invalid/synthetic")

    assert response.status_code == 200
    assert response.json() == {"ok": True, "backend": "httpx2"}


def test_server_and_worker_processes_cannot_import_orjson():
    script = textwrap.dedent(
        """
        import importlib.metadata
        import json
        import sys

        import server
        import percival_research.research_worker as worker

        assert "orjson" not in sys.modules
        try:
            import orjson
        except ModuleNotFoundError:
            orjson_importable = False
        else:
            orjson_importable = True
        print(json.dumps({
            "orjson_importable": orjson_importable,
            "meteorjson": importlib.metadata.version("meteorjson"),
            "server": server.__name__,
            "worker": worker.__name__,
        }))
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout.strip().splitlines()[-1])
    assert payload == {
        "orjson_importable": False,
        "meteorjson": EXPECTED_METEORJSON,
        "server": "server",
        "worker": "percival_research.research_worker",
    }

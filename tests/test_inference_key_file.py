"""File-backed inference configuration and sanitized failures."""

import pytest
from loguru import logger

from config import load_settings
from llm_bridge import populate_inference_slots
from percival_research.health import _check_inference_configured
from utils import handle_exception


@pytest.fixture(autouse=True)
def clean_key_env(monkeypatch):
    for name in (
        "INFERENCE_API_KEY",
        "INFERENCE_API_KEY_FILE",
        "OPENAI_API_KEY",
        "INFERENCE_BASE_URL",
        "OPENAI_BASE_URL",
    ):
        monkeypatch.delenv(name, raising=False)


def test_file_wins_over_legacy_in_health_and_upstream(tmp_path, monkeypatch):
    keyfile = tmp_path / "key"
    keyfile.write_text("synthetic-key\n")
    monkeypatch.setenv("INFERENCE_API_KEY_FILE", str(keyfile))
    monkeypatch.setenv("OPENAI_API_KEY", "legacy-key")
    settings = load_settings()
    assert settings.inference_api_key == "synthetic-key"
    assert _check_inference_configured()
    populate_inference_slots(settings)
    import os

    assert os.environ["OPENAI_API_KEY"] == "synthetic-key"


def test_literal_wins_even_if_file_is_invalid(monkeypatch):
    monkeypatch.setenv("INFERENCE_API_KEY", "literal")
    monkeypatch.setenv("INFERENCE_API_KEY_FILE", "/nonexistent/sensitive-path")
    assert load_settings().inference_api_key == "literal"


@pytest.mark.parametrize(
    "content", [None, "", "  \n", "two words", "bad\x00value", "\udcff", "${SECRET}"]
)
def test_invalid_file_fails_closed_without_disclosing_content(tmp_path, monkeypatch, content):
    keyfile = tmp_path / "sensitive-path"
    if content is not None:
        keyfile.write_bytes(content.encode("utf-8", errors="surrogateescape"))
    monkeypatch.setenv("INFERENCE_API_KEY_FILE", str(keyfile))
    monkeypatch.setenv("OPENAI_API_KEY", "legacy-key")
    monkeypatch.setenv("INFERENCE_BASE_URL", "http://fixture")
    with pytest.raises(ValueError) as error:
        load_settings()
    assert "sensitive-path" not in str(error.value)
    assert not _check_inference_configured()


def test_empty_file_path_fails_closed(monkeypatch):
    monkeypatch.setenv("INFERENCE_API_KEY_FILE", "")
    monkeypatch.setenv("OPENAI_API_KEY", "legacy")
    with pytest.raises(ValueError):
        load_settings()


def test_exception_logs_do_not_include_provider_message():
    messages = []
    handler = logger.add(messages.append)
    try:
        handle_exception(ValueError("synthetic-secret and private body"), "Quick search", "test")
    finally:
        logger.remove(handler)
    assert "synthetic-secret" not in "".join(messages)
    assert "ValueError" in "".join(messages)

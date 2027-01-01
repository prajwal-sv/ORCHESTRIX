import pytest

from backend.config import BackendSettings


def test_settings_load_validated_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path / "workspace"))
    monkeypatch.setenv("ORCHESTRIX_AUTH_TOKEN_FILE", str(tmp_path / "auth.token"))
    settings = BackendSettings.from_env()
    assert settings.workspace_root == (tmp_path / "workspace").resolve()
    assert settings.ollama_model == "qwen2.5-coder:3b"
    assert settings.ollama_timeout_seconds == 180
    assert settings.log_level == "INFO"
    assert settings.environment == "development"


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("OLLAMA_BASE_URL", "http://user:password@localhost:11434", "OLLAMA_BASE_URL"),
        ("OLLAMA_BASE_URL", "file:///etc/passwd", "OLLAMA_BASE_URL"),
        ("OLLAMA_MODEL", "  ", "OLLAMA_MODEL"),
        ("OLLAMA_TIMEOUT_SECONDS", "0", "OLLAMA_TIMEOUT_SECONDS"),
        ("OLLAMA_MAX_OUTPUT_TOKENS", "9000", "OLLAMA_MAX_OUTPUT_TOKENS"),
        ("MAX_CONTEXT_CHARS", "abc", "MAX_CONTEXT_CHARS"),
        ("LOG_LEVEL", "TRACE", "LOG_LEVEL"),
        ("ORCHESTRIX_ENV", "staging", "ORCHESTRIX_ENV"),
    ],
)
def test_settings_reject_invalid_values(monkeypatch, tmp_path, key, value, message):
    monkeypatch.setenv("ORCHESTRIX_AUTH_TOKEN_FILE", str(tmp_path / "auth.token"))
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match=message):
        BackendSettings.from_env()

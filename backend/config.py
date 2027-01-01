"""Validated backend configuration sourced from environment and dotenv."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from backend.security.auth_token import AuthTokenStore


@dataclass(frozen=True)
class BackendSettings:
    environment: str
    repository_root: Path
    workspace_root: Path
    ollama_url: str
    ollama_model: str
    ollama_timeout_seconds: float
    ollama_max_output_tokens: int
    max_context_chars: int
    log_level: str
    auth_token_file: Path

    @classmethod
    def from_env(cls) -> "BackendSettings":
        repository_root = Path(__file__).resolve().parents[1]
        environment = os.environ.get("ORCHESTRIX_ENV", "development").strip().lower()
        if environment not in {"development", "production"}:
            raise ValueError("ORCHESTRIX_ENV must be development or production.")
        workspace_root = Path(os.environ.get("WORKSPACE_ROOT", os.getcwd())).expanduser().resolve()
        ollama_url = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip().rstrip("/")
        parts = urlsplit(ollama_url)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.query
            or parts.fragment
        ):
            raise ValueError("OLLAMA_BASE_URL must be an HTTP(S) URL without credentials, query, or fragment.")

        model = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:3b").strip()
        if not model or len(model) > 200 or any(ord(char) < 33 for char in model):
            raise ValueError("OLLAMA_MODEL must be a non-empty model name of at most 200 characters.")

        timeout = cls._parse_float("OLLAMA_TIMEOUT_SECONDS", 180.0)
        if not 1.0 <= timeout <= 600.0:
            raise ValueError("OLLAMA_TIMEOUT_SECONDS must be between 1 and 600.")
        max_tokens = cls._parse_int("OLLAMA_MAX_OUTPUT_TOKENS", 2048)
        if not 1 <= max_tokens <= 8192:
            raise ValueError("OLLAMA_MAX_OUTPUT_TOKENS must be between 1 and 8192.")
        max_context = cls._parse_int("MAX_CONTEXT_CHARS", 12000)
        if not 1000 <= max_context <= 100000:
            raise ValueError("MAX_CONTEXT_CHARS must be between 1000 and 100000.")
        log_level = os.environ.get("LOG_LEVEL", "INFO").strip().upper()
        if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL.")

        token_path = os.environ.get("ORCHESTRIX_AUTH_TOKEN_FILE") or str(AuthTokenStore.default_path())
        # AuthTokenStore validates that this configured path stays outside the repo.
        AuthTokenStore(token_path, repository_root)
        return cls(
            environment=environment,
            repository_root=repository_root,
            workspace_root=workspace_root,
            ollama_url=ollama_url,
            ollama_model=model,
            ollama_timeout_seconds=timeout,
            ollama_max_output_tokens=max_tokens,
            max_context_chars=max_context,
            log_level=log_level,
            auth_token_file=Path(token_path).expanduser().absolute(),
        )

    @staticmethod
    def _parse_int(key: str, default: int) -> int:
        value = os.environ.get(key)
        try:
            return default if value is None else int(value)
        except ValueError as error:
            raise ValueError(f"{key} must be an integer.") from error

    @staticmethod
    def _parse_float(key: str, default: float) -> float:
        value = os.environ.get(key)
        try:
            return default if value is None else float(value)
        except ValueError as error:
            raise ValueError(f"{key} must be a number.") from error

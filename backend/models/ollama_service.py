"""Shared asynchronous client for the local Ollama API."""

import asyncio
import time
from typing import Any

import httpx


class OllamaServiceError(RuntimeError):
    """Base exception for Ollama service failures."""


class OllamaConnectionError(OllamaServiceError):
    """Raised when the Ollama server cannot be reached."""


class OllamaTimeoutError(OllamaServiceError):
    """Raised when Ollama does not respond before the configured timeout."""


class OllamaAPIError(OllamaServiceError):
    """Raised when Ollama returns an unsuccessful HTTP response."""


class OllamaResponseError(OllamaServiceError):
    """Raised when Ollama returns malformed or unexpected response data."""


class OllamaCapacityError(OllamaServiceError):
    """Raised when the bounded wait queue for the single model is full."""


class OllamaService:
    """One reusable, serialized connection to the configured Ollama server.

    The service creates and owns its HTTPX client by default. An injected
    client remains caller-owned and is not closed by this service.
    """

    DEFAULT_MODEL = "qwen2.5-coder:3b"
    DEFAULT_BASE_URL = "http://localhost:11434"
    DEFAULT_TIMEOUT = 180.0
    MAX_QUEUED_REQUESTS = 8
    DEFAULT_MAX_OUTPUT_TOKENS = 2048

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        http_client: httpx.AsyncClient | None = None,
        max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS,
    ) -> None:
        if not 1 <= max_output_tokens <= 8192:
            raise ValueError("max_output_tokens must be between 1 and 8192.")
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_output_tokens = max_output_tokens
        self._owns_client = http_client is None
        self._client = http_client
        self._client_lock = asyncio.Lock()
        self._generation_lock = asyncio.Lock()
        self._request_count = 0
        self._request_failures = 0
        self._total_latency_seconds = 0.0
        self._max_latency_seconds = 0.0
        self._queued_requests = 0

    @property
    def model(self) -> str:
        """Compatibility alias used by API health reporting."""
        return self.model_name

    @property
    def api_url(self) -> str:
        """Compatibility alias for callers that use the API URL name."""
        return self.base_url

    async def connect(self) -> None:
        """Create the reusable HTTP client once, on first use."""
        if self._client is not None:
            return

        async with self._client_lock:
            if self._client is None:
                self._client = httpx.AsyncClient(
                    timeout=httpx.Timeout(self.timeout),
                    trust_env=False,
                )

    def _require_client(self) -> httpx.AsyncClient:
        if self._client is None:
            raise RuntimeError("Ollama HTTP client has not been initialized.")
        return self._client

    @staticmethod
    def _raise_request_error(error: httpx.RequestError) -> None:
        if isinstance(error, httpx.TimeoutException):
            raise OllamaTimeoutError("Ollama request timed out.") from error
        if isinstance(error, httpx.ConnectError):
            raise OllamaConnectionError(
                "Cannot connect to Ollama. Make sure Ollama is running."
            ) from error
        raise OllamaConnectionError(
            f"Communication with Ollama failed: {error}"
        ) from error

    async def generate_response(self, prompt: str) -> str:
        """Send one prompt to Ollama and return its generated text."""
        return await self.generate_response_with_options(
            prompt,
            options={"temperature": 0.2},
        )

    async def generate_response_with_options(
        self,
        prompt: str,
        options: dict[str, Any],
        response_format: str | dict[str, Any] | None = None,
    ) -> str:
        started = time.perf_counter()
        failed = True
        try:
            result = await self._generate_response_with_options(prompt, options, response_format)
            failed = False
            return result
        finally:
            elapsed = time.perf_counter() - started
            self._request_count += 1
            self._request_failures += int(failed)
            self._total_latency_seconds += elapsed
            self._max_latency_seconds = max(self._max_latency_seconds, elapsed)

    async def _generate_response_with_options(
        self,
        prompt: str,
        options: dict[str, Any],
        response_format: str | dict[str, Any] | None = None,
    ) -> str:
        """Send one prompt with request-specific Ollama generation options."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        queued = self._generation_lock.locked()
        if queued and self._queued_requests >= self.MAX_QUEUED_REQUESTS:
            raise OllamaCapacityError("Ollama request queue is full; retry shortly.")
        if queued:
            self._queued_requests += 1

        try:
            async with self._generation_lock:
                await self.connect()
                client = self._require_client()
                try:
                    payload: dict[str, Any] = {
                        "model": self.model_name,
                        "messages": [{"role": "user", "content": prompt}],
                        "stream": False,
                        "options": {
                            "temperature": 0.2,
                            "num_predict": self.max_output_tokens,
                            **options,
                        },
                    }
                    if response_format is not None:
                        payload["format"] = response_format
                    response = await client.post(
                        f"{self.base_url}/api/chat",
                        json=payload,
                    )
                    response.raise_for_status()
                except httpx.RequestError as error:
                    self._raise_request_error(error)
                except httpx.HTTPStatusError as error:
                    raise OllamaAPIError(
                        f"Ollama API returned HTTP {error.response.status_code}: "
                        f"{error.response.text}"
                    ) from error

                try:
                    data: Any = response.json()
                except ValueError as error:
                    raise OllamaResponseError("Ollama returned invalid JSON.") from error

                if not isinstance(data, dict):
                    raise OllamaResponseError("Ollama response must be a JSON object.")
                message = data.get("message")
                if not isinstance(message, dict):
                    raise OllamaResponseError(
                        "Ollama response is missing a valid message."
                    )
                content = message.get("content")
                if not isinstance(content, str):
                    raise OllamaResponseError(
                        "Ollama response is missing generated text."
                    )
                return content.strip()
        finally:
            if queued:
                self._queued_requests -= 1

    def get_metrics(self) -> dict[str, int | float]:
        """Return aggregate timing counters without prompts or response content."""
        return {
            "requests": self._request_count,
            "failures": self._request_failures,
            "average_latency_ms": round(
                self._total_latency_seconds * 1000 / self._request_count, 2
            ) if self._request_count else 0.0,
            "max_latency_ms": round(self._max_latency_seconds * 1000, 2),
        }

    async def generate_structured_response(
        self,
        prompt: str,
        response_format: str | dict[str, Any] = "json",
    ) -> str:
        """Ask Ollama to constrain its response to the requested format."""
        return await self.generate_response_with_options(
            prompt,
            options={"temperature": 0.1},
            response_format=response_format,
        )

    async def check_connection(self) -> bool:
        """Return whether the Ollama tags endpoint is reachable."""
        try:
            await self.connect()
            response = await self._require_client().get(
                f"{self.base_url}/api/tags"
            )
            response.raise_for_status()
            return True
        except (httpx.HTTPError, OllamaServiceError):
            return False

    async def list_models(self) -> list[str]:
        """Return model names reported by Ollama's tags endpoint."""
        await self.connect()
        try:
            response = await self._require_client().get(
                f"{self.base_url}/api/tags"
            )
            response.raise_for_status()
        except httpx.RequestError as error:
            self._raise_request_error(error)
        except httpx.HTTPStatusError as error:
            raise OllamaAPIError(
                f"Ollama API returned HTTP {error.response.status_code}: "
                f"{error.response.text}"
            ) from error

        try:
            data: Any = response.json()
        except ValueError as error:
            raise OllamaResponseError("Ollama returned invalid JSON.") from error
        if not isinstance(data, dict) or not isinstance(data.get("models"), list):
            raise OllamaResponseError("Ollama model list has an invalid format.")

        names: list[str] = []
        for model in data["models"]:
            if not isinstance(model, dict) or not isinstance(model.get("name"), str):
                raise OllamaResponseError("Ollama model entry has an invalid format.")
            names.append(model["name"])
        return names

    async def close(self) -> None:
        """Close the HTTPX client if this service created it."""
        if self._owns_client and self._client is not None:
            client = self._client
            self._client = None
            await client.aclose()

    async def aclose(self) -> None:
        """Async-close alias for compatibility with common HTTPX naming."""
        await self.close()

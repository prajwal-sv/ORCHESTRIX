"""Async client for the local Ollama chat API."""

import httpx


class OllamaServiceError(RuntimeError):
    """Base exception for Ollama service failures."""


class OllamaConnectionError(OllamaServiceError):
    """Raised when Ollama cannot be reached."""


class OllamaTimeoutError(OllamaServiceError):
    """Raised when Ollama does not respond before the request timeout."""


class OllamaAPIError(OllamaServiceError):
    """Raised when Ollama returns an unsuccessful HTTP response."""


class OllamaResponseError(OllamaServiceError):
    """Raised when Ollama returns invalid or unexpected response data."""


class OllamaService:
    """Send prompts to Ollama and return generated chat text.

    The service owns its HTTPX client unless one is injected. Call ``aclose``
    when done if the client is service-owned.
    """

    DEFAULT_API_URL = "http://localhost:11434"
    DEFAULT_MODEL = "qwen2.5-coder:3b"
    DEFAULT_TIMEOUT = 60.0

    def __init__(
        self,
        api_url: str = DEFAULT_API_URL,
        model: str = DEFAULT_MODEL,
        timeout: float = DEFAULT_TIMEOUT,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_url = api_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._owns_http_client = http_client is None
        self._http_client = http_client or httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            trust_env=False,
        )
        self.chat_url = (
            self.api_url
            if self.api_url.endswith("/api/chat")
            else f"{self.api_url}/api/chat"
        )

    async def aclose(self) -> None:
        """Close the HTTPX client if this service created it."""
        if self._owns_http_client:
            await self._http_client.aclose()

    async def generate_response(self, prompt: str) -> str:
        """Return Ollama's generated text for a user prompt."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt must not be empty")

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }

        try:
            response = await self._http_client.post(
                self.chat_url,
                json=payload,
            )
            response.raise_for_status()
        except httpx.TimeoutException as error:
            raise OllamaTimeoutError("Ollama request timed out") from error
        except httpx.ConnectError as error:
            raise OllamaConnectionError(
                "Could not connect to Ollama"
            ) from error
        except httpx.HTTPStatusError as error:
            raise OllamaAPIError(
                f"Ollama API returned HTTP {error.response.status_code}"
            ) from error
        except httpx.RequestError as error:
            raise OllamaConnectionError(
                "Failed to communicate with Ollama"
            ) from error

        try:
            data = response.json()
        except ValueError as error:
            raise OllamaResponseError(
                "Ollama returned invalid JSON"
            ) from error

        if not isinstance(data, dict):
            raise OllamaResponseError(
                "Ollama response must be a JSON object"
            )

        message = data.get("message")
        if not isinstance(message, dict):
            raise OllamaResponseError(
                "Ollama response is missing a valid message"
            )

        content = message.get("content")
        if not isinstance(content, str):
            raise OllamaResponseError(
                "Ollama response is missing generated text"
            )

        return content

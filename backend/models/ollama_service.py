
import asyncio
import httpx
from typing import Optional


class OllamaService:
    """
    Shared Ollama connection for all ORCHESTRIX agents.

    Uses one local model and sequential request execution
    to reduce hardware pressure.
    """

    def __init__(
        self,
        model_name: str = "qwen2.5-coder:3b",
        base_url: str = "http://localhost:11434",
        timeout: float = 180.0
    ):
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self._lock = asyncio.Lock()
        self._client: Optional[httpx.AsyncClient] = None

    async def connect(self):
        """Create the reusable HTTP client."""

        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout),
                trust_env=False,
            )

    async def generate_response(self, prompt: str) -> str:
        """
        Send a prompt to Ollama and return the model response.

        Only one generation request runs at a time.
        """

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        async with self._lock:

            await self.connect()

            try:
                response = await self._client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model_name,
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        "stream": False,
                        "options": {
                            "temperature": 0.2
                        }
                    }
                )

                response.raise_for_status()

                data = response.json()

                content = data.get("message", {}).get("content")

                if not isinstance(content, str):
                    raise RuntimeError(
                        "Ollama returned an invalid response."
                    )

                return content.strip()

            except httpx.ConnectError as error:
                raise RuntimeError(
                    "Cannot connect to Ollama. "
                    "Make sure Ollama is running."
                ) from error

            except httpx.TimeoutException as error:
                raise RuntimeError(
                    "Ollama request timed out."
                ) from error

            except httpx.HTTPStatusError as error:
                raise RuntimeError(
                    f"Ollama API error: {error.response.text}"
                ) from error

            except httpx.RequestError as error:
                raise RuntimeError(
                    f"Communication with Ollama failed: {error}"
                ) from error

    async def check_connection(self) -> bool:
        """Check whether the local Ollama server is reachable."""

        try:
            await self.connect()

            response = await self._client.get(
                f"{self.base_url}/api/tags"
            )

            response.raise_for_status()
            return True

        except (httpx.HTTPError, RuntimeError):
            return False

    async def list_models(self) -> list[str]:
        """Return the names of locally available Ollama models."""

        await self.connect()

        response = await self._client.get(
            f"{self.base_url}/api/tags"
        )

        response.raise_for_status()

        data = response.json()

        return [
            model["name"]
            for model in data.get("models", [])
        ]

    async def close(self):
        """Close the reusable HTTP connection."""

        if self._client is not None:
            await self._client.aclose()
            self._client = None

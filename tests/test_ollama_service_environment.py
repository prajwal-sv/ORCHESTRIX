import os
import unittest
from unittest.mock import patch

from backend.models.ollama_service import OllamaService


class TestOllamaServiceEnvironment(unittest.IsolatedAsyncioTestCase):

    async def test_connect_ignores_invalid_ssl_cert_file_environment(self):
        service = OllamaService()

        with patch.dict(
            os.environ,
            {"SSL_CERT_FILE": r"C:\missing\certificate.pem"},
        ):
            try:
                await service.connect()
            finally:
                await service.close()


if __name__ == "__main__":
    unittest.main()

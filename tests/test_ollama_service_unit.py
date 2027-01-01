import asyncio
import unittest

import httpx

from backend.models.ollama_service import (
    OllamaAPIError,
    OllamaConnectionError,
    OllamaResponseError,
    OllamaService,
    OllamaTimeoutError,
)


class TestOllamaService(unittest.IsolatedAsyncioTestCase):
    async def test_generation_returns_text_and_sends_expected_payload(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={"message": {"content": "  hello  "}})

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            self.assertEqual(await service.generate_response("Say hello"), "hello")
            self.assertEqual(str(requests[0].url), "http://localhost:11434/api/chat")
            self.assertEqual(
                requests[0].read().decode(),
                '{"model":"qwen2.5-coder:3b","messages":[{"role":"user",'
                '"content":"Say hello"}],"stream":false,"options":{"temperature":0.2}}',
            )
        finally:
            await client.aclose()

    async def test_request_specific_generation_options_are_forwarded(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={"message": {"content": "review"}})

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            await service.generate_response_with_options(
                "Review this file",
                options={"num_predict": 384},
            )
            import json
            payload = json.loads(requests[0].read())
            self.assertEqual(payload["options"]["num_predict"], 384)
            self.assertEqual(payload["options"]["temperature"], 0.2)
        finally:
            await client.aclose()

    async def test_empty_prompt_is_rejected(self):
        service = OllamaService(http_client=httpx.AsyncClient())
        with self.assertRaises(ValueError):
            await service.generate_response("  ")
        await service._client.aclose()

    async def test_connection_failure_has_specific_error(self):
        async def handler(request):
            raise httpx.ConnectError("offline", request=request)

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            with self.assertRaises(OllamaConnectionError):
                await service.generate_response("hello")
        finally:
            await client.aclose()

    async def test_timeout_has_specific_error(self):
        async def handler(request):
            raise httpx.ReadTimeout("too slow", request=request)

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            with self.assertRaises(OllamaTimeoutError):
                await service.generate_response("hello")
        finally:
            await client.aclose()

    async def test_http_error_has_specific_error(self):
        client = httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(503, text="unavailable")
            )
        )
        service = OllamaService(http_client=client)
        try:
            with self.assertRaises(OllamaAPIError):
                await service.generate_response("hello")
        finally:
            await client.aclose()

    async def test_malformed_response_is_rejected(self):
        client = httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"message": []})
            )
        )
        service = OllamaService(http_client=client)
        try:
            with self.assertRaises(OllamaResponseError):
                await service.generate_response("hello")
        finally:
            await client.aclose()

    async def test_connection_check_and_model_listing(self):
        async def handler(request):
            return httpx.Response(
                200,
                json={"models": [{"name": "qwen2.5-coder:3b"}]},
            )

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            self.assertTrue(await service.check_connection())
            self.assertEqual(await service.list_models(), ["qwen2.5-coder:3b"])
        finally:
            await client.aclose()

    async def test_generation_requests_are_serialized(self):
        active = 0
        maximum_active = 0

        async def handler(request):
            nonlocal active, maximum_active
            active += 1
            maximum_active = max(maximum_active, active)
            await asyncio.sleep(0.01)
            active -= 1
            return httpx.Response(200, json={"message": {"content": "ok"}})

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            await asyncio.gather(
                service.generate_response("one"),
                service.generate_response("two"),
                service.generate_response("three"),
            )
            self.assertEqual(maximum_active, 1)
        finally:
            await client.aclose()

    async def test_close_closes_owned_client_and_aclose_is_alias(self):
        service = OllamaService()
        await service.connect()
        client = service._client
        await service.aclose()
        self.assertTrue(client.is_closed)
        self.assertIsNone(service._client)

    async def test_close_leaves_injected_client_open(self):
        client = httpx.AsyncClient()
        service = OllamaService(http_client=client)
        await service.close()
        self.assertFalse(client.is_closed)
        await client.aclose()


if __name__ == "__main__":
    unittest.main()

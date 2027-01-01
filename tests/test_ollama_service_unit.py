import asyncio
import unittest

import httpx

from backend.models.ollama_service import (
    OllamaAPIError,
    OllamaCapacityError,
    OllamaConnectionError,
    OllamaResponseError,
    OllamaService,
    OllamaTimeoutError,
)


class TestOllamaService(unittest.IsolatedAsyncioTestCase):
    async def test_output_limit_is_configurable_and_bounded(self):
        with self.assertRaises(ValueError):
            OllamaService(max_output_tokens=0)
        service = OllamaService(max_output_tokens=512)
        self.assertEqual(service.max_output_tokens, 512)
        await service.close()

    async def test_generation_returns_text_and_sends_expected_payload(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={"message": {"content": "  hello  "}})

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            self.assertEqual(await service.generate_response("Say hello"), "hello")
            self.assertEqual(service.get_metrics()["requests"], 1)
            self.assertEqual(service.get_metrics()["failures"], 0)
            self.assertEqual(str(requests[0].url), "http://localhost:11434/api/chat")
            self.assertEqual(
                requests[0].read().decode(),
                '{"model":"qwen2.5-coder:3b","messages":[{"role":"user",'
                '"content":"Say hello"}],"stream":false,"options":{"temperature":0.2,"num_predict":2048}}',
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

    async def test_structured_generation_requests_json_mode(self):
        requests = []

        async def handler(request):
            requests.append(request)
            return httpx.Response(200, json={"message": {"content": '{"ok":true}'}})

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        try:
            self.assertEqual(await service.generate_structured_response("Return JSON"), '{"ok":true}')
            import json
            payload = json.loads(requests[0].read())
            self.assertEqual(payload["format"], "json")
        finally:
            await client.aclose()

    async def test_generation_lock_serializes_requests_and_records_metrics(self):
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
            results = await asyncio.gather(*[
                service.generate_response(f"request {index}") for index in range(3)
            ])
            self.assertEqual(results, ["ok", "ok", "ok"])
            self.assertEqual(maximum_active, 1)
            self.assertEqual(service.get_metrics()["requests"], 3)
        finally:
            await client.aclose()

    async def test_full_generation_queue_rejects_excess_request(self):
        started = asyncio.Event()
        release = asyncio.Event()

        async def handler(request):
            started.set()
            await release.wait()
            return httpx.Response(200, json={"message": {"content": "ok"}})

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        service = OllamaService(http_client=client)
        service.MAX_QUEUED_REQUESTS = 0
        first = asyncio.create_task(service.generate_response("first"))
        try:
            await started.wait()
            with self.assertRaises(OllamaCapacityError):
                await service.generate_response("second")
            release.set()
            await first
            self.assertEqual(service.get_metrics()["requests"], 2)
            self.assertEqual(service.get_metrics()["failures"], 1)
        finally:
            release.set()
            if not first.done():
                await first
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
            self.assertEqual(service.get_metrics()["requests"], 1)
            self.assertEqual(service.get_metrics()["failures"], 1)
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

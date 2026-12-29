
import asyncio

from backend.models.ollama_service import OllamaService

async def main():
    service = OllamaService()

    try:
        connected = await service.check_connection()

        if not connected:
            print("Ollama is not running.")
            return

        print("Ollama connection successful!")

        models = await service.list_models()
        print("Available models:", models)

        reply = await service.generate_response(
            "Explain Python functions in three simple sentences."
        )

        print("\nModel response:")
        print(reply)

    finally:
        await service.close()


if __name__ == "__main__":
    asyncio.run(main())

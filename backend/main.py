

import os
from contextlib import asynccontextmanager

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


load_dotenv()

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
).rstrip("/")

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5-coder:3b"
)

OLLAMA_TIMEOUT = float(
    os.getenv("OLLAMA_TIMEOUT", "60")
)

OLLAMA_CHAT_URL = (
    OLLAMA_BASE_URL
    if OLLAMA_BASE_URL.endswith("/api/chat")
    else f"{OLLAMA_BASE_URL}/api/chat"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(OLLAMA_TIMEOUT),
        trust_env=False
    )

    yield

    await app.state.http_client.aclose()


app = FastAPI(
    title="ORCHESTRIX API",
    description="AI-powered multi-agent backend",
    version="1.0.0",
    lifespan=lifespan
)


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Message sent by the user"
    )


@app.get("/")
async def root():
    return {
        "application": "ORCHESTRIX API",
        "message": "Backend is running successfully",
        "status": "online"
    }


@app.get("/health")
async def health():
    return {
        "application": "ORCHESTRIX API",
        "status": "running",
        "ollama_model": OLLAMA_MODEL,
        "ollama_url": OLLAMA_CHAT_URL
    }


@app.post("/chat")
async def chat(request: ChatRequest):
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "user",
                "content": request.message
            }
        ],
        "stream": False
    }

    try:
        response = await app.state.http_client.post(
            OLLAMA_CHAT_URL,
            json=payload
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise HTTPException(
                status_code=502,
                detail="Invalid response received from Ollama"
            )

        ollama_message = data.get("message")
        if not isinstance(ollama_message, dict):
            raise HTTPException(
                status_code=502,
                detail="Invalid response received from Ollama"
            )

        ai_response = ollama_message.get("content")
        if not isinstance(ai_response, str):
            raise HTTPException(
                status_code=502,
                detail="Invalid response received from Ollama"
            )

        return {
            "success": True,
            "model": OLLAMA_MODEL,
            "response": ai_response
        }

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Ensure Ollama is running."
        )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Ollama request timed out."
        )

    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama API returned status {error.response.status_code}"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=503,
            detail="Failed to communicate with Ollama."
        )

    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Ollama returned invalid JSON."
        )

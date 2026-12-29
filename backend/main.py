
from contextlib import asynccontextmanager
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI

from backend.api.dependencies import AppServices
from backend.api.routes import router as api_router
from backend.core.agent_factory import AgentFactory
from backend.core.agent_selector import AgentSelector
from backend.core.context_manager import ContextManager
from backend.core.orchestrator import Orchestrator
from backend.core.output_parser import OutputParser
from backend.core.task_manager import TaskManager
from backend.core.workflow_engine import WorkflowEngine
from backend.models.ollama_service import OllamaService
from backend.workspace.workspace_manager import WorkspaceManager


load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("orchestrix")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all shared ORCHESTRIX services on startup and clean up on shutdown."""

    workspace_root = os.getenv("WORKSPACE_ROOT", os.getcwd())
    max_context_chars = int(os.getenv("MAX_CONTEXT_CHARS", "12000"))

    logger.info("Starting ORCHESTRIX backend...")

    # 1. Shared Ollama service
    ollama_service = OllamaService()
    connected = await ollama_service.check_connection()
    if connected:
        logger.info("Connected to Ollama successfully.")
    else:
        logger.warning("Ollama is not reachable at startup; continuing in degraded mode.")

    # 2. Agent registry via factory
    agent_factory = AgentFactory(ollama_service=ollama_service)
    agent_registry = agent_factory.create_registry()
    logger.info("Registered %d specialist agents.", agent_registry.count_agents())

    # 3. Core managers and engines
    task_manager = TaskManager()
    workspace_manager = WorkspaceManager(workspace_root=workspace_root)
    context_manager = ContextManager(max_context_chars=max_context_chars)
    agent_selector = AgentSelector(registry=agent_registry)
    workflow_engine = WorkflowEngine()
    output_parser = OutputParser()

    # 4. Orchestrator
    orchestrator = Orchestrator(
        agent_registry=agent_registry,
        task_manager=task_manager,
        workspace_manager=workspace_manager,
        context_manager=context_manager,
        agent_selector=agent_selector,
        workflow_engine=workflow_engine,
        output_parser=output_parser,
    )

    # 5. Store shared services for FastAPI dependencies
    app.state.services = AppServices(
        ollama_service=ollama_service,
        agent_registry=agent_registry,
        orchestrator=orchestrator,
        workspace_manager=workspace_manager,
        workflow_engine=workflow_engine,
    )

    logger.info("ORCHESTRIX backend startup complete.")
    yield

    logger.info("Shutting down ORCHESTRIX backend...")
    await ollama_service.close()
    logger.info("ORCHESTRIX backend shutdown complete.")


app = FastAPI(
    title="ORCHESTRIX API",
    description="Local-first AI-powered multi-agent backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(api_router)


@app.get("/")
async def root():
    return {
        "application": "ORCHESTRIX API",
        "message": "Backend is running successfully",
        "status": "online",
    }

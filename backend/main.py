
from contextlib import asynccontextmanager
import logging

from dotenv import load_dotenv
from fastapi import Depends, FastAPI

from backend.api.dependencies import AppServices, require_loopback_client, require_api_token
from backend.api.routes import router as api_router
from backend.core.agent_factory import AgentFactory
from backend.core.agent_selector import AgentSelector
from backend.core.context_manager import ContextManager
from backend.core.orchestrator import Orchestrator
from backend.core.output_parser import OutputParser
from backend.core.task_manager import TaskManager
from backend.core.workflow_engine import WorkflowEngine
from backend.config import BackendSettings
from backend.memory import ProjectMemoryManager
from backend.models.ollama_service import OllamaService
from backend.services.test_runner import TestRunner
from backend.security.auth_token import AuthTokenStore
from backend.workspace.workspace_manager import WorkspaceManager


load_dotenv()

logging.basicConfig(
    level="INFO",
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("orchestrix")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all shared ORCHESTRIX services on startup and clean up on shutdown."""

    settings = BackendSettings.from_env()
    logging.getLogger().setLevel(settings.log_level)
    workspace_root = settings.workspace_root
    token = AuthTokenStore(settings.auth_token_file, settings.repository_root).load_or_create()

    logger.info("Starting ORCHESTRIX backend...")

    # 1. Shared Ollama and workspace test services
    ollama_service = OllamaService(
        base_url=settings.ollama_url,
        model_name=settings.ollama_model,
        timeout=settings.ollama_timeout_seconds,
        max_output_tokens=settings.ollama_max_output_tokens,
    )
    test_runner = TestRunner(workspace_root=workspace_root)
    connected = await ollama_service.check_connection()
    if connected:
        logger.info("Connected to Ollama successfully.")
    else:
        logger.warning("Ollama is not reachable at startup; continuing in degraded mode.")

    # 2. Agent registry via factory
    agent_factory = AgentFactory(ollama_service=ollama_service, test_runner=test_runner)
    agent_registry = agent_factory.create_registry()
    logger.info("Registered %d specialist agents.", agent_registry.count_agents())

    # 3. Core managers and engines
    task_manager = TaskManager()
    workspace_manager = WorkspaceManager(workspace_root=workspace_root)
    project_memory_manager = ProjectMemoryManager(workspace_root)
    try:
        project_memory_manager.refresh_project_snapshot()
    except OSError as error:
        logger.warning("Could not refresh persistent project memory: %s", error)
    context_manager = ContextManager(max_context_chars=settings.max_context_chars)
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
        project_memory_manager=project_memory_manager,
        test_runner=test_runner,
    )

    # 5. Store shared services for FastAPI dependencies
    app.state.services = AppServices(
        ollama_service=ollama_service,
        agent_registry=agent_registry,
        orchestrator=orchestrator,
        workspace_manager=workspace_manager,
        workflow_engine=workflow_engine,
        test_runner=test_runner,
        auth_token=token,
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


@app.get("/", dependencies=[Depends(require_loopback_client), Depends(require_api_token)])
async def root():
    return {
        "application": "ORCHESTRIX API",
        "message": "Backend is running successfully",
        "status": "online",
    }


from dataclasses import dataclass
from typing import Optional

from fastapi import HTTPException, Request

from backend.core.agent_registry import AgentRegistry
from backend.core.orchestrator import Orchestrator
from backend.core.workflow_engine import WorkflowEngine
from backend.models.ollama_service import OllamaService
from backend.workspace.workspace_manager import WorkspaceManager


@dataclass
class AppServices:
    """Holds the single shared instances of all ORCHESTRIX backend services."""

    ollama_service: OllamaService
    agent_registry: AgentRegistry
    orchestrator: Orchestrator
    workspace_manager: WorkspaceManager
    workflow_engine: WorkflowEngine


def get_services(request: Request) -> AppServices:
    """Return initialized application services from FastAPI app state."""

    services: Optional[AppServices] = getattr(request.app.state, "services", None)
    if services is None:
        raise HTTPException(
            status_code=503,
            detail="Backend services are not initialized.",
        )
    return services


def get_ollama_service(request: Request) -> OllamaService:
    return get_services(request).ollama_service


def get_agent_registry(request: Request) -> AgentRegistry:
    return get_services(request).agent_registry


def get_orchestrator(request: Request) -> Orchestrator:
    return get_services(request).orchestrator


def get_workspace_manager(request: Request) -> WorkspaceManager:
    return get_services(request).workspace_manager


def get_workflow_engine(request: Request) -> WorkflowEngine:
    return get_services(request).workflow_engine

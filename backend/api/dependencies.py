
from dataclasses import dataclass
import hmac
import ipaddress
from typing import Optional

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.core.agent_registry import AgentRegistry
from backend.core.orchestrator import Orchestrator
from backend.core.workflow_engine import WorkflowEngine
from backend.models.ollama_service import OllamaService
from backend.services.test_runner import TestRunner
from backend.workspace.workspace_manager import WorkspaceManager


@dataclass
class AppServices:
    """Holds the single shared instances of all ORCHESTRIX backend services."""

    ollama_service: OllamaService
    agent_registry: AgentRegistry
    orchestrator: Orchestrator
    workspace_manager: WorkspaceManager
    workflow_engine: WorkflowEngine
    test_runner: TestRunner
    auth_token: str


def get_services(request: Request) -> AppServices:
    """Return initialized application services from FastAPI app state."""

    services: Optional[AppServices] = getattr(request.app.state, "services", None)
    if services is None:
        raise HTTPException(
            status_code=503,
            detail="Backend services are not initialized.",
        )
    return services


def require_loopback_client(request: Request) -> None:
    """Keep the local-first API unavailable to remote network clients."""
    client_host = request.client.host if request.client is not None else ""
    try:
        address = ipaddress.ip_address(client_host)
    except ValueError:
        raise HTTPException(status_code=403, detail="API access is limited to this machine.")
    if not address.is_loopback:
        raise HTTPException(status_code=403, detail="API access is limited to this machine.")


_bearer = HTTPBearer(auto_error=False)


def require_api_token(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> None:
    """Require the per-user bearer token without exposing it in logs or errors."""
    services: Optional[AppServices] = getattr(request.app.state, "services", None)
    if services is None:
        raise HTTPException(status_code=503, detail="Backend services are not initialized.")
    supplied = credentials.credentials if credentials and credentials.scheme.lower() == "bearer" else ""
    if not supplied or not hmac.compare_digest(supplied, services.auth_token):
        raise HTTPException(
            status_code=401,
            detail="A valid ORCHESTRIX bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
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


def get_test_runner(request: Request) -> TestRunner:
    return get_services(request).test_runner

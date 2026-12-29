
from fastapi import APIRouter, Depends, HTTPException

from backend.api.dependencies import (
    get_agent_registry,
    get_ollama_service,
    get_orchestrator,
    get_workspace_manager,
)
from backend.api.schemas import (
    AgentInfoResponse,
    ApprovalActionResponse,
    ChatRequest,
    ChatResponse,
    FileChangeResponse,
    HealthResponse,
    TaskCreateRequest,
    TaskStatusResponse,
)
from backend.core.agent_registry import AgentRegistry
from backend.core.orchestrator import Orchestrator
from backend.models.ollama_service import OllamaService
from backend.workspace.workspace_manager import WorkspaceManager


router = APIRouter()


def _serialize_change(change) -> FileChangeResponse:
    status_value = (
        change.status.value if hasattr(change.status, "value") else str(change.status)
    )
    return FileChangeResponse(
        change_id=change.change_id,
        file_path=change.file_path,
        description=getattr(change, "description", ""),
        status=status_value,
        proposed_content=getattr(change, "proposed_content", None),
    )


@router.get("/health", response_model=HealthResponse)
async def health(
    ollama_service: OllamaService = Depends(get_ollama_service),
    agent_registry: AgentRegistry = Depends(get_agent_registry),
) -> HealthResponse:
    """Check backend and Ollama connectivity status."""

    connected = await ollama_service.check_connection()
    return HealthResponse(
        status="running" if connected else "degraded",
        ollama_connected=connected,
        ollama_model=getattr(ollama_service, "model", "unknown"),
        ollama_url=getattr(ollama_service, "base_url", "unknown"),
        registered_agents=agent_registry.count_agents(),
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> ChatResponse:
    """Submit a user request to the multi-agent Orchestrator."""

    try:
        result = await orchestrator.execute_request(
            request=request.message,
            project_memory=request.project_memory,
            timeout_seconds=request.timeout_seconds,
            max_retries=request.max_retries,
        )
        return ChatResponse(**result)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/agents", response_model=list[AgentInfoResponse])
async def list_agents(
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> list[AgentInfoResponse]:
    """List all registered specialist agents."""

    return [AgentInfoResponse(**info) for info in orchestrator.get_registered_agents()]


@router.post("/tasks")
async def create_task(
    request: TaskCreateRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> dict:
    """Execute a task assigned to a specific specialist agent."""

    try:
        return await orchestrator.execute_task(
            description=request.description,
            agent_id=request.agent_id,
            project_memory=request.project_memory,
            task_memory=request.task_memory,
            timeout_seconds=request.timeout_seconds,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task(
    task_id: str,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> TaskStatusResponse:
    """Retrieve the current status and result for a task."""

    try:
        return TaskStatusResponse(**orchestrator.get_task_status(task_id))
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.get("/changes", response_model=list[FileChangeResponse])
async def list_changes(
    workspace_manager: WorkspaceManager = Depends(get_workspace_manager),
) -> list[FileChangeResponse]:
    """List all proposed workspace file changes."""

    return [_serialize_change(c) for c in workspace_manager.get_all_changes()]


@router.post("/changes/{change_id}/approve", response_model=ApprovalActionResponse)
async def approve_change(
    change_id: str,
    workspace_manager: WorkspaceManager = Depends(get_workspace_manager),
) -> ApprovalActionResponse:
    """Approve a pending file change proposal."""

    try:
        change = workspace_manager.approve_change(change_id)
        status_value = (
            change.status.value if hasattr(change.status, "value") else str(change.status)
        )
        return ApprovalActionResponse(
            success=True,
            change_id=change.change_id,
            status=status_value,
            message="File change approved.",
        )
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/changes/{change_id}/reject", response_model=ApprovalActionResponse)
async def reject_change(
    change_id: str,
    workspace_manager: WorkspaceManager = Depends(get_workspace_manager),
) -> ApprovalActionResponse:
    """Reject a pending file change proposal."""

    try:
        change = workspace_manager.reject_change(change_id)
        status_value = (
            change.status.value if hasattr(change.status, "value") else str(change.status)
        )
        return ApprovalActionResponse(
            success=True,
            change_id=change.change_id,
            status=status_value,
            message="File change rejected.",
        )
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))

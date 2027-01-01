
from fastapi import APIRouter, Depends, HTTPException

from backend.api.dependencies import (
    get_agent_registry,
    get_ollama_service,
    get_orchestrator,
    get_test_runner,
    get_workspace_manager,
    require_loopback_client,
    require_api_token,
)
from backend.api.schemas import (
    AgentInfoResponse,
    ApprovalActionResponse,
    ChatRequest,
    ChatResponse,
    ErrorResolutionRequest,
    FileChangeResponse,
    HealthResponse,
    TaskCreateRequest,
    TaskStatusResponse,
    TestRunRequest,
)
from backend.core.agent_registry import AgentRegistry
from backend.core.orchestrator import Orchestrator, WorkflowCapacityError
from backend.models.ollama_service import OllamaService
from backend.workspace.workspace_manager import WorkspaceManager
from backend.services.test_runner import TestRunner, TestRunBusyError


router = APIRouter(dependencies=[Depends(require_loopback_client), Depends(require_api_token)])


@router.post("/errors/resolve")
async def resolve_errors(
    request: ErrorResolutionRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> dict:
    """Analyze an error and create validated, approval-gated repair proposals."""
    try:
        return await orchestrator.resolve_errors(
            request.error_report,
            run_tests=request.run_tests,
            test_paths=request.test_paths or None,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except TestRunBusyError as error:
        raise HTTPException(status_code=429, detail=str(error))


@router.get("/tests/framework")
async def detect_test_framework(
    test_runner: TestRunner = Depends(get_test_runner),
) -> dict:
    return test_runner.detect_framework()


@router.post("/tests/run")
async def run_tests(
    request: TestRunRequest,
    test_runner: TestRunner = Depends(get_test_runner),
) -> dict:
    """Run the detected framework in the selected workspace with a bounded timeout."""
    try:
        return await test_runner.run_tests(
            paths=request.test_paths or None,
            timeout_seconds=request.timeout_seconds,
        )
    except (ValueError, PermissionError) as error:
        raise HTTPException(status_code=400, detail=str(error))
    except TestRunBusyError as error:
        raise HTTPException(status_code=429, detail=str(error))


@router.post("/changes/{change_id}/retest")
async def retest_after_application(
    change_id: str,
    request: TestRunRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> dict:
    """Rerun tests only after the approved proposal has actually been applied."""
    try:
        return await orchestrator.retest_applied_change(
            change_id,
            request.test_paths or None,
            request.timeout_seconds,
        )
    except (ValueError, PermissionError) as error:
        status_code = 404 if "not found" in str(error).lower() else 409
        raise HTTPException(status_code=status_code, detail=str(error))
    except TestRunBusyError as error:
        raise HTTPException(status_code=429, detail=str(error))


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
        history=getattr(change, "history", []),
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
        ollama_model=getattr(ollama_service, "model", getattr(ollama_service, "model_name", "unknown")),
        ollama_url=getattr(ollama_service, "base_url", getattr(ollama_service, "api_url", "unknown")),
        registered_agents=agent_registry.count_agents(),
    )


@router.get("/metrics")
async def metrics(
    ollama_service: OllamaService = Depends(get_ollama_service),
) -> dict:
    """Expose aggregate model timing only; prompts and responses are never recorded."""
    return {"ollama": ollama_service.get_metrics()}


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
            execution_id=request.execution_id,
            timeout_seconds=request.timeout_seconds,
            max_retries=request.max_retries,
        )
        return ChatResponse(**result)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except WorkflowCapacityError as error:
        raise HTTPException(status_code=429, detail=str(error))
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


@router.post("/changes/{change_id}/apply", response_model=ApprovalActionResponse)
async def apply_change(
    change_id: str,
    workspace_manager: WorkspaceManager = Depends(get_workspace_manager),
) -> ApprovalActionResponse:
    """Apply an approved proposal after WorkspaceManager conflict checks."""
    change = workspace_manager.get_change(change_id)
    if change is None:
        raise HTTPException(status_code=404, detail="File change was not found.")
    if change.status.value != "approved":
        raise HTTPException(status_code=409, detail="Change must be approved before applying.")
    try:
        change = workspace_manager.apply_change(change_id)
        return ApprovalActionResponse(
            success=True,
            change_id=change.change_id,
            status=change.status.value,
            message="File change applied.",
        )
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.get("/executions/{execution_id}/progress")
async def execution_progress(
    execution_id: str,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> dict:
    progress = orchestrator.get_execution_progress(execution_id)
    if progress is None:
        raise HTTPException(status_code=404, detail="Execution is not active.")
    return progress


@router.post("/executions/{execution_id}/cancel")
async def cancel_execution(
    execution_id: str,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> dict:
    cancelled = orchestrator.cancel_execution(execution_id)
    if not cancelled:
        raise HTTPException(status_code=404, detail="Execution is not active.")
    return {"success": True, "execution_id": execution_id, "status": "cancelling"}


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

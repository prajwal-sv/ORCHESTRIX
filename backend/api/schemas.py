
from typing import Any, Optional

from pydantic import BaseModel, Field


class APIErrorResponse(BaseModel):
    """Standard error response format for API failures."""

    success: bool = False
    error: str
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    """Backend and Ollama health status."""

    application: str = "ORCHESTRIX API"
    status: str
    ollama_connected: bool
    ollama_model: str
    ollama_url: str
    registered_agents: int


class ChatRequest(BaseModel):
    """Incoming user request sent to ORCHESTRIX."""

    message: str = Field(..., min_length=1, max_length=20000)
    project_memory: str = Field(default="", max_length=10000)
    execution_id: Optional[str] = Field(default=None, max_length=128)
    timeout_seconds: Optional[float] = Field(default=None, gt=0, le=600)
    max_retries: int = Field(default=0, ge=0, le=3)


class ChatResponse(BaseModel):
    """Response returned after executing a multi-agent chat request."""

    success: bool
    execution_id: str
    parent_task_id: Optional[str] = None
    status: str
    selected_agents: list[str] = Field(default_factory=list)
    final_output: str = ""
    agent_results: list[dict[str, Any]] = Field(default_factory=list)
    parsed_outputs: list[dict[str, Any]] = Field(default_factory=list)
    workflow_report: Optional[dict[str, Any]] = None
    error: Optional[str] = None


class AgentInfoResponse(BaseModel):
    """Metadata describing a registered specialist agent."""

    agent_id: str
    agent_name: str
    role: str
    description: str
    is_active: bool


class TaskCreateRequest(BaseModel):
    """Request to execute a task with a specific specialist agent."""

    description: str = Field(..., min_length=1, max_length=20000)
    agent_id: str = Field(..., min_length=1)
    project_memory: str = Field(default="", max_length=10000)
    task_memory: str = Field(default="", max_length=10000)
    timeout_seconds: Optional[float] = Field(default=None, gt=0, le=600)


class ErrorResolutionRequest(BaseModel):
    error_report: str = Field(..., min_length=1, max_length=20000)
    run_tests: bool = False
    test_paths: list[str] = Field(default_factory=list, max_length=100)


class TestRunRequest(BaseModel):
    test_paths: list[str] = Field(default_factory=list, max_length=100)
    timeout_seconds: int = Field(default=180, ge=1, le=600)


class TaskStatusResponse(BaseModel):
    """Status and result of a tracked ORCHESTRIX task."""

    task_id: str
    description: str
    status: str
    assigned_agent_id: Optional[str] = None
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    updated_at: str


class WorkflowStatusResponse(BaseModel):
    """Normalized workflow execution summary."""

    workflow_id: str
    request: str
    status: str
    cancelled: bool
    completed_stages: list[str] = Field(default_factory=list)
    failed_stages: list[str] = Field(default_factory=list)
    skipped_stages: list[str] = Field(default_factory=list)
    cancelled_stages: list[str] = Field(default_factory=list)


class FileChangeResponse(BaseModel):
    """Summary of a proposed workspace file modification."""

    change_id: str
    file_path: str
    description: str = ""
    status: str
    proposed_content: Optional[str] = None
    history: list[dict[str, str]] = Field(default_factory=list)


class ApprovalActionResponse(BaseModel):
    """Result of approving or rejecting a proposed file change."""

    success: bool
    change_id: str
    status: str
    message: str

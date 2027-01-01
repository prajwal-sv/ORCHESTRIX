import asyncio
import tempfile

from backend.core.agent_factory import AgentFactory
from backend.core.orchestrator import Orchestrator
from backend.core.orchestrator import WorkflowCapacityError
from backend.core.task_manager import TaskManager
from backend.models.ollama_service import OllamaTimeoutError
from backend.workspace.workspace_manager import WorkspaceManager


def test_file_analysis_returns_agent_timeout_in_chat_error():
    class TimedOutOllama:
        async def generate_response(self, _prompt: str) -> str:
            raise OllamaTimeoutError("Ollama request timed out.")

    with tempfile.TemporaryDirectory() as workspace_root:
        registry = AgentFactory(ollama_service=TimedOutOllama()).create_registry()
        orchestrator = Orchestrator(
            agent_registry=registry,
            task_manager=TaskManager(),
            workspace_manager=WorkspaceManager(workspace_root),
        )
        result = asyncio.run(orchestrator.execute_request(
            "Analyze this file (backend\\main.py): ```python\n"
            "print('continuing in degraded mode')\n```"
        ))

    assert result["selected_agents"] == ["code_reviewer"]
    assert result["success"] is False
    assert result["error"] == "code_reviewer: Ollama request timed out."


def test_orchestrator_rejects_workflow_when_capacity_is_full():
    with tempfile.TemporaryDirectory() as workspace_root:
        orchestrator = Orchestrator(
            agent_registry=AgentFactory().create_registry(),
            task_manager=TaskManager(),
            workspace_manager=WorkspaceManager(workspace_root),
        )
        orchestrator._active_workflows = {
            str(index): None for index in range(orchestrator.MAX_ACTIVE_WORKFLOWS)
        }
        try:
            asyncio.run(orchestrator.execute_request("summarize project"))
        except WorkflowCapacityError as error:
            assert "Try again shortly" in str(error)
        else:
            raise AssertionError("Expected workflow capacity to reject excess work.")

import asyncio
import tempfile

from backend.core.agent_factory import AgentFactory
from backend.core.orchestrator import Orchestrator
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

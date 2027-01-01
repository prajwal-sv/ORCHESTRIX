import asyncio
import tempfile

from backend.core.agent_factory import AgentFactory
from backend.core.orchestrator import Orchestrator
from backend.core.task_manager import TaskManager
from backend.workspace.workspace_manager import WorkspaceManager


class MockOllama:
    def __init__(self):
        self.calls = []

    async def generate_response(self, prompt):
        self.calls.append(prompt)
        return "Mock model response: API plan reviewed."


def test_all_agents_share_model_and_user_request_runs_end_to_end():
    with tempfile.TemporaryDirectory() as workspace:
        model = MockOllama()
        registry = AgentFactory(ollama_service=model).create_registry()
        assert registry.count_agents() == 16
        assert all(agent.ollama_service is model for agent in registry.get_all_agents())

        # Exercise all registered agent adapters against the shared model client.
        async def invoke_all():
            for agent in registry.get_all_agents():
                await agent.execute("integration check")

        asyncio.run(invoke_all())
        assert len(model.calls) == 16

        orchestrator = Orchestrator(
            registry,
            TaskManager(),
            WorkspaceManager(workspace),
        )
        response = asyncio.run(orchestrator.execute_request("Build a Python API"))
        assert response["success"] is True
        assert response["workflow_report"]["status"] == "completed"
        assert response["agent_results"]

        proposal = orchestrator.propose_file_change("src/api.py", "app = True\n", "integration")
        orchestrator.approve_file_change(proposal.change_id)
        orchestrator.apply_file_change(proposal.change_id)
        assert (orchestrator.workspace_manager.workspace_root / "src" / "api.py").read_text() == "app = True\n"

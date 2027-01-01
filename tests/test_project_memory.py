import asyncio
import os
import tempfile
from pathlib import Path

import pytest

from backend.agents.base_agent import BaseAgent
from backend.core.agent_registry import AgentRegistry
from backend.core.orchestrator import Orchestrator
from backend.core.task_manager import TaskManager
from backend.memory import ProjectMemoryManager
from backend.workspace.workspace_manager import WorkspaceManager


def test_project_snapshot_and_completed_summaries_persist_across_instances():
    with tempfile.TemporaryDirectory() as workspace:
        root = Path(workspace)
        (root / "src").mkdir()
        (root / "src" / "app.py").write_text("print('hello')", encoding="utf-8")
        (root / "README.md").write_text("Project uses FastAPI.", encoding="utf-8")
        (root / "DEV_GUIDE.md").write_text("Use type hints in Python.", encoding="utf-8")
        (root / ".env").write_text("PRIVATE_TOKEN=do-not-store", encoding="utf-8")
        (root / "node_modules").mkdir()
        (root / "node_modules" / "huge.js").write_text("ignored", encoding="utf-8")

        memory = ProjectMemoryManager(root)
        memory.refresh_project_snapshot()
        memory.record_completed_task(
            "Add health endpoint",
            "Added and verified the health endpoint.",
            ["backend_developer"],
        )

        restored = ProjectMemoryManager(root)
        context = restored.get_context()

        assert "src/app.py" in context
        assert "Project uses FastAPI." in context
        assert "Use type hints in Python." in context
        assert "Add health endpoint" in context
        assert "node_modules" not in context
        assert "PRIVATE_TOKEN" not in context
        assert len(context) <= 7000
        assert "Coding conventions:" in context
        assert "Recent completed work:" in context
        assert restored.storage_path.exists()


def test_orchestrator_retrieves_persistent_memory_and_records_successful_work():
    class CapturingAgent(BaseAgent):
        def __init__(self):
            super().__init__(
                agent_id="project_manager",
                agent_name="Project Manager",
                role="project_manager",
                description="Coordinates project work.",
                system_prompt="Use project context when answering.",
            )
            self.last_prompt = ""

        async def execute(self, task: str) -> str:
            self.last_prompt = task
            return "Completed the requested project check."

    with tempfile.TemporaryDirectory() as workspace:
        memory = ProjectMemoryManager(workspace)
        memory.record_completed_task(
            "Earlier setup",
            "The project uses a local FastAPI backend.",
            ["project_manager"],
        )

        agent = CapturingAgent()
        registry = AgentRegistry()
        registry.register_agent(agent)
        orchestrator = Orchestrator(
            agent_registry=registry,
            task_manager=TaskManager(),
            workspace_manager=WorkspaceManager(workspace),
            project_memory_manager=memory,
        )

        result = asyncio.run(orchestrator.execute_request("xyzzy qwerty blorp"))

        assert result["success"] is True, result
        assert "Earlier setup" in agent.last_prompt
        assert "local FastAPI backend" in agent.last_prompt
        assert "xyzzy qwerty blorp" in memory.get_context()


def test_invalid_persistent_memory_is_recovered_as_empty_memory():
    with tempfile.TemporaryDirectory() as workspace:
        memory_path = Path(workspace) / ".orchestrix" / "project_memory.json"
        memory_path.parent.mkdir(parents=True)
        memory_path.write_text("not valid json", encoding="utf-8")

        memory = ProjectMemoryManager(workspace)

        assert memory.get_context().startswith("Project:")
        memory.refresh_project_snapshot()
        assert memory_path.exists()


def test_sensitive_values_are_redacted_before_storage_and_context():
    with tempfile.TemporaryDirectory() as workspace:
        root = Path(workspace)
        (root / "README.md").write_text(
            'api_key = "readme-secret-123"\n'
            "Authorization: Bearer bearer-secret-456\n"
            "password: password-secret-789\n",
            encoding="utf-8",
        )
        memory = ProjectMemoryManager(root)
        memory.refresh_project_snapshot()
        memory.record_completed_task(
            "Configure token=task-secret-111",
            "Used client_secret='result-secret-222' and sk-proj-abcdefghijklmnop1234",
            ["documentation_specialist"],
        )

        stored = memory.storage_path.read_text(encoding="utf-8")
        context = memory.get_context()
        for secret in (
            "readme-secret-123",
            "bearer-secret-456",
            "password-secret-789",
            "task-secret-111",
            "result-secret-222",
            "sk-proj-abcdefghijklmnop1234",
        ):
            assert secret not in stored
            assert secret not in context
        assert "[REDACTED]" in stored

        if os.name != "nt":
            assert memory.storage_path.stat().st_mode & 0o777 == 0o600
            assert memory.storage_path.parent.stat().st_mode & 0o777 == 0o700


def test_large_project_snapshot_and_context_stay_bounded():
    with tempfile.TemporaryDirectory() as workspace:
        root = Path(workspace)
        source = root / "src"
        source.mkdir()
        for index in range(250):
            (source / f"module_{index}.py").write_text("pass\n", encoding="utf-8")

        memory = ProjectMemoryManager(root)
        memory.refresh_project_snapshot(max_entries=50)
        assert len(memory._data["project_structure"]) <= 50
        assert len(memory.get_context(max_chars=1000)) <= 1000


def test_memory_storage_rejects_symlinked_internal_directory():
    if os.name == "nt":
        pytest.skip("Symlink creation is unavailable or restricted on Windows.")
    with tempfile.TemporaryDirectory() as workspace, tempfile.TemporaryDirectory() as outside:
        os.symlink(outside, Path(workspace) / ".orchestrix", target_is_directory=True)
        with pytest.raises(PermissionError, match="symbolic links"):
            ProjectMemoryManager(workspace)

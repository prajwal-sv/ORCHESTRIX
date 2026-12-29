
from typing import Any, Optional

from backend.agents.base_agent import BaseAgent
from backend.core.agent_registry import AgentRegistry
from backend.core.task_manager import TaskManager, TaskStatus
from backend.core.context_manager import ContextManager
from backend.workspace.workspace_manager import WorkspaceManager


class Orchestrator:
    """
    Central coordination engine for ORCHESTRIX.

    Coordinates agents, tasks, context and workspace changes.
    """

    def __init__(
        self,
        agent_registry: AgentRegistry,
        task_manager: TaskManager,
        workspace_manager: WorkspaceManager,
        context_manager: Optional[ContextManager] = None
    ) -> None:

        self.agent_registry = agent_registry
        self.task_manager = task_manager
        self.workspace_manager = workspace_manager
        self.context_manager = context_manager or ContextManager()

    async def execute_task(
        self,
        description: str,
        agent_id: str,
        project_memory: str = "",
        task_memory: str = ""
    ) -> dict[str, Any]:

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Task description cannot be empty.")

        agent = self.agent_registry.get_agent(agent_id)

        if agent is None:
            raise ValueError(f"Agent '{agent_id}' is not registered.")

        if not agent.is_active:
            raise ValueError(f"Agent '{agent_id}' is inactive.")

        task = self.task_manager.create_task(description)

        try:
            self.task_manager.assign_task(task.task_id, agent.agent_id)
            self.task_manager.start_task(task.task_id)

            # Build a compact context for the selected agent.
            prompt = self.context_manager.build_context(
                task=description,
                agent_instructions=agent.system_prompt,
                project_memory=project_memory,
                task_memory=task_memory
            )

            # Execute the agent using the prepared context.
            result = await agent.execute(prompt)

            self.task_manager.complete_task(
                task.task_id,
                str(result)
            )

            return {
                "success": True,
                "task_id": task.task_id,
                "agent_id": agent.agent_id,
                "agent_name": agent.agent_name,
                "status": TaskStatus.COMPLETED.value,
                "result": result
            }

        except Exception as error:
            current_task = self.task_manager.get_task(task.task_id)

            if current_task and current_task.status in (
                TaskStatus.ASSIGNED,
                TaskStatus.IN_PROGRESS
            ):
                self.task_manager.fail_task(
                    task.task_id,
                    str(error)
                )

            return {
                "success": False,
                "task_id": task.task_id,
                "agent_id": agent.agent_id,
                "status": TaskStatus.FAILED.value,
                "error": str(error)
            }

    def propose_file_change(
        self,
        file_path: str,
        proposed_content: str,
        description: str = ""
    ):
        """
        Create a file modification proposal.
        Agents must use this instead of writing files directly.
        """

        return self.workspace_manager.propose_change(
            file_path=file_path,
            proposed_content=proposed_content,
            description=description
        )

    def approve_file_change(self, change_id: str):
        return self.workspace_manager.approve_change(change_id)

    def reject_file_change(self, change_id: str):
        return self.workspace_manager.reject_change(change_id)

    def apply_file_change(self, change_id: str):
        return self.workspace_manager.apply_change(change_id)

    def read_workspace_file(self, file_path: str):
        return self.workspace_manager.read_file(file_path)

    def get_registered_agents(self) -> list[dict[str, Any]]:
        return [
            agent.get_agent_info()
            for agent in self.agent_registry.get_all_agents()
        ]

    def get_task_status(self, task_id: str) -> dict[str, Any]:
        task = self.task_manager.get_task(task_id)

        if task is None:
            raise ValueError(f"Task '{task_id}' was not found.")

        return {
            "task_id": task.task_id,
            "description": task.description,
            "status": task.status.value,
            "assigned_agent_id": task.assigned_agent_id,
            "result": task.result,
            "error": task.error,
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat()
        }

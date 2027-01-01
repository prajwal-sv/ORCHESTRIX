
import asyncio
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from backend.core.agent_registry import AgentRegistry
from backend.core.agent_selector import AgentSelector
from backend.core.context_manager import ContextManager
from backend.core.output_parser import OutputParser
from backend.core.task_manager import TaskManager, TaskStatus
from backend.core.workflow_engine import Workflow, WorkflowEngine, WorkflowStage
from backend.workspace.workspace_manager import WorkspaceManager


class Orchestrator:
    """
    Central coordination engine for ORCHESTRIX.

    Coordinates agent selection, multi-agent workflows, tasks,
    context, output parsing, and workspace change proposals.
    """

    def __init__(
        self,
        agent_registry: AgentRegistry,
        task_manager: TaskManager,
        workspace_manager: WorkspaceManager,
        context_manager: Optional[ContextManager] = None,
        agent_selector: Optional[AgentSelector] = None,
        workflow_engine: Optional[WorkflowEngine] = None,
        output_parser: Optional[OutputParser] = None,
    ) -> None:

        self.agent_registry = agent_registry
        self.task_manager = task_manager
        self.workspace_manager = workspace_manager
        self.context_manager = context_manager or ContextManager()
        self.agent_selector = agent_selector or AgentSelector(agent_registry)
        self.workflow_engine = workflow_engine or WorkflowEngine()
        self.output_parser = output_parser or OutputParser()

        self._active_workflows: dict[str, Workflow] = {}
        self._current_agent_by_execution: dict[str, Optional[str]] = {}
        self._active_stage_tasks: dict[str, asyncio.Task] = {}
        self._pending_cancellations: set[str] = set()
        self._completed_executions: set[str] = set()

    async def execute_task(
        self,
        description: str,
        agent_id: str,
        project_memory: str = "",
        task_memory: str = "",
        timeout_seconds: Optional[float] = None,
    ) -> dict[str, Any]:
        """Execute a single task with a specific registered agent."""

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

            prompt = self.context_manager.build_context(
                task=description,
                agent_instructions=agent.system_prompt,
                project_memory=project_memory,
                task_memory=task_memory,
            )

            coro = agent.execute(prompt)
            if timeout_seconds is not None:
                result = await asyncio.wait_for(coro, timeout=timeout_seconds)
            else:
                result = await coro

            self.task_manager.complete_task(task.task_id, str(result))

            return {
                "success": True,
                "task_id": task.task_id,
                "agent_id": agent.agent_id,
                "agent_name": agent.agent_name,
                "status": TaskStatus.COMPLETED.value,
                "result": result,
            }

        except Exception as error:
            current_task = self.task_manager.get_task(task.task_id)

            if current_task and current_task.status in (
                TaskStatus.ASSIGNED,
                TaskStatus.IN_PROGRESS,
            ):
                self.task_manager.fail_task(task.task_id, str(error))

            return {
                "success": False,
                "task_id": task.task_id,
                "agent_id": agent.agent_id,
                "status": TaskStatus.FAILED.value,
                "error": str(error),
            }
        except asyncio.CancelledError:
            current_task = self.task_manager.get_task(task.task_id)
            if current_task and current_task.status in (TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS):
                self.task_manager.cancel_task(task.task_id)
            raise

    async def execute_request(
        self,
        request: str,
        project_memory: str = "",
        execution_id: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        max_retries: int = 0,
    ) -> dict[str, Any]:
        """
        Coordinate multiple agents sequentially for a single user request.

        Uses AgentSelector to choose relevant active agents, WorkflowEngine
        to enforce stage order and dependencies, and OutputParser to normalize
        each agent's response without directly writing workspace files.
        """

        if not isinstance(request, str) or not request.strip():
            raise ValueError("User request cannot be empty.")

        exec_id = execution_id or str(uuid4())
        if exec_id in self._active_workflows:
            raise ValueError(f"Execution '{exec_id}' is already running.")

        if exec_id in self._pending_cancellations:
            self._pending_cancellations.discard(exec_id)
            self._completed_executions.add(exec_id)
            return {
                "success": False,
                "execution_id": exec_id,
                "status": "cancelled",
                "error": "Request cancelled before workflow startup.",
                "selected_agents": [],
                "agent_results": [],
                "parsed_outputs": [],
                "started_at": datetime.now(timezone.utc).isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }

        started_at = datetime.now(timezone.utc)
        selected_agents = self.agent_selector.select_agents(request)

        if not selected_agents:
            self._completed_executions.add(exec_id)
            return {
                "success": False,
                "execution_id": exec_id,
                "status": "failed",
                "error": "No active agents were selected for this request.",
                "agent_results": [],
                "parsed_outputs": [],
                "started_at": started_at.isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }

        parent_task = self.task_manager.create_task(request)
        self.task_manager.assign_task(parent_task.task_id, "orchestrator")
        self.task_manager.start_task(parent_task.task_id)

        workflow = self.workflow_engine.create_workflow(
            request=request,
            agents=selected_agents,
            max_retries=max_retries,
        )
        self._active_workflows[exec_id] = workflow
        self._current_agent_by_execution[exec_id] = None
        if exec_id in self._pending_cancellations:
            self.workflow_engine.cancel_workflow(workflow)
            self._pending_cancellations.discard(exec_id)

        agent_results: list[dict[str, Any]] = []
        parsed_outputs: list[dict[str, Any]] = []

        async def run_stage(
            stage: WorkflowStage,
            dependency_outputs: dict[str, str],
        ) -> str:
            self._current_agent_by_execution[exec_id] = stage.agent_id

            # Pass only direct dependency outputs to keep context compact.
            task_memory = "\n\n".join(
                f"Previous output ({dep_id}):\n{output}"
                for dep_id, output in dependency_outputs.items()
                if output
            )

            stage_task = asyncio.create_task(self.execute_task(
                    description=stage.task_description,
                    agent_id=stage.agent_id,
                    project_memory=project_memory,
                    task_memory=task_memory,
                    timeout_seconds=timeout_seconds,
                ))
            self._active_stage_tasks[exec_id] = stage_task
            try:
                result = await stage_task
            finally:
                self._active_stage_tasks.pop(exec_id, None)

            agent_results.append(result)

            if not result.get("success"):
                raise RuntimeError(result.get("error", "Agent execution failed."))

            raw_output = result.get("result", "")
            parsed_items = self.output_parser.parse(stage.agent_id, raw_output)
            parsed_outputs.extend(item.to_dict() for item in parsed_items)

            return str(raw_output)

        try:
            workflow_report = await self.workflow_engine.execute_workflow(
                workflow=workflow,
                executor=run_stage,
            )

            final_output = next(
                (
                    str(item["result"])
                    for item in reversed(agent_results)
                    if item.get("success")
                ),
                "",
            )

            if workflow_report["status"] == "completed":
                self.task_manager.complete_task(parent_task.task_id, final_output)
                success = True
            elif workflow_report["status"] == "cancelled":
                self.task_manager.cancel_task(parent_task.task_id)
                success = False
            else:
                self.task_manager.fail_task(
                    parent_task.task_id,
                    "One or more workflow stages failed.",
                )
                success = False

            stage_errors = [
                f"{stage.get('agent_id', 'Agent')}: {stage['error']}"
                for stage in workflow_report.get("stages", [])
                if stage.get("status") == "failed" and stage.get("error")
            ]
            workflow_error = "; ".join(stage_errors) or None

            completed_at = datetime.now(timezone.utc)

            return {
                "success": success,
                "execution_id": exec_id,
                "parent_task_id": parent_task.task_id,
                "status": workflow_report["status"],
                "selected_agents": [agent.agent_id for agent in selected_agents],
                "agent_results": agent_results,
                "parsed_outputs": parsed_outputs,
                "workflow_report": workflow_report,
                "final_output": final_output,
                "error": workflow_error,
                "started_at": started_at.isoformat(),
                "completed_at": completed_at.isoformat(),
            }

        finally:
            self._active_workflows.pop(exec_id, None)
            self._current_agent_by_execution.pop(exec_id, None)
            self._active_stage_tasks.pop(exec_id, None)
            self._completed_executions.add(exec_id)
            if len(self._completed_executions) > 1000:
                self._completed_executions.pop()

    def cancel_execution(self, execution_id: str) -> bool:
        """Cancel an active multi-agent execution by its execution ID."""

        workflow = self._active_workflows.get(execution_id)
        if workflow is None:
            if execution_id in self._completed_executions:
                return False
            self._pending_cancellations.add(execution_id)
            if len(self._pending_cancellations) > 1000:
                self._pending_cancellations.pop()
            return True

        self.workflow_engine.cancel_workflow(workflow)
        active_task = self._active_stage_tasks.get(execution_id)
        if active_task is not None and not active_task.done():
            active_task.cancel()
        return True

    def get_current_agent(self, execution_id: str) -> Optional[str]:
        """Return the agent ID currently running for an execution, if any."""

        return self._current_agent_by_execution.get(execution_id)

    def get_execution_progress(self, execution_id: str) -> Optional[dict[str, Any]]:
        """Return a snapshot of a currently running workflow."""
        workflow = self._active_workflows.get(execution_id)
        if workflow is None:
            return None
        return {
            **workflow.to_report(),
            "current_agent_id": self.get_current_agent(execution_id),
        }

    def propose_file_change(
        self,
        file_path: str,
        proposed_content: str,
        description: str = "",
    ):
        """
        Create a file modification proposal.
        Agents must use this instead of writing files directly.
        """

        return self.workspace_manager.propose_change(
            file_path=file_path,
            proposed_content=proposed_content,
            description=description,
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
            "updated_at": task.updated_at.isoformat(),
        }

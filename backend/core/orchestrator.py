
import asyncio
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from backend.core.agent_registry import AgentRegistry
from backend.core.agent_selector import AgentSelector
from backend.core.context_manager import ContextManager
from backend.core.output_parser import OutputParser
from backend.core.task_manager import TaskManager, TaskStatus
from backend.core.workflow_engine import Workflow, WorkflowEngine, WorkflowStage
from backend.memory import ProjectMemoryManager
from backend.workspace.workspace_manager import WorkspaceManager
from backend.services.test_runner import TestRunner


logger = logging.getLogger(__name__)


class WorkflowCapacityError(RuntimeError):
    """Raised when the in-process workflow capacity is exhausted."""


class Orchestrator:
    """
    Central coordination engine for ORCHESTRIX.

    Coordinates agent selection, multi-agent workflows, tasks,
    context, output parsing, and workspace change proposals.
    """

    MAX_ACTIVE_WORKFLOWS = 4

    def __init__(
        self,
        agent_registry: AgentRegistry,
        task_manager: TaskManager,
        workspace_manager: WorkspaceManager,
        context_manager: Optional[ContextManager] = None,
        agent_selector: Optional[AgentSelector] = None,
        workflow_engine: Optional[WorkflowEngine] = None,
        output_parser: Optional[OutputParser] = None,
        project_memory_manager: Optional[ProjectMemoryManager] = None,
        test_runner: Optional[TestRunner] = None,
    ) -> None:

        self.agent_registry = agent_registry
        self.task_manager = task_manager
        self.workspace_manager = workspace_manager
        self.context_manager = context_manager or ContextManager()
        self.agent_selector = agent_selector or AgentSelector(agent_registry)
        self.workflow_engine = workflow_engine or WorkflowEngine()
        self.output_parser = output_parser or OutputParser()
        self.project_memory_manager = project_memory_manager
        self.test_runner = test_runner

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
        if timeout_seconds is not None and not 0 < timeout_seconds <= 600:
            raise ValueError("Task timeout must be between 0 and 600 seconds.")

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
        if timeout_seconds is not None and not 0 < timeout_seconds <= 600:
            raise ValueError("Workflow timeout must be between 0 and 600 seconds per agent.")
        if not 0 <= max_retries <= 3:
            raise ValueError("Workflow retries must be between 0 and 3.")

        exec_id = execution_id or str(uuid4())
        if exec_id in self._active_workflows:
            raise ValueError(f"Execution '{exec_id}' is already running.")
        if len(self._active_workflows) >= self.MAX_ACTIVE_WORKFLOWS:
            raise WorkflowCapacityError(
                f"ORCHESTRIX is already running {self.MAX_ACTIVE_WORKFLOWS} workflows. Try again shortly."
            )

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

        persistent_memory = (
            self.project_memory_manager.get_context()
            if self.project_memory_manager is not None
            else ""
        )
        combined_project_memory = "\n\n".join(
            value.strip()
            for value in (project_memory, persistent_memory)
            if value and value.strip()
        )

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
                    project_memory=combined_project_memory,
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

            if success and self.project_memory_manager is not None:
                try:
                    self.project_memory_manager.record_completed_task(
                        request=request,
                        result=final_output,
                        agent_ids=[agent.agent_id for agent in selected_agents],
                    )
                except OSError as error:
                    logger.warning("Could not persist completed task memory: %s", error)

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

    async def resolve_errors(
        self,
        error_report: str,
        run_tests: bool = False,
        test_paths: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Run test analysis, root-cause analysis, and repair proposal stages.

        This workflow never applies a proposal. Any generated file content is
        validated and stored as pending approval through WorkspaceManager.
        """
        if not isinstance(error_report, str) or not error_report.strip():
            raise ValueError("Error report cannot be empty.")
        initial_test_run = None
        if run_tests:
            if self.test_runner is None:
                raise ValueError("Test execution is not configured for this workspace.")
            initial_test_run = await self.test_runner.run_tests(paths=test_paths)

        required = ("testing_agent", "error_finder", "error_resolver")
        agents = [self.agent_registry.get_agent(agent_id) for agent_id in required]
        if any(agent is None or not agent.is_active for agent in agents):
            missing = [agent_id for agent_id, agent in zip(required, agents)
                       if agent is None or not agent.is_active]
            raise ValueError("Required repair agents are unavailable: " + ", ".join(missing))

        results: dict[str, str] = {}
        file_context = self._get_error_file_context(error_report)
        for agent in agents:
            if agent.agent_id == "testing_agent":
                stage_task = (
                    "Analyze this reported error and identify relevant tests. Do not claim "
                    "tests were executed unless the execution result below confirms it.\n\n" +
                    "Reported error:\n" + error_report +
                    "\n\nReferenced workspace files:\n" + file_context +
                    "\n\nActual test execution result:\n" +
                    (str(initial_test_run) if initial_test_run is not None else "Not requested.")
                )
            elif agent.agent_id == "error_finder":
                stage_task = (
                    "Identify the root cause using this error and Testing Agent analysis. "
                    "Separate evidence from hypotheses.\n\nError:\n" + error_report +
                    "\n\nReferenced workspace files:\n" + file_context +
                    "\n\nTesting analysis:\n" + results.get("testing_agent", "") +
                    "\n\nActual test runner output:\n" +
                    (str(initial_test_run) if initial_test_run is not None else "Not requested.")
                )
            else:
                stage_task = (
                    "Propose the smallest correction based on the evidence below. If source "
                    "code needs a change, return one compact JSON object containing file_path, "
                    "content, and summary; do not wrap that JSON in a Markdown code fence. "
                    "Treat the test suite as authoritative: never modify tests or assertions. "
                    "If no safe source change is clear, say so. Do not claim tests ran.\n\nError:\n" + error_report +
                    "\n\nTesting analysis:\n" + results.get("testing_agent", "") +
                    "\n\nRoot cause:\n" + results.get("error_finder", "") +
                    "\n\nReferenced workspace files:\n" + file_context +
                    "\n\nActual test runner output:\n" +
                    (str(initial_test_run) if initial_test_run is not None else "Not requested.")
                )
            result = await self.execute_task(
                description=f"[Repair workflow: {agent.agent_name}] {stage_task}",
                agent_id=agent.agent_id,
            )
            if not result.get("success"):
                return {
                    "success": False,
                    "status": "failed",
                    "stage": agent.agent_id,
                    "error": result.get("error", "Repair stage failed."),
                    "unresolved_errors": error_report,
                    "agent_results": results,
                    "proposals": [],
                    "test_run": initial_test_run,
                    "tests_executed": initial_test_run is not None and initial_test_run.get("exit_code") is not None,
                }
            results[agent.agent_id] = str(result.get("result", ""))

        proposals: list[dict[str, Any]] = []
        rejected_proposals: list[dict[str, str]] = []
        for parsed in self.output_parser.parse("error_resolver", results["error_resolver"]):
            if parsed.output_type.value != "file_proposal" or parsed.validation_status == "invalid":
                continue
            normalized_path = (parsed.file_path or "").replace("\\", "/").casefold()
            path_parts = normalized_path.split("/")
            if any(part in {"test", "tests", "__tests__"} for part in path_parts) or any(
                part.endswith(("_test.py", ".test.js", ".test.ts", ".spec.js", ".spec.ts"))
                for part in path_parts
            ):
                rejected_proposals.append({
                    "file_path": parsed.file_path or "",
                    "reason": "Automated repair will not alter test files or assertions.",
                })
                continue
            try:
                proposal = self.workspace_manager.propose_change(
                    parsed.file_path or "",
                    parsed.content,
                    parsed.summary,
                )
                proposals.append({
                    "change_id": proposal.change_id,
                    "file_path": proposal.file_path,
                    "description": proposal.description,
                    "status": proposal.status.value,
                })
            except (ValueError, PermissionError) as error:
                logger.warning("Rejected generated repair proposal: %s", error)

        unresolved_errors = (
            "The resolver did not provide an acceptable source-code proposal. "
            "Review the error and test output before making a change."
            if not proposals
            else "Review the proposed source change and approve it before applying."
        )
        return {
            "success": True,
            "status": "proposals_ready" if proposals else "analysis_complete",
            "agent_results": results,
            "proposals": proposals,
            "unresolved_errors": unresolved_errors,
            "rejected_proposals": rejected_proposals,
            "test_run": initial_test_run,
            "tests_executed": initial_test_run is not None and initial_test_run.get("exit_code") is not None,
            "test_execution_note": (
                "The Testing Agent analyzed the actual runner output."
                if initial_test_run is not None
                else "The Testing Agent analyzed the report; no test command was run."
            ),
        }

    def _get_error_file_context(self, error_report: str) -> str:
        """Read only safe, explicitly referenced workspace files for diagnosis."""
        candidates = re.findall(
            r"(?<![\w.-])((?:[\w.-]+[\\/])*[\w.-]+\.(?:py|pyi|js|jsx|ts|tsx|json|toml|yml|yaml))(?:[:](?:\d+))?",
            error_report,
            flags=re.IGNORECASE,
        )
        related_sources: list[str] = []
        for raw_path in candidates:
            test_path = Path(raw_path.replace("\\", "/"))
            if test_path.name.startswith("test_") and test_path.suffix.lower() == ".py":
                source_name = test_path.name.removeprefix("test_")
                root = self.workspace_manager.workspace_root
                related_sources.extend([
                    (root / source_name).as_posix(),
                    (root / "src" / source_name).as_posix(),
                    (root / "backend" / source_name).as_posix(),
                ])
        candidates.extend(related_sources)
        sections: list[str] = []
        seen: set[str] = set()
        for raw_path in candidates:
            normalized = raw_path.replace("\\", "/").removeprefix("./")
            if normalized in seen or len(seen) >= 5:
                continue
            seen.add(normalized)
            try:
                item = self.workspace_manager.read_file(normalized)
            except (ValueError, PermissionError):
                continue
            if item.get("exists") and isinstance(item.get("content"), str):
                sections.append(f"{normalized}:\n{item['content'][:6000]}")
        return "\n\n".join(sections) if sections else "No referenced source files were readable."

    def approve_file_change(self, change_id: str):
        return self.workspace_manager.approve_change(change_id)

    def reject_file_change(self, change_id: str):
        return self.workspace_manager.reject_change(change_id)

    def apply_file_change(self, change_id: str):
        return self.workspace_manager.apply_change(change_id)

    async def retest_applied_change(
        self,
        change_id: str,
        paths: Optional[list[str]] = None,
        timeout_seconds: int = 180,
    ) -> dict[str, Any]:
        """Rerun tests for an applied proposal and report repair outcome."""
        change = self.workspace_manager.get_change(change_id)
        if change is None:
            raise ValueError("File change was not found.")
        if change.status.value != "applied":
            raise ValueError("Apply the approved change before retesting.")
        if self.test_runner is None:
            raise ValueError("Test execution is not configured for this workspace.")
        test_run = await self.test_runner.run_tests(paths, timeout_seconds)
        follow_up_proposals: list[dict[str, Any]] = []
        if not test_run.get("success"):
            follow_up = await self.resolve_errors(
                f"An approved repair to {change.file_path} was applied, but the test rerun still failed. "
                "Analyze this output and propose a source-only follow-up if the cause is clear.\n\n"
                + str(test_run),
                run_tests=False,
            )
            follow_up_proposals = follow_up.get("proposals", [])
        return {
            "change_id": change_id,
            "repair_succeeded": test_run.get("success") is True,
            "status": "verified" if test_run.get("success") else "unresolved",
            "test_run": test_run,
            "follow_up_proposals": follow_up_proposals,
            "unresolved_errors": (
                None if test_run.get("success")
                else "The tests still fail or could not complete. Review the output and approve a follow-up proposal if one was generated."
            ),
        }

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

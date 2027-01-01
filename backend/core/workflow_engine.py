
from collections.abc import Awaitable, Callable
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from backend.agents.base_agent import BaseAgent


class StageStatus(str, Enum):
    """Execution states for a workflow stage."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


@dataclass
class WorkflowStage:
    """Represents a single stage in a multi-agent workflow."""

    stage_id: str
    agent_id: str
    task_description: str
    depends_on: list[str] = field(default_factory=list)
    critical: bool = True
    max_retries: int = 0
    attempts: int = 0
    status: StageStatus = StageStatus.PENDING
    output: Optional[str] = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> dict[str, Any]:
        duration_ms = None
        if self.started_at is not None and self.completed_at is not None:
            duration_ms = round((self.completed_at - self.started_at).total_seconds() * 1000, 2)
        return {
            "stage_id": self.stage_id,
            "agent_id": self.agent_id,
            "task_description": self.task_description,
            "depends_on": list(self.depends_on),
            "critical": self.critical,
            "max_retries": self.max_retries,
            "attempts": self.attempts,
            "status": self.status.value,
            "output": self.output,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": duration_ms,
        }


@dataclass
class Workflow:
    """Container for a workflow definition and its execution state."""

    workflow_id: str
    request: str
    stages: list[WorkflowStage]
    status: str = "pending"
    cancelled: bool = False
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_report(self) -> dict[str, Any]:
        completed = [s.stage_id for s in self.stages if s.status == StageStatus.COMPLETED]
        failed = [s.stage_id for s in self.stages if s.status == StageStatus.FAILED]
        skipped = [s.stage_id for s in self.stages if s.status == StageStatus.SKIPPED]
        cancelled = [s.stage_id for s in self.stages if s.status == StageStatus.CANCELLED]

        duration_seconds = None
        if self.started_at is not None and self.completed_at is not None:
            duration_seconds = round((self.completed_at - self.started_at).total_seconds(), 3)
        return {
            "workflow_id": self.workflow_id,
            "request": self.request,
            "status": self.status,
            "cancelled": self.cancelled,
            "completed_stages": completed,
            "failed_stages": failed,
            "skipped_stages": skipped,
            "cancelled_stages": cancelled,
            "stages": [stage.to_dict() for stage in self.stages],
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": duration_seconds,
        }


StageExecutor = Callable[[WorkflowStage, dict[str, str]], Awaitable[str]]
StageCallback = Callable[[WorkflowStage], None]


class WorkflowEngine:
    """
    Executes multi-stage agent workflows sequentially while
    respecting stage dependencies, retries, critical failures,
    and cancellation.
    """

    def create_workflow(
        self,
        request: str,
        agents: list[BaseAgent],
        max_retries: int = 0,
    ) -> Workflow:
        """Build a sequential workflow from the selected agents."""

        if not isinstance(request, str) or not request.strip():
            raise ValueError("Workflow request cannot be empty.")

        stages: list[WorkflowStage] = []
        previous_stage_id: Optional[str] = None

        for index, agent in enumerate(agents, start=1):
            stage_id = f"stage_{index}_{agent.agent_id}"
            depends_on = [previous_stage_id] if previous_stage_id else []

            stage = WorkflowStage(
                stage_id=stage_id,
                agent_id=agent.agent_id,
                task_description=f"[{agent.agent_name}] {request.strip()}",
                depends_on=depends_on,
                critical=True,
                max_retries=max_retries,
            )
            stages.append(stage)
            previous_stage_id = stage_id

        return Workflow(
            workflow_id=str(uuid4()),
            request=request.strip(),
            stages=stages,
        )

    def get_next_stage(self, workflow: Workflow) -> Optional[WorkflowStage]:
        """Return the next pending stage whose dependencies are all completed."""

        stage_map = {stage.stage_id: stage for stage in workflow.stages}

        for stage in workflow.stages:
            if stage.status != StageStatus.PENDING:
                continue

            deps_satisfied = all(
                dep_id in stage_map and stage_map[dep_id].status == StageStatus.COMPLETED
                for dep_id in stage.depends_on
            )
            if deps_satisfied:
                return stage

        return None

    def cancel_workflow(self, workflow: Workflow) -> None:
        """Cancel the workflow and mark remaining pending stages as cancelled."""

        workflow.cancelled = True
        workflow.status = "cancelled"

        for stage in workflow.stages:
            if stage.status == StageStatus.PENDING:
                stage.status = StageStatus.CANCELLED

    async def execute_workflow(
        self,
        workflow: Workflow,
        executor: StageExecutor,
        on_stage_start: Optional[StageCallback] = None,
        on_stage_complete: Optional[StageCallback] = None,
    ) -> dict[str, Any]:
        """
        Execute all stages sequentially, passing dependency outputs forward.

        Stops remaining dependent stages if a critical stage fails.
        Never re-runs stages that are already completed.
        """

        workflow.started_at = datetime.now(timezone.utc)
        workflow.status = "running"

        stage_map = {stage.stage_id: stage for stage in workflow.stages}

        while True:
            if workflow.cancelled:
                self.cancel_workflow(workflow)
                break

            stage = self.get_next_stage(workflow)
            if stage is None:
                break

            dependency_outputs = {
                dep_id: stage_map[dep_id].output or ""
                for dep_id in stage.depends_on
            }

            stage.status = StageStatus.RUNNING
            stage.started_at = datetime.now(timezone.utc)

            if on_stage_start is not None:
                on_stage_start(stage)

            succeeded = False
            last_error: Optional[str] = None

            for _ in range(stage.max_retries + 1):
                if workflow.cancelled:
                    stage.status = StageStatus.CANCELLED
                    break

                stage.attempts += 1
                try:
                    output = await executor(stage, dependency_outputs)
                    stage.output = str(output)
                    stage.error = None
                    stage.status = StageStatus.COMPLETED
                    stage.completed_at = datetime.now(timezone.utc)
                    succeeded = True
                    break
                except asyncio.CancelledError:
                    stage.status = StageStatus.CANCELLED
                    stage.completed_at = datetime.now(timezone.utc)
                    workflow.cancelled = True
                    break
                except Exception as error:
                    last_error = str(error)

            if workflow.cancelled:
                self.cancel_workflow(workflow)
                break

            if not succeeded:
                stage.status = StageStatus.FAILED
                stage.error = last_error or "Stage execution failed."
                stage.completed_at = datetime.now(timezone.utc)

                if on_stage_complete is not None:
                    on_stage_complete(stage)

                if stage.critical:
                    self._skip_remaining_pending(workflow)
                    workflow.status = "failed"
                    break
                self._skip_blocked_stages(workflow)
            else:
                if on_stage_complete is not None:
                    on_stage_complete(stage)

        workflow.completed_at = datetime.now(timezone.utc)

        if not workflow.cancelled and workflow.status == "running":
            has_failure = any(s.status == StageStatus.FAILED for s in workflow.stages)
            workflow.status = "failed" if has_failure else "completed"

        return workflow.to_report()

    @staticmethod
    def _skip_remaining_pending(workflow: Workflow) -> None:
        """Mark all remaining pending stages as skipped after a critical failure."""

        for stage in workflow.stages:
            if stage.status == StageStatus.PENDING:
                stage.status = StageStatus.SKIPPED

    @staticmethod
    def _skip_blocked_stages(workflow: Workflow) -> None:
        """Skip pending stages whose dependency can no longer complete."""
        stage_map = {stage.stage_id: stage for stage in workflow.stages}
        changed = True
        while changed:
            changed = False
            for stage in workflow.stages:
                if stage.status != StageStatus.PENDING:
                    continue
                if any(
                    dep_id not in stage_map
                    or stage_map[dep_id].status in {
                        StageStatus.FAILED, StageStatus.SKIPPED, StageStatus.CANCELLED,
                    }
                    for dep_id in stage.depends_on
                ):
                    stage.status = StageStatus.SKIPPED
                    changed = True

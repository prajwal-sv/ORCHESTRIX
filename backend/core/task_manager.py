
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4


class TaskStatus(str, Enum):
    """Available task statuses."""

    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    """Represents a development task in ORCHESTRIX."""

    task_id: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    assigned_agent_id: Optional[str] = None
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class TaskManager:
    """Manages ORCHESTRIX development tasks."""

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}

    def create_task(self, description: str) -> Task:
        """Create a new task."""

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Task description cannot be empty.")

        task = Task(
            task_id=str(uuid4()),
            description=description.strip()
        )

        self._tasks[task.task_id] = task
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """Retrieve a task by ID."""

        return self._tasks.get(task_id)

    def get_all_tasks(self) -> list[Task]:
        """Return all tasks."""

        return list(self._tasks.values())

    def assign_task(self, task_id: str, agent_id: str) -> Task:
        """Assign a task to an agent."""

        task = self._get_existing_task(task_id)

        if not agent_id or not agent_id.strip():
            raise ValueError("Agent ID cannot be empty.")

        if task.status not in (
            TaskStatus.PENDING,
            TaskStatus.ASSIGNED
        ):
            raise ValueError("Task cannot be assigned in its current status.")

        task.assigned_agent_id = agent_id
        task.status = TaskStatus.ASSIGNED
        self._update_timestamp(task)

        return task

    def start_task(self, task_id: str) -> Task:
        """Mark an assigned task as in progress."""

        task = self._get_existing_task(task_id)

        if task.status != TaskStatus.ASSIGNED:
            raise ValueError("Only assigned tasks can be started.")

        task.status = TaskStatus.IN_PROGRESS
        self._update_timestamp(task)

        return task

    def complete_task(self, task_id: str, result: str) -> Task:
        """Mark a task as completed."""

        task = self._get_existing_task(task_id)

        if task.status != TaskStatus.IN_PROGRESS:
            raise ValueError("Only running tasks can be completed.")

        task.status = TaskStatus.COMPLETED
        task.result = result
        task.error = None
        self._update_timestamp(task)

        return task

    def fail_task(self, task_id: str, error: str) -> Task:
        """Mark a task as failed."""

        task = self._get_existing_task(task_id)

        if task.status not in (
            TaskStatus.ASSIGNED,
            TaskStatus.IN_PROGRESS
        ):
            raise ValueError("Task cannot fail in its current status.")

        task.status = TaskStatus.FAILED
        task.error = error
        self._update_timestamp(task)

        return task

    def cancel_task(self, task_id: str) -> Task:
        """Cancel a pending or active task."""

        task = self._get_existing_task(task_id)

        if task.status not in (
            TaskStatus.PENDING,
            TaskStatus.ASSIGNED,
            TaskStatus.IN_PROGRESS
        ):
            raise ValueError("Task cannot be cancelled.")

        task.status = TaskStatus.CANCELLED
        self._update_timestamp(task)

        return task

    def get_tasks_by_status(self, status: TaskStatus) -> list[Task]:
        """Return tasks with a particular status."""

        return [
            task
            for task in self._tasks.values()
            if task.status == status
        ]

    def delete_task(self, task_id: str) -> bool:
        """Delete a task by ID."""

        if task_id not in self._tasks:
            return False

        del self._tasks[task_id]
        return True

    def _get_existing_task(self, task_id: str) -> Task:
        """Retrieve a task or raise an error."""

        task = self.get_task(task_id)

        if task is None:
            raise ValueError(f"Task '{task_id}' was not found.")

        return task

    @staticmethod
    def _update_timestamp(task: Task) -> None:
        """Update the task modification time."""

        task.updated_at = datetime.now(timezone.utc)

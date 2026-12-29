
from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """
    Abstract base class for all ORCHESTRIX AI agents.

    Every specialized agent must inherit from this class
    and implement its execute() method.
    """

    def __init__(
        self,
        agent_id: str,
        agent_name: str,
        role: str,
        description: str,
        system_prompt: str,
        ollama_service: Any = None
    ) -> None:

        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("Agent ID cannot be empty.")

        if not isinstance(agent_name, str) or not agent_name.strip():
            raise ValueError("Agent name cannot be empty.")

        if not isinstance(role, str) or not role.strip():
            raise ValueError("Agent role cannot be empty.")

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Agent description cannot be empty.")

        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError("System prompt cannot be empty.")

        self.agent_id = agent_id.strip()
        self.agent_name = agent_name.strip()
        self.role = role.strip()
        self.description = description.strip()
        self.system_prompt = system_prompt.strip()

        # Shared Ollama service
        self.ollama_service = ollama_service

        # Agent execution state
        self.is_active = True

    @abstractmethod
    async def execute(self, task: str) -> Any:
        """
        Execute a task assigned to the agent.

        Every specialized agent must implement this method.
        """
        pass

    def build_prompt(self, task: str) -> str:
        """
        Combine the agent's system instructions
        with the assigned task.
        """

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task cannot be empty.")

        return (
            f"SYSTEM INSTRUCTIONS:\n"
            f"{self.system_prompt}\n\n"
            f"ASSIGNED TASK:\n"
            f"{task.strip()}"
        )

    def get_agent_info(self) -> dict[str, Any]:
        """Return structured information about the agent."""

        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "role": self.role,
            "description": self.description,
            "is_active": self.is_active
        }

    def activate(self) -> None:
        """Activate the agent."""

        self.is_active = True

    def deactivate(self) -> None:
        """Deactivate the agent."""

        self.is_active = False

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} "
            f"id='{self.agent_id}' "
            f"name='{self.agent_name}'>"
        )

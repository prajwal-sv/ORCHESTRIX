
from typing import Optional

from backend.agents.base_agent import BaseAgent


class AgentRegistry:
    """Central registry for managing ORCHESTRIX agents."""

    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}

    def register_agent(self, agent: BaseAgent) -> None:
        """Register a new agent."""

        if not isinstance(agent, BaseAgent):
            raise TypeError("Agent must inherit from BaseAgent.")

        if not agent.agent_id:
            raise ValueError("Agent ID cannot be empty.")

        if agent.agent_id in self._agents:
            raise ValueError(
                f"Agent '{agent.agent_id}' is already registered."
            )

        self._agents[agent.agent_id] = agent

    def unregister_agent(self, agent_id: str) -> bool:
        """Remove an agent by ID."""

        if agent_id not in self._agents:
            return False

        del self._agents[agent_id]
        return True

    def get_agent(self, agent_id: str) -> Optional[BaseAgent]:
        """Retrieve an agent by ID."""

        return self._agents.get(agent_id)

    def get_all_agents(self) -> list[BaseAgent]:
        """Return all registered agents."""

        return list(self._agents.values())

    def get_agents_by_role(self, role: str) -> list[BaseAgent]:
        """Find agents by role."""

        if not isinstance(role, str) or not role.strip():
            raise ValueError("Role cannot be empty.")

        return [
            agent
            for agent in self._agents.values()
            if agent.role.strip().lower() == role.strip().lower()
        ]

    def agent_exists(self, agent_id: str) -> bool:
        """Check whether an agent exists."""

        return agent_id in self._agents

    def count_agents(self) -> int:
        """Return total registered agents."""

        return len(self._agents)

    def clear_registry(self) -> None:
        """Remove all registered agents."""

        self._agents.clear()

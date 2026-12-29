
from backend.core.agent_factory import AgentFactory
from backend.models.ollama_service import OllamaService


def test_agent_factory() -> None:
    """Verify that AgentFactory initializes and registers all 16 agents."""

    service = OllamaService()
    factory = AgentFactory(ollama_service=service)
    registry = factory.create_registry()

    agents = registry.get_all_agents()

    # 1. Check that the agent count is 16
    assert len(agents) == 16, (
        f"Expected 16 registered agents, but got {len(agents)}."
    )

    # 2. Check that every agent has a unique ID
    agent_ids = [agent.agent_id for agent in agents]
    assert len(agent_ids) == len(set(agent_ids)), (
        f"Duplicate agent IDs found: {agent_ids}"
    )

    # 3. Check that all agents share the same OllamaService instance
    for agent in agents:
        assert agent.ollama_service is service, (
            f"Agent '{agent.agent_id}' does not share the OllamaService instance."
        )

    # 4. Print names and IDs of all registered agents
    print(f"Successfully registered {len(agents)} agents:")
    for index, agent in enumerate(agents, start=1):
        print(f"  {index:2d}. {agent.agent_name} (id='{agent.agent_id}')")

    print("\nAll AgentFactory checks passed!")


if __name__ == "__main__":
    test_agent_factory()

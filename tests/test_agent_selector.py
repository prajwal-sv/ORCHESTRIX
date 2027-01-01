
from backend.core.agent_factory import AgentFactory
from backend.core.agent_selector import AGENT_EXECUTION_ORDER, AgentSelector


def _create_selector() -> AgentSelector:
    registry = AgentFactory().create_registry()
    return AgentSelector(registry)


def _selected_ids(selector: AgentSelector, task: str) -> list[str]:
    return [agent.agent_id for agent in selector.select_agents(task)]


def test_agent_selector() -> None:
    """Verify AgentSelector role matching, filtering, fallback, and ordering."""

    selector = _create_selector()

    # 1. Backend development request selects Backend Developer
    backend_ids = _selected_ids(selector, "Build a Python FastAPI backend service")
    assert "backend_developer" in backend_ids, (
        f"Expected 'backend_developer' in {backend_ids}"
    )

    # 2. Frontend development request selects Frontend Developer
    frontend_ids = _selected_ids(selector, "Create a React frontend dashboard")
    assert "frontend_developer" in frontend_ids, (
        f"Expected 'frontend_developer' in {frontend_ids}"
    )

    # 3. Database request selects Database Engineer
    db_ids = _selected_ids(selector, "Design a PostgreSQL database schema and migration")
    assert "database_engineer" in db_ids, (
        f"Expected 'database_engineer' in {db_ids}"
    )

    # 4. Testing request selects Testing Agent
    test_ids = _selected_ids(selector, "Write pytest unit tests for the calculator")
    assert "testing_agent" in test_ids, (
        f"Expected 'testing_agent' in {test_ids}"
    )

    # 5. Security request selects Security Engineer
    security_ids = _selected_ids(selector, "Perform a security audit for vulnerabilities")
    assert "security_engineer" in security_ids, (
        f"Expected 'security_engineer' in {security_ids}"
    )

    # 6. Inactive agents are not selected
    registry = AgentFactory().create_registry()
    backend_agent = registry.get_agent("backend_developer")
    assert backend_agent is not None
    backend_agent.deactivate()
    inactive_selector = AgentSelector(registry)
    inactive_ids = _selected_ids(
        inactive_selector,
        "Build a Python FastAPI backend service",
    )
    assert "backend_developer" not in inactive_ids, (
        f"Inactive 'backend_developer' should not be selected: {inactive_ids}"
    )

    # 7. Unknown requests are handled gracefully
    unknown_ids = _selected_ids(selector, "xyzzy qwerty blorp")
    assert isinstance(unknown_ids, list)
    assert unknown_ids == ["project_manager"], (
        f"Expected fallback ['project_manager'] for unknown request, got {unknown_ids}"
    )

    # 8. Selected agents are returned in the expected execution order
    multi_ids = _selected_ids(
        selector,
        "Build a web application with database, backend API, tests, and code review",
    )
    order_positions = [AGENT_EXECUTION_ORDER.index(agent_id) for agent_id in multi_ids]
    assert order_positions == sorted(order_positions), (
        f"Agents not in expected execution order: {multi_ids}"
    )
    assert len(multi_ids) < 16, (
        f"Expected selective agent list, got all {len(multi_ids)} agents."
    )

    # 9. File analysis uses one file-appropriate agent, without substring false positives.
    file_analysis_ids = _selected_ids(
        selector,
        "Analyze this file (backend\\main.py): ```python\n"
        "logger.warning('continuing in degraded mode')\n"
        "logger.info('Registered specialist agents')\n```",
    )
    assert file_analysis_ids == ["code_reviewer"], (
        f"Expected a single code reviewer for Python file analysis, got {file_analysis_ids}"
    )

    print("All AgentSelector checks passed!")
    print(f"Sample multi-agent selection: {multi_ids}")


if __name__ == "__main__":
    test_agent_selector()

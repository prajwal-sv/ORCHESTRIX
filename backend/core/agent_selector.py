
import re
from pathlib import PurePosixPath

from backend.agents.base_agent import BaseAgent
from backend.core.agent_registry import AgentRegistry


# Canonical execution order for ORCHESTRIX agents.
AGENT_EXECUTION_ORDER: tuple[str, ...] = (
    "project_manager",
    "requirement_analyst",
    "system_architect",
    "planning",
    "ui_ux_designer",
    "api_specialist",
    "database_engineer",
    "backend_developer",
    "frontend_developer",
    "devops_engineer",
    "error_finder",
    "error_resolver",
    "testing_agent",
    "code_reviewer",
    "security_engineer",
    "documentation_specialist",
)

# Keyword rules used to match a user request to relevant agent IDs.
ROLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "project_manager": (
        "project plan", "manage", "coordinate", "roadmap", "summary", "milestone",
    ),
    "requirement_analyst": (
        "requirement", "requirements", "spec", "specification", "user story",
        "functional", "build a", "create a", "web application", "full-stack",
    ),
    "system_architect": (
        "architecture", "architect", "system design", "folder structure",
        "component", "microservice", "web application", "full-stack",
    ),
    "planning": (
        "plan", "planning", "break down", "tasks", "task list", "steps",
        "web application", "full-stack",
    ),
    "ui_ux_designer": (
        "ui", "ux", "layout", "wireframe", "design", "accessibility",
        "typography", "color", "responsive", "theme",
    ),
    "api_specialist": (
        "api", "rest", "endpoint", "graphql", "http", "request", "response",
        "contract", "schema", "route",
    ),
    "database_engineer": (
        "database", "db", "sql", "postgres", "mysql", "sqlite", "mongodb",
        "table", "migration", "orm", "query", "model", "index",
    ),
    "backend_developer": (
        "backend", "server", "fastapi", "flask", "django", "node", "express",
        "python", "rest api", "api", "service", "auth", "authentication",
        "web application", "full-stack",
    ),
    "frontend_developer": (
        "frontend", "react", "vue", "angular", "html", "css", "javascript",
        "typescript", "webpage", "website", "component", "dashboard", "web app",
        "full-stack",
    ),
    "devops_engineer": (
        "devops", "docker", "container", "ci/cd", "pipeline", "deploy",
        "deployment", "kubernetes", "github actions", "environment",
    ),
    "error_finder": (
        "error", "bug", "crash", "exception", "traceback", "stack trace",
        "failing", "failure", "debug", "diagnose", "broken",
    ),
    "error_resolver": (
        "fix", "resolve", "patch", "repair", "solution", "correct",
    ),
    "testing_agent": (
        "test", "testing", "pytest", "unittest", "mocha", "unit test",
        "integration test", "coverage", "verify",
    ),
    "code_reviewer": (
        "review", "code review", "refactor", "clean code", "maintainability",
        "code quality", "optimize",
    ),
    "security_engineer": (
        "security", "secure", "vulnerability", "xss", "csrf", "sql injection",
        "secret", "audit", "permission", "sanitize", "encryption",
    ),
    "documentation_specialist": (
        "document", "documentation", "readme", "docs", "guide", "explain",
        "manual", "api docs",
    ),
}

DEFAULT_FALLBACK_AGENT_ID = "project_manager"

FILE_ANALYSIS_PATTERN = re.compile(
    r"\b(?:analyze|analyse|review|inspect)\s+this\s+"
    r"(?:file|selection)\s*\((?P<path>[^)]+)\)",
    re.IGNORECASE,
)

FILE_ANALYSIS_AGENT_BY_EXTENSION = {
    ".md": "documentation_specialist",
    ".rst": "documentation_specialist",
    ".html": "frontend_developer",
    ".css": "frontend_developer",
    ".scss": "frontend_developer",
    ".sql": "database_engineer",
}


class AgentSelector:
    """
    Selects the minimum set of active agents needed for a user request
    and returns them in execution order.
    """

    def __init__(self, registry: AgentRegistry) -> None:
        self.registry = registry

    def select_agents(self, task: str) -> list[BaseAgent]:
        """
        Match a task description to relevant active agents
        and return them ordered by AGENT_EXECUTION_ORDER.
        """

        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task description cannot be empty.")

        # File-analysis commands should use one relevant reviewer. Do not let
        # words inside source code (for example, "continuing" containing "ui")
        # trigger unrelated roles or create a slow multi-agent workflow.
        file_analysis = FILE_ANALYSIS_PATTERN.search(task)
        if file_analysis:
            file_path = file_analysis.group("path").strip().replace("\\", "/")
            extension = PurePosixPath(file_path).suffix.lower()
            agent_id = FILE_ANALYSIS_AGENT_BY_EXTENSION.get(
                extension,
                "code_reviewer",
            )
            agent = self.registry.get_agent(agent_id)
            if agent is not None and agent.is_active:
                return [agent]
            return []

        normalized_task = task.strip().lower()
        selected_ids: set[str] = set()

        for agent_id, keywords in ROLE_KEYWORDS.items():
            if any(keyword in normalized_task for keyword in keywords):
                selected_ids.add(agent_id)

        # Fallback for unclear/unsupported requests.
        if not selected_ids:
            fallback_agent = self.registry.get_agent(DEFAULT_FALLBACK_AGENT_ID)
            if fallback_agent is not None and fallback_agent.is_active:
                return [fallback_agent]
            return []

        ordered_agents: list[BaseAgent] = []

        for agent_id in AGENT_EXECUTION_ORDER:
            if agent_id not in selected_ids:
                continue

            agent = self.registry.get_agent(agent_id)
            if agent is not None and agent.is_active:
                ordered_agents.append(agent)

        return ordered_agents


from typing import Any, Optional

from backend.agents.api_specialist_agent import APISpecialistAgent
from backend.agents.backend_developer_agent import BackendDeveloperAgent
from backend.agents.base_agent import BaseAgent
from backend.agents.code_reviewer_agent import CodeReviewerAgent
from backend.agents.database_engineer_agent import DatabaseEngineerAgent
from backend.agents.devops_engineer_agent import DevOpsEngineerAgent
from backend.agents.documentation_specialist_agent import DocumentationSpecialistAgent
from backend.agents.error_finder_agent import ErrorFinderAgent
from backend.agents.error_resolver_agent import ErrorResolverAgent
from backend.agents.frontend_developer_agent import FrontendDeveloperAgent
from backend.agents.planning_agent import PlanningAgent
from backend.agents.project_manager_agent import ProjectManagerAgent
from backend.agents.requirement_analyst_agent import RequirementAnalystAgent
from backend.agents.security_engineer_agent import SecurityEngineerAgent
from backend.agents.system_architect_agent import SystemArchitectAgent
from backend.agents.testing_agent import TestingAgent
from backend.agents.ui_ux_designer_agent import UIUXDesignerAgent
from backend.core.agent_registry import AgentRegistry


AGENT_CLASSES: tuple[type[BaseAgent], ...] = (
    ProjectManagerAgent,
    RequirementAnalystAgent,
    SystemArchitectAgent,
    PlanningAgent,
    BackendDeveloperAgent,
    FrontendDeveloperAgent,
    TestingAgent,
    CodeReviewerAgent,
    UIUXDesignerAgent,
    APISpecialistAgent,
    DatabaseEngineerAgent,
    SecurityEngineerAgent,
    DevOpsEngineerAgent,
    DocumentationSpecialistAgent,
    ErrorFinderAgent,
    ErrorResolverAgent,
)


class AgentFactory:
    """
    Creates all ORCHESTRIX specialized agents using a shared
    Ollama service and registers them in an AgentRegistry.
    """

    def __init__(self, ollama_service: Any = None, test_runner: Any = None) -> None:
        self.ollama_service = ollama_service
        self.test_runner = test_runner

    def create_agents(self) -> list[BaseAgent]:
        """Instantiate all specialized agents with the shared Ollama service."""

        agents = []
        for agent_class in AGENT_CLASSES:
            if agent_class is TestingAgent:
                agents.append(agent_class(
                    ollama_service=self.ollama_service,
                    test_runner=self.test_runner,
                ))
            else:
                agents.append(agent_class(ollama_service=self.ollama_service))
        return agents

    def create_registry(
        self,
        registry: Optional[AgentRegistry] = None
    ) -> AgentRegistry:
        """
        Create all agents, register them in the given AgentRegistry
        (or a new one), and return the completed registry.
        """

        target_registry = registry if registry is not None else AgentRegistry()

        for agent in self.create_agents():
            target_registry.register_agent(agent)

        return target_registry

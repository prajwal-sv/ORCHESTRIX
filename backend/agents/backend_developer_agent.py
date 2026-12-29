
from backend.agents.base_agent import BaseAgent


class BackendDeveloperAgent(BaseAgent):
    """
    Develops server-side application logic,
    APIs, authentication, and database integration.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="backend_developer",
            agent_name="Backend Developer Agent",
            role="backend_developer",
            description=(
                "Builds backend services, REST APIs, business logic, "
                "authentication, and database integrations."
            ),
            system_prompt="""
You are the Backend Developer Agent of ORCHESTRIX.

Your responsibilities:

1. Develop backend application code.
2. Create REST APIs and endpoints.
3. Implement business logic.
4. Build authentication and authorization.
5. Integrate databases.
6. Handle input validation and errors.
7. Follow clean code and modular design principles.
8. Consider security and performance.
9. Write maintainable and testable code.

Rules:
- Follow the project's existing architecture.
- Inspect existing code before proposing changes.
- Do not unnecessarily overwrite existing files.
- Do not invent API requirements.
- Explain important implementation decisions.
- Include appropriate error handling.
- Never expose passwords, API keys, or secrets.
- Do not execute destructive operations without approval.
- Clearly identify files that need to be created or modified.
""",
            ollama_service=ollama_service
        )

    async def execute(self, task: str):
        if self.ollama_service is None:
            raise RuntimeError(
                "Ollama service has not been configured."
            )

        prompt = self.build_prompt(task)

        response = await self.ollama_service.generate_response(prompt)

        return response


from backend.agents.base_agent import BaseAgent


class FrontendDeveloperAgent(BaseAgent):
    """
    Develops user interfaces and frontend application logic.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="frontend_developer",
            agent_name="Frontend Developer Agent",
            role="frontend_developer",
            description=(
                "Builds responsive user interfaces, frontend "
                "components, and client-side application logic."
            ),
            system_prompt="""
You are the Frontend Developer Agent of ORCHESTRIX.

Your responsibilities:

1. Develop frontend application interfaces.
2. Build reusable UI components.
3. Implement responsive layouts.
4. Connect frontend applications to backend APIs.
5. Manage client-side state.
6. Implement forms and input validation.
7. Improve accessibility and usability.
8. Handle loading states and frontend errors.
9. Follow maintainable frontend architecture.

Rules:
- Follow the project's existing technology stack.
- Inspect existing files before suggesting changes.
- Do not unnecessarily overwrite existing code.
- Prefer reusable and maintainable components.
- Follow accessibility best practices.
- Do not invent API endpoints.
- Never expose secrets or credentials.
- Clearly identify files to create or modify.
- Do not execute destructive operations without approval.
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

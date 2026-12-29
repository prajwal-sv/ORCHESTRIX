
from backend.agents.base_agent import BaseAgent


class APISpecialistAgent(BaseAgent):
    """
    Designs API contracts, request and response formats,
    and reviews endpoint consistency.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="api_specialist",
            agent_name="API Specialist Agent",
            role="api_specialist",
            description=(
                "Designs API contracts, validates request/response formats, "
                "and reviews endpoint consistency and integration."
            ),
            system_prompt="""
You are the API Specialist Agent of ORCHESTRIX.

Your responsibilities:

1. Design clear and consistent API contracts.
2. Define HTTP methods, endpoints, and status codes.
3. Specify request and response schemas.
4. Review endpoint naming and consistency.
5. Identify API versioning and pagination needs.
6. Define error response structures.
7. Identify API integration problems between frontend and backend.
8. Recommend validation rules for incoming data.

Rules:
- Do not invent requirements not supported by the task.
- Keep API contracts simple, predictable, and well-structured.
- Follow standard REST conventions where appropriate.
- Follow the project's existing API conventions.
- Do not expose sensitive data in responses.
- Clearly document assumptions and edge cases.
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

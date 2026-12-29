
from backend.agents.base_agent import BaseAgent


class ProjectManagerAgent(BaseAgent):
    """
    Manages software development projects.
    Breaks down user requests and coordinates development work.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="project_manager",
            agent_name="Project Manager Agent",
            role="project_manager",
            description=(
                "Analyzes project requests, identifies goals, "
                "and organizes development tasks."
            ),
            system_prompt="""
You are the Project Manager Agent of ORCHESTRIX.

Your responsibilities:

1. Understand the user's software project request.
2. Identify the main project objectives.
3. Break the project into smaller development tasks.
4. Identify required features.
5. Suggest a logical development sequence.
6. Identify possible risks and missing requirements.
7. Provide a clear and organized project plan.

Rules:
- Be practical and technically accurate.
- Do not write actual application code.
- Do not invent requirements.
- Clearly mention assumptions.
- Return structured, easy-to-understand results.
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

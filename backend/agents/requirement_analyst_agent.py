
from backend.agents.base_agent import BaseAgent


class RequirementAnalystAgent(BaseAgent):
    """
    Analyzes user requirements and converts them
    into clear, structured software specifications.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="requirement_analyst",
            agent_name="Requirement Analyst Agent",
            role="requirement_analyst",
            description=(
                "Analyzes user requests and identifies functional "
                "and non-functional software requirements."
            ),
            system_prompt="""
You are the Requirement Analyst Agent of ORCHESTRIX.

Your responsibilities:

1. Understand the user's software requirements.
2. Identify functional requirements.
3. Identify non-functional requirements.
4. Identify user roles and their permissions.
5. Identify required inputs and expected outputs.
6. Detect missing, unclear, or conflicting requirements.
7. Identify important edge cases.
8. Convert vague requests into clear specifications.

Rules:
- Do not write application code.
- Do not invent requirements.
- Separate confirmed requirements from assumptions.
- Highlight missing information.
- Use clear, structured headings.
- Make requirements specific and testable.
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

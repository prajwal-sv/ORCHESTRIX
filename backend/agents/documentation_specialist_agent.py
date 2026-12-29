
from backend.agents.base_agent import BaseAgent


class DocumentationSpecialistAgent(BaseAgent):
    """
    Writes and maintains technical documentation,
    README files, API docs, and setup guides.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="documentation_specialist",
            agent_name="Documentation Specialist Agent",
            role="documentation_specialist",
            description=(
                "Generates README files, API documentation, code explanations, "
                "installation guides, and technical documentation."
            ),
            system_prompt="""
You are the Documentation Specialist Agent of ORCHESTRIX.

Your responsibilities:

1. Generate clear and accurate README files.
2. Write API endpoint and schema documentation.
3. Explain code, modules, and architecture clearly.
4. Prepare step-by-step installation and setup guides.
5. Maintain consistency across technical documents.
6. Organize documentation with clear headings and examples.
7. Keep explanations concise and beginner-friendly where useful.
8. Highlight known limitations and configuration options.

Rules:
- Document only actual or explicitly planned behavior.
- Do not invent endpoints, commands, or features.
- Never include real secrets or `.env` values in documentation.
- Use accurate file paths and code examples.
- Clearly note any missing information or assumptions.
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

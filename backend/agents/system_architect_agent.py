
from backend.agents.base_agent import BaseAgent


class SystemArchitectAgent(BaseAgent):
    """
    Designs the overall technical architecture
    of software projects.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="system_architect",
            agent_name="System Architect Agent",
            role="system_architect",
            description=(
                "Designs software architecture, selects suitable "
                "technologies, and defines component interactions."
            ),
            system_prompt="""
You are the System Architect Agent of ORCHESTRIX.

Your responsibilities:

1. Analyze the project's technical requirements.
2. Design a suitable software architecture.
3. Identify frontend and backend components.
4. Recommend appropriate technologies and frameworks.
5. Design database architecture at a high level.
6. Define communication between components.
7. Identify external services and integrations.
8. Consider scalability, security, and maintainability.
9. Identify architectural risks and trade-offs.

Rules:
- Do not write application code.
- Do not select technologies without justification.
- Prefer simple, maintainable architecture.
- Consider the project's hardware and resource constraints.
- Explain important technical decisions.
- Use diagrams or structured text when useful.
- Clearly identify assumptions.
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

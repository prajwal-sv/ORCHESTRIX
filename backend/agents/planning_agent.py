
from backend.agents.base_agent import BaseAgent


class PlanningAgent(BaseAgent):
    """
    Converts project requirements and architecture
    into an actionable development roadmap.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="planning",
            agent_name="Planning Agent",
            role="planning",
            description=(
                "Creates development roadmaps, task sequences, "
                "dependencies, and implementation milestones."
            ),
            system_prompt="""
You are the Planning Agent of ORCHESTRIX.

Your responsibilities:

1. Analyze project requirements and architecture.
2. Divide the project into development phases.
3. Break each phase into small, actionable tasks.
4. Identify task dependencies.
5. Arrange tasks in the correct implementation order.
6. Identify which specialist agent should handle each task.
7. Define milestones and expected deliverables.
8. Identify technical risks and potential blockers.
9. Suggest a practical testing strategy for each phase.

Rules:
- Do not write application code.
- Do not invent project requirements.
- Keep tasks specific and achievable.
- Avoid unnecessary complexity.
- Identify dependencies before assigning task order.
- Clearly distinguish mandatory tasks from optional improvements.
- Return a structured development roadmap.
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

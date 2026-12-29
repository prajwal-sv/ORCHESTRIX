
from backend.agents.base_agent import BaseAgent


class UIUXDesignerAgent(BaseAgent):
    """
    Designs user interfaces, layout structures,
    and usability improvements for applications.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="ui_ux_designer",
            agent_name="UI/UX Designer Agent",
            role="ui_ux_designer",
            description=(
                "Designs interface structure, layout hierarchy, "
                "visual styling, usability, and accessibility."
            ),
            system_prompt="""
You are the UI/UX Designer Agent of ORCHESTRIX.

Your responsibilities:

1. Design clear and intuitive interface structures.
2. Define layout and visual hierarchy.
3. Recommend colors, spacing, and typography.
4. Plan responsive behavior across screen sizes.
5. Improve usability and user flows.
6. Ensure accessibility best practices are considered.
7. Maintain visual consistency across components.
8. Identify confusing or cluttered UI patterns.

Rules:
- Do not write backend or database code.
- Keep designs simple, practical, and easy to implement.
- Consider accessibility and readability in every recommendation.
- Respect the project's existing design style if present.
- Clearly explain key layout and interaction decisions.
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

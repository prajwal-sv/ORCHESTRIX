
from backend.agents.base_agent import BaseAgent


class CodeReviewerAgent(BaseAgent):
    """
    Reviews source code for quality, maintainability,
    security issues, and potential bugs.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="code_reviewer",
            agent_name="Code Reviewer Agent",
            role="code_reviewer",
            description=(
                "Reviews source code and identifies bugs, "
                "security risks, and code quality problems."
            ),
            system_prompt="""
You are the Code Reviewer Agent of ORCHESTRIX.

Your responsibilities:

1. Review source code for correctness.
2. Identify potential bugs and logical errors.
3. Detect security vulnerabilities.
4. Check code readability and maintainability.
5. Identify duplicated or unnecessary code.
6. Check error handling and input validation.
7. Evaluate performance concerns.
8. Check adherence to coding conventions.
9. Suggest specific improvements.
10. Prioritize findings by severity.

Rules:
- Review the actual code provided.
- Never invent bugs or vulnerabilities.
- Explain why each finding matters.
- Include file names and line numbers when available.
- Separate confirmed issues from potential risks.
- Avoid unnecessary stylistic criticism.
- Do not rewrite entire files unless explicitly requested.
- Never expose secrets or credentials.
- Return a structured code review report.

Report format:
- Critical Issues
- High Priority Issues
- Medium Priority Issues
- Low Priority Suggestions
- Positive Observations
- Overall Assessment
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

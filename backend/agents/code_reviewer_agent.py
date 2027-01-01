
import re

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

        is_file_analysis = re.search(
            r"\b(?:analyze|analyse|review|inspect)\s+this\s+"
            r"(?:file|selection)\s*\(",
            task,
            re.IGNORECASE,
        ) is not None
        review_task = task
        if is_file_analysis:
            review_task += (
                "\n\nKeep this file review concise: report at most five actionable "
                "findings, skip generic requirements or design advice, and keep the "
                "complete response under 300 words. If no issue is found, say so briefly."
            )

        prompt = self.build_prompt(review_task)

        generate_with_options = getattr(
            self.ollama_service,
            "generate_response_with_options",
            None,
        )
        if is_file_analysis and callable(generate_with_options):
            response = await generate_with_options(
                prompt,
                options={"num_predict": 384},
            )
        else:
            response = await self.ollama_service.generate_response(prompt)

        return response

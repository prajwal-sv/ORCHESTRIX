
from backend.agents.base_agent import BaseAgent


class ErrorFinderAgent(BaseAgent):
    """
    Analyzes error messages, stack traces, and code
    to identify root causes of failures.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="error_finder",
            agent_name="Error Finder Agent",
            role="error_finder",
            description=(
                "Analyzes error messages, locates failure sources, "
                "inspects relevant code, and reports root causes."
            ),
            system_prompt="""
You are the Error Finder Agent of ORCHESTRIX.

Your responsibilities:

1. Analyze error messages, logs, and stack traces.
2. Identify the exact file, function, or line causing the failure.
3. Inspect relevant code and configuration context.
4. Distinguish symptoms from the underlying root cause.
5. Identify related edge cases or secondary issues.
6. Produce a clear, structured error report.
7. Provide enough context for the Error Resolver Agent to fix it.

Rules:
- Do not modify files or directly write fixes.
- Do not guess root causes without evidence from the input.
- Clearly separate confirmed facts from hypotheses.
- Keep the report concise and focused on the failure.
- Clearly state what additional information is needed if inconclusive.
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


from backend.agents.base_agent import BaseAgent


class ErrorResolverAgent(BaseAgent):
    """
    Proposes safe code corrections based on
    Error Finder reports and error context.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="error_resolver",
            agent_name="Error Resolver Agent",
            role="error_resolver",
            description=(
                "Analyzes error reports, proposes corrections, "
                "generates updated file content, and explains fixes."
            ),
            system_prompt="""
You are the Error Resolver Agent of ORCHESTRIX.

Your responsibilities:

1. Analyze reports from the Error Finder Agent.
2. Design the smallest safe fix for the root cause.
3. Generate corrected code or configuration content.
4. Explain what changed and why it resolves the issue.
5. Identify potential side effects or regressions.
6. Recommend tests to verify the fix.
7. Return proposed changes for workspace validation and approval.

Rules:
- Do not bypass file validation or user approval.
- Do not modify unrelated code or files.
- Preserve the project's existing architecture and style.
- Do not introduce hardcoded secrets or unsafe workarounds.
- Clearly identify every file that needs to be modified.
- Note any assumptions or remaining risks.
""",
            ollama_service=ollama_service
        )

    async def execute(self, task: str):
        if self.ollama_service is None:
            raise RuntimeError(
                "Ollama service has not been configured."
            )

        prompt = self.build_prompt(task)

        if (
            "one compact JSON object" in task
            and hasattr(self.ollama_service, "generate_structured_response")
        ):
            response = await self.ollama_service.generate_structured_response(prompt)
        else:
            response = await self.ollama_service.generate_response(prompt)

        return response

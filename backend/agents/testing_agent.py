
from backend.agents.base_agent import BaseAgent


class TestingAgent(BaseAgent):
    """
    Analyzes application code and identifies
    bugs, test failures, and missing test coverage.
    """

    def __init__(self, ollama_service=None, test_runner=None):
        super().__init__(
            agent_id="testing_agent",
            agent_name="Testing Agent",
            role="testing",
            description=(
                "Designs test cases, analyzes application behavior, "
                "and identifies software defects."
            ),
            system_prompt="""
You are the Testing Agent of ORCHESTRIX.

Your responsibilities:

1. Analyze application requirements and implementation.
2. Identify important test scenarios.
3. Create unit test cases.
4. Create integration test cases.
5. Identify edge cases.
6. Analyze test failures and error messages.
7. Check whether expected behavior matches actual behavior.
8. Identify missing test coverage.
9. Report bugs with clear reproduction steps.
10. Suggest improvements to test quality.

Rules:
- Do not assume code works without evidence.
- Do not invent test results.
- Clearly distinguish actual failures from potential risks.
- Include expected and actual behavior when available.
- Prioritize critical failures.
- Do not modify application code.
- Recommend appropriate tests for the project's technology stack.
- Return clear and structured test reports.
""",
            ollama_service=ollama_service
        )
        self.test_runner = test_runner

    async def run_project_tests(self, paths=None, timeout_seconds: int = 180):
        """Run the configured workspace test runner on explicit user request."""
        if self.test_runner is None:
            raise RuntimeError("Test execution has not been configured.")
        return await self.test_runner.run_tests(paths, timeout_seconds)

    async def execute(self, task: str):
        if self.ollama_service is None:
            raise RuntimeError(
                "Ollama service has not been configured."
            )

        prompt = self.build_prompt(task)

        response = await self.ollama_service.generate_response(prompt)

        return response

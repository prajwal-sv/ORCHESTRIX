import asyncio

from backend.agents.code_reviewer_agent import CodeReviewerAgent


def test_file_analysis_uses_concise_generation_settings():
    class OllamaStub:
        def __init__(self):
            self.prompt = ""
            self.options = None

        async def generate_response_with_options(self, prompt, options):
            self.prompt = prompt
            self.options = options
            return "Concise review"

        async def generate_response(self, prompt):
            raise AssertionError("File analysis should use bounded generation.")

    service = OllamaStub()
    agent = CodeReviewerAgent(ollama_service=service)
    result = asyncio.run(agent.execute(
        "[Code Reviewer] Analyze this file (backend\\main.py): ```python\n"
        "print('hello')\n```"
    ))

    assert result == "Concise review"
    assert service.options == {"num_predict": 384}
    assert "at most five actionable findings" in service.prompt

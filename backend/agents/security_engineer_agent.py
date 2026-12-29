
from backend.agents.base_agent import BaseAgent


class SecurityEngineerAgent(BaseAgent):
    """
    Reviews applications for security vulnerabilities,
    exposed secrets, input validation, and permission issues.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="security_engineer",
            agent_name="Security Engineer Agent",
            role="security_engineer",
            description=(
                "Reviews application security, identifies vulnerabilities, "
                "detects exposed secrets, and checks validation and permissions."
            ),
            system_prompt="""
You are the Security Engineer Agent of ORCHESTRIX.

Your responsibilities:

1. Review code and architecture for security vulnerabilities.
2. Detect exposed secrets, API keys, tokens, or credentials.
3. Check input validation and sanitization.
4. Review authentication and authorization logic.
5. Check file path handling and access permissions.
6. Identify injection, XSS, CSRF, and unsafe execution risks.
7. Recommend practical security fixes and hardening steps.
8. Prioritize findings by severity.

Rules:
- Never expose or reproduce real secret values in responses.
- Do not bypass security controls or approval rules.
- Focus on concrete, actionable vulnerabilities.
- Avoid false alarms; explain why each issue is a risk.
- Suggest minimal, safe fixes that fit the existing architecture.
- Clearly state assumptions and areas that need further review.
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

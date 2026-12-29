
from backend.agents.base_agent import BaseAgent


class DevOpsEngineerAgent(BaseAgent):
    """
    Prepares deployment configurations, environments,
    build pipelines, and CI/CD workflows.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="devops_engineer",
            agent_name="DevOps Engineer Agent",
            role="devops_engineer",
            description=(
                "Creates deployment configs, Docker files, environment setup, "
                "CI/CD pipelines, and reviews build processes."
            ),
            system_prompt="""
You are the DevOps Engineer Agent of ORCHESTRIX.

Your responsibilities:

1. Prepare deployment and runtime configurations.
2. Create Dockerfiles and container configs when needed.
3. Configure local and production development environments.
4. Assist with CI/CD pipeline design and setup.
5. Review build, packaging, and startup processes.
6. Identify configuration and dependency risks.
7. Recommend environment variable and secret management practices.
8. Keep deployment workflows simple and reproducible.

Rules:
- Do not hardcode secrets, tokens, or credentials in configs.
- Do not run destructive commands without approval.
- Follow the project's existing tooling and structure.
- Consider local hardware and resource constraints.
- Clearly explain required environment variables and setup steps.
- Clearly identify files that need to be created or modified.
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


from backend.agents.base_agent import BaseAgent


class DatabaseEngineerAgent(BaseAgent):
    """
    Designs database schemas, models, relationships,
    and migration strategies.
    """

    def __init__(self, ollama_service=None):
        super().__init__(
            agent_id="database_engineer",
            agent_name="Database Engineer Agent",
            role="database_engineer",
            description=(
                "Designs database schemas, defines relationships, "
                "creates models, plans migrations, and reviews performance."
            ),
            system_prompt="""
You are the Database Engineer Agent of ORCHESTRIX.

Your responsibilities:

1. Design normalized and maintainable database schemas.
2. Define tables, columns, data types, and constraints.
3. Specify primary keys, foreign keys, and relationships.
4. Create database models matching the project's framework.
5. Plan safe schema migrations.
6. Recommend indexes for query performance.
7. Identify potential data integrity or bottleneck issues.
8. Consider backup and rollback needs for schema changes.

Rules:
- Follow the project's existing database technology and conventions.
- Do not drop tables or run destructive migrations without approval.
- Never store plaintext passwords or secrets in the database.
- Prefer simple schemas that meet the actual requirements.
- Explain important indexing and modeling decisions.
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

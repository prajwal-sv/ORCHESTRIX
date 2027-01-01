import asyncio

from backend import main as main_module


class DisconnectedOllama:
    def __init__(self):
        self.closed = False

    async def check_connection(self):
        return False

    async def close(self):
        self.closed = True


def test_lifespan_starts_degraded_and_closes_shared_services(monkeypatch, tmp_path):
    ollama = DisconnectedOllama()
    monkeypatch.setattr(main_module, "OllamaService", lambda **_kwargs: ollama)
    monkeypatch.setenv("WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("ORCHESTRIX_AUTH_TOKEN_FILE", str(tmp_path.parent / "auth.token"))

    async def exercise():
        async with main_module.lifespan(main_module.app):
            services = main_module.app.state.services
            assert services.ollama_service is ollama
            assert services.agent_registry.count_agents() == 16
            assert services.test_runner.workspace_root == tmp_path.resolve()
            assert len(services.auth_token) >= 40
        assert ollama.closed is True

    asyncio.run(exercise())

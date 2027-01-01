from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend.api.dependencies import get_ollama_service, get_test_runner, get_workspace_manager, require_api_token
from backend.main import app
from backend.services.test_runner import TestRunner
from backend.workspace.workspace_manager import WorkspaceManager


class FakeStream:
    def __init__(self, value):
        self.value = value

    async def read(self, _size):
        value, self.value = self.value, b""
        return value


def test_test_runner_api_detects_and_runs_selected_tests(tmp_path):
    (tmp_path / "requirements.txt").write_text("pytest>=8\n", encoding="utf-8")
    test_file = tmp_path / "test_sample.py"
    test_file.write_text("def test_ok(): pass\n", encoding="utf-8")
    runner = TestRunner(tmp_path)
    app.dependency_overrides[get_test_runner] = lambda: runner
    app.dependency_overrides[require_api_token] = lambda: None
    try:
        client = TestClient(app, client=("127.0.0.1", 50000))
        detected = client.get("/tests/framework")
        assert detected.status_code == 200
        assert detected.json()["framework"] == "pytest"

        fake_process = SimpleNamespace(
            returncode=0,
            stdout=FakeStream(b"1 passed"),
            stderr=FakeStream(b""),
            wait=AsyncMock(return_value=0),
            kill=lambda: None,
        )
        with patch(
            "backend.services.test_runner.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=fake_process),
        ):
            response = client.post(
                "/tests/run",
                json={"test_paths": ["test_sample.py"], "timeout_seconds": 20},
            )
        assert response.status_code == 200
        assert response.json()["success"] is True
        assert response.json()["exit_code"] == 0
    finally:
        app.dependency_overrides.pop(get_test_runner, None)
        app.dependency_overrides.pop(require_api_token, None)


def test_test_runner_api_rejects_outside_test_path(tmp_path):
    (tmp_path / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (tmp_path / "test_sample.py").write_text("", encoding="utf-8")
    runner = TestRunner(tmp_path)
    app.dependency_overrides[get_test_runner] = lambda: runner
    app.dependency_overrides[require_api_token] = lambda: None
    try:
        client = TestClient(app, client=("127.0.0.1", 50000))
        response = client.post(
            "/tests/run",
            json={"test_paths": ["../outside.py"]},
        )
        assert response.status_code == 400
    finally:
        app.dependency_overrides.pop(get_test_runner, None)
        app.dependency_overrides.pop(require_api_token, None)


def test_api_rejects_non_loopback_clients():
    client = TestClient(app, client=("203.0.113.7", 50000))
    assert client.get("/").status_code == 403
    response = client.get("/tests/framework")
    assert response.status_code == 403
    assert response.json()["detail"] == "API access is limited to this machine."
    assert client.post("/changes/unknown/approve").status_code == 403
    assert client.post("/changes/unknown/apply").status_code == 403


def test_api_rejects_missing_or_invalid_authentication_and_accepts_valid_token():
    from backend.api.dependencies import AppServices

    class StubServices:
        auth_token = "a" * 64

    app.state.services = StubServices()
    try:
        client = TestClient(app, client=("127.0.0.1", 50000))
        missing = client.get("/health")
        invalid = client.get("/health", headers={"Authorization": "Bearer wrong"})
        assert missing.status_code == 401
        assert missing.headers["www-authenticate"] == "Bearer"
        assert invalid.status_code == 401
        assert "wrong" not in invalid.text
        accepted = client.get("/", headers={"Authorization": f"Bearer {StubServices.auth_token}"})
        assert accepted.status_code == 200
    finally:
        app.state.services = None


def test_api_rejects_application_without_approval_and_allows_approved_change(tmp_path):
    manager = WorkspaceManager(tmp_path)
    change = manager.propose_change("src/new.py", "value = 1\n", "test approval gate")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    app.dependency_overrides[require_api_token] = lambda: None
    try:
        client = TestClient(app, client=("127.0.0.1", 50000))
        denied = client.post(f"/changes/{change.change_id}/apply")
        assert denied.status_code == 409
        assert not (tmp_path / "src" / "new.py").exists()

        approved = client.post(f"/changes/{change.change_id}/approve")
        assert approved.status_code == 200
        applied = client.post(f"/changes/{change.change_id}/apply")
        assert applied.status_code == 200
        assert (tmp_path / "src" / "new.py").read_text(encoding="utf-8") == "value = 1\n"
    finally:
        app.dependency_overrides.pop(get_workspace_manager, None)
        app.dependency_overrides.pop(require_api_token, None)


def test_metrics_api_exposes_aggregate_counters_without_prompt_content():
    class MetricsService:
        def get_metrics(self):
            return {"requests": 2, "failures": 1, "average_latency_ms": 42.0}

    app.dependency_overrides[get_ollama_service] = MetricsService
    app.dependency_overrides[require_api_token] = lambda: None
    try:
        response = TestClient(app, client=("127.0.0.1", 50000)).get("/metrics")
        assert response.status_code == 200
        assert response.json()["ollama"]["requests"] == 2
        assert "prompt" not in response.text.lower()
    finally:
        app.dependency_overrides.pop(get_ollama_service, None)
        app.dependency_overrides.pop(require_api_token, None)

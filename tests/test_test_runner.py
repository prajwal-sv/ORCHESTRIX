import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from backend.services.test_runner import TestRunner


class FakeStream:
    def __init__(self, value):
        self.value = value

    async def read(self, _size):
        value, self.value = self.value, b""
        return value


class FakeProcess:
    def __init__(self, returncode=0, stdout=b"", stderr=b"", block=False):
        self.returncode = returncode
        self.stdout = FakeStream(stdout)
        self.stderr = FakeStream(stderr)
        self.done = asyncio.Event()
        self.killed = False
        if not block:
            self.done.set()

    async def wait(self):
        await self.done.wait()
        return self.returncode

    def kill(self):
        self.killed = True
        self.returncode = -9
        self.done.set()


def test_detects_pytest_and_runs_without_shell_with_captured_result(tmp_path):
    (tmp_path / "requirements.txt").write_text("pytest>=8\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_sample.py").write_text("def test_ok(): pass\n", encoding="utf-8")
    runner = TestRunner(tmp_path)

    process = FakeProcess(returncode=1, stdout=b"1 failed", stderr=b"trace")
    create_process = AsyncMock(return_value=process)
    with patch("backend.services.test_runner.asyncio.create_subprocess_exec", create_process):
        result = asyncio.run(runner.run_tests())

    assert runner.detect_framework()["framework"] == "pytest"
    assert result["success"] is False
    assert result["exit_code"] == 1
    assert "1 failed" in result["stdout"]
    args, kwargs = create_process.call_args
    assert "pytest" in args
    assert kwargs["cwd"] == tmp_path.resolve()
    assert "PYTHONPATH" not in kwargs["env"]


def test_detects_node_native_test_files(tmp_path):
    (tmp_path / "sample.test.js").write_text("", encoding="utf-8")
    runner = TestRunner(tmp_path)
    detected = runner.detect_framework()
    assert detected["framework"] == "node:test"
    assert detected["test_files"] == ["sample.test.js"]


def test_blocks_test_path_outside_workspace(tmp_path):
    outside = tmp_path.parent / "outside-test.py"
    outside.write_text("", encoding="utf-8")
    runner = TestRunner(tmp_path)
    (tmp_path / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (tmp_path / "test_here.py").write_text("", encoding="utf-8")
    with pytest.raises(PermissionError, match="outside the workspace"):
        asyncio.run(runner.run_tests([str(outside)]))


def test_refuses_to_execute_non_test_files(tmp_path):
    (tmp_path / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (tmp_path / "test_sample.py").write_text("", encoding="utf-8")
    (tmp_path / "application.py").write_text("", encoding="utf-8")
    runner = TestRunner(tmp_path)
    with pytest.raises(ValueError, match="not a detected test file"):
        asyncio.run(runner.run_tests(["application.py"]))


def test_timeout_is_returned_as_a_test_failure(tmp_path):
    (tmp_path / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (tmp_path / "test_sample.py").write_text("", encoding="utf-8")
    runner = TestRunner(tmp_path)
    process = FakeProcess(stdout=b"partial", block=True)
    with patch(
        "backend.services.test_runner.asyncio.create_subprocess_exec",
        new=AsyncMock(return_value=process),
    ):
        result = asyncio.run(runner.run_tests(timeout_seconds=1))
    assert result["timed_out"] is True
    assert result["exit_code"] is None
    assert result["success"] is False
    assert result["stdout"] == "partial"
    assert process.killed is True


def test_cancelled_run_terminates_the_test_process(tmp_path):
    (tmp_path / "requirements.txt").write_text("pytest\n", encoding="utf-8")
    (tmp_path / "test_sample.py").write_text("", encoding="utf-8")
    process = FakeProcess(block=True)
    create_process = AsyncMock(return_value=process)
    runner = TestRunner(tmp_path)

    async def cancel_run():
        with patch("backend.services.test_runner.asyncio.create_subprocess_exec", create_process):
            task = asyncio.create_task(runner.run_tests(timeout_seconds=60))
            await asyncio.sleep(0)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task

    asyncio.run(cancel_run())
    assert process.killed is True


def test_no_supported_tests_returns_explanatory_result(tmp_path):
    result = asyncio.run(TestRunner(tmp_path).run_tests())
    assert result["available"] is False
    assert result["exit_code"] is None
    assert "No supported test files" in result["stderr"]

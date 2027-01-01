"""Bounded, shell-free test discovery and execution for a workspace."""

from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Any

from backend.workspace.change_validator import ChangeValidator


class TestRunBusyError(RuntimeError):
    """Raised instead of building an unbounded queue of workspace test runs."""

    __test__ = False


class TestRunner:
    """Run only recognized test frameworks with argument arrays and a timeout."""

    __test__ = False

    DEFAULT_TIMEOUT_SECONDS = 180
    MAX_TIMEOUT_SECONDS = 600
    MAX_OUTPUT_CHARS = 64_000
    EXCLUDED_DIRS = {
        ".git", ".orchestrix", ".venv", "venv", "env", "node_modules",
        "__pycache__", ".pytest_cache", ".vscode-test", "dist", "build",
    }

    def __init__(self, workspace_root: str | Path) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.validator = ChangeValidator(str(self.workspace_root))
        self._run_lock = asyncio.Lock()

    def _find_test_files(self) -> list[Path]:
        found: list[Path] = []
        for current, directories, files in os.walk(self.workspace_root, followlinks=False):
            directories[:] = [
                name for name in directories
                if name.casefold() not in self.EXCLUDED_DIRS
                and not (Path(current) / name).is_symlink()
            ]
            for name in files:
                path = Path(current) / name
                lower = name.lower()
                if (
                    lower.startswith("test_") and lower.endswith(".py")
                    or lower.endswith("_test.py")
                    or lower.endswith((".test.js", ".test.cjs", ".test.mjs"))
                    or lower.endswith((".spec.js", ".spec.cjs", ".spec.mjs"))
                ):
                    found.append(path)
                    if len(found) >= 1000:
                        return found
        return found

    def detect_framework(self) -> dict[str, Any]:
        """Choose a supported framework from project markers and test files."""
        test_files = self._find_test_files()
        python_files = [p for p in test_files if p.suffix.lower() == ".py"]
        node_files = [p for p in test_files if p.suffix.lower() in {".js", ".cjs", ".mjs"}]

        pytest_markers = (
            self.workspace_root / "pytest.ini",
            self.workspace_root / "tox.ini",
        )
        requirements = self.workspace_root / "requirements.txt"
        setup_cfg = self.workspace_root / "setup.cfg"
        pytest_configured = any(path.is_file() for path in pytest_markers)
        pyproject = self.workspace_root / "pyproject.toml"
        try:
            pytest_configured |= "[tool.pytest" in pyproject.read_text(encoding="utf-8").lower()
        except (OSError, UnicodeError):
            pass
        for config in (requirements, setup_cfg):
            try:
                pytest_configured |= "pytest" in config.read_text(encoding="utf-8").lower()
            except (OSError, UnicodeError):
                pass

        if python_files and pytest_configured:
            framework = "pytest"
        elif python_files:
            framework = "unittest"
        elif node_files:
            framework = "node:test"
        else:
            return {"available": False, "framework": None, "test_files": []}

        return {
            "available": True,
            "framework": framework,
            "test_files": [
                p.relative_to(self.workspace_root).as_posix()
                for p in (node_files if framework == "node:test" else python_files)
            ],
        }

    def _resolve_selected_paths(self, paths: list[str] | None, framework: str) -> list[str]:
        known_tests = set(self.detect_framework()["test_files"])
        if not paths:
            if framework == "unittest":
                default_dir = self.workspace_root / "tests"
                return [str(default_dir if default_dir.is_dir() else self.workspace_root)]
            return [str(self.workspace_root / item) for item in known_tests]

        resolved: list[str] = []
        for raw_path in paths:
            if not isinstance(raw_path, str) or not raw_path:
                raise ValueError("Test paths must be non-empty strings.")
            if len(raw_path) > 1024:
                raise ValueError("Test paths cannot exceed 1024 characters.")
            path = self.validator.validate_path(raw_path)
            if not path.exists():
                raise ValueError(f"Test path does not exist: {raw_path}")
            if not (path.is_file() or path.is_dir()):
                raise ValueError(f"Invalid test path: {raw_path}")
            relative = path.relative_to(self.workspace_root).as_posix() or "."
            if path.is_file() and relative not in known_tests:
                raise ValueError(f"Selected file is not a detected test file: {raw_path}")
            if path.is_dir() and not any(
                test == relative or test.startswith(relative.rstrip("/") + "/")
                for test in known_tests
            ):
                raise ValueError(f"Selected directory contains no detected test files: {raw_path}")
            resolved.append(str(path))
        return resolved

    def _build_command(self, framework: str, paths: list[str]) -> list[str]:
        if framework == "pytest":
            return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths]
        if framework == "unittest":
            return [sys.executable, "-m", "unittest", "discover", "-s", paths[0]]
        if framework == "node:test":
            node = "node.exe" if os.name == "nt" else "node"
            return [node, "--test", *paths]
        raise ValueError(f"Unsupported testing framework: {framework}")

    @classmethod
    async def _capture_stream(cls, stream: asyncio.StreamReader) -> tuple[str, bool]:
        chunks: list[bytes] = []
        captured = 0
        truncated = False
        max_bytes = cls.MAX_OUTPUT_CHARS * 4
        while True:
            chunk = await stream.read(8192)
            if not chunk:
                break
            available = max_bytes - captured
            if available > 0:
                kept = chunk[:available]
                chunks.append(kept)
                captured += len(kept)
            if len(chunk) > max(available, 0):
                truncated = True
        return b"".join(chunks).decode("utf-8", errors="replace"), truncated

    @staticmethod
    def _safe_environment() -> dict[str, str]:
        keep_exact = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "COMSPEC"}
        env = {
            key: value for key, value in os.environ.items()
            if key.upper() in keep_exact
            and not any(word in key.upper() for word in ("TOKEN", "SECRET", "PASSWORD", "CREDENTIAL"))
        }
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        return env

    async def run_tests(
        self,
        paths: list[str] | None = None,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> dict[str, Any]:
        if not 1 <= timeout_seconds <= self.MAX_TIMEOUT_SECONDS:
            raise ValueError(f"Test timeout must be between 1 and {self.MAX_TIMEOUT_SECONDS} seconds.")

        detected = self.detect_framework()
        if not detected["available"]:
            return {
                "success": False,
                "available": False,
                "framework": None,
                "exit_code": None,
                "timed_out": False,
                "stdout": "",
                "stderr": "No supported test files or framework were detected.",
            }

        framework = detected["framework"]
        selected_paths = self._resolve_selected_paths(paths, framework)
        command = self._build_command(framework, selected_paths)
        started = time.monotonic()

        if self._run_lock.locked():
            raise TestRunBusyError("A test run is already active for this workspace.")
        async with self._run_lock:
            try:
                process = await asyncio.create_subprocess_exec(
                    *command,
                    cwd=self.workspace_root,
                    env=self._safe_environment(),
                    stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout_task = asyncio.create_task(self._capture_stream(process.stdout))
                stderr_task = asyncio.create_task(self._capture_stream(process.stderr))
                try:
                    await asyncio.wait_for(process.wait(), timeout=timeout_seconds)
                    timed_out = False
                except asyncio.TimeoutError:
                    process.kill()
                    await process.wait()
                    timed_out = True
                except asyncio.CancelledError:
                    process.kill()
                    await process.wait()
                    await asyncio.gather(stdout_task, stderr_task, return_exceptions=True)
                    raise
                (stdout, stdout_truncated), (stderr, stderr_truncated) = await asyncio.gather(
                    stdout_task, stderr_task,
                )
                exit_code = None if timed_out else process.returncode
                if timed_out:
                    stderr += f"\nTest run timed out after {timeout_seconds} seconds."
            except OSError as error:
                return {
                    "success": False,
                    "available": True,
                    "framework": framework,
                    "exit_code": None,
                    "timed_out": False,
                    "stdout": "",
                    "stderr": f"Could not start the test runner: {error}",
                    "command": command,
                }

        combined_size = len(stdout) + len(stderr)
        truncated = stdout_truncated or stderr_truncated or combined_size > self.MAX_OUTPUT_CHARS
        stdout = stdout[: self.MAX_OUTPUT_CHARS]
        remaining = max(0, self.MAX_OUTPUT_CHARS - len(stdout))
        stderr = stderr[:remaining]
        return {
            "success": exit_code == 0 and not timed_out,
            "available": True,
            "framework": framework,
            "exit_code": exit_code,
            "timed_out": timed_out,
            "duration_seconds": round(time.monotonic() - started, 3),
            "command": command,
            "stdout": stdout,
            "stderr": stderr,
            "output_truncated": truncated,
        }

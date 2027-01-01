"""Persistent, workspace-scoped project context for ORCHESTRIX."""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from threading import RLock
from datetime import datetime, timezone
from typing import Any


MEMORY_VERSION = 1
EXCLUDED_DIRS = {
    ".git",
    ".orchestrix",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".vscode-test",
    "dist",
    "build",
    "target",
}
EXCLUDED_FILES = {".env", "id_rsa", "id_ed25519", "credentials.json"}
IMPORTANT_FILES = (
    "README.md",
    "PROJECT_OVERVIEW.md",
    "AGENTS.md",
    "AGENT_ROLES.md",
    "DEV_GUIDE.md",
    "CONTRIBUTING.md",
    "pyproject.toml",
    "requirements.txt",
    "package.json",
    "docs/ARCHITECTURE.md",
    "docs/AGENT_SYSTEM.md",
)
CONVENTION_FILES = {
    "AGENTS.md",
    "DEV_GUIDE.md",
    "CONTRIBUTING.md",
    ".editorconfig",
}
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)(\b(?:api[_-]?key|access[_-]?token|token|auth(?:orization)?|client[_-]?secret|"
    r"password|passwd|secret|private[_-]?key)\b\s*[:=]\s*)(?:\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\s,;}\]]+)"
)
_AUTHORIZATION_ASSIGNMENT = re.compile(
    r"(?im)(\b(?:authorization|proxy-authorization)\b\s*[:=]\s*)[^\r\n]+"
)
_BEARER_SECRET = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*")
_KNOWN_TOKEN = re.compile(r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{16,})\b")
_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    re.DOTALL,
)


def _redact_sensitive_text(text: str) -> str:
    text = _AUTHORIZATION_ASSIGNMENT.sub(r'\1"[REDACTED]"', text)
    text = _SECRET_ASSIGNMENT.sub(r'\1"[REDACTED]"', text)
    text = _BEARER_SECRET.sub("Bearer [REDACTED]", text)
    text = _KNOWN_TOKEN.sub("[REDACTED]", text)
    return _PRIVATE_KEY_BLOCK.sub("[REDACTED PRIVATE KEY]", text)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clip(text: str, limit: int) -> str:
    normalized = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if len(normalized) <= limit:
        return normalized
    return normalized[: max(0, limit - 1)].rstrip() + "…"


class ProjectMemoryManager:
    """Persist a small, useful project summary independently of chat history.

    Memory is stored inside the workspace at ``.orchestrix/project_memory.json``.
    Only an explicit allowlist of project documents and configuration files is
    sampled; secrets and arbitrary source files are not copied into memory.
    """

    def __init__(self, workspace_root: str | Path) -> None:
        self.workspace_root = Path(workspace_root).expanduser().resolve()
        self.storage_path = self.workspace_root / ".orchestrix" / "project_memory.json"
        self._validate_storage_location()
        self._lock = RLock()
        self._data: dict[str, Any] = self._load()

    def _validate_storage_location(self) -> None:
        storage_dir = self.storage_path.parent
        if storage_dir.is_symlink() or self.storage_path.is_symlink():
            raise PermissionError("Project memory storage cannot use symbolic links.")
        try:
            storage_dir.resolve().relative_to(self.workspace_root)
        except ValueError as error:
            raise PermissionError("Project memory storage must remain inside the workspace.") from error

    def _empty_memory(self) -> dict[str, Any]:
        return {
            "version": MEMORY_VERSION,
            "project_name": self.workspace_root.name,
            "updated_at": _now(),
            "project_structure": [],
            "important_files": {},
            "coding_conventions": {},
            "completed_tasks": [],
        }

    def _load(self) -> dict[str, Any]:
        try:
            if self.storage_path.stat().st_size > 4 * 1024 * 1024:
                return self._empty_memory()
            raw = json.loads(self.storage_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return self._empty_memory()

        if not isinstance(raw, dict) or raw.get("version") != MEMORY_VERSION:
            return self._empty_memory()
        defaults = self._empty_memory()
        for key, default in defaults.items():
            if not isinstance(raw.get(key), type(default)):
                raw[key] = default
        raw["project_structure"] = [
            _redact_sensitive_text(item)
            for item in raw["project_structure"] if isinstance(item, str)
        ]
        raw["important_files"] = {
            path: _redact_sensitive_text(content)
            for path, content in raw["important_files"].items()
            if isinstance(path, str) and isinstance(content, str)
        }
        raw["coding_conventions"] = {
            path: _redact_sensitive_text(content)
            for path, content in raw["coding_conventions"].items()
            if isinstance(path, str) and isinstance(content, str)
        }
        raw["completed_tasks"] = [
            {
                **item,
                "request": _redact_sensitive_text(str(item.get("request", ""))),
                "result": _redact_sensitive_text(str(item.get("result", ""))),
            }
            for item in raw["completed_tasks"] if isinstance(item, dict)
        ][-20:]
        return raw

    def _save(self) -> None:
        self._data["updated_at"] = _now()
        self._validate_storage_location()
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            os.chmod(self.storage_path.parent, 0o700)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=self.storage_path.parent,
            prefix="project_memory_",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_file.write(json.dumps(self._data, ensure_ascii=False, indent=2) + "\n")
            temporary_path = Path(temporary_file.name)
        os.replace(temporary_path, self.storage_path)
        if os.name != "nt":
            os.chmod(self.storage_path, 0o600)

    def _read_allowlisted_file(self, relative_path: str) -> str | None:
        candidate = (self.workspace_root / relative_path).resolve()
        try:
            candidate.relative_to(self.workspace_root)
            if not candidate.is_file() or candidate.stat().st_size > 64_000:
                return None
            return _redact_sensitive_text(candidate.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            return None

    def refresh_project_snapshot(self, max_entries: int = 300) -> None:
        """Refresh bounded structure, important-document, and convention data."""
        entries: list[str] = []
        for current, directories, files in os.walk(self.workspace_root, followlinks=False):
            directories[:] = sorted(
                name
                for name in directories
                if name not in EXCLUDED_DIRS
                and not (Path(current) / name).is_symlink()
            )
            current_path = Path(current)
            for name in sorted(directories + files):
                if (
                    name.lower() in EXCLUDED_FILES
                    or name.lower().startswith(".env.")
                    or Path(name).suffix.lower() in {".pem", ".key", ".p12", ".pfx"}
                ):
                    continue
                candidate = current_path / name
                try:
                    relative = candidate.relative_to(self.workspace_root).as_posix()
                except ValueError:
                    continue
                entries.append(relative + ("/" if candidate.is_dir() else ""))
                if len(entries) >= max_entries:
                    break
            if len(entries) >= max_entries:
                break

        important: dict[str, str] = {}
        conventions: dict[str, str] = {}
        for relative_path in IMPORTANT_FILES:
            content = self._read_allowlisted_file(relative_path)
            if content is None:
                continue
            important[relative_path] = _clip(content, 2400)
            if Path(relative_path).name in CONVENTION_FILES:
                conventions[relative_path] = _clip(content, 3000)

        with self._lock:
            self._data["project_structure"] = entries
            self._data["important_files"] = important
            self._data["coding_conventions"] = conventions
            self._save()

    def record_completed_task(
        self,
        request: str,
        result: str,
        agent_ids: list[str],
    ) -> None:
        """Store a compact summary for a successfully completed workflow."""
        request_summary = request.split("```", maxsplit=1)[0].strip()
        summary = {
            "completed_at": _now(),
            "request": _clip(_redact_sensitive_text(request_summary), 240),
            "result": _clip(_redact_sensitive_text(result), 700),
            "agents": [str(agent_id)[:80] for agent_id in agent_ids[:16]],
        }
        with self._lock:
            self._data["completed_tasks"] = (
                self._data.get("completed_tasks", []) + [summary]
            )[-20:]
            self._save()

    def get_context(self, max_chars: int = 7000) -> str:
        """Format persistent project memory for an agent prompt."""
        with self._lock:
            data = {
                "project_name": self._data.get("project_name", self.workspace_root.name),
                "project_structure": list(self._data.get("project_structure", [])[:120]),
                "coding_conventions": dict(self._data.get("coding_conventions", {})),
                "completed_tasks": [
                    dict(item) for item in self._data.get("completed_tasks", [])[-5:]
                    if isinstance(item, dict)
                ],
                "important_files": dict(
                    list(self._data.get("important_files", {}).items())[:6]
                ),
            }

        sections = [f"Project: {data['project_name']}"]
        used = len(sections[0])

        def add_section(title: str, content: str, budget: int) -> None:
            nonlocal used
            if not content.strip() or used >= max_chars:
                return
            header = f"\n\n{title}:\n"
            available = min(budget, max_chars - used - len(header))
            if available <= 0:
                return
            rendered = header + _clip(content, available)
            sections.append(rendered)
            used += len(rendered)

        structure = data.get("project_structure", [])
        if structure:
            add_section("Project structure", "\n".join(structure), 1400)

        conventions = data.get("coding_conventions", {})
        if conventions:
            convention_sections = [
                f"{path}:\n{content}"
                for path, content in conventions.items()
            ]
            add_section("Coding conventions", "\n\n".join(convention_sections), 1500)

        completed = data.get("completed_tasks", [])
        if completed:
            summaries = [
                f"- {item.get('request', 'Completed task')}: {item.get('result', '')} "
                f"(agents: {', '.join(item.get('agents', []))})"
                for item in completed
            ]
            add_section("Recent completed work", "\n".join(summaries), 1800)

        important = data.get("important_files", {})
        if important:
            file_sections = [
                f"{path}:\n{content}"
                for path, content in list(important.items())[:6]
            ]
            add_section("Important project files", "\n\n".join(file_sections), 1800)

        return "".join(sections)

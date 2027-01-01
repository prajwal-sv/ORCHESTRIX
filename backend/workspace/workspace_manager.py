
import hashlib
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

from backend.workspace.file_state import (
    FileChange,
    FileStatus
)
from backend.workspace.change_validator import ChangeValidator


class WorkspaceManager:
    """
    Controls all ORCHESTRIX workspace file operations.

    Agents propose changes.
    WorkspaceManager validates and applies approved changes.
    """

    MAX_PROPOSALS = 100
    MAX_PROPOSAL_STORAGE_BYTES = 24 * 1024 * 1024
    MAX_STORAGE_FILE_BYTES = 64 * 1024 * 1024

    def __init__(self, workspace_root: str):
        self.workspace_root = Path(workspace_root).resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)

        self.validator = ChangeValidator(
            str(self.workspace_root)
        )

        self._changes: dict[str, FileChange] = {}
        self._storage_path = self.workspace_root / ".orchestrix" / "workspace_proposals.json"
        self._validate_storage_location()
        self._load_changes()

    def _validate_storage_location(self) -> None:
        storage_dir = self._storage_path.parent
        if storage_dir.is_symlink() or self._storage_path.is_symlink():
            raise PermissionError("Proposal storage cannot use symbolic links.")
        try:
            storage_dir.resolve().relative_to(self.workspace_root)
        except ValueError as error:
            raise PermissionError("Proposal storage must remain inside the workspace.") from error

    def _load_changes(self) -> None:
        try:
            if self._storage_path.stat().st_size > self.MAX_STORAGE_FILE_BYTES:
                return
            payload = json.loads(self._storage_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("changes", []), list):
                return
            for item in payload.get("changes", [])[: self.MAX_PROPOSALS]:
                try:
                    change = FileChange(
                        change_id=str(item["change_id"]),
                        file_path=str(item["file_path"]),
                        original_hash=item.get("original_hash"),
                        proposed_content=str(item["proposed_content"]),
                        status=FileStatus(item["status"]),
                        description=str(item.get("description", "")),
                        created_at=datetime.fromisoformat(item["created_at"]),
                        updated_at=datetime.fromisoformat(item["updated_at"]),
                        error=item.get("error"),
                        history=list(item.get("history", [])),
                    )
                    self.validator.validate_change(change.file_path, change.proposed_content)
                    self._changes[change.change_id] = change
                except (KeyError, TypeError, ValueError, PermissionError):
                    continue
        except (OSError, json.JSONDecodeError, AttributeError):
            return

    def _save_changes(self) -> None:
        self._validate_storage_location()
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            os.chmod(self._storage_path.parent, 0o700)
        payload = {
            "version": 1,
            "changes": [
                {
                    "change_id": c.change_id,
                    "file_path": c.file_path,
                    "original_hash": c.original_hash,
                    "proposed_content": c.proposed_content,
                    "status": c.status.value,
                    "description": c.description,
                    "created_at": c.created_at.isoformat(),
                    "updated_at": c.updated_at.isoformat(),
                    "error": c.error,
                    "history": c.history,
                }
                for c in self._changes.values()
            ],
        }
        serialized = json.dumps(payload, ensure_ascii=False, indent=2)
        if len(serialized.encode("utf-8")) > self.MAX_STORAGE_FILE_BYTES:
            raise ValueError("Proposal history exceeds the maximum storage file size.")
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self._storage_path.parent,
                delete=False, suffix=".tmp",
            ) as temp_file:
                temp_file.write(serialized)
                temp_path = Path(temp_file.name)
            os.replace(temp_path, self._storage_path)
            if os.name != "nt":
                os.chmod(self._storage_path, 0o600)
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()

    @staticmethod
    def _hash_content(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()

    def read_file(self, file_path: str) -> dict:
        path = self.validator.validate_path(file_path)

        if not path.exists():
            return {
                "path": str(path.relative_to(self.workspace_root)),
                "exists": False,
                "content": None,
                "hash": None
            }

        if not path.is_file():
            raise ValueError("Selected path is not a file.")

        if path.stat().st_size > self.validator.MAX_FILE_SIZE:
            raise ValueError("File exceeds the 2 MB size limit.")

        content = path.read_bytes()

        try:
            decoded_content = content.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("File is not valid UTF-8 text.")

        return {
            "path": str(path.relative_to(self.workspace_root)),
            "exists": True,
            "content": decoded_content,
            "hash": self._hash_content(content)
        }

    def propose_change(
        self,
        file_path: str,
        proposed_content: str,
        description: str = ""
    ) -> FileChange:

        path = self.validator.validate_change(
            file_path,
            proposed_content
        )

        if len(self._changes) >= self.MAX_PROPOSALS:
            raise ValueError("Proposal history is full; archive old workspace proposals first.")
        current_storage_size = sum(
            len(change.proposed_content.encode("utf-8")) for change in self._changes.values()
        )
        if current_storage_size + len(proposed_content.encode("utf-8")) > self.MAX_PROPOSAL_STORAGE_BYTES:
            raise ValueError("Proposal storage reached its workspace size limit.")

        current = self.read_file(str(path))

        change = FileChange.create(
            file_path=str(path.relative_to(self.workspace_root)),
            original_hash=current["hash"],
            proposed_content=proposed_content,
            description=description
        )

        self._changes[change.change_id] = change
        self._save_changes()

        return change

    def get_change(self, change_id: str) -> Optional[FileChange]:
        return self._changes.get(change_id)

    def get_all_changes(self) -> list[FileChange]:
        return list(self._changes.values())

    def approve_change(self, change_id: str) -> FileChange:
        change = self._get_change(change_id)

        if change.status != FileStatus.PENDING_APPROVAL:
            raise ValueError("Change is not awaiting approval.")

        change.update_status(FileStatus.APPROVED)
        self._save_changes()

        return change

    def reject_change(self, change_id: str) -> FileChange:
        change = self._get_change(change_id)

        if change.status != FileStatus.PENDING_APPROVAL:
            raise ValueError("Change cannot be rejected in its current state.")

        change.update_status(FileStatus.REJECTED)
        self._save_changes()

        return change

    def apply_change(self, change_id: str) -> FileChange:
        change = self._get_change(change_id)

        if change.status != FileStatus.APPROVED:
            raise ValueError("Change must be approved before applying.")

        try:
            path = self.validator.validate_change(
                change.file_path,
                change.proposed_content
            )

            # Check whether the original file has changed.
            if path.exists():
                current_hash = self._hash_content(path.read_bytes())
            else:
                current_hash = None

            if current_hash != change.original_hash:
                change.update_status(FileStatus.CONFLICT)
                self._save_changes()
                raise RuntimeError(
                    "File changed after the proposal was created. "
                    "Read it again and create a new proposal."
                )

            path.parent.mkdir(parents=True, exist_ok=True)

            # Write to a temporary file, then replace the target.
            temp_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=path.parent,
                    delete=False
                ) as temp_file:
                    temp_file.write(change.proposed_content)
                    temp_path = Path(temp_file.name)

                os.replace(temp_path, path)

            finally:
                if temp_path is not None and temp_path.exists():
                    temp_path.unlink()

            change.update_status(FileStatus.APPLIED)
            self._save_changes()

            return change

        except RuntimeError:
            raise

        except Exception as error:
            change.update_status(
                FileStatus.FAILED,
                str(error)
            )
            self._save_changes()
            raise

    def _get_change(self, change_id: str) -> FileChange:
        change = self.get_change(change_id)

        if change is None:
            raise ValueError(
                f"Change '{change_id}' was not found."
            )

        return change


import hashlib
import os
import tempfile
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

    def __init__(self, workspace_root: str):
        self.workspace_root = Path(workspace_root).resolve()
        self.workspace_root.mkdir(parents=True, exist_ok=True)

        self.validator = ChangeValidator(
            str(self.workspace_root)
        )

        self._changes: dict[str, FileChange] = {}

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

        current = self.read_file(str(path))

        change = FileChange.create(
            file_path=str(path.relative_to(self.workspace_root)),
            original_hash=current["hash"],
            proposed_content=proposed_content,
            description=description
        )

        self._changes[change.change_id] = change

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

        return change

    def reject_change(self, change_id: str) -> FileChange:
        change = self._get_change(change_id)

        if change.status != FileStatus.PENDING_APPROVAL:
            raise ValueError("Change cannot be rejected in its current state.")

        change.update_status(FileStatus.REJECTED)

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

            return change

        except RuntimeError:
            raise

        except Exception as error:
            change.update_status(
                FileStatus.FAILED,
                str(error)
            )
            raise

    def _get_change(self, change_id: str) -> FileChange:
        change = self.get_change(change_id)

        if change is None:
            raise ValueError(
                f"Change '{change_id}' was not found."
            )

        return change

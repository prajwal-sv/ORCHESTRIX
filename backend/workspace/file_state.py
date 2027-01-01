
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4


class FileStatus(str, Enum):
    UNCHANGED = "unchanged"
    PROPOSED = "proposed"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    APPLIED = "applied"
    REJECTED = "rejected"
    CONFLICT = "conflict"
    FAILED = "failed"


@dataclass
class FileChange:
    change_id: str
    file_path: str
    original_hash: Optional[str]
    proposed_content: str
    status: FileStatus = FileStatus.PENDING_APPROVAL
    description: str = ""
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    error: Optional[str] = None
    history: list[dict[str, str]] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        file_path: str,
        original_hash: Optional[str],
        proposed_content: str,
        description: str = ""
    ):
        return cls(
            change_id=str(uuid4()),
            file_path=file_path,
            original_hash=original_hash,
            proposed_content=proposed_content,
            description=description
        )

    def update_status(
        self,
        status: FileStatus,
        error: Optional[str] = None
    ):
        self.status = status
        self.error = error
        self.updated_at = datetime.now(timezone.utc)
        self.history.append({
            "status": status.value,
            "at": self.updated_at.isoformat(),
            "error": error or "",
        })

import os
import tempfile
from pathlib import Path

import pytest

from backend.workspace.change_validator import ChangeValidator
from backend.workspace.workspace_manager import WorkspaceManager


def test_blocks_traversal_and_absolute_paths_outside_workspace():
    with tempfile.TemporaryDirectory() as workspace, tempfile.TemporaryDirectory() as outside:
        validator = ChangeValidator(workspace)

        with pytest.raises(PermissionError, match="outside the workspace"):
            validator.validate_path("../outside.txt")
        with pytest.raises(PermissionError, match="outside the workspace"):
            validator.validate_path(str(Path(outside) / "secret.txt"))
        with pytest.raises(PermissionError, match="outside the workspace"):
            validator.validate_path("..\\outside-secret.txt")


@pytest.mark.parametrize("relative_path", ["src/file.py:secret", "NUL.txt", "folder./file.py"])
def test_blocks_windows_special_path_forms(relative_path):
    with tempfile.TemporaryDirectory() as workspace:
        validator = ChangeValidator(workspace)
        with pytest.raises((PermissionError, ValueError)):
            validator.validate_path(relative_path)


@pytest.mark.parametrize(
    "relative_path",
    [
        ".GIT/config",
        "node_modules/package/file.js",
        ".orchestrix/project_memory.json",
        ".ENV.production",
        "credentials.json",
        "keys/server.PEM",
        "keys/private.key",
    ],
)
def test_blocks_protected_workspace_paths(relative_path):
    with tempfile.TemporaryDirectory() as workspace:
        validator = ChangeValidator(workspace)
        with pytest.raises(PermissionError):
            validator.validate_path(relative_path)


def test_blocks_symlink_that_resolves_outside_workspace():
    with tempfile.TemporaryDirectory() as workspace, tempfile.TemporaryDirectory() as outside:
        link = Path(workspace) / "external"
        try:
            os.symlink(outside, link, target_is_directory=True)
        except (OSError, NotImplementedError):
            pytest.skip("Symlink creation is unavailable in this environment.")

        validator = ChangeValidator(workspace)
        with pytest.raises(PermissionError, match="outside the workspace"):
            validator.validate_path("external/secret.txt")


@pytest.mark.parametrize("content", ["bad\x00text", "x" * (2 * 1024 * 1024 + 1)])
def test_rejects_invalid_or_oversized_proposed_content(content):
    with tempfile.TemporaryDirectory() as workspace:
        manager = WorkspaceManager(workspace)
        with pytest.raises(ValueError):
            manager.propose_change("src/new_file.txt", content)
        assert manager.get_all_changes() == []


def test_proposal_must_be_approved_before_application():
    with tempfile.TemporaryDirectory() as workspace:
        manager = WorkspaceManager(workspace)
        change = manager.propose_change("src/new_file.txt", "safe content")

        with pytest.raises(ValueError, match="approved"):
            manager.apply_change(change.change_id)
        assert not (Path(workspace) / "src" / "new_file.txt").exists()

        manager.approve_change(change.change_id)
        manager.apply_change(change.change_id)
        assert (Path(workspace) / "src" / "new_file.txt").read_text(encoding="utf-8") == "safe content"


def test_proposals_and_status_history_survive_restart():
    with tempfile.TemporaryDirectory() as workspace:
        manager = WorkspaceManager(workspace)
        change = manager.propose_change("src/fix.py", "print('fixed')", "repair")
        manager.approve_change(change.change_id)

        restored = WorkspaceManager(workspace)
        recovered = restored.get_change(change.change_id)
        assert recovered is not None
        assert recovered.status.value == "approved"
        assert [event["status"] for event in recovered.history] == ["approved"]

        restored.apply_change(change.change_id)
        after_apply = WorkspaceManager(workspace).get_change(change.change_id)
        assert after_apply is not None
        assert after_apply.status.value == "applied"
        assert [event["status"] for event in after_apply.history] == ["approved", "applied"]


def test_rejected_proposal_and_history_survive_restart():
    with tempfile.TemporaryDirectory() as workspace:
        manager = WorkspaceManager(workspace)
        change = manager.propose_change("src/rejected.py", "safe", "test rejection")
        manager.reject_change(change.change_id)

        restored = WorkspaceManager(workspace).get_change(change.change_id)
        assert restored is not None
        assert restored.status.value == "rejected"
        assert [event["status"] for event in restored.history] == ["rejected"]


def test_corrupt_proposal_storage_recovers_as_empty():
    with tempfile.TemporaryDirectory() as workspace:
        storage = Path(workspace) / ".orchestrix" / "workspace_proposals.json"
        storage.parent.mkdir(parents=True)
        storage.write_text("{not json", encoding="utf-8")
        assert WorkspaceManager(workspace).get_all_changes() == []


def test_proposal_storage_permissions_are_private_on_posix():
    if os.name == "nt":
        pytest.skip("Windows uses inherited directory ACLs instead of POSIX mode bits.")
    with tempfile.TemporaryDirectory() as workspace:
        manager = WorkspaceManager(workspace)
        manager.propose_change("src/private.py", "value = 1\n")
        storage = Path(workspace) / ".orchestrix" / "workspace_proposals.json"
        assert storage.stat().st_mode & 0o777 == 0o600
        assert storage.parent.stat().st_mode & 0o777 == 0o700


def test_proposal_storage_has_a_total_size_limit(monkeypatch):
    with tempfile.TemporaryDirectory() as workspace:
        manager = WorkspaceManager(workspace)
        monkeypatch.setattr(manager, "MAX_PROPOSAL_STORAGE_BYTES", 4)
        manager.propose_change("src/a.py", "1234")
        with pytest.raises(ValueError, match="workspace size limit"):
            manager.propose_change("src/b.py", "x")


def test_proposal_storage_rejects_symlinked_internal_directory():
    if os.name == "nt":
        pytest.skip("Symlink creation is unavailable or restricted on Windows.")
    with tempfile.TemporaryDirectory() as workspace, tempfile.TemporaryDirectory() as outside:
        os.symlink(outside, Path(workspace) / ".orchestrix", target_is_directory=True)
        with pytest.raises(PermissionError, match="symbolic links"):
            WorkspaceManager(workspace)

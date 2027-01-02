
import tempfile
import unittest
from pathlib import Path

from backend.workspace.workspace_manager import WorkspaceManager
from backend.workspace.file_state import FileStatus
from backend.workspace.change_validator import ChangeValidator
from backend.core.context_manager import ContextManager


class TestORCHESTRIXCore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.workspace = WorkspaceManager(str(self.root))
        self.validator = ChangeValidator(str(self.root))
        self.context = ContextManager(max_context_chars=5000)

        (self.root / "example.py").write_text(
            "print('Hello')",
            encoding="utf-8"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    # FILE STATE + WORKSPACE MANAGER TESTS

    def test_file_reading(self):
        result = self.workspace.read_file("example.py")

        self.assertTrue(result["exists"])
        self.assertEqual(result["content"], "print('Hello')")

    def test_file_proposal(self):
        change = self.workspace.propose_change(
            "example.py",
            "print('Updated')"
        )

        self.assertEqual(
            change.status,
            FileStatus.PENDING_APPROVAL
        )

    def test_file_approval_and_application(self):
        change = self.workspace.propose_change(
            "example.py",
            "print('Updated')"
        )

        self.workspace.approve_change(change.change_id)
        self.workspace.apply_change(change.change_id)

        self.assertEqual(change.status, FileStatus.APPLIED)
        self.assertEqual(
            (self.root / "example.py").read_text(encoding="utf-8"),
            "print('Updated')"
        )

    def test_file_rejection(self):
        change = self.workspace.propose_change(
            "example.py",
            "print('Rejected')"
        )

        self.workspace.reject_change(change.change_id)

        self.assertEqual(change.status, FileStatus.REJECTED)
        self.assertEqual(
            (self.root / "example.py").read_text(encoding="utf-8"),
            "print('Hello')"
        )

    def test_file_conflict_detection(self):
        change = self.workspace.propose_change(
            "example.py",
            "print('New version')"
        )

        self.workspace.approve_change(change.change_id)

        (self.root / "example.py").write_text(
            "print('External change')",
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):
            self.workspace.apply_change(change.change_id)

        self.assertEqual(change.status, FileStatus.CONFLICT)

    # CHANGE VALIDATOR TESTS

    def test_path_validation(self):
        result = self.validator.validate_path("example.py")
        self.assertEqual(result, self.root.resolve() / "example.py")

    def test_block_external_path(self):
        with self.assertRaises(PermissionError):
            self.validator.validate_path("../outside.py")

    def test_block_sensitive_file(self):
        with self.assertRaises(PermissionError):
            self.validator.validate_path(".env")

    def test_block_binary_content(self):
        with self.assertRaises(ValueError):
            self.validator.validate_content("Hello\x00World")

    def test_file_size_limit(self):
        with self.assertRaises(ValueError):
            self.validator.validate_content("A" * (2 * 1024 * 1024 + 1))

    # CONTEXT MANAGER TESTS

    def test_context_generation(self):
        result = self.context.build_context(
            task="Create a login API",
            agent_instructions="You are a backend developer.",
            project_memory="Project uses FastAPI.",
            task_memory="Authentication is required.",
            relevant_files="main.py contains the API entry point."
        )

        self.assertIn("Create a login API", result)
        self.assertIn("FastAPI", result)
        self.assertIn("main.py", result)

    def test_context_size_limit(self):
        with self.assertRaises(ValueError):
            self.context.build_context(
                task="Build an API",
                agent_instructions="A" * 6000
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)

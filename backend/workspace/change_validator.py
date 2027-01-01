
from pathlib import Path


class ChangeValidator:
    """
    Validates proposed workspace file changes.
    """

    MAX_FILE_SIZE = 2 * 1024 * 1024  # 2 MB

    BLOCKED_PARTS = {
        ".git",
        ".orchestrix",
        ".vscode-test",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
    }

    BLOCKED_FILES = {
        ".env",
        ".env.local",
        ".env.production",
        "id_rsa",
        "id_ed25519",
        "credentials.json",
    }

    def __init__(self, workspace_root: str):
        self.workspace_root = Path(workspace_root).resolve()

    def validate_path(self, file_path: str) -> Path:
        if not isinstance(file_path, str) or not file_path.strip():
            raise ValueError("File path cannot be empty.")

        if "\x00" in file_path:
            raise ValueError("File path contains an invalid null character.")

        # Treat both separators consistently on Windows and POSIX so persisted
        # proposals cannot become traversals when moved between platforms.
        candidate = Path(file_path.replace("\\", "/"))

        if candidate.is_absolute():
            resolved = candidate.resolve()
        else:
            resolved = (self.workspace_root / candidate).resolve()

        try:
            resolved.relative_to(self.workspace_root)
        except ValueError:
            raise PermissionError(
                "File access outside the workspace is not allowed."
            )

        if any(part.casefold() in self.BLOCKED_PARTS for part in resolved.parts):
            raise PermissionError("Access to this directory is blocked.")

        relative_parts = resolved.relative_to(self.workspace_root).parts
        windows_devices = {"con", "prn", "aux", "nul"} | {
            f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
        }
        for part in relative_parts:
            if ":" in part:
                raise PermissionError("Alternate data stream paths are blocked.")
            if part.endswith((" ", ".")):
                raise ValueError("File path components cannot end with a space or period.")
            if part.split(".", maxsplit=1)[0].casefold() in windows_devices:
                raise PermissionError("Reserved device paths are blocked.")

        filename = resolved.name.casefold()
        if (
            filename in self.BLOCKED_FILES
            or filename.startswith(".env.")
            or resolved.suffix.casefold() in {".pem", ".key", ".p12", ".pfx"}
        ):
            raise PermissionError("Modification of this file is blocked.")

        if resolved.exists() and resolved.is_dir():
            raise ValueError("The selected path is a directory.")

        return resolved

    def validate_content(self, content: str) -> bool:
        if not isinstance(content, str):
            raise TypeError("File content must be a string.")

        if "\x00" in content:
            raise ValueError("Binary content is not allowed.")

        if len(content.encode("utf-8")) > self.MAX_FILE_SIZE:
            raise ValueError("File exceeds the 2 MB size limit.")

        return True

    def validate_change(
        self,
        file_path: str,
        content: str
    ) -> Path:
        resolved_path = self.validate_path(file_path)
        self.validate_content(content)

        return resolved_path

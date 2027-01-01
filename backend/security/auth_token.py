"""Per-user bearer token storage for the local ORCHESTRIX API."""

from __future__ import annotations

import os
import secrets
from pathlib import Path


class AuthTokenStore:
    """Load or atomically create a private random token outside the repository."""

    def __init__(
        self,
        token_path: str | Path | None = None,
        repository_root: str | Path | None = None,
    ) -> None:
        self.repository_root = Path(repository_root or Path(__file__).resolve().parents[2]).resolve()
        self.path = Path(token_path or self.default_path()).expanduser().absolute()
        resolved_path = self.path.parent.resolve() / self.path.name
        try:
            resolved_path.relative_to(self.repository_root)
        except ValueError:
            pass
        else:
            raise ValueError("API token storage must be outside the repository.")

    @staticmethod
    def default_path() -> Path:
        configured = os.environ.get("ORCHESTRIX_AUTH_TOKEN_FILE")
        if configured:
            return Path(configured)
        if os.name == "nt":
            base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
            return base / "ORCHESTRIX" / "auth.token"
        config_home = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
        return config_home / "orchestrix" / "auth.token"

    def _read_existing(self) -> str:
        if self.path.is_symlink():
            raise PermissionError("API token file cannot be a symbolic link.")
        try:
            token = self.path.read_text(encoding="ascii").strip()
        except (OSError, UnicodeError) as error:
            raise RuntimeError("Could not read the ORCHESTRIX API token file.") from error
        if len(token) < 40 or any(char.isspace() for char in token):
            raise ValueError("The ORCHESTRIX API token file is invalid; remove it and restart the backend.")
        if os.name != "nt":
            os.chmod(self.path, 0o600)
        return token

    def load_or_create(self) -> str:
        parent = self.path.parent
        parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            parent.resolve().relative_to(self.repository_root)
        except ValueError:
            pass
        else:
            raise ValueError("API token storage must remain outside the repository.")
        if parent.is_symlink():
            raise PermissionError("API token directory cannot be a symbolic link.")
        if os.name != "nt":
            os.chmod(parent, 0o700)
        if self.path.exists():
            return self._read_existing()

        token = secrets.token_urlsafe(48)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        try:
            descriptor = os.open(self.path, flags, 0o600)
        except FileExistsError:
            return self._read_existing()
        try:
            with os.fdopen(descriptor, "w", encoding="ascii") as token_file:
                token_file.write(token + "\n")
                token_file.flush()
                os.fsync(token_file.fileno())
        except OSError as error:
            try:
                self.path.unlink(missing_ok=True)
            except OSError:
                pass
            raise RuntimeError("Could not securely store the ORCHESTRIX API token.") from error
        return token

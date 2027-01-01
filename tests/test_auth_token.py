import os

import pytest

from backend.security.auth_token import AuthTokenStore


def test_token_store_creates_persistent_random_token_outside_repository(tmp_path):
    repository = tmp_path / "repo"
    repository.mkdir()
    token_path = tmp_path / "user-config" / "ORCHESTRIX" / "auth.token"
    store = AuthTokenStore(token_path, repository)

    first = store.load_or_create()
    second = store.load_or_create()

    assert first == second
    assert len(first) >= 64
    assert token_path.read_text(encoding="ascii").strip() == first
    if os.name != "nt":
        assert token_path.stat().st_mode & 0o777 == 0o600


def test_token_store_rejects_repository_path(tmp_path):
    repository = tmp_path / "repo"
    repository.mkdir()
    with pytest.raises(ValueError, match="outside the repository"):
        AuthTokenStore(repository / "auth.token", repository)


def test_token_store_rejects_invalid_existing_token(tmp_path):
    token_path = tmp_path / "auth.token"
    token_path.write_text("short\n", encoding="ascii")
    with pytest.raises(ValueError, match="token file is invalid"):
        AuthTokenStore(token_path, tmp_path / "repo").load_or_create()

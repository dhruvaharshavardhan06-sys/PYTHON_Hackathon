"""Unit tests for user authentication, PBKDF2 hashing, and rate limiting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from weather_planner.auth import AuthError, AuthStore, hash_password, verify_password
from weather_planner.styling import build_auth_header_markup


def test_password_hashing_uses_unique_salts_and_verifies() -> None:
    s1, h1 = hash_password("Secret123!")
    s2, h2 = hash_password("Secret123!")
    assert s1 != s2
    assert h1 != h2
    assert verify_password("Secret123!", s1, h1) is True
    assert verify_password("WrongPass", s1, h1) is False


def test_register_authenticate_and_persist_tasks(tmp_path: Path) -> None:
    db = tmp_path / "users.json"
    store = AuthStore(db)

    acct = store.register_user(
        username="koushik_26",
        password="MyPassword99",
        confirm_password="MyPassword99",
        display_name="Koushik Reddy",
    )
    assert acct.username == "koushik_26"
    assert acct.display_name == "Koushik Reddy"

    # Stored file must never contain plaintext password
    raw = json.loads(db.read_text(encoding="utf-8"))
    assert "MyPassword99" not in json.dumps(raw)

    # Case-insensitive username lookup
    logged_in = store.authenticate("KOUSHIK_26", "MyPassword99")
    assert logged_in.username == "koushik_26"

    store.save_user_tasks("koushik_26", [{"id": "t1", "title": "Walk"}])
    assert store.load_user_tasks("koushik_26") == [{"id": "t1", "title": "Walk"}]


def test_registration_validation_and_duplicate_checks(tmp_path: Path) -> None:
    store = AuthStore(tmp_path / "users.json")
    with pytest.raises(AuthError):
        store.register_user("ab", "Pass123!", "Pass123!", "Short User")
    with pytest.raises(AuthError):
        store.register_user("valid_user", "123", "123", "Valid Name")
    with pytest.raises(AuthError):
        store.register_user("valid_user", "Pass123!", "Other123!", "Valid Name")

    store.register_user("valid_user", "Pass123!", "Pass123!", "Valid Name")
    with pytest.raises(AuthError):
        store.register_user("valid_user", "Pass123!", "Pass123!", "Duplicate")


def test_rate_limiting_locks_after_five_failures(tmp_path: Path) -> None:
    store = AuthStore(tmp_path / "users.json")
    store.register_user("alice", "GoodPass1!", "GoodPass1!", "Alice")
    rate_state: dict[str, object] = {"failures": 0, "locked_until": 0.0}

    for i in range(5):
        with pytest.raises(AuthError) as exc_info:
            store.authenticate("alice", "wrong", rate_state=rate_state, now=100.0 + i)
        assert exc_info.value.message_key == "auth_err_invalid_creds"

    with pytest.raises(AuthError) as locked_exc:
        store.authenticate("alice", "GoodPass1!", rate_state=rate_state, now=110.0)
    assert locked_exc.value.message_key == "auth_err_locked"

    # Succeeds once cooldown expires
    acct = store.authenticate("alice", "GoodPass1!", rate_state=rate_state, now=140.0)
    assert acct.username == "alice"


def test_auth_header_markup_escapes_xss() -> None:
    html_out = build_auth_header_markup(
        app_name="Weather Day Planner",
        title="<script>alert(1)</script>",
        subtitle='<img src=x onerror="x">',
    )
    assert "<script>" not in html_out
    assert "<img " not in html_out

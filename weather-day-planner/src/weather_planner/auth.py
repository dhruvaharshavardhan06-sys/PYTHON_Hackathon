"""Local user authentication and per-user preference storage with salted PBKDF2 hashing."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .i18n import t

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
PBKDF2_ITERATIONS = 260_000


class AuthError(Exception):
    """Raised when registration or authentication fails."""

    def __init__(self, message_key: str, **fmt_kwargs: Any) -> None:
        self.message_key = message_key
        self.fmt_kwargs = fmt_kwargs
        super().__init__(t("en", message_key, **fmt_kwargs))

    def localized(self, lang: str) -> str:
        """Return the error message formatted in the active UI language."""
        return t(lang, self.message_key, **self.fmt_kwargs)


@dataclass(frozen=True)
class UserAccount:
    """Authenticated user profile."""

    username: str
    display_name: str
    is_demo: bool = False


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Hash a password with a cryptographically random 16-byte salt using PBKDF2-SHA256."""
    actual_salt = salt if salt is not None else os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        actual_salt,
        PBKDF2_ITERATIONS,
    )
    return actual_salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, expected_hash_hex: str) -> bool:
    """Verify a password in constant time against stored salt and hash."""
    try:
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hash_hex)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return hmac.compare_digest(candidate, expected)


class AuthStore:
    """File-backed user store with salted password hashing and login rate limiting."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)

    def _load(self) -> dict[str, dict[str, Any]]:
        if not self.db_path.is_file():
            return {}
        try:
            raw = json.loads(self.db_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        users = raw.get("users") if isinstance(raw, dict) else None
        return users if isinstance(users, dict) else {}

    def _save(self, users: dict[str, dict[str, Any]]) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.db_path.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps({"users": users}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp_path.replace(self.db_path)

    def register_user(
        self,
        username: str,
        password: str,
        confirm_password: str,
        display_name: str,
    ) -> UserAccount:
        """Validate inputs, hash password, and persist a new user account."""
        cleaned_user = username.strip()
        cleaned_name = display_name.strip()

        if not cleaned_name or len(cleaned_name) > 60:
            raise AuthError("auth_err_name_empty")
        if not USERNAME_RE.fullmatch(cleaned_user):
            raise AuthError("auth_err_username_rules")
        if len(password) < 6 or len(password) > 128:
            raise AuthError("auth_err_pw_len")
        if password != confirm_password:
            raise AuthError("auth_err_pw_mismatch")

        key = cleaned_user.lower()
        users = self._load()
        if key in users:
            raise AuthError("auth_err_user_exists")

        salt_hex, hash_hex = hash_password(password)
        users[key] = {
            "username": cleaned_user,
            "display_name": cleaned_name,
            "salt": salt_hex,
            "password_hash": hash_hex,
            "tasks": [],
        }
        self._save(users)
        return UserAccount(username=cleaned_user, display_name=cleaned_name, is_demo=False)

    def authenticate(
        self,
        username: str,
        password: str,
        rate_state: dict[str, Any] | None = None,
        now: float | None = None,
    ) -> UserAccount:
        """Authenticate username and password with optional session brute-force cooldown."""
        current_ts = time.monotonic() if now is None else now
        if rate_state is not None:
            locked_until = float(rate_state.get("locked_until", 0.0))
            if current_ts < locked_until:
                remaining = max(1, int(locked_until - current_ts))
                raise AuthError("auth_err_locked", secs=remaining)

        cleaned_user = username.strip()
        if not cleaned_user or not password or len(password) > 128:
            self._record_failure(rate_state, current_ts)
            raise AuthError("auth_err_invalid_creds")

        users = self._load()
        record = users.get(cleaned_user.lower())
        if not record or not verify_password(
            password,
            str(record.get("salt", "")),
            str(record.get("password_hash", "")),
        ):
            self._record_failure(rate_state, current_ts)
            raise AuthError("auth_err_invalid_creds")

        if rate_state is not None:
            rate_state["failures"] = 0
            rate_state["locked_until"] = 0.0

        return UserAccount(
            username=str(record["username"]),
            display_name=str(record["display_name"]),
            is_demo=False,
        )

    def load_user_tasks(self, username: str) -> list[dict[str, Any]] | None:
        """Return saved task list for a registered user, or None if not set."""
        users = self._load()
        record = users.get(username.strip().lower())
        if not record:
            return None
        tasks = record.get("tasks")
        if isinstance(tasks, list) and tasks:
            return tasks
        return None

    def save_user_tasks(self, username: str, tasks: list[dict[str, Any]]) -> None:
        """Persist non-sensitive task list for a registered user."""
        key = username.strip().lower()
        users = self._load()
        if key not in users:
            return
        users[key]["tasks"] = tasks
        self._save(users)

    @staticmethod
    def _record_failure(rate_state: dict[str, Any] | None, current_ts: float) -> None:
        if rate_state is None:
            return
        failures = int(rate_state.get("failures", 0)) + 1
        rate_state["failures"] = failures
        if failures >= 5:
            rate_state["locked_until"] = current_ts + 30.0
            rate_state["failures"] = 0

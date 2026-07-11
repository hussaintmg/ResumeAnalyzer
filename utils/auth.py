from __future__ import annotations

import hashlib
import json
import secrets
from pathlib import Path
from typing import Any

import streamlit as st


USERS_PATH = Path("data/users.json")


def require_login() -> bool:
    """Signup/login flow backed by a small local JSON user store."""
    if st.session_state.get("authenticated"):
        with st.sidebar:
            st.caption(f"Logged in as {st.session_state.get('username', 'HR User')}")
            if st.button("Logout", use_container_width=True):
                st.session_state.pop("authenticated", None)
                st.session_state.pop("username", None)
                st.rerun()
        return True

    st.title("HR Account")
    st.caption("Login or create a new HR account.")

    login_tab, signup_tab = st.tabs(["Login", "Signup"])
    with login_tab:
        _render_login()
    with signup_tab:
        _render_signup()

    return False


def _render_login() -> None:
    with st.form("login_form"):
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        submitted = st.form_submit_button("Login", type="primary")

    if not submitted:
        return

    user = _find_user(username)
    if not user or not _verify_password(password, user.get("salt", ""), user.get("password_hash", "")):
        st.error("Invalid username or password.")
        return

    st.session_state["authenticated"] = True
    st.session_state["username"] = user["username"]
    st.rerun()


def _render_signup() -> None:
    with st.form("signup_form"):
        username = st.text_input("Username", key="signup_username")
        email = st.text_input("Email", key="signup_email")
        password = st.text_input("Password", type="password", key="signup_password")
        submitted = st.form_submit_button("Create Account", type="primary")

    if not submitted:
        return

    username = username.strip()
    email = email.strip().lower()
    if not username or not email or not password:
        st.error("Username, email, and password are required.")
        return
    if "@" not in email or "." not in email:
        st.error("Please enter a valid email address.")
        return
    if len(password) < 6:
        st.error("Password must be at least 6 characters.")
        return

    users = _load_users()
    if any(user["username"].lower() == username.lower() for user in users):
        st.error("This username already exists.")
        return
    if any(user["email"].lower() == email for user in users):
        st.error("This email is already registered.")
        return

    salt = secrets.token_hex(16)
    users.append(
        {
            "username": username,
            "email": email,
            "salt": salt,
            "password_hash": _hash_password(password, salt),
        }
    )
    _save_users(users)
    st.success("Account created. You can login now.")


def _load_users() -> list[dict[str, Any]]:
    if not USERS_PATH.exists():
        return []
    try:
        return json.loads(USERS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def _save_users(users: list[dict[str, Any]]) -> None:
    USERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    USERS_PATH.write_text(json.dumps(users, indent=2), encoding="utf-8")


def _find_user(username: str) -> dict[str, Any] | None:
    username = username.strip().lower()
    for user in _load_users():
        if user.get("username", "").lower() == username:
            return user
    return None


def _hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()


def _verify_password(password: str, salt: str, expected_hash: str) -> bool:
    actual_hash = _hash_password(password, salt)
    return secrets.compare_digest(actual_hash, expected_hash)

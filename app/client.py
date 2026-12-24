"""Server-side calls from Streamlit to the FastAPI service.

The API address comes only from configuration. The session token stays in
Streamlit's server-side session state and is never rendered.
"""
from __future__ import annotations

import os

import requests
import streamlit as st

API = os.getenv("SEHATSAATHI_API_URL", "http://localhost:8000").rstrip("/")
SYNTHETIC_ONLY = os.getenv("SEHATSAATHI_SYNTHETIC_ONLY", "false").casefold() in {"1", "true", "yes"}
KEPT_ON_SIGN_OUT = {"language"}


class ApiError(Exception):
    """A failed call, reduced to a translation key. Raw server text is never shown."""

    def __init__(self, key: str, status: int = 0):
        super().__init__(key)
        self.key = key
        self.status = status


def clear_session(notice: str | None = None) -> None:
    """Schedule account state cleanup before the next run draws widgets."""
    st.session_state["_clear_user_state_next_run"] = True
    st.session_state["auth_token"] = ""
    st.session_state["auth_username"] = ""
    if notice:
        st.session_state["flash"] = ("warning", notice)


def prepare_session() -> None:
    """Clear stale widget and account state before Streamlit instantiates widgets."""
    if not st.session_state.pop("_clear_user_state_next_run", False):
        return
    keep = KEPT_ON_SIGN_OUT | {"auth_token", "auth_username", "flash"}
    for key in list(st.session_state.keys()):
        if key not in keep:
            del st.session_state[key]


def _error_key(status: int) -> str:
    return {
        401: "err_credentials", 403: "err_restricted", 404: "err_missing", 409: "err_taken",
        413: "err_too_large", 415: "err_type", 422: "err_unreadable", 429: "err_rate",
    }.get(status, "err_server")


def call(method: str, path: str, *, timeout: int = 30, **kwargs) -> requests.Response:
    token = st.session_state.get("auth_token", "")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = requests.request(method, f"{API}{path}", headers=headers, timeout=timeout, **kwargs)
    except requests.RequestException as exc:
        raise ApiError("err_offline") from exc
    if response.status_code == 401 and token:
        clear_session("err_expired")
        st.rerun()
    if not response.ok:
        if response.status_code == 409:
            try:
                if response.json().get("detail") == "Use a separate account for bundled examples and your own documents.":
                    raise ApiError("err_workspace_mode", 409)
            except ValueError:
                pass
        raise ApiError(_error_key(response.status_code), response.status_code)
    return response


def get_json(path: str, **kwargs):
    return call("GET", path, **kwargs).json()


def sign_in(action: str, username: str, password: str) -> None:
    session = call("POST", f"/api/auth/{action}", json={"username": username, "password": password}, timeout=15).json()
    # Defer cleanup: this function runs after the auth form widgets are instantiated.
    st.session_state["_clear_user_state_next_run"] = True
    st.session_state["auth_token"] = session["access_token"]
    st.session_state["auth_username"] = session["username"]


def sign_out() -> None:
    try:
        call("POST", "/api/auth/logout", timeout=5)
    except ApiError:
        pass  # The local session is cleared regardless; the server token expires within 12 hours.
    clear_session("signed_out")

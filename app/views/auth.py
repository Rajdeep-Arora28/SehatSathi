"""Welcome screen with sign-in and account creation."""
from __future__ import annotations

import re

import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json, sign_in
from app.views.common import esc, html, show_error, stretch, t
from app.views.design import local
from app.visuals import banner, icon

USERNAME = re.compile(r"^[a-zA-Z0-9_.-]{3,40}$")


def _form(action: str) -> None:
    with st.form(f"auth_{action}"):
        username = st.text_input(t("username"), key=f"auth_{action}_username", max_chars=40,
                                 autocomplete="username", help=t("username_help"))
        password = st.text_input(t("password"), key=f"auth_{action}_password", type="password", max_chars=200,
                                 autocomplete="current-password" if action == "login" else "new-password",
                                 help=t("password_help"))
        submitted = st.form_submit_button(t("sign_in" if action == "login" else "create_account"),
                                          type="primary", **stretch())
    if not submitted:
        return
    if not USERNAME.match(username):
        st.error(t("err_username"))
    elif len(password) < 10:
        st.error(t("err_password"))
    else:
        try:
            with st.spinner(t("loading")):
                sign_in(action, username, password)
        except ApiError as error:
            show_error(error)
        else:
            st.rerun()


def render() -> None:
    # The key lets the stylesheet put the form first on narrow screens.
    with st.container(key="welcome"):
        left, right = st.columns([1.15, 0.85], gap="large")
        with left:
            html(banner(local("Welcome to SehatSathi", "SehatSathi में आपका स्वागत है"),
                        t("welcome_title"), t("welcome_lead"), welcome=True))
            items = "".join(
                f"<li><em>{number}</em><b>{esc(t(f'how_{number}_title'))}</b><span>{esc(t(f'how_{number}_detail'))}</span></li>"
                for number in (1, 2, 3))
            html(f'<ol class="ss-steps">{items}</ol>')
            st.caption(t("limits_short"))
        with right:
            with st.container(border=True, key="auth_card"):
                html(f'<div class="ss-page-icon">{icon("shield")}</div>')
                st.subheader(t("start_here"))
                st.caption(t("start_hint"))
                sign_in_tab, create_tab = st.tabs([t("sign_in"), t("create_account")])
                with sign_in_tab:
                    _form("login")
                with create_tab:
                    if SYNTHETIC_ONLY:
                        st.caption(t("username_public_hint"))
                    _form("register")
    if not SYNTHETIC_ONLY:
        try:
            recovery = get_json("/api/account/recovery-config")["available"]
        except ApiError:
            recovery = False
        if recovery:
            with st.expander(t("reset_password")):
                with st.form("request_reset"):
                    username = st.text_input(t("username"), max_chars=40)
                    if st.form_submit_button(t("reset_request")):
                        try:
                            call("POST", "/api/account/password/reset-request", json={"username": username})
                        except ApiError as error:
                            show_error(error)
                        else:
                            st.info(t("reset_sent"))
                with st.form("reset_password"):
                    code = st.text_input(t("code"), type="password")
                    password = st.text_input(t("new_password"), type="password", autocomplete="new-password")
                    if st.form_submit_button(t("reset_password")):
                        try:
                            call("POST", "/api/account/password/reset", json={"code": code, "password": password})
                        except ApiError as error:
                            show_error(error)
                        else:
                            st.success(t("password_changed"))

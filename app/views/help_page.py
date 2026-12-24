"""What the product can and cannot do, plus account actions."""
from __future__ import annotations

import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, clear_session, sign_out
from app.views.common import show_error, t
from app.views.design import page_heading


def render() -> None:
    page_heading(t("nav_help"), "help")
    does, does_not = st.columns(2, gap="large")
    with does:
        st.subheader(t("can_title"))
        st.markdown("\n".join(f"- {t(f'can_{n}')}" for n in range(1, 5)))
    with does_not:
        st.subheader(t("cannot_title"))
        st.markdown("\n".join(f"- {t(f'cannot_{n}')}" for n in range(1, 5)))

    st.subheader(t("your_data"))
    st.write(t("data_public" if SYNTHETIC_ONLY else "data_local"))

    st.subheader(t("account"))
    st.caption(t("signed_in_as", name=st.session_state["auth_username"]))
    if st.button(t("sign_out"), key="help_sign_out"):
        sign_out()
        st.rerun()

    with st.expander(t("delete_account_title")):
        st.write(t("delete_account_warning"))
        confirmation = st.text_input(t("type_delete"), key="delete_account_confirmation")
        if st.button(t("delete_account")):
            if confirmation != "DELETE":
                st.error(t("err_type_delete"))
                return
            try:
                call("DELETE", "/api/account")
            except ApiError as error:
                show_error(error)
                return
            clear_session("account_deleted")
            st.rerun()

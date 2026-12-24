"""Account settings, family members and in-app reminders."""
import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, clear_session, get_json
from app.views.common import flash, show_error, t
from app.views.design import page_heading

RELATIONS = ("self", "spouse", "child", "parent", "other")


def submit(method, path, payload=None):
    try:
        call(method, path, **({"json": payload} if payload is not None else {}))
    except ApiError as error:
        show_error(error)
        return False
    flash("success", "saved")
    st.rerun()


def render():
    page_heading(t("nav_settings"), "settings")
    try:
        profile = get_json("/api/account/profile")
        reminders = get_json("/api/account/notifications")
    except ApiError as error:
        show_error(error)
        return
    if not SYNTHETIC_ONLY:
        st.subheader(t("profile"))
        with st.form("profile"):
            name = st.text_input(t("display_name"), value=profile["display_name"], max_chars=80)
            email = st.text_input(t("email"), value=profile["email"], disabled=not profile["email_available"], max_chars=254)
            if st.form_submit_button(t("save")):
                submit("PUT", "/api/account/profile", {"display_name": name, "email": email})
        if profile["email_available"] and profile["email"]:
            st.caption(t("email_verified" if profile["email_verified"] else "email_unverified"))
            if not profile["email_verified"]:
                if st.button(t("send_code")):
                    submit("POST", "/api/account/email/request")
                with st.form("verify_email"):
                    code = st.text_input(t("code"), type="password")
                    if st.form_submit_button(t("verify_code")):
                        submit("POST", "/api/account/email/verify", {"code": code})
        elif not profile["email_available"]:
            st.caption(t("email_unavailable"))
        st.subheader(t("family"))
        for member in profile["family"]:
            mid = member["id"]
            with st.expander(member["name"]):
                with st.form(f"family_{mid}"):
                    name = st.text_input(t("member_name"), value=member["name"], max_chars=80)
                    relation = st.selectbox(t("relationship"), RELATIONS, index=RELATIONS.index(member["relationship"]), format_func=t)
                    if st.form_submit_button(t("save")):
                        submit("PUT", f"/api/account/family/{mid}", {"name": name, "relationship": relation})
                if st.button(t("remove"), key=f"remove_{mid}"):
                    submit("DELETE", f"/api/account/family/{mid}")
        with st.form("new_family"):
            name = st.text_input(t("member_name"), max_chars=80)
            relation = st.selectbox(t("relationship"), RELATIONS, format_func=t)
            if st.form_submit_button(t("add_member")):
                submit("POST", "/api/account/family", {"name": name, "relationship": relation})
    with st.expander(t("password_change")):
        with st.form("change_password"):
            current = st.text_input(t("current_password"), type="password", autocomplete="current-password")
            password = st.text_input(t("new_password"), type="password", autocomplete="new-password")
            if st.form_submit_button(t("password_change")):
                try:
                    call("POST", "/api/account/password/change", json={"current_password": current, "password": password})
                except ApiError as error:
                    show_error(error)
                else:
                    clear_session("password_changed")
                    st.rerun()
    st.subheader(t("notifications"))
    if not reminders:
        st.info(t("no_notifications"))
    for reminder in reminders:
        with st.container(border=True):
            st.write(t("claim_reminder" if reminder["kind"] == "claim" else "renewal_reminder"))
            st.caption(str(reminder.get("date", reminder.get("count", ""))))
            if reminder["read"]:
                st.caption(t("read"))
            elif st.button(t("mark_read"), key=reminder["key"]):
                submit("POST", "/api/account/notifications/read", {"key": reminder["key"]})
    with st.expander(t("activity_log")):
        try:
            events = get_json("/api/account/audit")
        except ApiError as error:
            show_error(error)
        else:
            for event in events:
                st.text(f"{event['created_at']} · {event['action']} · {event['status']}")

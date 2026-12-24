"""Saved bill checks, downloads and feedback."""
from __future__ import annotations

import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json
from app.formatting import inr, when
from app.views.common import (category_name, chip, doc_name, esc, flash, html, language, nav_button, show_error, t)
from app.views.design import page_heading


def _exports(analysis_id: str) -> None:
    """Fetch files only when asked, instead of two requests per saved check on every rerun."""
    ready = st.session_state.setdefault("exports", {})
    for kind, mime in (("pdf", "application/pdf"), ("csv", "text/csv")):
        key = f"{kind}_{analysis_id}"
        if key in ready:
            st.download_button(t(f"download_{kind}"), ready[key], f"sehatsaathi-{analysis_id[:8]}.{kind}", mime,
                               key=f"download_{key}", type="primary")
        elif st.button(t(f"prepare_{kind}"), key=f"prepare_{key}"):
            try:
                with st.spinner(t("loading")):
                    ready[key] = call("GET", f"/api/analyses/{analysis_id}/report.{kind}").content
            except ApiError as error:
                show_error(error)
            else:
                st.rerun()


def _feedback_form(analysis_id: str) -> None:
    with st.form(f"feedback_{analysis_id}", clear_on_submit=True):
        rating = st.radio(t("was_useful"), ["helpful", "needs-change"], horizontal=True,
                          format_func=lambda value: t("rating_helpful" if value == "helpful" else "rating_change"))
        note = "" if SYNTHETIC_ONLY else st.text_input(t("feedback_note"), max_chars=2000)
        if st.form_submit_button(t("save_feedback")):
            try:
                call("POST", "/api/feedback", json={"analysis_id": analysis_id, "rating": rating, "note": note})
            except ApiError as error:
                show_error(error)
            else:
                flash("success", "feedback_saved")
                st.rerun()


def render() -> None:
    page_heading(t("nav_history"), "history")
    try:
        history = get_json("/api/analyses")
        documents = get_json("/api/documents")
        feedback = get_json("/api/feedback")
    except ApiError as error:
        show_error(error)
        st.button(t("retry"))
        return
    if not history:
        st.info(t("history_empty"))
        nav_button(t("go_review"), "review", "history_review", primary=True)
        return

    with st.container(border=True, key="card_export_help"):
        st.subheader(t("exports_title"))
        st.markdown(f"- {t('export_pdf_contents')}\n- {t('export_csv_contents')}")
        st.caption(t("export_warning"))

    st.caption(t("history_limit"))
    titles = {d["id"]: d["title"] for d in documents}
    for row in history:
        result = row["result"]
        reviewed = result.get("reviewed_by_user")
        name = doc_name(titles.get(row["document_id"], t("bill")))
        with st.expander(f"{name} · {inr(result.get('total'))} · {when(row['created_at'], language())}"):
            html(chip(t("status_saved"), "ok") if reviewed else chip(t("status_unreviewed"), "warn"))
            st.table([{t("description"): item["description"], t("category"): category_name(item["category"]),
                       t("amount"): inr(item["amount"])} for item in result.get("items", [])])
            nav_button(t("open_to_edit"), "review", f"history_open_{row['id']}", bill_id=row["document_id"],
                       analysis_id=row["id"])
            _exports(row["id"])
            _feedback_form(row["id"])

    st.subheader(t("your_feedback"))
    st.caption(t("feedback_counts", count=feedback["count"], helpful=feedback["helpful"],
                 change=feedback["needs_change"]))
    notes = [entry for entry in feedback["entries"] if entry["note"]]
    for entry in notes[:5]:
        html(f'<div class="ss-quote">{esc(entry["note"])}</div><div class="ss-meta">{esc(when(entry["created_at"], language()))}</div>')

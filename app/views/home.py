"""Workspace home: progress, one next action, recent work."""
from __future__ import annotations

import streamlit as st
import pandas as pd

from app.client import SYNTHETIC_ONLY, ApiError, get_json
from app.formatting import inr, when
from app.views.common import (category_name, chip, doc_name, esc, html, language, load_examples, nav_button, show_error, t)

ANALYSIS_LIMIT = 30  # GET /api/analyses and the summary count stop here.


def insights(data: dict) -> None:
    st.subheader(t("insights"))
    st.caption(t("insights_note"))
    left, right = st.columns(2)
    left.metric(t("reviewed_total"), inr(data["total_inr"]))
    right.metric(t("reviewed_bills"), data["reviewed_bills"])
    if data["by_category"]:
        left, right = st.columns(2)
        with left:
            st.caption(t("by_category"))
            frame = pd.DataFrame([{"label": category_name(r["category"]), "amount": float(r["amount"])}
                                  for r in data["by_category"]]).set_index("label")
            st.bar_chart(frame)
        with right:
            st.caption(t("by_month"))
            frame = pd.DataFrame([{"month": r["month"], "amount": float(r["amount"])}
                                  for r in data["by_review_month"]]).set_index("month")
            st.line_chart(frame)
    else:
        st.info(t("no_insights"))
    counts = {t(key): value for key, value in data["claims_by_status"].items() if value}
    if counts:
        st.caption(t("claim_distribution"))
        st.bar_chart(pd.DataFrame({"count": counts}))
    if data["by_invoice_month"]:
        st.caption(t("invoice_trend"))
        st.line_chart(pd.DataFrame([{"month": r["month"], "amount": float(r["amount"])}
                                   for r in data["by_invoice_month"]]).set_index("month"))
    if data["by_hospital"]:
        st.caption(t("hospital_spending"))
        st.bar_chart(pd.DataFrame([{"hospital": r["hospital"], "amount": float(r["amount"])}
                                  for r in data["by_hospital"]]).set_index("hospital"))
    if data["by_family"]:
        st.caption(t("family_spending"))
        st.bar_chart(pd.DataFrame([{"member": r["member"], "amount": float(r["amount"])}
                                  for r in data["by_family"]]).set_index("member"))
    if data["payment_bills"]:
        st.caption(t("recorded_payments"))
        st.bar_chart(pd.DataFrame({"amount": {t(k): float(v) for k, v in data["recorded_payments"].items()}}))
    if data["verified_policies"]:
        st.caption(t("verified_policies"))
        for policy in data["verified_policies"]:
            st.text(f"{policy['title']} · {inr(policy['sum_insured'])}")


def render() -> None:
    try:
        summary = get_json("/api/summary")
        documents = get_json("/api/documents")
        analytics = get_json("/api/analytics")
    except ApiError as error:
        show_error(error)
        st.button(t("retry"))
        return

    recent = summary["recent_analyses"]
    reviewed = any(row["result"].get("reviewed_by_user") for row in recent)
    has_docs = summary["bills"] > 0 and summary["policies"] > 0
    done = [has_docs, summary["analyses"] > 0, reviewed]
    current = done.index(False) if False in done else None

    st.header(t("hello", name=st.session_state["auth_username"]))
    items = []
    for index, complete in enumerate(done):
        state = "done" if complete else "next" if index == current else ""
        label = t("step_done" if complete else "step_next" if index == current else "step_later")
        mark = "✓ " if complete else ""
        items.append(f'<li class="{state}"><em>{mark}{esc(label)}</em><b>{index + 1}. {esc(t(f"step_{index}_title"))}</b>'
                     f'<span>{esc(t(f"step_{index}_detail"))}</span></li>')
    html(f'<ol class="ss-steps">{"".join(items)}</ol>')

    with st.container(border=True, key="card_next"):
        if not summary["bills"]:
            st.subheader(t("next_bill_title"))
            st.write(t("next_bill_public" if SYNTHETIC_ONLY else "next_bill_local"))
            load_examples("home_examples")
            if not SYNTHETIC_ONLY:
                nav_button(t("upload_own"), "documents", "home_upload")
        elif not summary["policies"]:
            st.subheader(t("next_policy_title"))
            st.write(t("next_policy_detail"))
            if SYNTHETIC_ONLY:
                load_examples("home_policy_examples")
            else:
                nav_button(t("add_policy"), "documents", "home_policy", primary=True)
            nav_button(t("continue_without_policy"), "review", "home_skip")
        elif not recent:
            st.subheader(t("next_check_title"))
            st.write(t("next_check_detail"))
            nav_button(t("go_review"), "review", "home_check", primary=True)
        elif not recent[0]["result"].get("reviewed_by_user"):
            st.subheader(t("next_review_title"))
            st.write(t("next_review_detail"))
            nav_button(t("continue_review"), "review", "home_continue", primary=True,
                       bill_id=recent[0]["document_id"])
        else:
            st.subheader(t("next_export_title"))
            st.write(t("next_export_detail"))
            nav_button(t("go_exports"), "history", "home_export", primary=True)

    count = summary["analyses"]
    stats = [("stat_bills", summary["bills"]), ("stat_policies", summary["policies"]),
             ("stat_reviews", f"{count}+" if count >= ANALYSIS_LIMIT else count)]
    html('<div class="ss-stats">' + "".join(
        f'<div class="ss-stat"><span>{esc(t(key))}</span><b>{value}</b></div>' for key, value in stats) + "</div>")

    insights(analytics)
    st.subheader(t("recent_work"))
    if not recent:
        st.info(t("recent_empty"))
        return
    titles = {doc["id"]: doc["title"] for doc in documents}
    for row in recent[:3]:
        result = row["result"]
        with st.container(border=True, key=f"card_recent_{row['id']}"):
            left, right = st.columns([0.75, 0.25], vertical_alignment="center")
            status = chip(t("status_saved"), "ok") if result.get("reviewed_by_user") else chip(t("status_unreviewed"), "warn")
            left.markdown(
                f'<div class="ss-title">{esc(doc_name(titles.get(row["document_id"], t("bill"))))} · {esc(inr(result.get("total")))}</div>'
                f'<div class="ss-meta">{esc(when(row["created_at"], language()))}</div>{status}', unsafe_allow_html=True)
            with right:
                nav_button(t("open"), "review", f"recent_{row['id']}", bill_id=row["document_id"], analysis_id=row["id"])

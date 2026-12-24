"""The workspace overview and its next actionable step."""
from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, get_json
from app.formatting import inr, when
from app.views.common import (category_name, chip, doc_name, esc, html, language, load_examples,
                              nav_button, show_error, t)
from app.views.design import local, overview_banner
from app.visuals import icon, metric


def _metrics(summary: dict, analytics: dict) -> None:
    active = sum(analytics["claims_by_status"].get(status, 0) for status in ("draft", "preparing", "submitted"))
    cards = [
        (local("Reviewed expenses", "समीक्षित खर्च"), inr(analytics["total_inr"]), "wallet", "mint"),
        (t("stat_bills"), str(summary["bills"]), "documents", "blue"),
        (t("stat_policies"), str(summary["policies"]), "shield", "gold"),
        (local("Active claims", "सक्रिय दावे"), str(active), "claims", "lilac"),
    ]
    html('<div class="ss-metrics">' + "".join(metric(*card) for card in cards) + "</div>")


def _trend(data: dict) -> None:
    st.subheader(local("Expense activity", "खर्च की गतिविधि"))
    st.caption(local("Reviewed amounts by month of review", "समीक्षा के महीने के अनुसार समीक्षित राशि"))
    if not data["by_review_month"]:
        html(f'<div class="ss-empty">{icon("wallet", 30)}<p>{esc(t("no_insights"))}</p></div>')
        return
    frame = pd.DataFrame([{"month": r["month"], "amount": float(r["amount"])} for r in data["by_review_month"]])
    base = alt.Chart(frame).encode(
        x=alt.X("month:O", title=None, axis=alt.Axis(labelAngle=0, labelColor="#526b69", domain=False)),
        y=alt.Y("amount:Q", title=None, axis=alt.Axis(labelColor="#526b69", gridColor="#e1ebe3", domain=False)),
        tooltip=[alt.Tooltip("month:O", title=local("Month", "महीना")),
                 alt.Tooltip("amount:Q", title="₹", format=",.2f")])
    if len(frame) == 1:
        chart = base.mark_bar(color="#38af98", cornerRadiusTopLeft=7, cornerRadiusTopRight=7, size=48)
    else:
        chart = (base.mark_area(line={"color": "#08796c", "strokeWidth": 3}, color=alt.Gradient(
            gradient="linear", stops=[alt.GradientStop(color="#8edcb8", offset=0),
                                      alt.GradientStop(color="#f3faf4", offset=1)], x1=0, x2=0, y1=0, y2=1)) +
            base.mark_circle(color="#08796c", size=65))
    st.altair_chart(chart.properties(height=210, background="white").configure_view(stroke=None),
                    use_container_width=True)


def _next_action(summary: dict, recent: list) -> None:
    st.subheader(local("Your next step", "अगला कदम"))
    if not summary["bills"]:
        st.write(t("next_bill_public" if SYNTHETIC_ONLY else "next_bill_local"))
        load_examples("home_examples")
        if not SYNTHETIC_ONLY:
            nav_button(t("upload_own"), "documents", "home_upload")
    elif not summary["policies"]:
        st.write(t("next_policy_detail"))
        if SYNTHETIC_ONLY:
            load_examples("home_policy_examples")
        else:
            nav_button(t("add_policy"), "documents", "home_policy", primary=True)
        nav_button(t("continue_without_policy"), "review", "home_skip")
    elif not recent:
        st.write(t("next_check_detail"))
        nav_button(t("go_review"), "review", "home_check", primary=True)
    elif not recent[0]["result"].get("reviewed_by_user"):
        st.write(t("next_review_detail"))
        nav_button(t("continue_review"), "review", "home_continue", primary=True,
                   bill_id=recent[0]["document_id"], analysis_id=recent[0]["id"])
    else:
        st.write(t("next_export_detail"))
        nav_button(t("go_exports"), "history", "home_export", primary=True)


def _categories(data: dict) -> None:
    st.subheader(t("by_category"))
    if not data["by_category"]:
        st.caption(t("no_insights"))
        return
    maximum = max(float(row["amount"]) for row in data["by_category"]) or 1
    for row in sorted(data["by_category"], key=lambda item: float(item["amount"]), reverse=True):
        width = min(100, max(0, float(row["amount"]) / maximum * 100))
        html(f'<div class="ss-bar"><div><span>{esc(category_name(row["category"]))}</span>'
             f'<b>{esc(inr(row["amount"]))}</b></div><div class="track"><div class="fill" style="width:{width:.1f}%"></div></div></div>')


def _more_insights(data: dict) -> None:
    if data["by_invoice_month"]:
        st.caption(t("invoice_trend"))
        st.line_chart(pd.DataFrame(data["by_invoice_month"]).assign(
            amount=lambda frame: frame["amount"].astype(float)).set_index("month"))
    if data["by_hospital"]:
        st.caption(t("hospital_spending"))
        st.bar_chart(pd.DataFrame(data["by_hospital"]).assign(
            amount=lambda frame: frame["amount"].astype(float)).set_index("hospital"))
    if data["by_family"]:
        st.caption(t("family_spending"))
        st.bar_chart(pd.DataFrame(data["by_family"]).assign(
            amount=lambda frame: frame["amount"].astype(float))[["member", "amount"]].set_index("member"))
    if data["payment_bills"]:
        st.caption(t("recorded_payments"))
        st.bar_chart(pd.DataFrame({"amount": {t(k): float(v) for k, v in data["recorded_payments"].items()}}))
    if data["verified_policies"]:
        st.caption(t("verified_policies"))
        for policy in data["verified_policies"]:
            st.text(f"{policy['title']} · {inr(policy['sum_insured'])}")
    counts = {t(key): value for key, value in data["claims_by_status"].items() if value}
    if counts:
        st.caption(t("claim_distribution"))
        st.bar_chart(pd.DataFrame({"count": counts}))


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
    overview_banner(st.session_state["auth_username"])
    _metrics(summary, analytics)

    main, side = st.columns([1.65, 1], gap="medium")
    with main:
        with st.container(border=True, key="card_trend"):
            _trend(analytics)
    with side:
        with st.container(border=True, key="card_next"):
            html(f'<div class="ss-page-icon">{icon("spark")}</div>')
            _next_action(summary, recent)
        with st.container(border=True, key="card_categories"):
            _categories(analytics)

    st.subheader(t("recent_work"))
    if not recent:
        html(f'<div class="ss-empty">{esc(t("recent_empty"))}</div>')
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
    with st.expander(t("insights")):
        _more_insights(analytics)

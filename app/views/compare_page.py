"""Compare reviewed bill items with cited policy wording."""
import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json
from app.formatting import inr
from app.views.common import doc_label, show_error, t
from app.views.design import page_heading


def render():
    page_heading(t("nav_compare"), "compare")
    st.write(t("compare_intro"))
    try:
        docs = get_json("/api/documents")
    except ApiError as error:
        show_error(error)
        return
    bills = {d["id"]: d for d in docs if d["kind"] == "bill"}
    policies = {d["id"]: d for d in docs if d["kind"] == "policy"}
    if not bills or not policies:
        st.info(t("next_policy_detail"))
        return
    bill = st.selectbox(t("assistant_bill"), list(bills), format_func=lambda x: doc_label(bills[x]))
    policy = st.selectbox(t("assistant_policies"), list(policies), format_func=lambda x: doc_label(policies[x]))
    if st.button(t("compare_run"), type="primary"):
        try:
            result = call("POST", "/api/comparison", timeout=60, json={"bill_id": bill, "policy_id": policy}).json()
        except ApiError as error:
            show_error(error)
        else:
            st.session_state["comparison_result"] = result
    result = st.session_state.get("comparison_result")
    if not result or result["bill_id"] != bill or result["policy_id"] != policy:
        return
    st.metric(t("compare_total"), inr(result["total"]))
    for line in result["items"]:
        with st.container(border=True):
            st.text(f"{line['description']} · {inr(line['amount'])}")
            if not line["evidence"]:
                st.caption(t("compare_no_evidence"))
            for source in line["evidence"]:
                with st.expander(f"{source['title']} · {source['page']}"):
                    st.text(source["text"])
    if SYNTHETIC_ONLY:
        return
    try:
        job = get_json(f"/api/processing/{policy}")
    except ApiError:
        return
    copay = job.get("facts", {}).get("fields", {}).get("copayment")
    if not copay or not copay.get("verified") or not copay.get("page"):
        st.caption(t("compare_assumptions"))
        return
    st.subheader(t("compare_estimate"))
    st.caption(t("compare_assumptions"))
    with st.form("estimate"):
        selected = st.multiselect(t("compare_eligible"), list(range(len(result["items"]))),
                                  format_func=lambda i: result["items"][i]["description"])
        deductible = st.number_input(t("compare_deductible"), min_value=0.0, step=1.0)
        limit = st.number_input(t("compare_limit"), min_value=0.0, step=1.0)
        confirmed = st.checkbox(t("compare_confirm"))
        if st.form_submit_button(t("compare_calculate"), disabled=False) and confirmed and selected:
            try:
                estimate = call("POST", "/api/comparison/estimate", json={"bill_id": bill, "policy_id": policy,
                    "eligible_indices": selected, "deductible": str(deductible), "remaining_limit": str(limit),
                    "confirm_assumptions": True}).json()
            except ApiError as error:
                show_error(error)
            else:
                st.metric(t("compare_contribution"), inr(estimate["estimated_insurer_contribution"]))
                st.metric(t("compare_share"), inr(estimate["estimated_patient_share"]))
                st.text(f"{estimate['policy_source']['page']}: {estimate['policy_source']['text']}")

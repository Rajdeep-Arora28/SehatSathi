"""Prepare and track claims without submitting anything to an insurer."""
import streamlit as st
import re

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json
from app.views.common import doc_label, flash, show_error, t
from app.views.design import page_heading

STATUSES = ("draft", "preparing", "submitted", "completed", "closed")
ITEM_KEYS = {
    "Policy copy": "item_policy", "Hospital bill": "item_bill", "Discharge summary": "item_discharge",
    "Prescriptions": "item_prescriptions", "Investigation reports": "item_reports",
    "Payment receipts": "item_receipts", "Claim form": "item_form",
    "Preauthorisation form": "item_preauth", "Pharmacy bills": "item_pharmacy",
}


def source_label(source):
    page = re.search(r"page (\d+)", source)
    return t("claim_policy_mention", page=page.group(1)) if page else t("claim_common_item")


def render() -> None:
    page_heading(t("nav_claims"), "claims")
    st.write(t("claims_intro"))
    try:
        docs = get_json("/api/documents")
        claims = get_json("/api/claims")
    except ApiError as error:
        show_error(error)
        return
    with st.container(border=True):
        st.subheader(t("new_claim"))
        with st.form("create_claim"):
            kind = st.selectbox(t("claim_type"), ["cashless", "reimbursement"], format_func=t)
            choices = {}
            for doc_kind in ("bill", "policy"):
                matching = {doc["id"]: doc for doc in docs if doc["kind"] == doc_kind}
                choices[doc_kind] = st.selectbox(t(f"optional_{doc_kind}"), [None, *matching],
                    format_func=lambda value, matching=matching: doc_label(matching[value]) if value else t("none"))
            if st.form_submit_button(t("create_claim"), type="primary"):
                try:
                    call("POST", "/api/claims", json={"claim_type": kind, "bill_id": choices["bill"],
                                                       "policy_id": choices["policy"]})
                except ApiError as error:
                    show_error(error)
                else:
                    flash("success", "claim_created")
                    st.rerun()
    st.subheader(t("saved_claims"))
    if not claims:
        st.info(t("no_claims"))
    for row in claims:
        try:
            claim = get_json(f"/api/claims/{row['id']}")
        except ApiError as error:
            show_error(error)
            continue
        cid = claim["id"]
        with st.expander(f"{t(claim['claim_type'])} · {t(claim['status'])} · {cid[:8]}"):
            st.caption(t("claim_source"))
            done = sum(item["completed"] for item in claim["items"])
            st.progress(done / len(claim["items"]) if claim["items"] else 0, text=f"{done}/{len(claim['items'])}")
            with st.form(f"edit_claim_{cid}"):
                status = st.selectbox(t("claim_status"), STATUSES, index=STATUSES.index(claim["status"]), format_func=t)
                items = []
                for item in claim["items"]:
                    checked = st.checkbox(t(ITEM_KEYS[item["label"]]) if item["label"] in ITEM_KEYS else item["label"],
                                          value=item["completed"], help=source_label(item["source"]),
                                          key=f"item_{item['id']}")
                    items.append({"id": item["id"], "completed": checked})
                notes = "" if SYNTHETIC_ONLY else st.text_area(t("claim_notes"), value=claim["notes"], max_chars=2000)
                if st.form_submit_button(t("claim_save"), type="primary"):
                    try:
                        call("PUT", f"/api/claims/{cid}", json={"status": status, "notes": notes, "items": items})
                    except ApiError as error:
                        show_error(error)
                    else:
                        flash("success", "claim_saved")
                        st.rerun()
            if st.button(t("claim_export"), key=f"prepare_claim_{cid}"):
                try:
                    st.session_state[f"claim_file_{cid}"] = call("GET", f"/api/claims/{cid}/report.csv").content
                except ApiError as error:
                    show_error(error)
            if f"claim_file_{cid}" in st.session_state:
                st.download_button(t("claim_export"), st.session_state[f"claim_file_{cid}"],
                                   f"sehatsaathi-claim-{cid[:8]}.csv", "text/csv", key=f"download_claim_{cid}")
            confirm = st.checkbox(t("claim_confirm"), key=f"confirm_claim_{cid}")
            if st.button(t("claim_delete"), key=f"delete_claim_{cid}", disabled=not confirm):
                try:
                    call("DELETE", f"/api/claims/{cid}")
                except ApiError as error:
                    show_error(error)
                else:
                    st.session_state.pop(f"claim_file_{cid}", None)
                    flash("success", "claim_removed")
                    st.rerun()

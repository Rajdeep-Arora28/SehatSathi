"""Check a bill line by line, with policy references and the claim checklist.

Edits are held in a per-analysis draft in session state, so they survive
pagination, page changes and language changes until saved.
"""
from __future__ import annotations

from collections import Counter

import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json
from app.formatting import inr, reviewed_csv, when
from app.views.common import (CATEGORIES, category_name, chip, doc_label, esc, flash, html, language, load_examples,
                              nav_button, show_error, stretch, t)
from app.views.documents import show_preview
from app.views.design import page_heading

PAGE_SIZE = 20
REASONS = {
    "Category is unclear; confirm it manually.": "reason_category",
    "Same description and amount appeared earlier; verify against source.": "reason_duplicate",
}
CHECKLIST = {
    "Itemised hospital bill": "itemised", "Discharge summary": "discharge", "Prescriptions": "prescriptions",
    "Investigation reports": "reports", "Payment receipts": "receipts", "Claim form": "form",
    "Policy schedule": "schedule",
}


def new_draft(items: list[dict]) -> dict:
    rows = [{
        "uid": index, "description": item["description"], "category": item["category"],
        "amount": float(item["amount"]), "review_required": bool(item.get("review_required")),
        "review_reason": item.get("review_reason"), "confidence": item.get("confidence", 0.7), "include": True,
    } for index, item in enumerate(items)]
    return {"rows": rows, "next_uid": len(rows), "saved": payload(rows)}


def payload(rows: list[dict]) -> list[dict]:
    """Rows as the review route expects them; unticked rows are left out."""
    return [{
        "description": row["description"].strip(), "amount": f"{row['amount']:.2f}", "category": row["category"],
        "review_required": row["review_required"], "review_reason": row["review_reason"],
        "confidence": row["confidence"],
    } for row in rows if row["include"]]


def _sync(row: dict, field: str, key: str) -> None:
    value = st.session_state[key]
    row[field] = 0.0 if field == "amount" and value is None else value


def _bind(widget, label: str, row: dict, field: str, prefix: str, **kwargs):
    key = f"{prefix}_{field}_{row['uid']}"
    if key not in st.session_state:
        st.session_state[key] = row[field]
    return widget(label, key=key, on_change=_sync, args=(row, field, key), **kwargs)


def _references(matches: list[dict], policy_names: dict[str, str]) -> None:
    for citation in matches:
        source = policy_names.get(citation["clause_id"].split("-")[0], t("policy"))
        html(f'<div class="ss-quote">{esc(citation["text"])}</div>'
             f'<div class="ss-meta">{esc(t("source_page", name=source, page=citation["page"]))}</div>')


def _line(row: dict, prefix: str, matches: list[dict], policy_names: dict[str, str], repeated: bool) -> None:
    with st.container(border=True, key=f"card_line_{prefix}_{row['uid']}"):
        info, money = st.columns([0.66, 0.34])
        with info:
            tags = chip(category_name(row["category"]), "plain")
            if row["review_required"]:
                tags += chip(t("needs_check"), "warn")
            elif not repeated:
                tags += chip(t("no_flag"), "ok")
            if repeated:
                tags += chip(t("repeated"), "warn")
            html(f'<div class="ss-title">{esc(row["description"] or t("unnamed_line"))}</div>{tags}')
            if row["review_reason"]:
                key = REASONS.get(row["review_reason"])
                html(f'<div class="ss-meta">{esc(t(key) if key else row["review_reason"])}</div>')
        with money:
            _bind(st.number_input, t("amount_for", name=row["description"]), row, "amount", prefix,
                  min_value=0.0, step=1.0, format="%.2f")
        first, second = st.columns(2)
        with first:
            _bind(st.checkbox, t("keep_line"), row, "include", prefix)
        with second:
            _bind(st.checkbox, t("needs_check_box"), row, "review_required", prefix)
        if not SYNTHETIC_ONLY:
            with st.expander(t("edit_details")):
                _bind(st.text_input, t("description"), row, "description", prefix, max_chars=180)
                options = list(CATEGORIES)
                if row["category"] not in options:
                    options.append(row["category"])
                _bind(st.selectbox, t("category"), row, "category", prefix, options=options,
                      format_func=category_name)
        if matches:
            with st.expander(t("references_for_line", count=len(matches))):
                st.caption(t("candidate_note"))
                _references(matches, policy_names)


def _add_line(draft: dict) -> None:
    with st.expander(t("add_line")):
        with st.form("add_line_form", clear_on_submit=True):
            description = st.text_input(t("description"), max_chars=180)
            amount = st.number_input(t("amount"), min_value=0.0, step=1.0, format="%.2f")
            category = st.selectbox(t("category"), list(CATEGORIES), format_func=category_name)
            if st.form_submit_button(t("add_line")):
                if not description.strip():
                    st.error(t("err_description"))
                else:
                    draft["rows"].append({
                        "uid": draft["next_uid"], "description": description.strip(), "category": category,
                        "amount": float(amount), "review_required": False, "review_reason": None,
                        "confidence": 0.7, "include": True,
                    })
                    draft["next_uid"] += 1
                    st.rerun()


def _analyse(bill_id: str) -> None:
    try:
        with st.spinner(t("checking")):
            result = call("POST", f"/api/documents/{bill_id}/analyze", timeout=60).json()
    except ApiError as error:
        st.error(t("err_no_rows" if error.status == 422 else error.key))
        return
    st.session_state["analysis_id"] = result["analysis_id"]
    flash("success", "checked")
    st.rerun()


def _save(analysis_id: str, draft: dict) -> None:
    rows = payload(draft["rows"])
    if not rows:
        st.error(t("err_no_lines"))
    elif any(not row["description"] for row in rows):
        st.error(t("err_description"))
    else:
        try:
            saved = call("PUT", f"/api/analyses/{analysis_id}/review", json={"items": rows}).json()
        except ApiError as error:
            show_error(error)
            return
        st.session_state["drafts"].pop(analysis_id, None)
        st.session_state.pop("exports", None)
        flash("success", "review_saved", total=inr(saved["total"]))
        st.rerun()


def _checklist(items: list[dict]) -> None:
    st.subheader(t("checklist"))
    st.caption(t("checklist_note"))
    for item in items:
        code = CHECKLIST.get(item["label"])
        found = item["status"] == "mentioned"
        label = t(f"check_{code}") if code else item["label"]
        action = t("mentioned_action") if found else t(f"check_{code}_action") if code else item["reason"]
        with st.container(border=True, key=f"card_check_{code or item['label']}"):
            html(f'{chip("✓ " + t("mentioned") if found else "○ " + t("to_check"), "ok" if found else "warn")}'
                 f'<div class="ss-title">{esc(label)}</div><div class="ss-meta">{esc(action)}</div>')


def _breakdown(rows: list[dict]) -> None:
    totals: dict[str, float] = {}
    for row in rows:
        if row["include"]:
            totals[row["category"]] = totals.get(row["category"], 0) + row["amount"]
    if not totals:
        return
    st.subheader(t("by_category"))
    largest = max(totals.values()) or 1
    for category, amount in sorted(totals.items(), key=lambda pair: -pair[1]):
        html(f'<div class="ss-bar"><div><span>{esc(category_name(category))}</span><b>{esc(inr(amount))}</b></div>'
             f'<div class="track" aria-hidden="true"><div class="fill" style="width:{amount / largest * 100:.0f}%"></div></div></div>')
    st.caption(t("by_category_note"))


def render() -> None:
    page_heading(t("nav_review"), "review")
    try:
        documents = get_json("/api/documents")
        processing = {j["document_id"]: j["status"] for j in get_json("/api/processing")}
        history = get_json("/api/analyses")
    except ApiError as error:
        show_error(error)
        st.button(t("retry"))
        return
    bills = {d["id"]: d for d in documents if d["kind"] == "bill" and processing.get(d["id"], "ready") == "ready"}
    if not bills:
        st.info(t("review_empty"))
        load_examples("review_examples")
        if not SYNTHETIC_ONLY:
            nav_button(t("upload_own"), "documents", "review_upload")
        return

    bill_ids = list(bills)
    wanted = st.session_state.get("bill_id")
    bill_id = st.selectbox(t("choose_bill"), bill_ids, index=bill_ids.index(wanted) if wanted in bills else 0,
                           format_func=lambda value: doc_label(bills[value]), key=f"bill_select_{wanted}_{language()}")
    if bill_id != wanted:
        st.session_state["bill_id"] = bill_id
        st.session_state.pop("analysis_id", None)
        st.rerun()

    saved = [row for row in history if row["document_id"] == bill_id]  # newest first
    chosen = next((row for row in saved if row["id"] == st.session_state.get("analysis_id")), saved[0] if saved else None)
    has_policy = any(d["kind"] == "policy" for d in documents)
    if not chosen:
        if not has_policy:
            st.warning(t("no_policy_yet"))
        st.write(t("check_explainer"))
        if st.button(t("check_bill"), type="primary"):
            _analyse(bill_id)
        return

    analysis_id, result = chosen["id"], chosen["result"]
    draft = st.session_state.setdefault("drafts", {}).setdefault(analysis_id, new_draft(result["items"]))
    rows = draft["rows"]
    included = [row for row in rows if row["include"]]
    dirty = payload(rows) != draft["saved"]

    status = (chip(t("status_unsaved"), "warn") if dirty else
              chip(t("status_saved"), "ok") if result.get("reviewed_by_user") else chip(t("status_unreviewed"), "warn"))
    html(f'<div class="ss-meta">{esc(t("checked_on", when=when(chosen["created_at"], language())))}</div>{status}')
    totals = st.empty()  # filled below, after this run's widget values are in the draft
    st.info(t("human_review"))

    counts = Counter((r["description"].casefold().strip(), f"{r['amount']:.2f}") for r in included)
    repeated = {key for key, count in counts.items() if count > 1}
    if repeated:
        names = ", ".join(sorted({r["description"] for r in included
                                  if (r["description"].casefold().strip(), f"{r['amount']:.2f}") in repeated}))
        st.warning(t("duplicates", names=names))

    with st.expander(t("original_text")):
        show_preview(bill_id)

    matches: dict[str, list[dict]] = {}
    for match in result.get("policy_matches", []):
        found = matches.setdefault(match["bill_item"], [])
        found += [c for c in match["citations"] if c["clause_id"] not in {x["clause_id"] for x in found}]
    policy_names = {d["id"][:8]: doc_label(d).split(" · ")[0] for d in documents if d["kind"] == "policy"}

    st.subheader(t("bill_lines"))
    pages = max(1, (len(rows) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = 1
    if pages > 1:
        page = st.number_input(t("page_of", pages=pages), 1, pages, key=f"line_page_{analysis_id}")
    prefix = f"line_{analysis_id}"
    for row in rows[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]:
        key = (row["description"].casefold().strip(), f"{row['amount']:.2f}")
        _line(row, prefix, matches.get(row["description"], []), policy_names, row["include"] and key in repeated)
    if not SYNTHETIC_ONLY:
        _add_line(draft)
    if not matches:
        st.info(t("no_matches") if has_policy else t("no_policy_yet"))

    total = sum(row["amount"] for row in included)
    totals.markdown('<div class="ss-stats">' + "".join(
        f'<div class="ss-stat"><span>{esc(t(label))}</span><b>{esc(value)}</b></div>' for label, value in (
            ("total_kept", inr(total)), ("line_count", len(included)),
            ("lines_to_check", sum(r["review_required"] for r in included)))) + "</div>", unsafe_allow_html=True)

    st.caption(t("save_note"))
    if st.button(t("save_review"), type="primary", key=f"save_{analysis_id}", **stretch()):
        _save(analysis_id, draft)
    if dirty:
        st.button(t("discard"), on_click=lambda: _discard(analysis_id))

    _breakdown(rows)
    if included:
        st.subheader(t("bill_explanation_title"))
        st.write(t("bill_explanation", count=len(included), total=inr(total)))
        if repeated or any(row["review_required"] for row in included):
            st.caption(t("bill_explanation_flag"))
    if result.get("quality_checks"):
        st.subheader(t("bill_checks"))
        for check in result["quality_checks"]:
            status = t("check_" + check["status"])
            details = (f" · {check['calculated']} / {check['stated']}" if "calculated" in check else
                       f" · {check['description']} ({check['share_percent']}%)" if "share_percent" in check else "")
            st.caption(f"{t('quality_' + check['code'])}: {status}{details}")
        st.caption(t("quality_note"))
    _checklist(result.get("claim_checklist", []))

    st.subheader(t("take_away"))
    st.caption(t("screen_csv_note"))
    st.download_button(t("download_screen_csv"), reviewed_csv(payload(rows)), "sehatsaathi_review.csv", "text/csv")
    nav_button(t("go_exports"), "history", "review_exports")

    with st.expander(t("check_again_title")):
        st.write(t("check_again_detail"))
        if st.button(t("check_again")):
            _analyse(bill_id)


def _discard(analysis_id: str) -> None:
    st.session_state["drafts"].pop(analysis_id, None)
    for key in [k for k in st.session_state if str(k).startswith(f"line_{analysis_id}_")]:
        del st.session_state[key]

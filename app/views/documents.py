"""Add, find, preview and delete bill and policy text."""
from __future__ import annotations

import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json
from app.formatting import when
from app.processing_copy import label
from app.document_processing import FIELD_LABELS
from app.views.common import (chip, doc_name, esc, flash, language, load_examples, nav_button, show_error,
                              stretch, t)
from app.views.design import page_heading

PAGE_SIZE = 10
MAX_BYTES = 8 * 1024 * 1024


def _upload(kind: str) -> None:
    st.subheader(t(f"add_{kind}"))
    version = st.session_state.get(f"upload_version_{kind}", 0)
    st.caption(t("upload_pdf_image"))
    uploads = st.file_uploader(t(f"choose_{kind}"), type=["txt", "md", "csv", "pdf", "jpg", "jpeg", "png"],
                               accept_multiple_files=True, key=f"upload_{kind}_{version}")
    if not st.button(t(f"save_{kind}"), key=f"save_{kind}", type="primary", disabled=not uploads):
        return
    if len(uploads) > 5 or any(upload.size > MAX_BYTES for upload in uploads):
        st.error(t("err_too_large"))
        return
    try:
        with st.spinner(t("reading_file")):
            for upload in uploads:
                path = "/api/documents/upload" if upload.name.lower().endswith((".txt", ".md", ".csv")) else "/api/processing/upload"
                call("POST", path, data={"kind": kind}, timeout=60,
                     files={"file": (upload.name, upload.getvalue(), upload.type or "application/octet-stream")})
    except ApiError as error:
        show_error(error)
        return
    st.session_state[f"upload_version_{kind}"] = version + 1  # empties the file picker
    flash("success", "upload_queued")
    st.rerun()


def extraction_review(doc_id: str, kind: str) -> None:
    try:
        job = get_json(f"/api/processing/{doc_id}")
    except ApiError as error:
        show_error(error)
        return
    st.caption(t("processing_note"))
    facts = job["facts"]
    with st.form(f"extract_{doc_id}"):
        values = {}
        for key in FIELD_LABELS[kind]:
            field = facts["fields"].get(key)
            help_text = field.get("source") if field else None
            values[key] = st.text_input(label(key, language()), value=field["value"] if field else "",
                                        max_chars=180, help=help_text, key=f"field_{doc_id}_{key}")
        raw_lines = ""
        if kind == "bill":
            raw_lines = st.text_area(t("extracted_lines"), value="\n".join(
                f"{line['description']} | {line['amount']}" for line in facts.get("lines", [])),
                help=t("bill_format"), key=f"lines_{doc_id}")
        if st.form_submit_button(t("save_extraction"), type="primary"):
            lines = []
            try:
                for line in raw_lines.splitlines():
                    if line.strip():
                        description, amount = line.rsplit("|", 1)
                        lines.append({"description": description.strip(), "amount": amount.strip()})
                call("PUT", f"/api/processing/{doc_id}/review", json={"fields": values, "lines": lines})
            except ValueError:
                st.error(t("err_unreadable"))
            except ApiError as error:
                show_error(error)
            else:
                flash("success", "extraction_saved")
                st.rerun()
    if st.button(t("original_file"), key=f"original_{doc_id}"):
        try:
            st.session_state[f"original_bytes_{doc_id}"] = call("GET", f"/api/processing/{doc_id}/original").content
        except ApiError as error:
            show_error(error)
    if f"original_bytes_{doc_id}" in st.session_state:
        st.download_button(t("original_file"), st.session_state[f"original_bytes_{doc_id}"],
                           f"document-{doc_id}", key=f"download_original_{doc_id}")


def _delete(doc_id: str) -> None:
    try:
        call("DELETE", f"/api/documents/{doc_id}")
    except ApiError as error:
        flash("error", error.key)
        return
    for key in ("confirm_delete", "preview_id", "bill_id", "analysis_id", "drafts", "exports"):
        st.session_state.pop(key, None)
    flash("success", "document_deleted")


def _set(key: str, value) -> None:
    st.session_state[key] = value


def show_preview(doc_id: str) -> None:
    try:
        preview = get_json(f"/api/documents/{doc_id}/preview")
    except ApiError as error:
        show_error(error)
        return
    st.caption(t("preview_note"))
    st.code(preview["text"], language="text", wrap_lines=True)
    if preview["truncated"]:
        st.caption(t("preview_truncated"))


def _card(doc: dict, job: dict | None, family: dict) -> None:
    doc_id = doc["id"]
    with st.container(border=True, key=f"card_doc_{doc_id}"):
        st.markdown(f'{chip(t(doc["kind"]), "plain")}<div class="ss-title">{esc(doc_name(doc["title"]))}</div>'
                    f'<div class="ss-meta">{esc(t("added", when=when(doc["created_at"], language())))} · {esc(doc["title"])}</div>',
                    unsafe_allow_html=True)
        if job:
            st.caption(t(job["status"]))
            if job["status"] == "failed" and st.button(t("retry_processing"), key=f"retry_{doc_id}"):
                try:
                    call("POST", f"/api/processing/{doc_id}/retry")
                except ApiError as error:
                    show_error(error)
                else:
                    st.rerun()
            if job["status"] == "ready":
                with st.expander(t("processing_review")):
                    extraction_review(doc_id, doc["kind"])
        if family:
            choices = [None, *family]
            current = doc.get("member_id")
            selected = st.selectbox(t("document_member"), choices,
                index=choices.index(current) if current in choices else 0,
                format_func=lambda x: family[x]["name"] if x else t("none"), key=f"member_{doc_id}")
            if st.button(t("save"), key=f"save_member_{doc_id}"):
                try:
                    call("PUT", f"/api/account/documents/{doc_id}/family", json={"member_id": selected})
                except ApiError as error:
                    show_error(error)
                else:
                    flash("success", "saved")
                    st.rerun()
        columns = st.columns(3)
        is_open = st.session_state.get("preview_id") == doc_id
        columns[0].button(t("hide_text" if is_open else "view_text"), key=f"view_{doc_id}", on_click=_set,
                          args=("preview_id", None if is_open else doc_id), **stretch())
        with columns[1]:
            if doc["kind"] == "bill":
                nav_button(t("check_this_bill"), "review", f"check_{doc_id}", primary=True, bill_id=doc_id,
                           analysis_id=None)
        columns[2].button(t("delete"), key=f"delete_{doc_id}", on_click=_set, args=("confirm_delete", doc_id), **stretch())
        if st.session_state.get("confirm_delete") == doc_id:
            st.warning(t("delete_doc_warning"))
            yes, no = st.columns(2)
            yes.button(t("delete_confirm"), key=f"yes_{doc_id}", on_click=_delete, args=(doc_id,), **stretch())
            no.button(t("cancel"), key=f"no_{doc_id}", on_click=_set, args=("confirm_delete", None), **stretch())
        if is_open:
            show_preview(doc_id)


def render() -> None:
    page_heading(t("nav_documents"), "documents")
    st.write(t("documents_intro"))

    with st.container(border=True, key="card_examples"):
        st.subheader(t("examples_title"))
        st.write(t("examples_detail"))
        load_examples("documents_examples", primary=SYNTHETIC_ONLY)

    if SYNTHETIC_ONLY:
        st.info(t("uploads_off"))
    else:
        st.caption(t("file_rules"))
        bill_column, policy_column = st.columns(2, gap="large")
        with bill_column:
            _upload("bill")
        with policy_column:
            _upload("policy")

    st.subheader(t("saved_documents"))
    try:
        documents = get_json("/api/documents")
        jobs = {job["document_id"]: job for job in get_json("/api/processing")}
        family = {} if SYNTHETIC_ONLY else {m["id"]: m for m in get_json("/api/account/profile")["family"]}
    except ApiError as error:
        show_error(error)
        st.button(t("retry"))
        return
    if not documents:
        st.info(t("documents_empty"))
        return
    if any(job["status"] in ("queued", "running") for job in jobs.values()):
        st.button(t("refresh_status"))
    search_column, kind_column = st.columns([0.65, 0.35])
    query = search_column.text_input(t("find_document"), key="doc_search", placeholder=t("find_placeholder")).casefold()
    kind = kind_column.selectbox(t("show"), ["all", "bill", "policy"], key="doc_kind",
                                 format_func=lambda value: t("all_documents" if value == "all" else value))
    visible = [d for d in documents if kind in ("all", d["kind"])
               and query in f"{d['title']} {doc_name(d['title'])} {t(d['kind'])}".casefold()]
    st.caption(t("showing", shown=len(visible), total=len(documents)))
    limit = st.session_state.get("doc_limit", PAGE_SIZE)
    for doc in visible[:limit]:
        _card(doc, jobs.get(doc["id"]), family)
    if len(visible) > limit:
        st.button(t("show_more"), on_click=_set, args=("doc_limit", limit + PAGE_SIZE))

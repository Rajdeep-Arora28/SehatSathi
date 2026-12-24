"""Add, find, preview and delete bill and policy text."""
from __future__ import annotations

import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json
from app.formatting import when
from app.views.common import (chip, doc_name, esc, flash, language, load_examples, nav_button, show_error,
                              stretch, t)

PAGE_SIZE = 10
MAX_BYTES = 8 * 1024 * 1024


def _upload(kind: str) -> None:
    st.subheader(t(f"add_{kind}"))
    version = st.session_state.get(f"upload_version_{kind}", 0)
    upload = st.file_uploader(t(f"choose_{kind}"), type=["txt", "md", "csv", "pdf"], key=f"upload_{kind}_{version}")
    if kind == "bill":
        st.caption(t("bill_format"))
        st.code("Room charge | 2500\nBlood test | 850", language="text")
    if not st.button(t(f"save_{kind}"), key=f"save_{kind}", type="primary", disabled=upload is None):
        return
    content = upload.getvalue()
    if len(content) > MAX_BYTES:
        st.error(t("err_too_large"))
        return
    try:
        with st.spinner(t("reading_file")):
            saved = call("POST", "/api/documents/upload", data={"kind": kind}, timeout=60,
                         files={"file": (upload.name, content, upload.type or "application/octet-stream")}).json()
    except ApiError as error:
        show_error(error)
        return
    st.session_state[f"upload_version_{kind}"] = version + 1  # empties the file picker
    flash("success", "uploaded", name=saved["title"], count=saved["characters_extracted"])
    st.rerun()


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


def _card(doc: dict) -> None:
    doc_id = doc["id"]
    with st.container(border=True, key=f"card_doc_{doc_id}"):
        st.markdown(f'{chip(t(doc["kind"]), "plain")}<div class="ss-title">{esc(doc_name(doc["title"]))}</div>'
                    f'<div class="ss-meta">{esc(t("added", when=when(doc["created_at"], language())))} · {esc(doc["title"])}</div>',
                    unsafe_allow_html=True)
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
    st.header(t("nav_documents"))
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
    except ApiError as error:
        show_error(error)
        st.button(t("retry"))
        return
    if not documents:
        st.info(t("documents_empty"))
        return
    search_column, kind_column = st.columns([0.65, 0.35])
    query = search_column.text_input(t("find_document"), key="doc_search", placeholder=t("find_placeholder")).casefold()
    kind = kind_column.selectbox(t("show"), ["all", "bill", "policy"], key="doc_kind",
                                 format_func=lambda value: t("all_documents" if value == "all" else value))
    visible = [d for d in documents if kind in ("all", d["kind"])
               and query in f"{d['title']} {doc_name(d['title'])} {t(d['kind'])}".casefold()]
    st.caption(t("showing", shown=len(visible), total=len(documents)))
    limit = st.session_state.get("doc_limit", PAGE_SIZE)
    for doc in visible[:limit]:
        _card(doc)
    if len(visible) > limit:
        st.button(t("show_more"), on_click=_set, args=("doc_limit", limit + PAGE_SIZE))

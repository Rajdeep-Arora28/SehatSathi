"""Document questions with visible evidence and explicit provider consent."""
import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call, get_json
from app.views.common import doc_label, language, show_error, t
from app.views.design import page_heading


def render():
    page_heading(t("nav_assistant"), "assistant")
    st.write(t("assistant_intro"))
    st.caption(t("assistant_disclaimer"))
    try:
        config = get_json("/api/assistant/config")
        docs = get_json("/api/documents")
        claims = get_json("/api/claims")
        conversations = get_json("/api/assistant/conversations")
    except ApiError as error:
        show_error(error)
        return
    version = st.session_state.get("chat_version", 0)
    ids = [None] + [c["id"] for c in conversations]
    active = st.session_state.get("active_chat")
    selected = st.selectbox(t("assistant_history"), ids, index=ids.index(active) if active in ids else 0,
        format_func=lambda value: value[:8] if value else t("new_conversation"), key=f"chat_select_{version}")
    st.session_state["active_chat"] = selected
    if selected:
        try:
            messages = get_json(f"/api/assistant/conversations/{selected}")["messages"]
        except ApiError as error:
            show_error(error)
            return
        for message in messages:
            with st.chat_message(message["role"]):
                st.text(message["content"])
                meta = message["metadata"]
                if message["role"] == "assistant":
                    st.caption(t("assistant_external_mode" if meta.get("mode") == "external" else "assistant_local"))
                    if meta.get("warning"):
                        st.warning(t("assistant_fallback"))
                    if meta.get("sources"):
                        st.caption(t("assistant_sources"))
                    for source in meta.get("sources", []):
                        with st.expander(f"{source['title']} · {source['page'] or '—'}"):
                            st.text(source["text"])
        if st.button(t("assistant_delete")):
            try:
                call("DELETE", f"/api/assistant/conversations/{selected}")
            except ApiError as error:
                show_error(error)
            else:
                st.session_state["active_chat"] = None
                st.session_state["chat_version"] = version + 1
                st.rerun()

    with st.expander(t("assistant_scope"), expanded=not selected):
        policies = {d["id"]: d for d in docs if d["kind"] == "policy"}
        bills = {d["id"]: d for d in docs if d["kind"] == "bill"}
        policy_ids = st.multiselect(t("assistant_policies"), list(policies), default=list(policies)[:5],
                                    max_selections=5, format_func=lambda x: doc_label(policies[x]))
        bill_id = st.selectbox(t("assistant_bill"), [None, *bills],
                               format_func=lambda x: doc_label(bills[x]) if x else t("none"))
        claim_ids = {c["id"]: c for c in claims}
        claim_id = st.selectbox(t("assistant_claim"), [None, *claim_ids],
                                format_func=lambda x: x[:8] if x else t("none"))
    if SYNTHETIC_ONLY:
        pairs = config["sample_questions"]
        question = st.selectbox(t("assistant_question"), list(pairs),
                                format_func=lambda x: pairs[x][1 if language() == "Hindi" else 0])
        question = pairs[question][1 if language() == "Hindi" else 0]
    else:
        question = st.text_input(t("assistant_question"), max_chars=1000)
    consent = False
    if config["external_available"]:
        consent = st.checkbox(t("assistant_external"), key=f"consent_{version}")
    if st.button(t("assistant_send"), type="primary", disabled=not question or len(question.strip()) < 3):
        try:
            with st.spinner(t("loading")):
                result = call("POST", "/api/assistant/ask", timeout=45, json={
                    "question": question, "language": language(), "policy_ids": policy_ids,
                    "bill_id": bill_id, "claim_id": claim_id, "conversation_id": selected,
                    "allow_external": consent}).json()
        except ApiError as error:
            show_error(error)
        else:
            st.session_state["active_chat"] = result["conversation_id"]
            st.session_state["chat_version"] = version + 1
            st.rerun()

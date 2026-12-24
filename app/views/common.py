"""Shared pieces used by several screens."""
from __future__ import annotations

from html import escape

import streamlit as st

from app.client import SYNTHETIC_ONLY, ApiError, call
from app.formatting import when
from app.i18n import TEXT
from app.product_copy import COPY

LANGUAGES = {"English": "English", "Hindi": "हिन्दी"}
PAGES = ("home", "documents", "review", "compare", "assistant", "claims", "history", "settings", "help")
SAMPLE_TITLES = {"sample_bill.txt": "sample_bill_name", "sample_policy.txt": "sample_policy_name"}
CATEGORIES = {
    "Room and care": "cat_room", "Medicines": "cat_medicines", "Tests and procedures": "cat_tests",
    "Consultation": "cat_consultation", "Other": "cat_other",
}


def language() -> str:
    return st.session_state.get("language", "English")


def t(key: str, **values) -> str:
    text = COPY[language()].get(key) or TEXT[language()].get(key) or COPY["English"].get(key) or TEXT["English"].get(key, key)
    return text.format(**values) if values else text


def stretch() -> dict:
    """Full-width widgets across the supported Streamlit range (1.40 to 1.x)."""
    major, minor = (int(part) for part in st.__version__.split(".")[:2])
    return {"width": "stretch"} if (major, minor) >= (1, 46) else {"use_container_width": True}


def html(markup: str) -> None:
    """Render our own markup. Every dynamic value must be passed through `esc` first."""
    st.markdown(markup, unsafe_allow_html=True)


def esc(value) -> str:
    # `$` would otherwise start a maths span inside Streamlit markdown.
    return escape(str(value)).replace("$", "&#36;")


def chip(label: str, tone: str) -> str:
    return f'<span class="ss-chip {tone}">{esc(label)}</span>'


def doc_name(title: str) -> str:
    return t(SAMPLE_TITLES[title]) if title in SAMPLE_TITLES else title


def doc_label(doc: dict) -> str:
    return f"{doc_name(doc['title'])} · {when(doc.get('created_at'), language())}"


def category_name(category: str) -> str:
    return t(CATEGORIES[category]) if category in CATEGORIES else category


def go(page: str, **state) -> None:
    st.session_state["page"] = page
    st.session_state.update(state)


def flash(kind: str, key: str, **values) -> None:
    """Queue a message that survives the next rerun."""
    st.session_state["flash"] = (kind, key, values)


def show_flash() -> None:
    message = st.session_state.pop("flash", None)
    if message:
        kind, key, *rest = message
        getattr(st, kind)(t(key, **(rest[0] if rest else {})))


def show_error(error: ApiError) -> None:
    st.error(t(error.key))


def nav_button(label: str, page: str, key: str, primary: bool = False, **state) -> None:
    st.button(label, key=key, type="primary" if primary else "secondary", on_click=go, args=(page,), kwargs=state)


def load_examples(key: str, primary: bool = True) -> None:
    """Button for the bundled example bill and policy (safe to press repeatedly)."""
    if st.button(t("load_examples"), key=key, type="primary" if primary else "secondary"):
        try:
            with st.spinner(t("loading")):
                call("POST", "/api/demo/sample-workspace")
        except ApiError as error:
            show_error(error)
            return
        flash("success", "examples_loaded")
        st.rerun()


def privacy_notice() -> None:
    html(f'<div class="ss-notice" role="note">{esc(t("notice_public" if SYNTHETIC_ONLY else "notice_local"))}</div>')

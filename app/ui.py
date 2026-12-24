"""SehatSathi interface: page setup, header, navigation and routing."""
import sys
from pathlib import Path

import streamlit as st

# `streamlit run app/ui.py` puts app/ on the import path, not the project root.
ROOT = str(Path(__file__).resolve().parent.parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import theme
from app.client import ApiError, call, get_json, prepare_session, sign_out
from app.views import assistant_page, auth, claims, compare_page, documents, help_page, history, home, review, settings
from app.views.common import LANGUAGES, PAGES, esc, html, language, privacy_notice, show_flash, t

SCREENS = {"home": home, "documents": documents, "review": review, "compare": compare_page, "assistant": assistant_page,
           "claims": claims, "history": history, "settings": settings, "help": help_page}


def _save_language() -> None:
    if st.session_state.get("auth_token"):
        try:
            call("PUT", "/api/preferences", json={"language": st.session_state["language"]})
        except ApiError:
            st.session_state["language_save_failed"] = True


def _header() -> None:
    brand, controls = st.columns([0.7, 0.3], vertical_alignment="center")
    with controls:
        # Read first so the brand line below is drawn in the chosen language.
        st.selectbox("Language / भाषा", list(LANGUAGES), format_func=LANGUAGES.get, key="language", on_change=_save_language)
    with brand:
        html(f'<div class="ss-brand"><div class="ss-mark" aria-hidden="true">सा</div><div>'
             f'<div class="ss-brand-name">{esc(t("title"))}</div><div class="ss-brand-sub">{esc(t("subtitle"))}</div></div></div>')


def _navigate(key: str) -> None:
    st.session_state["page"] = st.session_state[key]


def main() -> None:
    st.set_page_config(page_title="SehatSathi", page_icon="💚", layout="wide")
    prepare_session()
    theme.apply()
    if st.session_state.get("auth_token") and not st.session_state.get("preferences_loaded"):
        try:
            st.session_state["language"] = get_json("/api/preferences")["language"]
            st.session_state["preferences_loaded"] = True
        except ApiError:
            pass
    # Streamlit forgets a widget's value if a run ends before drawing it; re-assigning keeps the choice.
    st.session_state["language"] = language()
    _header()
    if st.session_state.pop("language_save_failed", False):
        st.warning(t("err_server"))
    privacy_notice()
    show_flash()

    if not st.session_state.get("auth_token"):
        auth.render()
    else:
        page = st.session_state.setdefault("page", PAGES[0])
        # The key changes with page and language so buttons elsewhere can move the selection.
        nav_key = f"nav_{page}_{language()}"
        with st.container(key="main_nav"):
            st.radio(t("navigation"), PAGES, index=PAGES.index(page), horizontal=True, label_visibility="collapsed",
                     format_func=lambda value: t(f"nav_{value}"), key=nav_key, on_change=_navigate, args=(nav_key,))
        SCREENS[page].render()
        if page != "help":
            st.button(t("sign_out"), key="footer_sign_out", on_click=sign_out)

    html(f'<div class="ss-footer">{esc(t("footer"))}</div>')


main()

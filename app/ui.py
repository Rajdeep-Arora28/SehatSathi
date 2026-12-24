"""SehatSathi interface: page setup, header, navigation and routing."""
import sys
from pathlib import Path

import streamlit as st

# `streamlit run app/ui.py` puts app/ on the import path, not the project root.
ROOT = str(Path(__file__).resolve().parent.parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import theme
from app.client import SYNTHETIC_ONLY, ApiError, call, get_json, prepare_session, sign_out
from app.views import assistant_page, auth, claims, compare_page, documents, help_page, history, home, review, settings
from app.views.common import LANGUAGES, PAGES, esc, html, language, privacy_notice, show_flash, t
from app.views.design import local
from app.visuals import brand

SCREENS = {"home": home, "documents": documents, "review": review, "compare": compare_page, "assistant": assistant_page,
           "claims": claims, "history": history, "settings": settings, "help": help_page}


def _save_language() -> None:
    if st.session_state.get("auth_token"):
        try:
            call("PUT", "/api/preferences", json={"language": st.session_state["language"]})
        except ApiError:
            st.session_state["language_save_failed"] = True


def _language_control() -> None:
    st.selectbox("Language / भाषा", list(LANGUAGES), format_func=LANGUAGES.get, key="language", on_change=_save_language)


def _brand() -> None:
    html(brand(local("HEALTH WORKSPACE", "स्वास्थ्य कार्यस्थल")))


def _sidebar(page: str) -> None:
    with st.sidebar:
        _brand()
        html(f'<div class="ss-nav-label">{esc(local("Workspace", "कार्यस्थल"))}</div>')
        nav_key = f"nav_{page}_{language()}"
        with st.container(key="main_nav"):
            st.radio(t("navigation"), PAGES, index=PAGES.index(page), label_visibility="collapsed",
                     format_func=lambda value: t(f"nav_{value}"), key=nav_key, on_change=_navigate, args=(nav_key,))
        st.divider()
        _language_control()
        st.button(t("sign_out"), key="sidebar_sign_out", on_click=sign_out)


def _topline(page: str) -> None:
    status = local("Example workspace", "उदाहरण कार्यस्थल") if SYNTHETIC_ONLY else local("Private workspace", "निजी कार्यस्थल")
    html(f'<div class="ss-topline"><span>{esc(local("Workspace", "कार्यस्थल"))} / '
         f'<b>{esc(t(f"nav_{page}"))}</b></span><span class="ss-status"><i class="ss-live-dot"></i>{esc(status)}</span></div>')


def _reset_scroll(page: str) -> None:
    if st.session_state.get("rendered_page") != page:
        st.session_state["rendered_page"] = page
        # The workspace uses one Streamlit page, so reset the main scroll on navigation.
        st.components.v1.html(
            """<script>
            try {
              const main = window.parent.document.querySelector('[data-testid="stMain"]');
              if (main) main.scrollTo(0, 0);
            } catch (_) {}
            </script>""", height=0, width=0)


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
    if st.session_state.get("auth_token"):
        page = st.session_state.setdefault("page", PAGES[0])
        _sidebar(page)
        _reset_scroll(page)
        _topline(page)
    else:
        brand_col, language_col = st.columns([0.72, 0.28], vertical_alignment="center")
        with brand_col:
            _brand()
        with language_col:
            _language_control()
    if st.session_state.pop("language_save_failed", False):
        st.warning(t("err_server"))
    privacy_notice()
    show_flash()

    if not st.session_state.get("auth_token"):
        auth.render()
    else:
        SCREENS[page].render()

    html(f'<div class="ss-footer">{esc(t("footer"))}</div>')


main()

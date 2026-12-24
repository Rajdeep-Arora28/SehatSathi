"""Load the shared interface styles and navigation icons."""
from pathlib import Path
from urllib.parse import quote

import streamlit as st

from app.visuals import ICONS


def apply() -> None:
    css = Path(__file__).with_name("interface.css").read_text(encoding="utf-8")
    for index, name in enumerate(("home", "documents", "review", "compare", "assistant", "claims", "history", "settings", "help"), 1):
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'
        uri = "data:image/svg+xml," + quote(svg, safe="")
        css += f'\n.st-key-main_nav [role="radiogroup"] label:has(input[value="{index - 1}"])::before {{ mask-image:url("{uri}"); }}'
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

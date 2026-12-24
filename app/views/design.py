"""Shared presentation components for the workspace."""
from app.views.common import esc, html, language, t
from app.visuals import banner, icon


def local(english: str, hindi: str) -> str:
    return hindi if language() == "Hindi" else english


def page_heading(title: str, symbol: str) -> None:
    section = local("Workspace", "कार्यस्थल")
    html(f'<div class="ss-page-heading"><div class="ss-page-icon">{icon(symbol)}</div>'
         f'<div><small>{esc(section)}</small><h1>{esc(title)}</h1></div></div>')


def overview_banner(name: str) -> None:
    html(banner(local("Health finance overview", "स्वास्थ्य खर्च का अवलोकन"),
                t("hello", name=name),
                local("Your bills, policies and claim preparation in one clear view.",
                      "बिल, पॉलिसी और दावे की तैयारी एक ही जगह देखें।")))

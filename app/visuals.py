"""Small, original SVG illustrations and interface icons."""
from html import escape

ICONS = {
    "home": '<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/>',
    "documents": '<path d="M6 3h8l5 5v13H6z"/><path d="M14 3v6h5M9 13h7M9 17h7"/>',
    "review": '<path d="M9 4H5v17h14V4h-4"/><rect x="9" y="2" width="6" height="4" rx="1"/><path d="m8 13 3 3 5-6"/>',
    "compare": '<path d="M3 7h16l-3-3m5 13H5l3 3M19 7l-3 3M5 17l3-3"/>',
    "assistant": '<path d="M4 5h16v12H9l-5 4z"/><path d="M8 10h8M8 13h5"/>',
    "claims": '<rect x="4" y="6" width="16" height="15" rx="2"/><path d="M8 6V3h8v3m-8 8 3 3 5-6"/>',
    "history": '<path d="M3 12a9 9 0 1 0 2-6M3 4v5h5m4-3v6l4 3"/>',
    "settings": '<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0 1 16 0v2"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.7 2.7 0 0 1 5.3 1c0 2-2.8 2.5-2.8 4m0 3h.01"/>',
    "wallet": '<path d="M4 7V5l13-2v4M4 7h16v13H4z"/><path d="M20 12h-6v4h6m-3-2h.01"/>',
    "shield": '<path d="m12 2 8 3v6c0 5-3.5 8-8 11-4.5-3-8-6-8-11V5z"/><path d="m8 12 3 3 5-6"/>',
    "heart": '<path d="M20.5 8.5c0 4-4.3 7.5-8.5 11-4.2-3.5-8.5-7-8.5-11a4.7 4.7 0 0 1 8.5-2.7 4.7 4.7 0 0 1 8.5 2.7z"/><path d="M5 12h4l2-4 2 7 2-3h4"/>',
    "spark": '<path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z"/>',
    "arrow": '<path d="M4 12h15m-6-6 6 6-6 6"/>',
}


def icon(name: str, size: int = 24) -> str:
    return (f'<svg aria-hidden="true" width="{size}" height="{size}" viewBox="0 0 24 24" '
            f'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICONS[name]}</svg>')


def brand(subtitle: str) -> str:
    return ('<div class="ss-brand"><div class="ss-brand-mark">' + icon("heart", 28) + '</div>'
            f'<div><strong>SehatSathi</strong><small>{escape(subtitle)}</small></div></div>')


def illustration() -> str:
    """Decorative artwork for the welcome and overview panels."""
    return """
    <svg class="ss-art" viewBox="0 0 390 240" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id="ss-paper" x1="0" y1="0" x2="1" y2="1">
          <stop stop-color="#fff"/><stop offset="1" stop-color="#D9F3EA"/>
        </linearGradient>
        <linearGradient id="ss-orb" x1="0" y1="0" x2="1" y2="1">
          <stop stop-color="#71E4C1"/><stop offset="1" stop-color="#2DAF9C"/>
        </linearGradient>
      </defs>
      <circle cx="222" cy="116" r="102" fill="#14776F"/>
      <circle cx="222" cy="116" r="88" stroke="#7BD7BF" stroke-opacity=".45" stroke-dasharray="3 6"/>
      <path d="M27 174c57-39 79-31 119-19s72 16 114-7 70-26 104-16"
            stroke="#64CDB4" stroke-opacity=".42" stroke-width="2"/>
      <path d="M18 189c60-42 91-30 130-18s77 18 117-5 67-28 112-18"
            stroke="#64CDB4" stroke-opacity=".26" stroke-width="2"/>
      <g transform="rotate(-9 190 111)">
        <rect x="133" y="33" width="111" height="164" rx="12" fill="#082F35" fill-opacity=".3" transform="translate(4 5)"/>
        <rect x="133" y="33" width="111" height="164" rx="12" fill="url(#ss-paper)"/>
        <rect x="162" y="24" width="54" height="18" rx="6" fill="#F7B75D"/>
        <rect x="149" y="53" width="32" height="30" rx="8" fill="#B3E8D8"/>
        <path d="M165 59v18m-9-9h18" stroke="#12766C" stroke-width="4" stroke-linecap="round"/>
        <path d="M149 97h78m-78 12h62m-62 12h73m-73 12h48" stroke="#8BBDB2" stroke-width="4" stroke-linecap="round"/>
        <rect x="149" y="149" width="77" height="30" rx="7" fill="#C5EBDD"/>
        <path d="m158 165 7 6 12-13" stroke="#158471" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M185 161h31m-31 8h22" stroke="#65AC99" stroke-width="3" stroke-linecap="round"/>
      </g>
      <g transform="rotate(8 274 155)">
        <rect x="231" y="128" width="91" height="65" rx="12" fill="#083E3D" fill-opacity=".28" transform="translate(3 5)"/>
        <rect x="231" y="128" width="91" height="65" rx="12" fill="#fff"/>
        <path d="M245 177v-12m12 12v-23m12 23v-17m12 17v-30" stroke="#38AF98" stroke-width="7" stroke-linecap="round"/>
        <path d="M296 151h13m-13 9h10" stroke="#A5CFC4" stroke-width="3" stroke-linecap="round"/>
      </g>
      <circle cx="284" cy="62" r="23" fill="url(#ss-orb)"/>
      <path d="M272 62h7l4-8 5 16 4-8h6" stroke="#075D55" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="98" cy="77" r="5" fill="#F7B75D"/>
      <path d="M327 91v12m-6-6h12M110 133v8m-4-4h8" stroke="#B8F5DD" stroke-width="2.5" stroke-linecap="round"/>
    </svg>"""


def banner(kicker: str, title: str, description: str, welcome: bool = False) -> str:
    cls = "ss-hero ss-hero-welcome" if welcome else "ss-hero"
    return (f'<section class="{cls}"><div class="ss-hero-copy"><div class="ss-eyebrow">'
            f'<span class="ss-live-dot"></span>{escape(kicker)}</div><h1>{escape(title)}</h1>'
            f'<p>{escape(description)}</p></div>{illustration()}</section>')


def metric(name: str, value: str, symbol: str, tone: str) -> str:
    return (f'<div class="ss-metric ss-tone-{tone}"><div class="ss-metric-icon">{icon(symbol)}</div>'
            f'<div class="ss-metric-label">{escape(name)}</div><strong>{escape(value)}</strong></div>')

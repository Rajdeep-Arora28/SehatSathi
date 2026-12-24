"""Design tokens and the small amount of CSS Streamlit's theme cannot express.

Selectors target our own `ss-` classes, Streamlit `key=` classes (`st-key-*`), or
stable `data-testid` attributes. Core colours live in `.streamlit/config.toml`.
"""
import streamlit as st

CSS = """
<style>
:root {
  --ss-ink:#14303A; --ss-muted:#475E66; --ss-teal:#0E5A60; --ss-teal-soft:#E4F0EF;
  --ss-marigold:#E59A2F; --ss-surface:#FFFFFF; --ss-line:#DDD6C9;
  --ss-warn-ink:#704300; --ss-warn-bg:#FFF1D6; --ss-ok-ink:#17533A; --ss-ok-bg:#E2F1E8;
}
html, body, .stApp { font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", "Noto Sans Devanagari", sans-serif; }
.block-container { max-width:1080px; padding-top:3.5rem; padding-bottom:3rem; }
.stApp h1, .stApp h2, .stApp h3 { color:var(--ss-ink); line-height:1.3; }
.stApp h1 { font-size:1.9rem; } .stApp h2 { font-size:1.45rem; } .stApp h3 { font-size:1.12rem; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color:var(--ss-muted); opacity:1; }

.ss-brand { display:flex; align-items:center; gap:.7rem; }
.ss-mark { width:2.5rem; height:2.5rem; border-radius:.8rem .8rem .8rem .2rem; background:var(--ss-teal); color:#fff;
  display:grid; place-items:center; font-weight:700; font-size:1.15rem; border-bottom:4px solid var(--ss-marigold); }
.ss-brand-name { font-size:1.4rem; font-weight:750; color:var(--ss-ink); line-height:1.15; }
.ss-brand-sub { color:var(--ss-muted); font-size:.85rem; }
.ss-notice { border-left:4px solid var(--ss-marigold); background:var(--ss-warn-bg); color:var(--ss-warn-ink);
  padding:.6rem .9rem; border-radius:.5rem; font-size:.92rem; margin:.25rem 0 .5rem; }
.ss-lead { font-size:1.08rem; color:var(--ss-muted); max-width:38rem; }

/* Navigation: a real radio group, drawn as tabs. Selectors cover old and new Streamlit markup. */
.st-key-main_nav [role="radiogroup"] { gap:.35rem; flex-wrap:wrap; border-bottom:1px solid var(--ss-line); padding-bottom:.6rem; width:100%; }
.st-key-main_nav [role="radiogroup"] label { margin:0; padding:.45rem .9rem; border-radius:999px; min-height:2.6rem; display:flex; align-items:center; }
.st-key-main_nav label[data-baseweb="radio"] > div:first-child,
.st-key-main_nav [role="radiogroup"] label div:has(+ [data-testid="stMarkdownContainer"]) { display:none; }
.st-key-main_nav [role="radiogroup"] label:hover { background:var(--ss-teal-soft); }
.st-key-main_nav [role="radiogroup"] label:has(input:checked) { background:var(--ss-teal); }
.st-key-main_nav [role="radiogroup"] label:has(input:checked) p { color:#fff; font-weight:650; }
.st-key-main_nav [role="radiogroup"] label:has(input:focus-visible) { outline:3px solid var(--ss-marigold); outline-offset:2px; }
.st-key-main_nav, .st-key-main_nav [data-testid="stElementContainer"], .st-key-main_nav [data-testid="stRadio"] { width:100% !important; }

.stApp button { min-height:2.75rem; border-radius:.7rem; }
.stApp button:focus-visible, .stApp input:focus-visible, .stApp summary:focus-visible { outline:3px solid var(--ss-marigold); outline-offset:2px; }
.stApp [data-testid="stForm"], .stApp [data-testid="stExpander"] details { background:var(--ss-surface); border-color:var(--ss-line); }
[class*="st-key-card_"], [data-testid="stVerticalBlockBorderWrapper"]:has(> div > [class*="st-key-card_"]) { background:var(--ss-surface); }
.stApp [data-testid="stTextInputRootElement"], .stApp [data-testid="stNumberInputContainer"],
.stApp [data-testid="stSelectbox"] [role="group"], .stApp [data-baseweb="input"], .stApp [data-baseweb="select"] > div {
  background:var(--ss-surface); border:1px solid #857F72; }
.stApp [data-testid="stTextInputRootElement"] input, .stApp [data-testid="stNumberInputContainer"] input,
.stApp [data-testid="stSelectbox"] input { background:var(--ss-surface); }

.ss-steps { list-style:none; padding:0; margin:.5rem 0 1rem; display:grid; gap:.6rem; grid-template-columns:repeat(auto-fit,minmax(13rem,1fr)); }
.ss-steps li { margin:0; background:var(--ss-surface); border:1px solid var(--ss-line); border-radius:.9rem; padding:.85rem 1rem; }
.ss-steps li.done { border-color:#8DBDA3; background:var(--ss-ok-bg); }
.ss-steps li.next { border:2px solid var(--ss-teal); }
.ss-steps b { display:block; color:var(--ss-ink); }
.ss-steps span { display:block; color:var(--ss-muted); font-size:.88rem; }
.ss-steps em { display:block; font-style:normal; font-weight:650; font-size:.8rem; color:var(--ss-teal); margin-bottom:.2rem; }
.ss-steps li.done em { color:var(--ss-ok-ink); }

.ss-stats { display:flex; flex-wrap:wrap; gap:.6rem; margin:.25rem 0 1rem; }
.ss-stat { flex:1 1 9rem; background:var(--ss-surface); border:1px solid var(--ss-line); border-radius:.9rem; padding:.7rem 1rem; }
.ss-stat span { display:block; color:var(--ss-muted); font-size:.85rem; }
.ss-stat b { display:block; color:var(--ss-ink); font-size:1.5rem; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }

.ss-chip { display:inline-block; border-radius:999px; padding:.12rem .65rem; font-size:.8rem; font-weight:650; margin:0 .3rem .2rem 0; }
.ss-chip.ok { background:var(--ss-ok-bg); color:var(--ss-ok-ink); }
.ss-chip.warn { background:var(--ss-warn-bg); color:var(--ss-warn-ink); }
.ss-chip.plain { background:var(--ss-teal-soft); color:#0A464B; }
.ss-title { font-weight:700; color:var(--ss-ink); font-size:1.02rem; overflow-wrap:anywhere; }
.ss-meta { color:var(--ss-muted); font-size:.87rem; overflow-wrap:anywhere; }
.ss-quote { border-left:3px solid var(--ss-teal); padding:.15rem .75rem; margin:.3rem 0; color:var(--ss-ink); overflow-wrap:anywhere; }
.ss-bar { margin:.45rem 0; }
.ss-bar div:first-child { display:flex; justify-content:space-between; gap:.75rem; font-size:.92rem; color:var(--ss-ink); }
.ss-bar .track { height:.5rem; background:#EAE4D8; border-radius:1rem; overflow:hidden; }
.ss-bar .fill { height:100%; background:var(--ss-teal); }
.ss-footer { border-top:1px solid var(--ss-line); margin-top:2rem; padding-top:.8rem; color:var(--ss-muted); font-size:.85rem; }

@media (max-width:640px) {
  .block-container { padding-left:1rem; padding-right:1rem; }
  .stApp h1 { font-size:1.55rem; }
  /* Only the form column has focusable controls, so keyboard order is unaffected. */
  .st-key-welcome [data-testid="stHorizontalBlock"] { flex-direction:column-reverse; }
  .st-key-main_nav [role="radiogroup"] > label { padding:.35rem .7rem; }
}
@media (prefers-reduced-motion:reduce) { * { transition:none !important; animation:none !important; } }
</style>
"""


def apply() -> None:
    st.markdown(CSS, unsafe_allow_html=True)

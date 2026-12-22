import requests
import streamlit as st
from app.i18n import TEXT

st.set_page_config(page_title="SehatSathi", page_icon="💚", layout="wide")
st.markdown("""
<style>
  :root {--ink:#143447;--teal:#087e8b;--mint:#e8f5f3;--line:#d7e5e8;}
  .stApp {background:linear-gradient(180deg,#f4faf9 0%,#f7f9fc 260px,#f7f9fc 100%);}
  .block-container {max-width:1280px;padding-top:1.5rem;padding-bottom:3rem;}
  [data-testid="stMetric"] {background:linear-gradient(145deg,#fff,#f0f8f7);border:1px solid var(--line);padding:1rem 1.1rem;border-radius:16px;box-shadow:0 3px 12px #1434470b;}
  [data-testid="stMetricLabel"] {color:#55717b;font-weight:600;}
  [data-testid="stMetricValue"] {color:var(--ink);font-weight:750;}
  [data-testid="stAlert"] {border-radius:14px;border:1px solid #d9e7e9;}
  [data-testid="stTabs"] button {font-weight:650;}
  [data-testid="stFileUploader"] {background:white;border:1px dashed #9ebfc3;border-radius:16px;padding:1rem;}
  .ss-hero {background:linear-gradient(120deg,#10394b 0%,#087e8b 65%,#25a89a 100%);border-radius:22px;padding:1.7rem 2rem;color:#fff;margin:.4rem 0 1.3rem;box-shadow:0 14px 35px #0b5c6d26;}
  .ss-eyebrow {font-size:.74rem;text-transform:uppercase;letter-spacing:.14em;color:#b7eeea;font-weight:750;}
  .ss-hero h1 {font-size:2.3rem;color:white;margin:.3rem 0 .1rem;letter-spacing:-.04em;}
  .ss-hero p {font-size:1.02rem;color:#e0f5f4;margin:0;}
  h1,h2,h3 {letter-spacing:-.025em;color:var(--ink);}
  div.stButton > button {border-radius:11px;font-weight:650;min-height:2.6rem;}
</style>
""", unsafe_allow_html=True)
API = st.sidebar.text_input("Local API URL", "http://localhost:8000")
language = st.sidebar.selectbox("Language / भाषा", ["English", "Hindi"])
copy = TEXT[language]
if "auth_token" not in st.session_state:
    st.session_state["auth_token"] = ""
if "auth_username" not in st.session_state:
    st.session_state["auth_username"] = ""
HEADERS = {"Authorization": f"Bearer {st.session_state['auth_token']}"} if st.session_state["auth_token"] else {}
st.markdown(f"""<div class="ss-hero"><div class="ss-eyebrow">Your healthcare paperwork companion</div><h1>{copy['title']}</h1><p>{copy['subtitle']}</p></div>""", unsafe_allow_html=True)
st.caption(copy["warning"])
try:
    summary = requests.get(f"{API}/api/summary", headers=HEADERS, timeout=5)
    if summary.ok:
        counts = summary.json()
        cards = st.columns(4)
        cards[0].metric("Bills", counts["bills"])
        cards[1].metric("Policies", counts["policies"])
        cards[2].metric("Analyses", counts["analyses"])
        cards[3].metric("Feedback", counts["feedback"])
except requests.RequestException:
    pass

def request(method: str, path: str, **kwargs):
    return requests.request(method, f"{API}{path}", headers=HEADERS, timeout=30, **kwargs)


def spreadsheet_safe(value) -> str:
    text = str(value if value is not None else "")
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else text

try:
    health = requests.get(f"{API}/health", timeout=3)
    if health.ok:
        st.sidebar.success("API connected")
    else:
        st.sidebar.error("API is not healthy")
except requests.RequestException:
    st.sidebar.error("Start the API at localhost:8000")

if not st.session_state["auth_token"]:
    st.header("Sign in to your local workspace")
    st.caption("Create a local account. Use a unique password; account data is stored in the local SQLite database.")
    username = st.text_input("Username", key="auth_user_input")
    password = st.text_input("Password (10 or more characters)", type="password", key="auth_password_input")
    auth_col1, auth_col2 = st.columns(2)
    for col, action, label in [(auth_col1, "login", "Sign in"), (auth_col2, "register", "Create account")]:
        if col.button(label, use_container_width=True):
            try:
                res = requests.post(f"{API}/api/auth/{action}", json={"username": username, "password": password}, timeout=10)
                if res.ok:
                    session = res.json()
                    st.session_state["auth_token"] = session["access_token"]
                    st.session_state["auth_username"] = session["username"]
                    st.rerun()
                st.error(res.json().get("detail", "Could not sign in."))
            except requests.RequestException as exc:
                st.error(f"Authentication unavailable: {exc}")
    st.stop()

st.sidebar.caption(f"Signed in as {st.session_state['auth_username']}")
if st.sidebar.button("Sign out"):
    try:
        requests.post(f"{API}/api/auth/logout", headers=HEADERS, timeout=5)
    finally:
        st.session_state["auth_token"] = ""
        st.session_state["auth_username"] = ""
        st.rerun()

tabs = st.tabs(copy["tabs"])
with tabs[0]:
    st.header(copy["documents"])
    col1, col2 = st.columns(2)
    for col, kind, label in [(col1, "bill", "Hospital bill"), (col2, "policy", "Insurance policy")]:
        with col:
            st.subheader(label)
            upload = st.file_uploader(f"Upload {kind} (TXT, MD, CSV, or text PDF)", type=["txt", "md", "csv", "pdf"], key=f"upload_{kind}")
            if upload and st.button(f"Save {kind}", key=f"save_{kind}"):
                try:
                    res = request("POST", "/api/documents/upload", data={"kind": kind}, files={"file": (upload.name, upload.getvalue(), upload.type or "application/octet-stream")})
                    res.raise_for_status()
                    st.success(f"Saved {upload.name}; extracted {res.json()['characters_extracted']} characters.")
                except requests.RequestException as exc:
                    st.error(f"Upload failed: {exc}")
    try:
        docs = request("GET", "/api/documents").json()
        if docs:
            st.dataframe(docs, use_container_width=True, hide_index=True)
            options = {f"{d['kind'].title()}: {d['title']} ({d['id'][:8]})": d["id"] for d in docs}
            selected = st.selectbox("Select a document to delete", list(options))
            if st.button("Preview extracted text"):
                try:
                    preview = request("GET", f"/api/documents/{options[selected]}/preview")
                    preview.raise_for_status()
                    st.session_state["document_preview"] = preview.json()
                except requests.RequestException as exc:
                    st.error(f"Could not load preview: {exc}")
            if st.session_state.get("document_preview"):
                preview = st.session_state["document_preview"]
                st.caption(preview["source_label"])
                st.code(preview["text"], language="text")
                if preview["truncated"]:
                    st.caption("Preview limited to the first 12,000 characters.")
            if st.button("Delete selected document"):
                res = request("DELETE", f"/api/documents/{options[selected]}")
                res.raise_for_status()
                st.rerun()
        else:
            st.caption("No saved documents yet. Upload a synthetic example above.")
    except requests.RequestException as exc:
        st.error(f"Could not load documents: {exc}")
    st.markdown("**Quick start:** the synthetic examples are in `data/synthetic/`. Upload `sample_policy.txt` and `sample_bill.txt`.")

with tabs[1]:
    st.header(copy["bill_review"])
    try:
        bills = request("GET", "/api/documents", params={"kind": "bill"}).json()
        if bills:
            choices = {f"{b['title']} - {b['id'][:8]}": b["id"] for b in bills}
            choice = st.selectbox("Choose a saved bill", list(choices))
            if st.button("Analyze against saved policies", type="primary"):
                res = request("POST", f"/api/documents/{choices[choice]}/analyze")
                res.raise_for_status()
                st.session_state["analysis"] = res.json()
            result = st.session_state.get("analysis")
            if result:
                st.caption(result["source_label"])
                edited = st.data_editor(result["items"], num_rows="dynamic", use_container_width=True, key="review_items")
                reviewed_total = sum(float(row.get("amount", 0)) for row in edited)
                st.metric("Total after your edits", f"₹{reviewed_total:,.2f}")
                if st.button(copy["save_review"]):
                    try:
                        saved = request("PUT", f"/api/analyses/{result['analysis_id']}/review", json={"items": edited})
                        saved.raise_for_status()
                        st.success(f"Review saved. Total: ₹{float(saved.json()['total']):,.2f}")
                    except requests.RequestException as exc:
                        st.error(f"Could not save review: {exc}")
                if result["possible_duplicates"]:
                    st.warning("Possible repeated lines need checking against the original: " + ", ".join(result["possible_duplicates"]))
                st.caption(result["disclaimer"])
                st.subheader(copy["checklist"])
                st.dataframe(result["claim_checklist"], use_container_width=True, hide_index=True)
                if result["policy_matches"]:
                    st.subheader("Potentially relevant policy text")
                    for match in result["policy_matches"]:
                        with st.expander(match["bill_item"]):
                            st.write(match["answer"])
                            for citation in match["citations"]:
                                st.caption(f"Source: {citation['title']} - page {citation['page']} ({citation['clause_id']})")
                            st.warning("Verify the exact clause in your policy schedule and with the insurer.")
                else:
                    st.info("No policy clause matched the bill items. No inference is made about coverage.")
                csv_content = "description,amount_inr,category,confidence,review_required\n" + "\n".join(
                    f'"{spreadsheet_safe(r.get("description", "")).replace(chr(34), chr(34)*2)}",{r.get("amount", 0)},"{spreadsheet_safe(r.get("category", "")).replace(chr(34), chr(34)*2)}",{r.get("confidence", 0)},{r.get("review_required", False)}' for r in edited)
                st.download_button("Download reviewed items CSV", csv_content, "sehatsaathi_review.csv", "text/csv")
        else:
            st.info("Upload a synthetic bill in My workspace first.")
    except requests.RequestException as exc:
        st.error(f"Could not load or analyze bill: {exc}")

with tabs[2]:
    st.header("Saved analyses")
    try:
        feedback_summary = request("GET", "/api/feedback").json()
        f1, f2, f3 = st.columns(3)
        f1.metric("Feedback entries", feedback_summary["count"])
        f2.metric("Helpful", feedback_summary["helpful"])
        f3.metric("Needs change", feedback_summary["needs_change"])
        if feedback_summary["entries"]:
            with st.expander("Recent feedback notes"):
                st.dataframe(feedback_summary["entries"], use_container_width=True, hide_index=True)
        history = request("GET", "/api/analyses").json()
        for analysis in history:
            result = analysis["result"]
            with st.expander(f"{analysis['created_at']} - total ₹{result.get('total', '?')}"):
                st.json(result)
                report = request("GET", f"/api/analyses/{analysis['id']}/report.pdf")
                if report.ok:
                    st.download_button("Download summary PDF", report.content,
                                       f"sehatsaathi-{analysis['id'][:8]}.pdf", "application/pdf",
                                       key=f"pdf_{analysis['id']}")
                case_export = request("GET", f"/api/analyses/{analysis['id']}/report.csv")
                if case_export.ok:
                    st.download_button("Download full case CSV", case_export.content,
                                       f"sehatsaathi-case-{analysis['id'][:8]}.csv", "text/csv",
                                       key=f"csv_{analysis['id']}")
                rating = st.radio("Was this analysis useful?", ["helpful", "needs-change"], horizontal=True, key=f"rating_{analysis['id']}")
                note = st.text_input("What should improve?", key=f"note_{analysis['id']}")
                if st.button("Save feedback", key=f"feedback_{analysis['id']}"):
                    res = request("POST", "/api/feedback", json={"analysis_id": analysis["id"], "rating": rating, "note": note})
                    res.raise_for_status()
                    st.success("Feedback saved.")
        if not history:
            st.caption("No analyses saved yet.")
    except requests.RequestException as exc:
        st.error(f"Could not load analysis history: {exc}")

with tabs[3]:
    st.header("What this demo does and does not do")
    st.markdown("""
    **Does:** store uploaded selectable text in a local SQLite database, parse simple bill lines, flag exact repeated entries for review, retrieve matching policy text by keywords, show source excerpts, export user-reviewed line items, and record feedback.

    **Does not:** provide production authentication, OCR for scanned images, medical advice, a coverage/payout decision, legal advice, automatic insurer contact, or production-grade privacy/security. The demo workspace label is not authentication. Use synthetic data only.
    """)
    st.divider()
    st.subheader("Delete local account and data")
    st.caption("This permanently removes this local account, its documents, analyses, feedback, and sessions from SQLite.")
    confirmation = st.text_input("Type DELETE to confirm", key="delete_account_confirmation")
    if st.button("Delete my account and data", type="secondary"):
        if confirmation != "DELETE":
            st.error("Type DELETE exactly to confirm.")
        else:
            try:
                response = request("DELETE", "/api/account")
                response.raise_for_status()
                st.session_state["auth_token"] = ""
                st.session_state["auth_username"] = ""
                st.success("Local account and associated data deleted.")
                st.rerun()
            except requests.RequestException as exc:
                st.error(f"Account deletion failed: {exc}")

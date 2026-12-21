import requests
import streamlit as st

API = "http://localhost:8000"
SAMPLE_BILL = "Room charge | 2500\nBlood test | 850\nMedicine pack | 420\nBlood test | 850"
SAMPLE_POLICY = [
    {"clause_id": "P-04", "title": "Room rent limit", "text": "Room rent is covered up to the eligible room category limit stated in the schedule.", "page": 4},
    {"clause_id": "P-09", "title": "Waiting period", "text": "Specified conditions are subject to the waiting period listed in the policy schedule.", "page": 9},
    {"clause_id": "P-12", "title": "Exclusions", "text": "Non-medical consumables listed in the policy are excluded unless an add-on applies.", "page": 12},
]

st.set_page_config(page_title="SehatSathi", page_icon="💚", layout="wide")
st.title("SehatSathi")
st.subheader("Healthcare expense and insurance navigator")
st.info("Document assistance only. No diagnosis, guaranteed coverage or payout, or automatic claim submission.")

bill_tab, policy_tab = st.tabs(["Bill review", "Policy text lookup"])
with bill_tab:
    st.write("Paste synthetic or anonymised line items as `description | amount`.")
    bill_text = st.text_area("Bill items", value=SAMPLE_BILL, height=140)
    if st.button("Extract for review", type="primary"):
        try:
            response = requests.post(f"{API}/api/bills/parse-text", json={"text": bill_text}, timeout=10)
            response.raise_for_status()
            result = response.json()
            st.caption(result["source_label"])
            edited = st.data_editor(result["items"], num_rows="dynamic", use_container_width=True, key="bill_review")
            total = sum(float(row.get("amount", 0)) for row in edited)
            st.metric("Reviewed total", f"₹{total:,.2f}")
            if result["possible_duplicates"]:
                st.warning("Possible repeated items: " + ", ".join(result["possible_duplicates"]))
            st.caption(result["disclaimer"])
            if st.button("Prepare CSV export"):
                export = requests.post(f"{API}/api/bills/export.csv", json={"text": bill_text}, timeout=10)
                export.raise_for_status()
                payload = export.json()
                st.download_button("Download review CSV", payload["content"], payload["filename"], "text/csv")
        except requests.RequestException as exc:
            st.error(f"API unavailable. Start FastAPI first. Details: {exc}")

with policy_tab:
    st.write("The current demo searches only the synthetic clauses below. Matches are evidence to review, not a coverage decision.")
    question = st.text_input("Question about the sample policy", "What does the policy say about room rent?")
    st.json(SAMPLE_POLICY)
    if st.button("Find relevant clauses"):
        try:
            response = requests.post(f"{API}/api/policies/retrieve", json={"question": question, "clauses": SAMPLE_POLICY}, timeout=10)
            response.raise_for_status()
            result = response.json()
            st.write(result["answer"])
            if result["citations"]:
                st.markdown("**Sources**")
                for clause in result["citations"]:
                    st.write(f"{clause['title']} - page {clause['page']} ({clause['clause_id']})")
            st.warning(result["disclaimer"])
        except requests.RequestException as exc:
            st.error(f"API unavailable. Start FastAPI first. Details: {exc}")

st.caption("Development uses synthetic documents only. OCR, authentication, and persistent storage are not implemented yet.")

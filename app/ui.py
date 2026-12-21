import streamlit as st
import requests

st.set_page_config(page_title="SehatSathi", page_icon="💚", layout="centered")
st.title("SehatSathi")
st.subheader("Healthcare expense and insurance navigator")
st.write(
    "Understand hospital bill items and organise the documents needed for an "
    "insurance claim, with sources and human review."
)
st.info(
    "This project is an educational document assistant. It does not diagnose, "
    "promise insurance coverage or reimbursement, or submit claims."
)
st.markdown("### First workflow")
st.write("Paste line items from a synthetic bill using `description | amount`, then review the parsed result.")
sample = "Room charge | 2500\nBlood test | 850\nMedicine pack | 420\nBlood test | 850"
bill_text = st.text_area("Synthetic bill text", value=sample, height=140)
if st.button("Parse for review", type="primary"):
    try:
        response = requests.post(
            "http://localhost:8000/api/bills/parse-text",
            json={"text": bill_text},
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()
        st.caption(result["source_label"])
        rows = result["items"]
        edited = st.data_editor(rows, num_rows="dynamic", use_container_width=True)
        st.metric("Extracted total", f"₹{result['total']}")
        if result["possible_duplicates"]:
            st.warning("Possible repeated line items need your review: " + ", ".join(result["possible_duplicates"]))
        st.write("Review and edit the table against the original document before using these values.")
    except requests.RequestException as exc:
        st.error(f"Could not reach the local API. Start it first. Details: {exc}")
st.caption("Development uses synthetic documents only.")

import streamlit as st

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
st.write("Bill upload and policy analysis will be added in small, reviewable steps.")
st.caption("Development uses synthetic documents only.")

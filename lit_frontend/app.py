import streamlit as st

st.set_page_config(
    page_title="Legal Intake & Triage",
    page_icon="\u2696\ufe0f",
    layout="wide",
    initial_sidebar_state="expanded",
)

# API base URL
API_URL = "http://localhost:8000"

# Store API URL in session state for pages to access
if "api_url" not in st.session_state:
    st.session_state.api_url = API_URL

# Sidebar navigation
st.sidebar.title("Legal Intake & Triage")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigate",
    ["Submit Request", "Dashboard", "Admin"],
    label_visibility="collapsed",
)

if page == "Submit Request":
    from pages.submit_request import render
    render()
elif page == "Dashboard":
    from pages.dashboard import render
    render()
elif page == "Admin":
    from pages.admin import render
    render()

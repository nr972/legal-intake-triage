import httpx
import streamlit as st


def render() -> None:
    st.header("Submit a Legal Request")
    st.markdown(
        "Fill out the form below to submit a new legal request. "
        "The system will automatically classify your request, assess urgency, "
        "and route it to the appropriate team member."
    )

    api_url = st.session_state.api_url

    with st.form("submit_request_form"):
        title = st.text_input(
            "Request Title",
            placeholder="Brief summary of your legal request",
            max_chars=200,
        )
        description = st.text_area(
            "Description",
            placeholder="Provide details about your request: what do you need, any deadlines, relevant parties, contract values, etc.",
            height=200,
            max_chars=5000,
        )

        col1, col2 = st.columns(2)
        with col1:
            requester_name = st.text_input(
                "Your Name", placeholder="Jane Smith"
            )
            requester_email = st.text_input(
                "Your Email", placeholder="jane.smith@company.com"
            )
        with col2:
            requester_department = st.text_input(
                "Department", placeholder="e.g., Engineering, Sales, HR"
            )

        submitted = st.form_submit_button("Submit Request", type="primary")

    if submitted:
        if not title or not description or not requester_name or not requester_email:
            st.error("Please fill in all required fields (title, description, name, email).")
            return

        with st.spinner("Analyzing your request..."):
            try:
                response = httpx.post(
                    f"{api_url}/api/requests",
                    json={
                        "title": title,
                        "description": description,
                        "requester_name": requester_name,
                        "requester_email": requester_email,
                        "requester_department": requester_department,
                    },
                    timeout=30.0,
                )
                response.raise_for_status()
                data = response.json()
            except httpx.ConnectError:
                st.error("Could not connect to the API server. Make sure it's running on port 8000.")
                return
            except httpx.HTTPStatusError as e:
                st.error(f"Error submitting request: {e.response.text}")
                return

        st.success("Request submitted successfully!")

        # Display triage results
        st.markdown("### Triage Results")

        col1, col2, col3 = st.columns(3)
        with col1:
            request_type = data.get("request_type", "Pending")
            st.metric("Request Type", request_type)
        with col2:
            urgency = data.get("urgency", "Pending")
            urgency_colors = {
                "low": "green",
                "medium": "orange",
                "high": "red",
                "critical": "red",
            }
            color = urgency_colors.get(urgency, "gray")
            st.markdown(f"**Urgency**")
            st.markdown(f":{color}[{urgency.upper() if urgency else 'PENDING'}]")
        with col3:
            assigned = data.get("assigned_member_name", "Unassigned")
            st.metric("Assigned To", assigned or "Unassigned")

        if data.get("urgency_reasoning"):
            st.info(f"**Urgency reasoning:** {data['urgency_reasoning']}")

        if data.get("extracted_details"):
            with st.expander("Extracted Details"):
                details = data["extracted_details"]
                for key, value in details.items():
                    st.markdown(f"- **{key.replace('_', ' ').title()}:** {value}")

        st.markdown(f"**Request ID:** #{data['id']} | **Status:** {data['status']} | **Method:** {data.get('classification_method', 'N/A')}")

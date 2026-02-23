import httpx
import streamlit as st


def render() -> None:
    st.header("Admin")
    api_url = st.session_state.api_url

    tab1, tab2, tab3 = st.tabs(["Request Types", "Team Members", "Routing Rules"])

    with tab1:
        _render_request_types(api_url)
    with tab2:
        _render_team_members(api_url)
    with tab3:
        _render_routing_rules(api_url)


def _api_get(url: str) -> list | dict | None:
    try:
        resp = httpx.get(url, timeout=10.0)
        resp.raise_for_status()
        return resp.json()
    except httpx.ConnectError:
        st.error("Could not connect to API server.")
        return None
    except httpx.HTTPStatusError as e:
        st.error(f"API error: {e.response.text}")
        return None


# --- Request Types ---


def _render_request_types(api_url: str) -> None:
    st.subheader("Request Types")

    types = _api_get(f"{api_url}/api/request-types?active_only=false")
    if types is None:
        return

    if types:
        import pandas as pd

        df = pd.DataFrame(types)
        df = df[["id", "name", "description", "is_active"]]
        st.dataframe(df, use_container_width=True, hide_index=True)

    # Add new type
    st.markdown("#### Add Request Type")
    with st.form("add_request_type"):
        name = st.text_input("Name", max_chars=100)
        description = st.text_input("Description", max_chars=500)
        add_submitted = st.form_submit_button("Add")

    if add_submitted and name:
        try:
            resp = httpx.post(
                f"{api_url}/api/request-types",
                json={"name": name, "description": description},
                timeout=10.0,
            )
            resp.raise_for_status()
            st.success(f"Added request type: {name}")
            st.rerun()
        except httpx.HTTPStatusError as e:
            st.error(f"Error: {e.response.json().get('detail', str(e))}")

    # Toggle active/inactive
    if types:
        st.markdown("#### Toggle Active Status")
        type_options = {f"{t['name']} ({'active' if t['is_active'] else 'inactive'})": t for t in types}
        selected = st.selectbox("Select type to toggle", list(type_options.keys()), key="toggle_type")
        if st.button("Toggle Active/Inactive", key="toggle_type_btn"):
            t = type_options[selected]
            try:
                resp = httpx.patch(
                    f"{api_url}/api/request-types/{t['id']}",
                    json={"is_active": not t["is_active"]},
                    timeout=10.0,
                )
                resp.raise_for_status()
                st.success(f"Updated {t['name']}")
                st.rerun()
            except httpx.HTTPStatusError as e:
                st.error(f"Error: {e.response.json().get('detail', str(e))}")


# --- Team Members ---


def _render_team_members(api_url: str) -> None:
    st.subheader("Team Members")

    members = _api_get(f"{api_url}/api/team?active_only=false")
    if members is None:
        return

    if members:
        import pandas as pd

        df = pd.DataFrame(members)
        df["specialties"] = df["specialties"].apply(lambda x: ", ".join(x) if x else "")
        df = df[["id", "name", "email", "specialties", "is_active"]]
        st.dataframe(df, use_container_width=True, hide_index=True)

    # Add new team member
    st.markdown("#### Add Team Member")
    with st.form("add_team_member"):
        name = st.text_input("Name", max_chars=200)
        email = st.text_input("Email")
        specialties = st.text_input(
            "Specialties (comma-separated)",
            placeholder="Contract review, NDA request",
        )
        add_submitted = st.form_submit_button("Add")

    if add_submitted and name and email:
        spec_list = [s.strip() for s in specialties.split(",") if s.strip()] if specialties else []
        try:
            resp = httpx.post(
                f"{api_url}/api/team",
                json={"name": name, "email": email, "specialties": spec_list},
                timeout=10.0,
            )
            resp.raise_for_status()
            st.success(f"Added team member: {name}")
            st.rerun()
        except httpx.HTTPStatusError as e:
            st.error(f"Error: {e.response.json().get('detail', str(e))}")

    # Toggle active/inactive
    if members:
        st.markdown("#### Toggle Active Status")
        member_options = {f"{m['name']} - {m['email']} ({'active' if m['is_active'] else 'inactive'})": m for m in members}
        selected = st.selectbox("Select member to toggle", list(member_options.keys()), key="toggle_member")
        if st.button("Toggle Active/Inactive", key="toggle_member_btn"):
            m = member_options[selected]
            try:
                resp = httpx.patch(
                    f"{api_url}/api/team/{m['id']}",
                    json={"is_active": not m["is_active"]},
                    timeout=10.0,
                )
                resp.raise_for_status()
                st.success(f"Updated {m['name']}")
                st.rerun()
            except httpx.HTTPStatusError as e:
                st.error(f"Error: {e.response.json().get('detail', str(e))}")


# --- Routing Rules ---


def _render_routing_rules(api_url: str) -> None:
    st.subheader("Routing Rules")

    rules = _api_get(f"{api_url}/api/routing-rules?active_only=false")
    types = _api_get(f"{api_url}/api/request-types")
    members = _api_get(f"{api_url}/api/team")
    if rules is None or types is None or members is None:
        return

    if rules:
        import pandas as pd

        df = pd.DataFrame(rules)
        df = df[["id", "request_type_name", "team_member_name", "priority", "is_active"]]
        df.columns = ["ID", "Request Type", "Team Member", "Priority", "Active"]
        st.dataframe(df, use_container_width=True, hide_index=True)

    # Add new routing rule
    st.markdown("#### Add Routing Rule")
    if not types or not members:
        st.warning("Need at least one request type and one team member to create routing rules.")
        return

    with st.form("add_routing_rule"):
        type_options = {t["name"]: t["id"] for t in types}
        member_options = {f"{m['name']} ({m['email']})": m["id"] for m in members}

        selected_type = st.selectbox("Request Type", list(type_options.keys()))
        selected_member = st.selectbox("Route To", list(member_options.keys()))
        priority = st.number_input("Priority (higher = preferred)", min_value=0, value=10)
        add_submitted = st.form_submit_button("Add Rule")

    if add_submitted:
        try:
            resp = httpx.post(
                f"{api_url}/api/routing-rules",
                json={
                    "request_type_id": type_options[selected_type],
                    "team_member_id": member_options[selected_member],
                    "priority": priority,
                },
                timeout=10.0,
            )
            resp.raise_for_status()
            st.success("Routing rule added!")
            st.rerun()
        except httpx.HTTPStatusError as e:
            st.error(f"Error: {e.response.json().get('detail', str(e))}")

    # Delete rule
    if rules:
        st.markdown("#### Delete Routing Rule")
        rule_options = {
            f"#{r['id']}: {r.get('request_type_name', 'Unknown')} -> {r.get('team_member_name', 'Unknown')} (priority {r['priority']})": r["id"]
            for r in rules
        }
        selected_rule = st.selectbox("Select rule to delete", list(rule_options.keys()), key="delete_rule")
        if st.button("Delete Rule", key="delete_rule_btn"):
            try:
                resp = httpx.delete(
                    f"{api_url}/api/routing-rules/{rule_options[selected_rule]}",
                    timeout=10.0,
                )
                resp.raise_for_status()
                st.success("Rule deleted!")
                st.rerun()
            except httpx.HTTPStatusError as e:
                st.error(f"Error: {e.response.json().get('detail', str(e))}")

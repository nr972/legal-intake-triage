import httpx
import streamlit as st


def render() -> None:
    st.header("Dashboard")

    api_url = st.session_state.api_url

    try:
        stats_resp = httpx.get(f"{api_url}/api/dashboard/stats", timeout=10.0)
        volume_resp = httpx.get(f"{api_url}/api/dashboard/volume-by-type", timeout=10.0)
        cycle_resp = httpx.get(f"{api_url}/api/dashboard/cycle-times", timeout=10.0)
        requests_resp = httpx.get(f"{api_url}/api/requests?limit=20", timeout=10.0)
        stats_resp.raise_for_status()
        volume_resp.raise_for_status()
        cycle_resp.raise_for_status()
        requests_resp.raise_for_status()
    except httpx.ConnectError:
        st.error("Could not connect to the API server. Make sure it's running on port 8000.")
        return
    except httpx.HTTPStatusError as e:
        st.error(f"Error loading dashboard data: {e}")
        return

    stats = stats_resp.json()
    volume = volume_resp.json()
    cycle_times = cycle_resp.json()
    recent_requests = requests_resp.json()

    # Key metrics row
    st.markdown("### Overview")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Queue Depth", stats["queue_depth"])
    with col2:
        st.metric("Total Requests", stats["total_requests"])
    with col3:
        st.metric("New", stats["by_status"].get("new", 0))
    with col4:
        st.metric("Resolved", stats["by_status"].get("resolved", 0))

    # Volume by type chart
    st.markdown("### Request Volume by Type")
    if volume:
        import pandas as pd

        df = pd.DataFrame(volume)
        st.bar_chart(df.set_index("request_type")["count"])
    else:
        st.info("No classified requests yet.")

    # Cycle times
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("### Average Cycle Times")
        if cycle_times:
            import pandas as pd

            df = pd.DataFrame(cycle_times)
            df.columns = ["Request Type", "Avg Hours", "Resolved Count"]
            df["Avg Days"] = (df["Avg Hours"] / 24).round(1)
            st.dataframe(
                df[["Request Type", "Avg Days", "Avg Hours", "Resolved Count"]],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No resolved requests yet to calculate cycle times.")

    with col_right:
        st.markdown("### Status Breakdown")
        if stats["by_status"]:
            import pandas as pd

            status_df = pd.DataFrame(
                [
                    {"Status": k.replace("_", " ").title(), "Count": v}
                    for k, v in stats["by_status"].items()
                ]
            )
            st.bar_chart(status_df.set_index("Status")["Count"])
        else:
            st.info("No requests yet.")

    # Recent requests table
    st.markdown("### Recent Requests")
    if recent_requests:
        import pandas as pd

        rows = []
        for r in recent_requests:
            urgency = r.get("urgency", "")
            rows.append(
                {
                    "ID": r["id"],
                    "Title": r["title"],
                    "Type": r.get("request_type", "Pending"),
                    "Urgency": urgency.upper() if urgency else "PENDING",
                    "Status": r["status"].replace("_", " ").title(),
                    "Assigned To": r.get("assigned_member_name") or "Unassigned",
                    "Requester": r["requester_name"],
                    "Department": r.get("requester_department", ""),
                }
            )
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No requests yet. Submit one using the Submit Request page.")

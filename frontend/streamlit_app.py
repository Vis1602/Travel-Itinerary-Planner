import os
import json
import requests
import streamlit as st

BACKEND_URL = os.getenv("STREAMLIT_BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Travel Planner", layout="wide")

st.sidebar.header("Your Trip Preferences")
with st.sidebar.form("prefs"):
    destination = st.text_input("Destination (city, country)", "Paris, France")
    start_date = st.date_input("Start date")
    end_date = st.date_input("End date")
    party_size = st.number_input("Party size", min_value=1, value=2)
    travel_style = st.selectbox("Travel style", ["relaxed", "standard", "packed"], index=1)
    budget_tier = st.selectbox("Budget tier", ["cheap", "standard", "luxury"], index=1)
    dietary_prefs = st.multiselect("Dietary preferences", ["vegetarian", "vegan", "halal", "kosher", "none"], default=["none"])
    interests = st.multiselect("Interests", ["history", "food", "outdoors", "art", "nightlife"], default=["history", "food"])
    transport = st.selectbox("Transport preference", ["public", "rideshare", "walk", "mixed"], index=3)
    jwt = st.text_input("JWT token", placeholder="Paste token from login")
    submitted = st.form_submit_button("Generate Itinerary")

st.title("Travel Itinerary Planner")
status = st.empty()
output_tab, json_tab = st.tabs(["Itinerary", "Raw JSON"])
share_id = st.session_state.get("share_id")

def call_backend():
    status.info("Fetching live results → Summarizing → Generating itinerary")
    payload = {
        "destination": destination,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "party_size": party_size,
        "travel_style": travel_style,
        "budget_tier": budget_tier,
        "dietary_preferences": dietary_prefs,
        "interests": interests,
        "transport_preference": transport,
    }
    headers = {"Authorization": f"Bearer {jwt}"} if jwt else {}
    r = requests.post(f"{BACKEND_URL}/itineraries/generate", json=payload, headers=headers, timeout=60)
    if r.status_code != 200:
        st.error(f"Error: {r.status_code} {r.text}")
        return None
    return r.json()

if submitted:
    data = call_backend()
    if data:
        with output_tab:
            st.subheader(f"{data['destination']} ({data['start_date']} → {data['end_date']})")
            st.write(data.get("summary", ""))
            for day in data.get("days", []):
                with st.expander(f"Day {day['day_index']} - {day['date']}: {day.get('summary','')}"):
                    for a in day.get("activities", []):
                        cols = st.columns([2, 1, 2, 2])
                        with cols[0]:
                            st.markdown(f"**{a['time']}** · {a['name']} ({a['type']})")
                            st.caption(a.get("description", ""))
                        with cols[1]:
                            st.caption(f"{a['duration_minutes']} mins")
                            cost = a.get("estimated_cost", {})
                            st.caption(f"{cost.get('currency','')} {cost.get('amount',0)}")
                        with cols[2]:
                            loc = a.get("location", {})
                            if loc.get("maps_url"):
                                st.link_button("Map", loc["maps_url"])
                        with cols[3]:
                            if a.get("booking_url"):
                                st.link_button("Book", a["booking_url"])
            st.download_button("Download JSON", data=json.dumps(data, indent=2), file_name="itinerary.json")
            # Store share id
            st.session_state["share_id"] = data.get("itinerary_id")
            if st.session_state.get("share_id"):
                permalink = f"{BACKEND_URL}/itineraries/{st.session_state['share_id']}"
                st.write("Share link:")
                st.code(permalink)
            # basic printable HTML export
            html = f"<h2>{data['destination']} ({data['start_date']} → {data['end_date']})</h2>" + "<br/>".join(
                [
                    f"<h3>Day {d['day_index']} - {d['date']}</h3>" + "".join(
                        [
                            f"<div><b>{a['time']}</b> {a['name']} - {a['type']} ({a['duration_minutes']}m)</div>"
                            for a in d.get('activities', [])
                        ]
                    )
                    for d in data.get('days', [])
                ]
            )
            st.download_button("Download HTML", data=html, file_name="itinerary.html")
        with json_tab:
            st.code(json.dumps(data, indent=2), language="json")

# Simple edit mode controls (skip/prioritize) placeholder
if st.session_state.get("share_id"):
    st.sidebar.subheader("Edit Mode")
    st.sidebar.caption("Reorder not implemented; use flags.")
    st.sidebar.checkbox("Prioritize museums", key="prio_museums")
    st.sidebar.checkbox("Skip nightlife", key="skip_nightlife")



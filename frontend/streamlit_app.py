import os
import json
import requests
import streamlit as st

BACKEND_URL = os.getenv("STREAMLIT_BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Travel Planner", layout="wide")

# Authentication state
if "jwt" not in st.session_state:
    st.session_state["jwt"] = None

# Authentication flow
if not st.session_state["jwt"]:
    st.title("Welcome to Travel Planner")
    auth_choice = st.radio("Choose an option:", ["Login", "Sign Up"], horizontal=True)

    if auth_choice == "Login":
        st.subheader("Login")
        with st.form("login_form"):
            email = st.text_input("Email")  # Changed from 'username' to 'email'
            password = st.text_input("Password", type="password")
            login_submitted = st.form_submit_button("Login")

        if login_submitted:
            login_payload = {"email": email, "password": password}  # Updated key to 'email'
            try:
                response = requests.post(f"{BACKEND_URL}/auth/login", json=login_payload)
                if response.status_code == 200:
                    jwt_token = response.json().get("access_token")
                    st.session_state["jwt"] = jwt_token
                    st.success("Login successful!")
                    st.rerun()
                else:
                    st.error(f"Login failed: {response.json().get('detail', 'Unknown error')}")
            except requests.exceptions.RequestException as e:
                st.error(f"Error connecting to backend: {e}")

    elif auth_choice == "Sign Up":
        st.subheader("Sign Up")
        with st.form("signup_form"):
            signup_email = st.text_input("Email")
            signup_password = st.text_input("Password", type="password")
            signup_submitted = st.form_submit_button("Sign Up")

        if signup_submitted:
            signup_payload = {"email": signup_email, "password": signup_password}
            try:
                response = requests.post(f"{BACKEND_URL}/auth/signup", json=signup_payload)
                if response.status_code == 200:
                    jwt_token = response.json().get("access_token")
                    st.session_state["jwt"] = jwt_token
                    st.success("Signup successful! You are now logged in.")
                    st.rerun()
                else:
                    st.error(f"Signup failed: {response.json().get('detail', 'Unknown error')}")
            except requests.exceptions.RequestException as e:
                st.error(f"Error connecting to backend: {e}")
else:
    st.sidebar.success("Authenticated")
    
    # Add tabs for New Trip and History
    tab1, tab2 = st.tabs(["✈️ Plan New Trip", "📚 Travel History"])
    
    with tab1:
        st.title("Travel Itinerary Planner")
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
            submitted = st.form_submit_button("Generate Itinerary")

        if submitted:
            status = st.empty()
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
            headers = {"Authorization": f"Bearer {st.session_state['jwt']}"}
            try:
                r = requests.post(f"{BACKEND_URL}/itineraries/generate", json=payload, headers=headers, timeout=60)
                if r.status_code == 200:
                    data = r.json()
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.success("Itinerary generated successfully!")
                    with col2:
                        if st.button("💾 Save Itinerary"):
                            save_payload = {
                                "destination": destination,
                                "start_date": start_date.isoformat(),
                                "end_date": end_date.isoformat(),
                                "summary": data.get("summary", ""),
                                "json_data": data
                            }
                            try:
                                save_response = requests.post(
                                    f"{BACKEND_URL}/itineraries/save",
                                    json=save_payload,
                                    headers=headers
                                )
                                if save_response.status_code == 200:
                                    st.success("Itinerary saved successfully!")
                                else:
                                    st.error("Failed to save itinerary")
                            except Exception as e:
                                st.error(f"Error saving itinerary: {e}")
                    
                    # Display trip overview
                    st.header(f"Your Trip to {destination}")
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Duration", f"{(end_date - start_date).days + 1} days")
                    with col2:
                        st.metric("Party Size", f"{party_size} people")
                    with col3:
                        st.metric("Style", travel_style.title())
                    
                    # Display overall summary
                    st.markdown("### 📝 Trip Summary")
                    st.write(data.get("summary", "No summary available"))
                    
                    # Display daily itineraries
                    for day in data.get("days", []):
                        with st.expander(f"Day {day.get('day_index')} - {day.get('date')}", expanded=True):
                            st.markdown(f"### Daily Summary")
                            st.write(day.get("summary", ""))
                            
                            # Sort activities by time
                            activities = day.get("activities", [])
                            activities.sort(key=lambda x: x.get("time", "00:00"))
                            
                            for activity in activities:
                                st.markdown("---")
                                time = activity.get("time", "")
                                duration = activity.get("duration_minutes", 0)
                                end_time = f"{int(time.split(':')[0]) + duration//60:02d}:{int(time.split(':')[1]) + duration%60:02d}"
                                
                                # Activity header with timing
                                st.markdown(f"#### 🕒 {time} - {end_time}")
                                
                                # Activity details
                                st.markdown(f"""
                                **{activity.get('name', 'Activity')}** ({activity.get('type', 'activity').title()})
                                
                                {activity.get('description', '')}
                                """)
                                
                                # Location information
                                if location := activity.get('location'):
                                    st.markdown(f"📍 **Location:** {location.get('address', '')}")
                                    if maps_url := location.get('maps_url'):
                                        st.markdown(f"[View on Maps]({maps_url})")
                                
                                # Cost information
                                if cost := activity.get('estimated_cost'):
                                    st.markdown(f"💰 **Cost:** {cost.get('currency', '')} {cost.get('amount', 0)}")
                                
                                # Additional notes
                                if notes := activity.get('notes'):
                                    st.info(f"ℹ️ **Note:** {notes}")
                                
                                # Booking link
                                if booking_url := activity.get('booking_url'):
                                    st.markdown(f"[🎫 Book Now]({booking_url})")
                else:
                    st.error(f"Failed to generate itinerary: {r.json().get('detail', 'Unknown error')}")
            except Exception as e:
                st.error(f"Error generating itinerary: {e}")
    
    with tab2:
        # Initialize view state if not exists
        if 'current_view' not in st.session_state:
            st.session_state['current_view'] = 'list'
            
        if st.session_state['current_view'] == 'list':
            st.title("Your Travel History")
            try:
                headers = {"Authorization": f"Bearer {st.session_state['jwt']}"}
                response = requests.get(f"{BACKEND_URL}/itineraries/user/history", headers=headers)
                
                if response.status_code == 200:
                    itineraries = response.json()
                    if not itineraries:
                        st.info("No previous trips found. Start planning your first adventure!")
                    else:
                        # Create a grid of cards for itineraries
                        for itinerary in itineraries:
                            with st.container(border=True):
                                col1, col2 = st.columns([3, 1])
                                with col1:
                                    # Destination as header
                                    st.markdown(f"### 🌎 {itinerary['destination']}")
                                    
                                    # Trip dates
                                    st.markdown(f"📅 **{itinerary['start_date']}** to **{itinerary['end_date']}**")
                                    
                                    # Brief summary
                                    if itinerary.get('summary'):
                                        st.markdown("---")
                                        st.markdown(itinerary['summary'][:200] + "..." if len(itinerary['summary']) > 200 else itinerary['summary'])
                                    
                                    # Created date
                                    st.caption(f"Created: {itinerary['created_at'][:10]}")
                                
                                with col2:
                                    st.markdown("#")  # Add some spacing
                                    if st.button("📋 View Details", key=f"view_itinerary_{itinerary['id']}", use_container_width=True):
                                        st.session_state['viewing_itinerary'] = itinerary['details']
                                        st.session_state['current_view'] = 'detail'
                                        st.rerun()
                else:
                    st.error("Failed to fetch itineraries")
            except Exception as e:
                st.error(f"Error loading travel history: {e}")
        
        # Show full itinerary if in detail view
        elif st.session_state['current_view'] == 'detail' and 'viewing_itinerary' in st.session_state:
            # Add a back button at the top
            col1, col2, col3 = st.columns([1, 3, 1])
            with col1:
                if st.button("← Back to History", key="back_to_history"):
                    st.session_state['current_view'] = 'list'
                    if 'viewing_itinerary' in st.session_state:
                        del st.session_state['viewing_itinerary']
                    st.rerun()
            
            data = st.session_state['viewing_itinerary']
            
            # Display trip overview
            with col2:
                st.header(f"Your Trip to {data.get('destination', 'Unknown Location')}")
            
            metric_col1, metric_col2, metric_col3 = st.columns(3)
            with metric_col1:
                st.metric("Duration", f"{len(data.get('days', []))} days")
            with metric_col2:
                st.metric("Start Date", data.get('start_date', 'N/A'))
            with metric_col3:
                st.metric("End Date", data.get('end_date', 'N/A'))
            
            # Display trip summary
            if summary := data.get('summary'):
                st.markdown("### 📝 Trip Summary")
                st.write(summary)
            
            # Display daily itineraries
            for day in data.get('days', []):
                with st.container(border=True):
                    st.markdown(f"### 📅 Day {day.get('day_index')} - {day.get('date')}")
                    st.markdown(f"#### Daily Summary")
                    st.write(day.get("summary", ""))
                    
                    # Sort activities by time
                    activities = day.get("activities", [])
                    activities.sort(key=lambda x: x.get("time", "00:00"))
                    
                    for activity in activities:
                        st.markdown("---")
                        time = activity.get("time", "")
                        duration = activity.get("duration_minutes", 0)
                        end_time = f"{int(time.split(':')[0]) + duration//60:02d}:{int(time.split(':')[1]) + duration%60:02d}"
                        
                        # Activity header with timing
                        st.markdown(f"#### 🕒 {time} - {end_time}")
                        
                        # Activity details
                        st.markdown(f"""
                        **{activity.get('name', 'Activity')}** ({activity.get('type', 'activity').title()})
                        
                        {activity.get('description', '')}
                        """)
                        
                        # Location information
                        if location := activity.get('location'):
                            st.markdown(f"📍 **Location:** {location.get('address', '')}")
                            if maps_url := location.get('maps_url'):
                                st.markdown(f"[View on Maps]({maps_url})")
                        
                        # Cost information
                        if cost := activity.get('estimated_cost'):
                            st.markdown(f"💰 **Cost:** {cost.get('currency', '')} {cost.get('amount', 0)}")
                        
                        # Additional notes
                        if notes := activity.get('notes'):
                            st.info(f"ℹ️ **Note:** {notes}")
                        
                        # Booking link
                        if booking_url := activity.get('booking_url'):
                            st.markdown(f"[🎫 Book Now]({booking_url})")
            
            # Add a close button at the bottom
            st.markdown("---")  # Add a separator
            bottom_col1, bottom_col2, bottom_col3 = st.columns([1, 2, 1])
            with bottom_col2:
                if st.button("Close Itinerary View", key="close_itinerary_view", use_container_width=True):
                    st.session_state['current_view'] = 'list'
                    if 'viewing_itinerary' in st.session_state:
                        del st.session_state['viewing_itinerary']
                    st.rerun()
    
    st.sidebar.button("Logout", on_click=lambda: st.session_state.update(jwt=None))
    
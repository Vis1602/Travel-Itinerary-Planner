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
    st.sidebar.button("Logout", on_click=lambda: st.session_state.update(jwt=None))

    # Travel form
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
                st.success("Itinerary generated successfully!")
                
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
                                
                    # Add total cost for the day
                    if day_activities := day.get("activities", []):
                        day_cost = sum(
                            activity.get("estimated_cost", {}).get("amount", 0) 
                            for activity in day_activities
                        )
                        if day_cost > 0:
                            st.markdown(f"**Daily Total:** {day_activities[0].get('estimated_cost', {}).get('currency', 'INR')} {day_cost:,.2f}")
                
                # Display travel recommendations
                if data.get("recommendations"):
                    st.header("Additional Recommendations")
                    tabs = st.tabs(["Hotels", "Restaurants", "Transportation"])
                    
                    with tabs[0]:
                        st.subheader("🏨 Recommended Hotels")
                        for hotel in data.get("recommendations", {}).get("hotels", []):
                            st.markdown(f"""
                            **{hotel.get('name', 'Hotel')}**  
                            {hotel.get('description', '')}  
                            💰 Price Range: {hotel.get('price_range', 'Not specified')}  
                            ⭐ Rating: {hotel.get('rating', 'Not rated')}
                            """)
                    
                    with tabs[1]:
                        st.subheader("🍽️ Restaurant Suggestions")
                        for restaurant in data.get("recommendations", {}).get("restaurants", []):
                            st.markdown(f"""
                            **{restaurant.get('name', 'Restaurant')}**  
                            {restaurant.get('description', '')}  
                            🍴 Cuisine: {restaurant.get('cuisine', 'Various')}  
                            💰 Price Range: {restaurant.get('price_range', 'Not specified')}
                            """)
                    
                    with tabs[2]:
                        st.subheader("🚗 Transportation Tips")
                        for tip in data.get("recommendations", {}).get("transport", []):
                            st.info(tip)
            else:
                st.error(f"Error: {r.status_code} {r.text}")
        except requests.exceptions.RequestException as e:
            st.error(f"Error connecting to backend: {e}")



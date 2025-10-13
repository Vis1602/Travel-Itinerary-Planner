import os
import json
import uuid
from typing import Any, Dict

from langchain.prompts import PromptTemplate
from langchain.schema import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnableSequence

# -------------------------
# JSON Schema
# -------------------------
ITINERARY_JSON_SCHEMA = {
    "itinerary_id": "<uuid>",
    "destination": "string",
    "start_date": "YYYY-MM-DD",
    "end_date": "YYYY-MM-DD",
    "summary": "short text summary",
    "days": [
        {
            "date": "YYYY-MM-DD",
            "day_index": 1,
            "summary": "short",
            "activities": [
                {
                    "time": "HH:MM",
                    "duration_minutes": 90,
                    "name": "string",
                    "type": "restaurant|attraction|hotel|flight|transit",
                    "description": "string (max 50 words)",
                    "estimated_cost": {"currency": "INR", "amount": 0},
                    "location": {
                        "lat": 0.0,
                        "lon": 0.0,
                        "address": "string",
                        "maps_url": "string"
                    },
                    "booking_url": "string|null",
                    "notes": "string|null"
                }
            ]
        }
    ],
    "estimated_total_cost": {"currency": "INR", "amount": 0}
}

# -------------------------
# Prompt Templates
# -------------------------
SYSTEM_PROMPT = """
You are a travel planning expert. Do not perform any web searches yourself.
You MUST rely only on the provided structured data from SerpAPI and the user preferences.
Respect constraints: opening hours, travel time between places, budget tier, dietary needs, travel pace, and rest.
Return STRICTLY valid JSON following this schema (no extra commentary):
{schema}
Include alternative options (A/B) when suitable in notes fields. Keep descriptions concise.
""".strip()

TEMPLATE = """
{system}

User Prefs:
- Destination: {destination}
- Dates: {start_date} to {end_date}
- Party Size: {party_size}
- Style: {travel_style}
- Budget: {budget_tier}
- Dietary: {dietary_preferences}
- Interests: {interests}
- Transport: {transport_preference}

Structured Data (SerpAPI summaries):
- Flights: {flights}
- Hotels: {hotels}
- Attractions: {attractions}
- Restaurants: {restaurants}
- Events: {events}
- Transit: {transit}

Produce the JSON only, matching the schema exactly.
""".strip()

# -------------------------
# LLM Setup
# -------------------------
def get_llm():
    import google.generativeai as genai
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY", ""))
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.2)

# -------------------------
# Chain Builder
# -------------------------
def build_chain():
    llm = get_llm()
    prompt = PromptTemplate.from_template(TEMPLATE)
    system = SYSTEM_PROMPT.format(schema=json.dumps(ITINERARY_JSON_SCHEMA, indent=2))

    chain: RunnableSequence = (
        {
            "system": RunnableLambda(lambda _: system),
            "destination": lambda x: x["destination"],
            "start_date": lambda x: x["start_date"],
            "end_date": lambda x: x["end_date"],
            "party_size": lambda x: x["party_size"],
            "travel_style": lambda x: x["travel_style"],
            "budget_tier": lambda x: x["budget_tier"],
            "dietary_preferences": lambda x: ", ".join(x.get("dietary_preferences", [])),
            "interests": lambda x: ", ".join(x.get("interests", [])),
            "transport_preference": lambda x: x["transport_preference"],
            "flights": lambda x: x.get("flights", [])[:5],
            "hotels": lambda x: x.get("hotels", [])[:5],
            "attractions": lambda x: x.get("attractions", [])[:10],
            "restaurants": lambda x: x.get("restaurants", [])[:10],
            "events": lambda x: x.get("events", [])[:5],
            "transit": lambda x: x.get("transit", [])[:5],
        }
        | prompt
        | llm
        | StrOutputParser()
    )
    return chain

# -------------------------
# Itinerary Generator
# -------------------------
def generate_itinerary(context: Dict[str, Any]) -> Dict[str, Any]:
    chain = build_chain()
    raw = chain.invoke(context)

    # --- Clean LLM output ---
    raw_str = raw.strip()
    # Remove Markdown fences like ```json
    if raw_str.startswith("```"):
        raw_str = raw_str.strip("`")
        if raw_str.lower().startswith("json"):
            raw_str = raw_str[4:].strip()

    # Extract JSON substring
    if "{" in raw_str and "}" in raw_str:
        raw_str = raw_str[raw_str.find("{"): raw_str.rfind("}") + 1]

    try:
        data = json.loads(raw_str)
        if "itinerary_id" not in data or data["itinerary_id"] in ("<uuid>", None, ""):
            import uuid
            data["itinerary_id"] = str(uuid.uuid4())
    except Exception as e:
        print("⚠️ JSON parsing failed:", e)
        # fallback schema
        data = {
            "itinerary_id": str(uuid.uuid4()),
            "destination": context.get("destination"),
            "start_date": context.get("start_date"),
            "end_date": context.get("end_date"),
            "summary": "Failed to parse LLM output. Please retry.",
            "days": [],
            "estimated_total_cost": {"currency": "INR", "amount": 0}
        }

    return data

# -------------------------
# Example Runner
# -------------------------
# if __name__ == "__main__":
#     example_context = {
#         "destination": "Goa, India",
#         "start_date": "2025-12-20",
#         "end_date": "2025-12-25",
#         "party_size": 2,
#         "travel_style": "relaxed with some adventure",
#         "budget_tier": "mid-range",
#         "dietary_preferences": ["vegetarian"],
#         "interests": ["beach", "culture", "nightlife"],
#         "transport_preference": "public transport",
#         "flights": ["Sample flight option A", "Sample flight option B"],
#         "hotels": ["Sample hotel option A", "Sample hotel option B"],
#         "attractions": ["Fort Aguada", "Baga Beach", "Old Goa Churches"],
#         "restaurants": ["Fisherman’s Wharf", "Gunpowder"],
#         "events": ["Goa Carnival Parade"],
#         "transit": ["Taxi, Bus options"]
#     }

#     result = generate_itinerary(example_context)
#     print(json.dumps(result, indent=2))

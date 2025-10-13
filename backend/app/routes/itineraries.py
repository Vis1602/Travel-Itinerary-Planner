import os
import jwt
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from app.db.client import get_itinerary as db_get_itinerary, save_itinerary


router = APIRouter()


class EstimatedCost(BaseModel):
    currency: str
    amount: float


class Location(BaseModel):
    lat: float
    lon: float
    address: Optional[str] = None
    maps_url: Optional[str] = None


class Activity(BaseModel):
    time: str
    duration_minutes: int
    name: str
    type: str
    description: str
    estimated_cost: EstimatedCost
    location: Location
    booking_url: Optional[str] = None
    notes: Optional[str] = None


class DayPlan(BaseModel):
    date: str
    day_index: int
    summary: str
    activities: List[Activity]


class ItineraryResponse(BaseModel):
    itinerary_id: str
    destination: str
    start_date: str
    end_date: str
    summary: str
    days: List[DayPlan]
    estimated_total_cost: EstimatedCost


class GenerateRequest(BaseModel):
    destination: str
    start_date: str
    end_date: str
    party_size: int
    travel_style: str
    budget_tier: str
    dietary_preferences: List[str]
    interests: List[str]
    transport_preference: str


def require_auth(authorization: Optional[str] = Header(None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    return authorization.split(" ", 1)[1]


class SaveItineraryRequest(BaseModel):
    destination: str
    start_date: str
    end_date: str
    summary: str
    json_data: Dict[str, Any]


@router.post("/save", response_model=Dict[str, str])
def save_user_itinerary(payload: SaveItineraryRequest, token: str = Depends(require_auth)):
    """Save an itinerary for the authenticated user."""
    # Decode the JWT token to get the user information
    secret = os.getenv("JWT_SECRET", "dev_secret")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    try:
        payload_data = jwt.decode(token, secret, algorithms=[algorithm])
        user_id = payload_data['sub'].split(':')[0]  # Get user_id part from the subject
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    
    itinerary_id = save_itinerary(
        user_id=user_id,
        destination=payload.destination,
        start=payload.start_date,
        end=payload.end_date,
        summary=payload.summary,
        json_data=payload.json_data
    )
    return {"itinerary_id": itinerary_id}


@router.post("/generate", response_model=ItineraryResponse)
def generate_itinerary(payload: GenerateRequest, token: str = Depends(require_auth)):
    # Get user_id from token
    secret = os.getenv("JWT_SECRET", "dev_secret")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    try:
        payload_data = jwt.decode(token, secret, algorithms=[algorithm])
        user_id = payload_data['sub'].split(':')[0]  # Get user_id part from the subject
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

    from app.services import serpapi_client
    from app.services.langchain_agent import generate_itinerary as llm_generate
    
    destination = payload.destination
    date_range = f"{payload.start_date} to {payload.end_date}"

    flights = serpapi_client.search_flights(f"flights to {destination} {date_range}")
    hotels = serpapi_client.search_hotels(f"hotels in {destination} {date_range}")
    attractions = serpapi_client.search_places(destination, "top attractions")
    restaurants = serpapi_client.search_places(destination, "best restaurants")
    events = serpapi_client.search_places(destination, "events")
    transit = serpapi_client.search_places(destination, "public transport options")

    context = {
        **payload.model_dump(),
        "flights": flights,
        "hotels": hotels,
        "attractions": attractions,
        "restaurants": restaurants,
        "events": events,
        "transit": transit,
    }

    itinerary_json = llm_generate(context)
    itinerary_id = save_itinerary(
        user_id=user_id,
        destination=itinerary_json.get("destination", destination),
        start=itinerary_json.get("start_date", payload.start_date),
        end=itinerary_json.get("end_date", payload.end_date),
        summary=itinerary_json.get("summary", ""),
        json_data=itinerary_json,
    )
    itinerary_json["itinerary_id"] = itinerary_id

    # Coerce into response model shape; if keys missing, defaults will error intentionally
    return ItineraryResponse(**itinerary_json)


@router.get("/{itinerary_id}", response_model=ItineraryResponse)
def get_itinerary(itinerary_id: str, token: str = Depends(require_auth)):
    row = db_get_itinerary(itinerary_id)
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    data = row["json_data"]
    data["itinerary_id"] = row["id"]
    return ItineraryResponse(**data)


@router.get("/user/history", response_model=List[Dict[str, Any]])
def get_user_itineraries(token: str = Depends(require_auth)):
    """Get all itineraries for the authenticated user."""
    # Decode the JWT token to get the user information
    secret = os.getenv("JWT_SECRET", "dev_secret")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    try:
        payload = jwt.decode(token, secret, algorithms=[algorithm])
        user_id = payload['sub'].split(':')[0]  # Get user_id part from the subject
        from app.db.client import get_user_itineraries
        return get_user_itineraries(user_id)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token")



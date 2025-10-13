from dotenv import load_dotenv
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Load environment variables
load_dotenv()

from app.routes import auth, itineraries, admin


def create_app() -> FastAPI:
    app = FastAPI(title="Travel Itinerary Planner API", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix="/auth", tags=["auth"])
    app.include_router(itineraries.router, prefix="/itineraries", tags=["itineraries"])
    app.include_router(admin.router, prefix="/admin", tags=["admin"])

    return app


app = create_app()



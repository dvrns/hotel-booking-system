
from fastapi import FastAPI

from .database import engine, Base
from . import models
from .routes import router


# Initialize FastAPI application
app = FastAPI(
    title="Hotel Room Management Service",
    description="API for managing hotels, rooms and room availability",
    version="1.0.0"
)


# Create database tables
Base.metadata.create_all(bind=engine)


# Register API routes
app.include_router(router)


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Hotel Room Management Service is running",
        "status": "success"
    }


# Health check endpoint
@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "Room Management Service"
    }

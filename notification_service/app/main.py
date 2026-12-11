
from fastapi import FastAPI, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db, engine, Base
from . import models
from .models import Notification
from .schemas import NotificationResponse


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Hotel Notification Service",
    description="API for viewing hotel booking notifications",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Notification Service is running",
        "status": "success"
    }


@app.get(
    "/notifications",
    response_model=list[NotificationResponse]
)
def get_notifications(db: Session = Depends(get_db)):

    query = select(Notification).order_by(
        Notification.created_at.desc()
    )

    return db.scalars(query).all()


@app.get(
    "/notifications/{notification_id}",
    response_model=NotificationResponse
)
def get_notification(
    notification_id: int,
    db: Session = Depends(get_db)
):

    notification = db.get(Notification, notification_id)

    if not notification:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    return notification

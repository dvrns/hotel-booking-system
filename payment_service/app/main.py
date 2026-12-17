from .kafka_producer import publish_event
from .booking_client import validate_booking
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .database import Base, engine, get_db
from .models import Payment
from .schemas import PaymentCreate, PaymentResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Payment Service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "service": "payment"}


@app.post("/payments", response_model=PaymentResponse)
def create_payment(data: PaymentCreate, db: Session = Depends(get_db)):
    def check_existing(payment):
        expected = "FAILED" if data.simulate_failure else "COMPLETED"
        if (
            payment.booking_id != data.booking_id
            or payment.amount != data.amount
            or payment.status != expected
        ):
            raise HTTPException(409, "Idempotency key conflict")
        return payment

    existing = db.query(Payment).filter_by(
        idempotency_key=data.idempotency_key
    ).first()

    if existing:
        return check_existing(existing)

    previous = db.query(Payment).filter_by(
        booking_id=data.booking_id
    ).first()

    if previous:
        raise HTTPException(409, "Booking already has a payment")

    validate_booking(data.booking_id)

    payment = Payment(
        booking_id=data.booking_id,
        amount=data.amount,
        idempotency_key=data.idempotency_key,
        status="FAILED" if data.simulate_failure else "COMPLETED"
    )

    try:
        db.add(payment)
        db.commit()
        db.refresh(payment)
        publish_event(
            "payment.completed" if payment.status == "COMPLETED" else "payment.failed",
            {
                "event_type": "PaymentCompleted" if payment.status == "COMPLETED" else "PaymentFailed",
                "booking_id": payment.booking_id,
                "payment_id": payment.id,
                "amount": str(payment.amount),
                "status": payment.status
            }
        )
        return payment
    except IntegrityError:
        db.rollback()
        existing = db.query(Payment).filter_by(
            idempotency_key=data.idempotency_key
        ).first()
        if existing:
            return check_existing(existing)

        previous = db.query(Payment).filter_by(
            booking_id=data.booking_id
        ).first()

        if previous:
            raise HTTPException(409, "Booking already has a payment")
        raise


@app.get("/payments", response_model=list[PaymentResponse])
def get_payments(db: Session = Depends(get_db)):
    return db.query(Payment).order_by(Payment.id).limit(100).all()


@app.get("/payments/{payment_id}", response_model=PaymentResponse)
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(404, "Payment not found")
    return payment

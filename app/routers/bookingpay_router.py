# from fastapi import APIRouter, Depends, HTTPException, Query, Request
# from sqlalchemy.orm import Session
# from typing import List
# from datetime import datetime, timedelta
# import stripe
# import os
# import json

# from app.db.database import get_db
# from app.db.bookingpay_models import Booking, Guest, Cabin, Payment
# from app.schemas.bookingpay_schemas import BookingInitSchema, GuestSchema
# from app.services.bookingpay_inventory import lock_inventory
# from app.services.bookingpay_payment import create_payment_intent
# from app.utils.bookingpay_i18n import get_message

# # Set Stripe API key from environment
# stripe.api_key = os.getenv("STRIPE_API_KEY")

# router = APIRouter(prefix="/bookingpay", tags=["BookingPay"])

# # -------------------
# # Initialize Booking
# # -------------------
# # @router.post("/initialize")
# # def initialize_booking(
# #     data: BookingInitSchema, lang: str = Query("en"), db: Session = Depends(get_db)
# # ):
# #     # Check cabin availability
# #     cabin = db.query(Cabin).filter(Cabin.id == data.cabin_id, Cabin.availability > 0).first()
# #     if not cabin:
# #         raise HTTPException(status_code=400, detail=get_message("cabin_not_available", lang))

# #     # Create booking record with Pending status
# #     booking = Booking(
# #         sailing_id=data.sailing_id,
# #         total_price=cabin.price,
# #         status="Pending",
# #         locked_until=datetime.utcnow() + timedelta(hours=4),  # lock for 4 hours
# #     )
# #     booking = lock_inventory(booking)  # temporarily reserve cabin
# #     db.add(booking)
# #     db.commit()
# #     db.refresh(booking)

# #     # Create initial Payment record
# #     payment = Payment(
# #         booking_id=booking.id,
# #         status="Pending",
# #         amount=cabin.price,
# #         currency="USD"
# #     )
# #     db.add(payment)
# #     db.commit()

# #     return {"booking_id": booking.id, "locked_until": booking.locked_until}


# # # -------------------
# # # Add Guests
# # # -------------------
# # @router.post("/{booking_id}/guests")
# # def add_guests(
# #     booking_id: str, guests: List[GuestSchema], lang: str = Query("en"), db: Session = Depends(get_db)
# # ):
# #     booking = db.query(Booking).filter(Booking.id == booking_id).first()
# #     if not booking:
# #         raise HTTPException(status_code=404, detail="Booking not found")

# #     if datetime.utcnow() > booking.locked_until:
# #         raise HTTPException(status_code=400, detail=get_message("booking_expired", lang))

# #     for g in guests:
# #         guest = Guest(
# #             booking_id=booking_id,
# #             first_name=g.first_name,
# #             last_name=g.last_name,
# #             age=g.age,
# #             passport_number=g.passport_number,
# #             nationality=g.nationality
# #         )
# #         db.add(guest)
# #     db.commit()

# #     return {"message": get_message("guests_added", lang)}


# # # -------------------
# # # Create Payment Intent
# # # -------------------
# # @router.post("/create-intent")
# # def create_intent(booking_id: str, db: Session = Depends(get_db)):
# #     booking = db.query(Booking).filter(Booking.id == booking_id).first()
# #     if not booking:
# #         raise HTTPException(status_code=404, detail="Booking not found")

# #     payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
# #     if not payment:
# #         raise HTTPException(status_code=404, detail="Payment record not found")

# #     intent = stripe.PaymentIntent.create(
# #         amount=int(payment.amount * 100),  # amount in cents
# #         currency=payment.currency,
# #         metadata={"booking_id": str(booking.id)}
# #     )

# #     return {"client_secret": intent.client_secret}


# # # -------------------
# # # Available Cabins
# # # -------------------
# # @router.get("/available-cabins/{sailing_id}")
# # def get_available_cabins(sailing_id: str, db: Session = Depends(get_db)):
# #     cabins = db.query(Cabin).filter(Cabin.sailing_id == sailing_id, Cabin.availability > 0).all()
# #     return [{"id": c.id, "type": c.cabin_type, "price": c.price} for c in cabins]


# # # -------------------
# # # Booking Summary
# # # -------------------
# # @router.get("/{booking_id}/summary")
# # def booking_summary(booking_id: str, db: Session = Depends(get_db)):
# #     booking = db.query(Booking).filter(Booking.id == booking_id).first()
# #     if not booking:
# #         raise HTTPException(status_code=404, detail="Booking not found")
# #     guests = db.query(Guest).filter(Guest.booking_id == booking_id).all()
# #     return {"booking": booking, "guests": guests}




# # # -------------------
# # # Stripe Webhook
# # # -------------------
# # @router.post("/webhook")
# # async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
# #     payload = await request.body()
# #     sig_header = request.headers.get("stripe-signature")
# #     endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET")

# #     try:
# #         event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
# #     except ValueError:
# #         raise HTTPException(status_code=400, detail="Invalid payload")
# #     except stripe.error.SignatureVerificationError:
# #         raise HTTPException(status_code=400, detail="Invalid signature")

# #     # Payment succeeded
# #     if event["type"] == "payment_intent.succeeded":
# #         payment_intent = event["data"]["object"]
# #         booking_id = payment_intent.metadata.get("booking_id")
# #         if booking_id:
# #             booking = db.query(Booking).filter(Booking.id == booking_id).first()
# #             payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
# #             if booking and payment:
# #                 payment.status = "Success"
# #                 booking.status = "Confirmed"
# #                 db.commit()

# #     # Payment failed
# #     elif event["type"] == "payment_intent.payment_failed":
# #         payment_intent = event["data"]["object"]
# #         booking_id = payment_intent.metadata.get("booking_id")
# #         if booking_id:
# #             payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
# #             if payment:
# #                 payment.status = "Failed"
# #                 db.commit()

# #     return {"status": "success"}

# # @router.get("/{booking_id}/status")
# # def booking_status(booking_id: str, db: Session = Depends(get_db)):
# #     booking = db.query(Booking).filter(Booking.id == booking_id).first()
# #     payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
# #     if not booking or not payment:
# #         raise HTTPException(status_code=404, detail="Booking or payment not found")

# #     if payment.status == "Success":
# #         status = "Confirmed"
# #     elif payment.status == "Failed":
# #         status = "Failed"
# #     else:
# #         status = "Pending"

# #     return {"booking_status": status, "payment_status": payment.status}
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
import stripe
import os

from app.db.database import get_db
from app.db.bookingpay_models import Booking, Guest, Cabin, Payment
from app.schemas.bookingpay_schemas import BookingInitSchema, GuestSchema
from app.services.bookingpay_inventory import lock_inventory
from app.utils.bookingpay_i18n import get_message

# Set Stripe API key
stripe.api_key = os.getenv("STRIPE_API_KEY")

router = APIRouter(prefix="/bookingpay", tags=["BookingPay"])


# -------------------
# Initialize Booking
# -------------------
@router.post("/initialize")
def initialize_booking(
    data: BookingInitSchema, lang: str = Query("en"), db: Session = Depends(get_db)
):
    # Check cabin availability
    cabin = db.query(Cabin).filter(Cabin.id == data.cabin_id, Cabin.availability > 0).first()
    if not cabin:
        raise HTTPException(status_code=400, detail=get_message("cabin_not_available", lang))

    # Create booking record with Pending status
    booking = Booking(
        sailing_id=data.sailing_id,
        total_price=cabin.price,
        status="Pending",
        locked_until=datetime.utcnow() + timedelta(hours=4),  # lock for 4 hours
    )
    booking = lock_inventory(booking)  # temporarily reserve cabin
    db.add(booking)
    db.commit()
    db.refresh(booking)

    # Create initial Payment record
    payment = Payment(
        booking_id=booking.id,
        status="Pending",
        amount=cabin.price,
        currency="USD"
    )
    db.add(payment)
    db.commit()

    return {"booking_id": booking.id, "locked_until": booking.locked_until}


# -------------------
# Add Guests
# -------------------
@router.post("/{booking_id}/guests")
def add_guests(
    booking_id: str, guests: List[GuestSchema], lang: str = Query("en"), db: Session = Depends(get_db)
):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    if datetime.utcnow() > booking.locked_until:
        raise HTTPException(status_code=400, detail=get_message("booking_expired", lang))

    for g in guests:
        guest = Guest(
            booking_id=booking_id,
            first_name=g.first_name,
            last_name=g.last_name,
            age=g.age,
            passport_number=g.passport_number,
            nationality=g.nationality
        )
        db.add(guest)
    db.commit()

    return {"message": get_message("guests_added", lang)}


# -------------------
# Create Payment Intent & Auto-Confirm
# -------------------
@router.post("/create-intent")
def create_intent(booking_id: str, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found")

    # Create PaymentIntent and auto-confirm for test environment
    intent = stripe.PaymentIntent.create(
        amount=int(payment.amount * 100),  # amount in cents
        currency=payment.currency,
        payment_method_types=["card"],
        metadata={"booking_id": str(booking.id)},
        confirm=True,   # auto-confirm to trigger webhook immediately
        payment_method="pm_card_visa"  # Stripe test card
    )

    # Immediately update DB if succeeded
    if intent.status == "succeeded":
        payment.status = "Success"
        booking.status = "Confirmed"
        db.commit()

    return {"client_secret": intent.client_secret, "payment_status": payment.status}


# -------------------
# Available Cabins
# -------------------
@router.get("/available-cabins/{sailing_id}")
def get_available_cabins(sailing_id: str, db: Session = Depends(get_db)):
    cabins = db.query(Cabin).filter(Cabin.sailing_id == sailing_id, Cabin.availability > 0).all()
    return [{"id": c.id, "type": c.cabin_type, "price": c.price} for c in cabins]


# -------------------
# Booking Summary
# -------------------
@router.get("/{booking_id}/summary")
def booking_summary(booking_id: str, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    guests = db.query(Guest).filter(Guest.booking_id == booking_id).all()
    return {"booking": booking, "guests": guests}


# -------------------
# Booking Status
# -------------------
@router.get("/{booking_id}/status")
def booking_status(booking_id: str, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
    if not booking or not payment:
        raise HTTPException(status_code=404, detail="Booking or payment not found")

    if payment.status == "Success":
        status = "Confirmed"
    elif payment.status == "Failed":
        status = "Failed"
    else:
        status = "Pending"

    return {"booking_status": status, "payment_status": payment.status}


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: Session = Depends(get_db),
    dev_mode: bool = Query(False)
):
    """
    Handles Stripe Webhooks.
    - dev_mode=True allows simulating payment success/failure without Stripe signature.
    """
    if dev_mode:
        # For testing: manually send JSON with booking_id and status
        payload = await request.json()
        booking_id = payload.get("booking_id")
        status = payload.get("status", "Success")  # default to success

        if not booking_id:
            raise HTTPException(status_code=400, detail="Missing booking_id")

        booking = db.query(Booking).filter(Booking.id == booking_id).first()
        payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
        if not booking or not payment:
            raise HTTPException(status_code=404, detail="Booking or payment not found")

        payment.status = status
        booking.status = "Confirmed" if status == "Success" else "Failed"
        db.commit()

        return {"booking_status": booking.status, "payment_status": payment.status}

    # Production: verify Stripe signature
    payload_bytes = await request.body()
    sig_header = request.headers.get("stripe-signature")
    endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET")

    try:
        event = stripe.Webhook.construct_event(payload_bytes, sig_header, endpoint_secret)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Handle real Stripe events
    if event["type"] == "payment_intent.succeeded":
        payment_intent = event["data"]["object"]
        booking_id = payment_intent.metadata.get("booking_id")
        if booking_id:
            booking = db.query(Booking).filter(Booking.id == booking_id).first()
            payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
            if booking and payment:
                payment.status = "Success"
                booking.status = "Confirmed"
                db.commit()

    elif event["type"] == "payment_intent.payment_failed":
        payment_intent = event["data"]["object"]
        booking_id = payment_intent.metadata.get("booking_id")
        if booking_id:
            payment = db.query(Payment).filter(Payment.booking_id == booking_id).first()
            if payment:
                payment.status = "Failed"
                db.commit()

    return {"status": "success"}


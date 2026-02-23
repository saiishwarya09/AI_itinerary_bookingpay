import stripe
from app.core.config import STRIPE_API_KEY
from app.db.bookingpay_models import Payment
from app.db.database import SessionLocal

stripe.api_key = STRIPE_API_KEY

def create_payment_intent(booking_id, amount, currency="USD"):
    intent = stripe.PaymentIntent.create(
        amount=int(amount * 100),
        currency=currency.lower(),
        metadata={"booking_id": booking_id}
    )
    db = SessionLocal()
    payment = Payment(
        booking_id=booking_id,
        payment_intent_id=intent.id,
        status="Pending",
        amount=amount,
        currency=currency
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)
    db.close()
    return intent.client_secret
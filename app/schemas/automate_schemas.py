from pydantic import BaseModel
from typing import Optional

class FeedbackSchema(BaseModel):
    booking_id: int
    user_id: int
    rating: int
    comments: str

class PaymentSchema(BaseModel):
    amount: float
    currency: str = "usd"


class TicketResponse(BaseModel):
    booking_id: int
    pdf_bytes: bytes

class InvoiceResponse(BaseModel):
    booking_id: int
    pdf_bytes: bytes

class FeedbackResponse(BaseModel):
    booking_id: int
    sentiment_score: float

class PaymentResponse(BaseModel):
    payment_id: str
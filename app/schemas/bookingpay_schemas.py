from pydantic import BaseModel
from typing import List
from datetime import datetime

class BookingInitSchema(BaseModel):
    sailing_id: str
    cabin_id: str

class GuestSchema(BaseModel):
    first_name: str
    last_name: str
    age: int
    passport_number: str
    nationality: str

class BookingSummarySchema(BaseModel):
    booking_id: str
    total_price: float
    currency: str
    status: str
    locked_until: datetime
    guests: List[GuestSchema]
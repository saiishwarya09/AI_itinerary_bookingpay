import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.database import Base

class Booking(Base):
    __tablename__ = "bookingpay_bookings"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sailing_id = Column(UUID(as_uuid=True), nullable=False)
    status = Column(String, default="Pending")
    locked_until = Column(DateTime)
    total_price = Column(Float, nullable=False)
    currency = Column(String, default="USD")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    guests = relationship("Guest", backref="booking")
    payments = relationship("Payment", backref="booking")

class Guest(Base):
    __tablename__ = "bookingpay_guests"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    booking_id = Column(UUID(as_uuid=True), ForeignKey("bookingpay_bookings.id"), nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    passport_number = Column(String, nullable=False)
    nationality = Column(String, nullable=False)

class Cabin(Base):
    __tablename__ = "bookingpay_cabins"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sailing_id = Column(UUID(as_uuid=True))
    cabin_type = Column(String)
    price = Column(Float)
    availability = Column(Integer)

class Payment(Base):
    __tablename__ = "bookingpay_payments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    booking_id = Column(UUID(as_uuid=True), ForeignKey("bookingpay_bookings.id"), nullable=False)
    payment_intent_id = Column(String)
    status = Column(String)
    amount = Column(Float)
    currency = Column(String, default="USD")
    created_at = Column(DateTime, default=datetime.utcnow)
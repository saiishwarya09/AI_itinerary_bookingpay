from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.types import Enum as SQLEnum
from enum import Enum as PyEnum

Base = declarative_base()


# PYTHON ENUMS

class UserRole(PyEnum):
    TRAVELLER = "TRAVELLER"
    VENDOR = "VENDOR"

class VendorStatus(PyEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


# USER TABLE

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    phone = Column(String)
    hashed_password = Column(String)
    role = Column(SQLEnum(UserRole), default=UserRole.TRAVELLER)
    otp = Column(String, nullable=True)
    otp_created_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

 
    vendor_profile = relationship("VendorProfile", back_populates="user", uselist=False)
    reviews_given = relationship("ReviewFeedback", back_populates="traveller")


# VENDOR PROFILE TABLE

class VendorProfile(Base):
    __tablename__ = "vendor_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    company_name = Column(String, nullable=False)
    account_status = Column(SQLEnum(VendorStatus), default=VendorStatus.ACTIVE)
    average_rating = Column(Float, default=0.0)

    user = relationship("User", back_populates="vendor_profile")
    reviews = relationship("ReviewFeedback", back_populates="vendor")

# REVIEW FEEDBACK TABLE

class ReviewFeedback(Base):
    __tablename__ = "reviews_feedback"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, nullable=False)
    traveller_id = Column(Integer, ForeignKey("users.id"))
    vendor_id = Column(Integer, ForeignKey("vendor_profiles.id"))
    rating = Column(Integer)
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    traveller = relationship("User", back_populates="reviews_given")
    vendor = relationship("VendorProfile", back_populates="reviews")

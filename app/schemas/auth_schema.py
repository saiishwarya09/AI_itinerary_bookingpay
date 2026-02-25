
from pydantic import BaseModel, EmailStr, Field, constr
from enum import Enum
from typing import Optional, List

PHONE_REGEX = r"^[6-9]\d{9}$"


class UserRole(str, Enum):
    TRAVELLER = "TRAVELLER"
    VENDOR = "VENDOR"

class VendorStatus(str, Enum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"

#  Auth Schemas 
class SignupSchema(BaseModel):
    email: EmailStr
    phone: str = Field(..., pattern=PHONE_REGEX)
    password: constr(min_length=3, max_length=72)
    role: UserRole = UserRole.TRAVELLER  

class LoginSchema(BaseModel):
    email: EmailStr
    password: str

class ForgotPasswordSchema(BaseModel):
    email: EmailStr

class ResetPasswordSchema(BaseModel):
    email: EmailStr
    otp: str
    new_password: str

# Role Selection 
class RoleSelectSchema(BaseModel):
    role: UserRole
class RoleUpdateSchema(BaseModel):
    user_id: int
    role: str     

# Vendor Schemas 
class VendorProfileCreateSchema(BaseModel):
    company_name: str

class VendorProfileResponseSchema(BaseModel):
    id: int
    user_id: int
    company_name: str
    account_status: VendorStatus
    average_rating: float

#  Feedback Schemas 
class ReviewSubmitSchema(BaseModel):
    booking_id: int
    vendor_id: int
    rating: int = Field(..., ge=1, le=5)
    comments: Optional[str]

class ReviewResponseSchema(BaseModel):
    id: int
    booking_id: int
    traveller_id: int
    vendor_id: int
    rating: int
    comments: Optional[str]
    created_at: str  

#  Dashboard Schema 
class VendorDashboardSchema(BaseModel):
    id: int
    company_name: str
    average_rating: float
    account_status: VendorStatus
    reviews: Optional[List[ReviewResponseSchema]] = []
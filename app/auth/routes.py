from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import List
from app.db.database import SessionLocal
from app.db.auth_models import User, VendorProfile, ReviewFeedback, UserRole
from app.schemas.auth_schema import (
    SignupSchema,
    LoginSchema,
    ForgotPasswordSchema,
    ResetPasswordSchema,
    RoleSelectSchema,
    VendorDashboardSchema,
    VendorProfileResponseSchema,
    ReviewResponseSchema,
    ReviewSubmitSchema,
    RoleUpdateSchema,
    VendorStatus
)
import hashlib
from passlib.context import CryptContext
from app.auth.jwt_handler import create_access_token
from app.auth.otp import generate_otp, otp_timestamp
from app.auth.email_service import send_email

router = APIRouter(prefix="/auth", tags=["Auth"])
# Password hashing

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    sha256_pw = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return pwd_context.hash(sha256_pw)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    sha256_pw = hashlib.sha256(plain_password.encode("utf-8")).hexdigest()
    return pwd_context.verify(sha256_pw, hashed_password)




def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# SIGNUP

@router.post("/signup")
def signup(user: SignupSchema, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        email=user.email,
        phone=user.phone,
        hashed_password=hash_password(user.password),
        # role=user.role
        role=UserRole(user.role)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "User registered successfully", "user_id": new_user.id}


# LOGIN

@router.post("/login")
def login(user: LoginSchema, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({
        "sub": db_user.email,
        "role": db_user.role.value  # use .value if Enum
    })
    return {"access_token": token, "token_type": "bearer"}

# SELECT ROLE

@router.patch("/select-role")
def select_role(data: RoleUpdateSchema = Body(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        user.role = UserRole(data.role)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid role: {data.role}")

    db.commit()
    db.refresh(user)

    if user.role == UserRole.VENDOR:
        vendor_profile = db.query(VendorProfile).filter(VendorProfile.user_id == user.id).first()
        if not vendor_profile:
            vendor_profile = VendorProfile(user_id=user.id, company_name="New Company")
            db.add(vendor_profile)
            db.commit()
            db.refresh(vendor_profile)

    return {
        "user_id": str(user.id),
        "role_data": {"role": user.role.value},
        "message": f"Role updated to {user.role.value}"
    }

# LIST VENDORS DASHBOARD

@router.get("/dashboard/vendors", response_model=list[VendorProfileResponseSchema])
def get_vendors_dashboard(db: Session = Depends(get_db)):
    vendors = (
        db.query(VendorProfile)
        .filter(VendorProfile.account_status == VendorStatus.ACTIVE.value)  # Must match DB enum
        .order_by(VendorProfile.average_rating.desc())
        .all()
    )
    return vendors


# VENDOR PROFILE DETAILS

@router.get("/dashboard/vendor/{user_id}", response_model=VendorDashboardSchema)
def get_vendor_profile(user_id: int, db: Session = Depends(get_db)):
    vendor = db.query(VendorProfile).filter(VendorProfile.user_id == user_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    reviews = [
        ReviewResponseSchema(
            id=r.id,
            booking_id=r.booking_id,
            traveller_id=r.traveller_id,
            vendor_id=r.vendor_id,
            rating=r.rating,
            comments=r.comments,
            created_at=str(r.created_at)
        ) for r in vendor.reviews
    ]

    return VendorDashboardSchema(
        id=vendor.id,
        company_name=vendor.company_name,
        average_rating=vendor.average_rating,
        account_status=vendor.account_status,
        reviews=reviews
    )

# SUBMIT REVIEW

@router.post("/review/submit")
def submit_feedback(review_data: ReviewSubmitSchema, traveller_id: int = Body(...), db: Session = Depends(get_db)):
    vendor = db.query(VendorProfile).filter(VendorProfile.id == review_data.vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    review = ReviewFeedback(
        booking_id=review_data.booking_id,
        traveller_id=traveller_id,
        vendor_id=review_data.vendor_id,
        rating=review_data.rating,
        comments=review_data.comments
    )
    db.add(review)
    db.commit()

    
    avg_rating = db.query(func.avg(ReviewFeedback.rating)).filter(ReviewFeedback.vendor_id == vendor.id).scalar()
    vendor.average_rating = avg_rating
    db.commit()
    return {"message": "Review submitted successfully", "average_rating": avg_rating}

# FORGOT PASSWORD

@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordSchema, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    otp = generate_otp()
    user.otp = otp
    user.otp_created_at = otp_timestamp()
    db.commit()
    await send_email(user.email, otp)
    return {"message": "OTP sent to email"}


# RESET PASSWORD

@router.post("/reset-password")
def reset_password(data: ResetPasswordSchema, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or user.otp != data.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    if datetime.utcnow() - user.otp_created_at > timedelta(minutes=5):
        raise HTTPException(status_code=400, detail="OTP expired")
    user.hashed_password = hash_password(data.new_password)
    user.otp = None
    user.otp_created_at = None
    db.commit()
    return {"message": "Password reset successful"}
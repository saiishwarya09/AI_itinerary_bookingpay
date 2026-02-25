from app.db.auth_models import Base, User, VendorProfile, ReviewFeedback
from app.core.config import DATABASE_URL
from sqlalchemy import create_engine

engine = create_engine(DATABASE_URL)
Base.metadata.create_all(bind=engine)
print("All tables created successfully!")
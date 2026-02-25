from sqlalchemy import Column, Integer, String, Text, ForeignKey, Float, DECIMAL, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from app.core.config import DATABASE_URL

Base = declarative_base()

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, autoincrement=True)
    cruise_name = Column(String, nullable=False)
    sailing_dates = Column(String, nullable=False)
    cabin_details = Column(String, nullable=False)
    passenger_names = Column(String, nullable=False)

class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False)
    ticket_number = Column(String, nullable=False)
    qr_code_data = Column(Text, nullable=False)
    booking = relationship("Booking")

class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(Integer, primary_key=True, autoincrement=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False)
    invoice_number = Column(String, nullable=False)
    total_amount = Column(DECIMAL, nullable=False)
    booking = relationship("Booking")

class Feedback(Base):
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True, autoincrement=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False)
    user_id = Column(Integer, nullable=False)
    rating = Column(Integer, nullable=False)
    comments = Column(Text, nullable=False)
    sentiment_score = Column(Float)
    booking = relationship("Booking")


engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


Base.metadata.create_all(bind=engine)
print("All tables created successfully!")
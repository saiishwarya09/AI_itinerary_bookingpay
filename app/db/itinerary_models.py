from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, Table
from sqlalchemy.orm import relationship
from app.db.database import Base  

cruise_sailing = Table(
    'cruise_sailing',
    Base.metadata,
    Column('cruise_id', Integer, ForeignKey('cruises.id')),
    Column('sailing_id', Integer, ForeignKey('sailings.id'))
)

class Cruise(Base):
    __tablename__ = "cruises"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    duration_nights = Column(Integer, nullable=False, default=5)  # ← Add this
    travel_style = Column(String)
    price_tier = Column(String)
    onboard_highlights = Column(String)
    ports_of_call = Column(String)
    destination = Column(String, nullable=False)

    sailings = relationship("Sailing", secondary=cruise_sailing, back_populates="cruises")


class Sailing(Base):
    __tablename__ = "sailings"

    id = Column(Integer, primary_key=True, index=True)
    cruise_id = Column(Integer, ForeignKey("cruises.id"), nullable=True)
    embarkation_date = Column(Date, nullable=False)
    availability = Column(Integer, default=0)
    estimated_price = Column(Float)

    cruises = relationship("Cruise", secondary=cruise_sailing, back_populates="sailings")
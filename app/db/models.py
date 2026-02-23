from sqlalchemy import Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class AIIntent(Base):
    __tablename__ = "ai_intents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    raw_text = Column(String)
    detected_intent = Column(String)
    confidence_score = Column(Float)


class PlannerSession(Base):
    __tablename__ = "planner_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    destination = Column(String)
    travel_date = Column(String)
    duration = Column(String)
    budget = Column(String)
    trip_style = Column(String)


class CruiseMetadata(Base):
    __tablename__ = "cruise_metadata"

    id = Column(Integer, primary_key=True)
    type = Column(String) 
    label_en = Column(String)
    label_ar = Column(String)

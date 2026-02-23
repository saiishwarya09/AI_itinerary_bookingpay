from pydantic import BaseModel
from typing import List, Optional
from datetime import date

class ItineraryRequest(BaseModel):
    destination: str
    travel_date: date
    duration_nights: Optional[int]
    budget_min: Optional[float] = 0
    budget_max: Optional[float] = 10000
    travel_style: Optional[str]

class SailingInfo(BaseModel):
    embarkation_date: date
    availability: int
    estimated_price: float

class CruiseInfo(BaseModel):
    name: str
    duration_nights: int
    travel_style: str
    price_tier: str
    ports_of_call: List[str]
    onboard_highlights: List[str]
    sailings: List[SailingInfo]
    destination: str   

class ItineraryResponse(BaseModel):
    selected_cruises: List[CruiseInfo]
    ai_summary: str  
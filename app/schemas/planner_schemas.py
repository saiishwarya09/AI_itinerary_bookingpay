from pydantic import BaseModel
from typing import Optional

class PlannerRequest(BaseModel):
    user_id: int
    destination: Optional[str] = None
    travel_date: Optional[str] = None
    duration: Optional[str] = None
    budget: Optional[str] = None
    trip_style: Optional[str] = None

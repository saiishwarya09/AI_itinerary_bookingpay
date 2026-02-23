from pydantic import BaseModel
from typing import Optional

class AIRequest(BaseModel):
    user_id: int
    message: str


class AIResponse(BaseModel):
    intent: str
    confidence: float
    destination: Optional[str]
    budget: Optional[str]
    duration: Optional[str]
    trip_style: Optional[str]

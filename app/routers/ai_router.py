from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import AIIntent, PlannerSession
from app.schemas.ai_schemas import AIRequest, AIResponse
from app.core.ai_parser import parse_intent

router = APIRouter(prefix="/ai", tags=["AI Intelligence"])

@router.post("/parse", response_model=AIResponse)
def parse_ai(request: AIRequest, db: Session = Depends(get_db)):

    result = parse_intent(request.message)

    db_record = AIIntent(
        user_id=request.user_id,
        raw_text=request.message,
        detected_intent=result["intent"],
        confidence_score=result["confidence"]
    )

    db.add(db_record)
    db.commit()

    # Auto-create planner session if booking
    if result["intent"] == "Booking":
        session = PlannerSession(
            user_id=request.user_id,
            destination=result.get("destination"),
            budget=result.get("budget"),
            duration=result.get("duration"),
            trip_style=result.get("trip_style")
        )
        db.add(session)
        db.commit()

    return result

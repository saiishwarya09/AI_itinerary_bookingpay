from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import PlannerSession, CruiseMetadata
from app.schemas.planner_schemas import PlannerRequest
from app.services.planner_service import apply_defaults

router = APIRouter(prefix="/planner", tags=["Smart Planner"])


@router.post("/step")
def save_step(request: PlannerRequest, db: Session = Depends(get_db)):

    session = db.query(PlannerSession).filter(
        PlannerSession.user_id == request.user_id
    ).first()

    if not session:
        session = PlannerSession(user_id=request.user_id)

    session.destination = request.destination or session.destination
    session.travel_date = request.travel_date or session.travel_date
    session.duration = request.duration or session.duration
    session.budget = request.budget or session.budget
    session.trip_style = request.trip_style or session.trip_style

    db.add(session)
    db.commit()
    db.refresh(session)

    return {"message": "Step Saved", "session_id": session.id}


@router.post("/finalize")
def finalize(user_id: int, db: Session = Depends(get_db)):

    session = db.query(PlannerSession).filter(
        PlannerSession.user_id == user_id
    ).first()

    if not session:
        return {"error": "No session found"}

    final_plan = apply_defaults(session.__dict__)

    return {"status": "Plan Generated", "plan": final_plan}


@router.get("/metadata")
def get_metadata(lang: str = "en", db: Session = Depends(get_db)):

    data = db.query(CruiseMetadata).all()

    return [
        {
            "id": item.id,
            "label": item.label_ar if lang == "ar" else item.label_en
        }
        for item in data
    ]

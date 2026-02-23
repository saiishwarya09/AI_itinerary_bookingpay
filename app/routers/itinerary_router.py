# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from app.db.database import get_db
# from app.db.itinerary_models import Cruise, Sailing
# from app.schemas.itinerary_schemas import ItineraryRequest, ItineraryResponse, CruiseInfo, SailingInfo
# from app.services.itinerary_groq import rank_cruises_groq


# @router.post("/generate", response_model=ItineraryResponse)
# def generate_itinerary(request: ItineraryRequest, db: Session = Depends(get_db)):

#     cruises = db.query(Cruise).all()
#     cruise_list = []

#     for c in cruises:

#         # 1️⃣ Destination filter
#         if request.destination.lower() not in c.destination.lower() and \
#            not any(request.destination.lower() in port.strip().lower()
#                    for port in c.ports_of_call.split(",")):
#             continue

#         # 2️⃣ Travel style filter
#         if request.travel_style.lower() != c.travel_style.lower():
#             continue

#         # 3️⃣ Duration filter (smart ±1 night)
#         if abs(c.duration_nights - request.duration_nights) > 1:
#             continue

#         # 4️⃣ Sailing filter (availability + budget)
#         sailings = [
#             SailingInfo(
#                 embarkation_date=s.embarkation_date,
#                 availability=s.availability,
#                 estimated_price=s.estimated_price
#             )
#             for s in c.sailings
#             if s.availability > 0 and
#                request.budget_min <= s.estimated_price <= request.budget_max
#         ]

#         if sailings:
#             cruise_list.append(
#                 CruiseInfo(
#                     name=c.name,
#                     destination=c.destination,
#                     duration_nights=c.duration_nights,
#                     travel_style=c.travel_style,
#                     price_tier=c.price_tier,
#                     ports_of_call=[p.strip() for p in c.ports_of_call.split(",")],
#                     onboard_highlights=[h.strip() for h in c.onboard_highlights.split(",")],
#                     sailings=sailings
#                 )
#             )

#     if not cruise_list:
#         raise HTTPException(status_code=404, detail="No matching cruises found")

#     return rank_cruises_groq(request.dict(), cruise_list)


# # Endpoint 2: Regenerate itinerary (simulate with same logic)
# # @router.post("/regenerate", response_model=ItineraryResponse)
# # def regenerate_itinerary(request: ItineraryRequest, db: Session = Depends(get_db)):
# #     return generate_itinerary(request, db)
# @router.post("/regenerate", response_model=ItineraryResponse)
# def regenerate_itinerary(request: ItineraryRequest, db: Session = Depends(get_db)):

#     cruise_list = filter_cruises(request, db)

#     if not cruise_list:
#         raise HTTPException(status_code=404, detail="No matching cruises found")

#     request_data = request.dict()
#     request_data["regeneration"] = True   # 🔥 signal to AI

#     return rank_cruises_groq(request_data, cruise_list)

# # Endpoint 3: Edit user preferences
# @router.put("/edit", response_model=ItineraryResponse)
# def edit_itinerary(request: ItineraryRequest, db: Session = Depends(get_db)):
#     return generate_itinerary(request, db)


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.itinerary_models import Cruise
from app.schemas.itinerary_schemas import ItineraryRequest, ItineraryResponse, CruiseInfo, SailingInfo
from app.services.itinerary_groq import rank_cruises_groq

router = APIRouter(prefix="/itinerary", tags=["Itinerary"])


@router.post("/generate", response_model=ItineraryResponse)
def generate_itinerary(request: ItineraryRequest, db: Session = Depends(get_db)):

    cruises = db.query(Cruise).all()
    cruise_list = []

    for c in cruises:

        if request.destination.lower() not in c.destination.lower() and \
           not any(request.destination.lower() in port.strip().lower()
                   for port in c.ports_of_call.split(",")):
            continue

        if request.travel_style.lower() != c.travel_style.lower():
            continue

        if abs(c.duration_nights - request.duration_nights) > 1:
            continue

        sailings = [
            SailingInfo(
                embarkation_date=s.embarkation_date,
                availability=s.availability,
                estimated_price=s.estimated_price
            )
            for s in c.sailings
            if s.availability > 0 and
               request.budget_min <= s.estimated_price <= request.budget_max
        ]

        if sailings:
            cruise_list.append(
                CruiseInfo(
                    name=c.name,
                    destination=c.destination,
                    duration_nights=c.duration_nights,
                    travel_style=c.travel_style,
                    price_tier=c.price_tier,
                    ports_of_call=[p.strip() for p in c.ports_of_call.split(",")],
                    onboard_highlights=[h.strip() for h in c.onboard_highlights.split(",")],
                    sailings=sailings
                )
            )

    if not cruise_list:
        raise HTTPException(status_code=404, detail="No matching cruises found")

    return rank_cruises_groq(request.dict(), cruise_list)


# ✅ Proper Regenerate (No filter_cruises call)
@router.post("/regenerate", response_model=ItineraryResponse)
def regenerate_itinerary(request: ItineraryRequest, db: Session = Depends(get_db)):

    # Reuse generate logic
    response = generate_itinerary(request, db)

    # Tell AI this is regeneration
    request_data = request.dict()
    request_data["regeneration"] = True

    return rank_cruises_groq(request_data, response.selected_cruises)


@router.put("/edit", response_model=ItineraryResponse)
def edit_itinerary(request: ItineraryRequest, db: Session = Depends(get_db)):
    return generate_itinerary(request, db)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import itinerary_router
from app.db.database import engine, Base
from app.routers import ai_router, planner_router
from app.routers import bookingpay_router



Base.metadata.create_all(bind=engine)

app = FastAPI(title="iCruiseEgypt AI-Powered Itinerary")

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(ai_router.router)
app.include_router(planner_router.router)
app.include_router(itinerary_router.router)
app.include_router(bookingpay_router.router)

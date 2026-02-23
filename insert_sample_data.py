from datetime import date
from app.db.database import SessionLocal
from app.db.itinerary_models import Cruise, Sailing

# 1️⃣ Connect to the database
db = SessionLocal()

# 2️⃣ Create Cruise
cruise = Cruise(
    name="Nile Explorer",
    destination="Egypt",          # Make sure Cruise model has this column
    duration_nights=7,
    travel_style="Family",
    price_tier="Standard",
    onboard_highlights="Luxurious cabins, Nile sightseeing",
    ports_of_call="Cairo, Luxor, Aswan"
)

# 3️⃣ Create a corresponding Sailing
sailing = Sailing(
    embarkation_date=date(2026, 2, 21),
    availability=20,
    estimated_price=3000.0
)

# 4️⃣ Link Cruise <-> Sailing (many-to-many)
cruise.sailings.append(sailing)

cruise2 = Cruise(
    name="Pharaoh's Journey",
    destination="Egypt",
    duration_nights=5,
    travel_style="Couple",
    price_tier="Premium",
    onboard_highlights="Fine dining, Historical lectures",
    ports_of_call="Cairo, Luxor, Edfu"
)

sailing2 = Sailing(
    embarkation_date=date(2026, 3, 10),
    availability=15,
    estimated_price=4000.0
)

cruise2.sailings.append(sailing2)
db.add(cruise2)


# ---------------- Cruise 3 ----------------
cruise3 = Cruise(
    name="Luxor & Aswan Explorer",
    destination="Egypt",
    duration_nights=6,
    travel_style="Family",
    price_tier="Standard",
    onboard_highlights="Kids activities, Sightseeing tours",
    ports_of_call="Luxor, Aswan, Kom Ombo"
)

sailing3 = Sailing(
    embarkation_date=date(2026, 4, 5),
    availability=25,
    estimated_price=3500.0
)

cruise3.sailings.append(sailing3)
db.add(cruise3)

# 5️⃣ Add to DB and commit
db.add(cruise)
db.commit()
db.close()

print("Sample cruise and sailing inserted successfully!")

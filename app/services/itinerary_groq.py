from typing import List
from app.schemas.itinerary_schemas import ItineraryResponse, CruiseInfo, SailingInfo
import json
import datetime
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)


def rank_cruises_groq(user_input: dict, cruises: List[CruiseInfo]) -> ItineraryResponse:
    """
    Rank cruises using Groq AI with regeneration support.
    """

    if not cruises:
        return ItineraryResponse(
            selected_cruises=[],
            ai_summary="No cruises available"
        )

    # Detect regeneration mode
    regeneration_mode = user_input.get("regeneration", False)

    # Serialize travel_date if needed
    serializable_input = user_input.copy()
    if isinstance(serializable_input.get("travel_date"), datetime.date):
        serializable_input["travel_date"] = serializable_input["travel_date"].isoformat()

    # Convert CruiseInfo objects to JSON-serializable dictionaries
    cruise_data = []
    for c in cruises:
        sailings_list = []
        for s in c.sailings:
            sailings_list.append({
                "embarkation_date": (
                    s.embarkation_date.isoformat()
                    if isinstance(s.embarkation_date, datetime.date)
                    else s.embarkation_date
                ),
                "availability": s.availability,
                "estimated_price": s.estimated_price
            })

        cruise_data.append({
            "name": c.name,
            "duration_nights": c.duration_nights,
            "travel_style": c.travel_style,
            "price_tier": c.price_tier,
            "ports_of_call": c.ports_of_call,
            "onboard_highlights": c.onboard_highlights,
            "sailings": sailings_list,
            "destination": getattr(c, "destination", "")
        })

   
    if regeneration_mode:
        instruction = """
The user is requesting ALTERNATIVE cruise options.
Avoid returning the exact same top-ranked cruise if possible.
Prioritize different ships, sailing dates, or price tiers.
Provide variety while still respecting user preferences.
"""
    else:
        instruction = """
Select the BEST 3 cruises strictly based on user preferences.
"""

    prompt = f"""
You are a professional cruise travel expert.

{instruction}

User preferences:
{json.dumps(serializable_input)}

Cruises data:
{json.dumps(cruise_data)}

Return ONLY valid JSON in this exact format:
{{
    "selected_cruises": [...],
    "ai_summary": "..."
}}
Do not include explanations outside JSON.
"""

    try:
        response = client.responses.create(
            model="openai/gpt-oss-20b",
            input=prompt,
            temperature=0.9 if regeneration_mode else 0.3
        )

        ai_text = response.output_text.strip()

        # Extract JSON safely
        start = ai_text.find("{")
        end = ai_text.rfind("}") + 1
        ai_text = ai_text[start:end]

        data = json.loads(ai_text)

        selected_cruises = [
            CruiseInfo(
                name=c["name"],
                duration_nights=c["duration_nights"],
                travel_style=c["travel_style"],
                price_tier=c["price_tier"],
                ports_of_call=c["ports_of_call"],
                onboard_highlights=c["onboard_highlights"],
                sailings=[SailingInfo(**s) for s in c["sailings"]],
                destination=c.get("destination", "")
            )
            for c in data.get("selected_cruises", [])
        ]

        ai_summary = data.get("ai_summary", "")

        return ItineraryResponse(
            selected_cruises=selected_cruises,
            ai_summary=ai_summary
        )

    except Exception:
        
        scored = []
        for cruise in cruises:
            score = 0

            if serializable_input.get("travel_style") and cruise.travel_style == serializable_input["travel_style"]:
                score += 2

            if cruise.duration_nights == serializable_input.get("duration_nights"):
                score += 1

            for s in cruise.sailings:
                if serializable_input["budget_min"] <= s.estimated_price <= serializable_input["budget_max"]:
                    score += 1

            scored.append((score, cruise))

        ranked = sorted(scored, key=lambda x: x[0], reverse=True)
        selected_cruises = [c for _, c in ranked[:3]]

        ai_summary = f"Top {len(selected_cruises)} cruises selected based on your preferences (AI fallback)."

        return ItineraryResponse(
            selected_cruises=selected_cruises,
            ai_summary=ai_summary
        )
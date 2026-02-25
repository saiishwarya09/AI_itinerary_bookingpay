import json
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is not set in environment variables!")


client = Groq(api_key=GROQ_API_KEY)


SYSTEM_PROMPT = """
You are an AI engine for iCruiseEgypt.

Detect:
- intent: Booking, Support, Explore
- destination
- budget
- duration
- trip_style
- confidence (0-1)

Return ONLY valid JSON object.
"""


def parse_intent(text: str) -> dict:
    try:
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text}
            ],
            temperature=0.2
        )

        raw_text = completion.choices[0].message.content
        print("RAW RESPONSE CONTENT:", raw_text)

        # Extract JSON from LLM string (remove ``` or extra text)
        first_brace = raw_text.find("{")
        last_brace = raw_text.rfind("}") + 1
        if first_brace != -1 and last_brace != -1:
            json_text = raw_text[first_brace:last_brace]
            try:
                ai_result = json.loads(json_text)
            except json.JSONDecodeError:
                ai_result = {}
        else:
            ai_result = {}

        # Force budget/duration to strings for Pydantic
        return {
            "intent": ai_result.get("intent", "Explore"),
            "confidence": ai_result.get("confidence", 0.5),
            "destination": ai_result.get("destination", None),
            "budget": str(ai_result.get("budget")) if ai_result.get("budget") is not None else None,
            "duration": str(ai_result.get("duration")) if ai_result.get("duration") is not None else None,
            "trip_style": ai_result.get("trip_style", None)
        }

    except Exception as e:
        print("Groq Error:", e)
        return {
            "intent": "Explore",
            "confidence": 0.5,
            "destination": None,
            "budget": None,
            "duration": None,
            "trip_style": None
        }

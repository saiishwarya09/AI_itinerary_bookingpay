import os
import requests

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.ai/v1/predict"

def capture_traveler_intent(user_input: str):
    """
    Sends traveler input to Groq AI to extract intent.
    """
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "travel-intent-v1",
        "input": user_input
    }
    response = requests.post(GROQ_API_URL, json=payload, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Groq AI error: {response.text}")
    return response.json()
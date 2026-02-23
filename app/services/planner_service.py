def apply_defaults(data: dict):
    
    defaults = {
        "destination": "Nile Cruise",
        "travel_date": "Next Available Month",
        "duration": "Medium (4 Nights)",
        "budget": "Standard (1000-3000 USD)",
        "trip_style": "Relaxation"
    }

    for key, value in defaults.items():
        if not data.get(key):
            data[key] = value

    return data

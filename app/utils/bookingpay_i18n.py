messages = {
    "en": {
        "cabin_not_available": "Cabin not available",
        "booking_expired": "Booking expired",
        "guests_added": "Guests added successfully"
    },
    "ar": {
        "cabin_not_available": "الغرفة غير متوفرة",
        "booking_expired": "انتهت صلاحية الحجز",
        "guests_added": "تمت إضافة الركاب بنجاح"
    }
}

def get_message(key, lang="en"):
    return messages.get(lang, {}).get(key, key)
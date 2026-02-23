from datetime import datetime, timedelta

def lock_inventory(booking, hours=4):
    booking.locked_until = datetime.utcnow() + timedelta(hours=hours)
    booking.status = "Pending"
    return booking
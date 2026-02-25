import random
from datetime import datetime

def generate_otp():
    return str(random.randint(100000, 999999))

def otp_timestamp():
    return datetime.utcnow()

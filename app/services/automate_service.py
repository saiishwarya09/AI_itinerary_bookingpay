import stripe, io
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader 
from app.utils.automated_utils import generate_qr, format_pdf_text
from app.core.config import STRIPE_API_KEY
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
import requests
from PIL import Image 
from dotenv import load_dotenv
from reportlab.lib.pagesizes import A4
from openai import OpenAI
import os
import re
from dotenv import load_dotenv
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import (EMAIL_HOST,EMAIL_PORT,EMAIL_USERNAME,EMAIL_PASSWORD,EMAIL_FROM)

stripe.api_key = STRIPE_API_KEY


def process_payment(amount: float, currency: str = "usd") -> str:
    intent = stripe.PaymentIntent.create(amount=int(amount*100), currency=currency)
    return intent.id

# ---------------------- PDF ----------------------
# def generate_ticket_pdf(booking, lang="en") -> io.BytesIO:
#     buffer = io.BytesIO()
#     p = canvas.Canvas(buffer)
#     text = format_pdf_text(


def generate_ticket_pdf(booking, lang="en") -> io.BytesIO:
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4

    # Title
    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, height - 50, "CRUISE E-TICKET")

    # Booking Details
    p.setFont("Helvetica", 12)
    y = height - 100

    lines = [
        f"Cruise: {booking.cruise_name}",
        f"Sailing Dates: {booking.sailing_dates}",
        f"Cabin: {booking.cabin_details}",
        f"Passengers: {booking.passenger_names}",
        f"Booking ID: {booking.id}"
    ]

    for line in lines:
        p.drawString(50, y, line)
        y -= 20

    # QR Code
    qr_buffer = generate_qr(f"BookingID:{booking.id}")
    qr_image = Image.open(qr_buffer)
    p.drawImage(ImageReader(qr_image), width - 150, height - 200, width=100, height=100)

    p.save()
    buffer.seek(0)
    return buffer
#------------------invoice---------------------------

import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

def generate_invoice_pdf(invoice, lang="en") -> io.BytesIO:
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    
    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, height - 50, "INVOICE")


    p.setFont("Helvetica", 12)
    y = height - 100
    lines = [
        f"Invoice Number: {invoice.invoice_number}",
        f"Booking ID: {invoice.booking_id}",
        f"Total Amount: ₹{getattr(invoice, 'total_amount', 'N/A')}",
        f"Status: {getattr(invoice, 'status', 'Pending')}"
    ]

    for line in lines:
        p.drawString(50, y, line)
        y -= 20

   
    p.setFont("Helvetica-Oblique", 10)
    p.drawString(50, 50, "Thank you for booking with us!")

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer

# ---------------------- Notifications ----------------------


def send_notification(channel: str, recipient: str, content: str):

    channel = channel.lower()

    # ---------------- EMAIL (GMAIL SMTP) ----------------
    if channel == "email":

        msg = MIMEMultipart()
        msg["From"] = EMAIL_FROM
        msg["To"] = recipient
        msg["Subject"] = "Travel Notification"

        msg.attach(MIMEText(content, "html"))

        server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
        server.starttls()
        server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()

        return {"status": "Email sent successfully"}


    # ---------------- SMS (TWILIO) ----------------
    elif channel == "sms":

        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        message = client.messages.create(
            body=content,
            from_=TWILIO_PHONE,
            to=recipient
        )

        return {"status": "SMS sent successfully", "sid": message.sid}


   
    else:
        return {"error": "Invalid channel. Use 'email' or 'sms'."}

# app/services/automate_service.py

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is not set in environment variables")

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)


def analyze_sentiment(text: str) -> float:
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a sentiment analyzer. "
                    "Return ONLY a number between -1 and 1."
                )
            },
            {
                "role": "user",
                "content": text
            }
        ],
        temperature=0,
        max_tokens=10
    )

    sentiment_text = response.choices[0].message.content.strip()
    print("MODEL OUTPUT:", sentiment_text)

    import re
    match = re.search(r"-?\d+\.?\d*", sentiment_text)

    if match:
        return float(match.group())

    return 0.0
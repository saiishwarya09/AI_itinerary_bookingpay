from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
import base64  
import tempfile
from app.db.automate_models import Booking, Invoice, Feedback, SessionLocal, Ticket
from app.schemas.automate_schemas import FeedbackSchema, PaymentSchema
from app.services.automate_service import (generate_ticket_pdf,generate_invoice_pdf,send_notification,analyze_sentiment,process_payment)
from io import BytesIO
from fastapi.responses import StreamingResponse
import io
import os

from fastapi import BackgroundTasks
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
router = APIRouter()
conf = ConnectionConfig(
    MAIL_USERNAME="your_email@gmail.com",
    MAIL_PASSWORD="your_password",
    MAIL_FROM="your_email@gmail.com",
    MAIL_PORT=587,
    MAIL_SERVER="smtp.gmail.com",
    MAIL_STARTTLS=True,   
    MAIL_SSL_TLS=False,   
    USE_CREDENTIALS=True
)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

from fastapi.responses import StreamingResponse
import io

@router.get("/fulfillment/{booking_id}/ticket")
def get_ticket(booking_id: int, db: Session = Depends(get_db), lang: str = "en"):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        return {"error": "Booking not found"}

    pdf_buffer = generate_ticket_pdf(booking, lang) 
    pdf_buffer.seek(0)

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=ticket_{booking_id}.pdf"}
    )



    
@router.get("/fulfillment/{booking_id}/invoice")
def get_invoice_pdf(
    booking_id: int,
    db: Session = Depends(get_db),
    lang: str = Query("en", description="Language for the invoice PDF")
):
    
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    
    invoice = db.query(Invoice).filter(Invoice.booking_id == booking_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    
    
    pdf_buffer = generate_invoice_pdf(invoice, lang)
    pdf_buffer.seek(0)

   
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=invoice_{invoice.invoice_number}.pdf"}
    )



@router.post("/feedback/submit")
def submit_feedback(data: FeedbackSchema, db: Session = Depends(get_db)):
    sentiment = analyze_sentiment(data.comments)
    fb = Feedback(
        booking_id=data.booking_id,
        user_id=data.user_id,
        rating=data.rating,
        comments=data.comments,
        sentiment_score=sentiment
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"booking_id": fb.booking_id, "sentiment_score": sentiment}


@router.get("/feedback/analysis/{booking_id}")
def get_feedback_analysis(booking_id: int, db: Session = Depends(get_db)):

    feedback = (
        db.query(Feedback)
        .filter(Feedback.booking_id == booking_id)
        .order_by(Feedback.id.desc())  
        .first()
    )

    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")

    if feedback.sentiment_score > 0.2:
        sentiment_label = "Positive"
    elif feedback.sentiment_score < -0.2:
        sentiment_label = "Negative"
    else:
        sentiment_label = "Neutral"

    return {
        "booking_id": booking_id,
        "rating": feedback.rating,
        "comments": feedback.comments,
        "sentiment_score": feedback.sentiment_score,
        "sentiment_label": sentiment_label
    }
    



conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("EMAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("EMAIL_PASSWORD"),
    MAIL_FROM=os.getenv("EMAIL_FROM"),
    MAIL_PORT=int(os.getenv("EMAIL_PORT", 587)),
    MAIL_SERVER=os.getenv("EMAIL_HOST"),
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True
)


@router.post("/notifications/send")
async def notifications_send(
    booking_id: int = Query(..., description="Booking ID"),
    recipient: str = Query(..., description="Recipient email address"),
    doc_type: str = Query(..., description="Document type: 'ticket', 'invoice', or 'both'"),
    db: Session = Depends(get_db)
):
    
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    attachments = []
    temp_files = []  

  
    if doc_type.lower() in ["ticket", "both"]:
        ticket_pdf = generate_ticket_pdf(booking)
        tmp_ticket = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        tmp_ticket.write(ticket_pdf.getvalue())
        tmp_ticket.close()
        attachments.append(tmp_ticket.name)
        temp_files.append(tmp_ticket.name)

    
    if doc_type.lower() in ["invoice", "both"]:
        invoice = db.query(Invoice).filter(Invoice.booking_id == booking_id).first()
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found")
        invoice_pdf = generate_invoice_pdf(invoice)
        tmp_invoice = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        tmp_invoice.write(invoice_pdf.getvalue())
        tmp_invoice.close()
        attachments.append(tmp_invoice.name)
        temp_files.append(tmp_invoice.name)

    if not attachments:
        raise HTTPException(status_code=400, detail="Invalid doc_type. Choose 'ticket', 'invoice', or 'both'.")

   
    message = MessageSchema(
        subject=f"Booking Documents - {booking_id}",
        recipients=[recipient],
        body="Please find attached your booking documents.",
        subtype="plain",
        attachments=attachments
    )

    fm = FastMail(conf)

    try:
        await fm.send_message(message)  
    except Exception as e:
        for f in temp_files:
            if os.path.exists(f):
                os.remove(f)
        raise HTTPException(status_code=500, detail=f"Failed to send email: {e}")

    for f in temp_files:
        if os.path.exists(f):
            os.remove(f)

    return {"message": f"{doc_type.capitalize()} sent to {recipient}"}



@router.post("/payment/process")
def payment(data: PaymentSchema):
    payment_id = process_payment(data.amount, data.currency)
    return {"payment_id": payment_id, "status": "succeeded"}
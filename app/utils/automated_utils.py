import qrcode
import io
from reportlab.pdfgen import canvas

def generate_qr(data: str) -> io.BytesIO:
    qr = qrcode.make(data)
    buffer = io.BytesIO()
    qr.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer

def format_pdf_text(text: str, lang="en") -> str:
    if lang == "ar":
        return text[::-1]  
    return text
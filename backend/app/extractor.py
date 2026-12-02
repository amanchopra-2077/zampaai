import pdfplumber
import pytesseract
from PIL import Image
from pdf2image import convert_from_path
import io
import tempfile
import os
from typing import Optional


def extract_text_from_pdf(file_bytes: bytes) -> tuple[str, str]:
    """
    Returns (text, method) where method is 'pdfplumber' or 'ocr'
    """
    text = ""
    method = "pdfplumber"

    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception:
        pass

    # If pdfplumber got meaningful text, return it
    if len(text.strip()) > 50:
        return text.strip(), method

    # Fallback to OCR
    method = "ocr"
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        images = convert_from_path(tmp_path, dpi=200)
        ocr_text = ""
        for image in images:
            ocr_text += pytesseract.image_to_string(image) + "\n"
        os.unlink(tmp_path)
        text = ocr_text.strip()
    except Exception as e:
        text = f"OCR_ERROR: {str(e)}"

    return text, method

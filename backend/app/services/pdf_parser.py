"""OCR + text extraction for Reliance Retail / SmartBazaar PDF bills.

Strategy:
  1. Try pdfplumber for digital PDFs (text layer present).
  2. Fall back to pytesseract on a rendered page image for scanned bills.
  3. Detect line-item rows by a regex matching: <description> ... <qty> <price>.
"""
from __future__ import annotations

import io
import re
from datetime import date, datetime
from typing import List, Optional

import pdfplumber
import pytesseract
from PIL import Image
from sqlalchemy.orm import Session

from ..config import settings
from ..models import OrderHistory
from .csv_parser import parse_quantity


if settings.TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD


# A typical Reliance line: "AASHIRVAAD ATTA 5KG     1     325.00"
_LINE_REGEX = re.compile(
    r"^(?P<name>[A-Z0-9][A-Z0-9 .,'/&\-]{4,})\s+(?P<qty>\d+(?:\.\d+)?)\s+(?P<price>\d+(?:\.\d{1,2})?)\s*$"
)
_DATE_REGEX = re.compile(r"(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})")


def _extract_text(path: str) -> str:
    chunks: List[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if not text.strip():
                # Scanned page — OCR the rendered image.
                im = page.to_image(resolution=200).original
                if isinstance(im, bytes):
                    im = Image.open(io.BytesIO(im))
                text = pytesseract.image_to_string(im)
            chunks.append(text)
    return "\n".join(chunks)


def _detect_bill_date(text: str) -> date:
    m = _DATE_REGEX.search(text)
    if not m:
        return date.today()
    raw = m.group(1).replace("-", "/")
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return date.today()


def ingest_pdf(db: Session, user_id: int, source: str, path: str) -> int:
    text = _extract_text(path)
    bill_date = _detect_bill_date(text)

    inserted = 0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = _LINE_REGEX.match(line)
        if not m:
            continue

        name = re.sub(r"\s+", " ", m.group("name")).title()
        qty_raw = float(m.group("qty"))
        price_raw = float(m.group("price"))

        # If the title encodes pack size (e.g. "Atta 5Kg"), prefer that.
        qty_val, qty_unit = parse_quantity(name)
        if qty_val is None:
            qty_val = qty_raw

        record = OrderHistory(
            user_id=user_id,
            source=source,
            order_date=bill_date,
            raw_name=name,
            quantity=qty_val,
            unit=qty_unit,
            price=price_raw,
            raw_payload={"raw_line": line},
        )
        db.add(record)
        inserted += 1

    db.commit()
    return inserted

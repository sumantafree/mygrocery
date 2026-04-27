"""Ingest CSV order history exports from Amazon, Blinkit, BigBasket.

Handles slightly different column conventions per source. Falls back to
heuristic column detection if the exact headers are missing.
"""
from __future__ import annotations

import re
from datetime import datetime, date
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from ..models import OrderHistory


SOURCE_COLUMN_MAP = {
    "amazon": {
        "name": ["Title", "Product Name", "Item Name", "Product"],
        "qty":  ["Quantity", "Qty", "Item Quantity"],
        "price":["Item Total", "Unit Price", "Price", "Total Owed"],
        "date": ["Order Date", "Purchase Date", "Date"],
    },
    "blinkit": {
        "name": ["Product", "Item", "Name"],
        "qty":  ["Qty", "Quantity"],
        "price":["Price", "MRP", "Total"],
        "date": ["Order Date", "Date"],
    },
    "bigbasket": {
        "name": ["Product Name", "Item", "Description"],
        "qty":  ["Quantity", "Qty"],
        "price":["Total", "Price", "MRP"],
        "date": ["Order Date", "Invoice Date", "Date"],
    },
    "reliance": {
        "name": ["Description", "Product", "Item"],
        "qty":  ["Qty", "Quantity"],
        "price":["Total", "Amount", "Price"],
        "date": ["Bill Date", "Invoice Date", "Date"],
    },
}


_QTY_REGEX = re.compile(
    r"(\d+(?:\.\d+)?)\s*(kg|g|gm|gms|grams?|l|ltr|litres?|ml|pcs?|pieces?|pack|packets?)",
    re.IGNORECASE,
)


def _first_present(row: pd.Series, candidates: list[str]) -> Optional[str]:
    for c in candidates:
        if c in row and pd.notna(row[c]):
            return str(row[c])
    return None


def parse_quantity(text: str) -> tuple[Optional[float], Optional[str]]:
    """Extract (value, unit) from a noisy product title or qty cell."""
    if text is None:
        return None, None
    m = _QTY_REGEX.search(str(text))
    if not m:
        return None, None
    value = float(m.group(1))
    unit = m.group(2).lower()
    unit_map = {
        "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
        "kg": "kg",
        "ml": "ml",
        "l": "l", "ltr": "l", "litre": "l", "litres": "l",
        "pc": "pcs", "pcs": "pcs", "piece": "pcs", "pieces": "pcs",
        "pack": "pcs", "packet": "pcs", "packets": "pcs",
    }
    return value, unit_map.get(unit, unit)


def _parse_date(text: Optional[str]) -> date:
    if not text:
        return date.today()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(str(text).strip(), fmt).date()
        except ValueError:
            continue
    try:
        return pd.to_datetime(text).date()
    except Exception:
        return date.today()


def _to_float(value) -> Optional[float]:
    if value is None:
        return None
    s = re.sub(r"[^0-9.\-]", "", str(value))
    try:
        return float(s) if s else None
    except ValueError:
        return None


def ingest_csv(db: Session, user_id: int, source: str, path: str) -> int:
    df = pd.read_csv(path, encoding_errors="ignore")
    columns = SOURCE_COLUMN_MAP.get(source, SOURCE_COLUMN_MAP["amazon"])

    inserted = 0
    for _, row in df.iterrows():
        name = _first_present(row, columns["name"])
        if not name:
            continue
        raw_qty = _first_present(row, columns["qty"])
        raw_date = _first_present(row, columns["date"])
        raw_price = _first_present(row, columns["price"])

        qty_val, qty_unit = parse_quantity(name)
        if qty_val is None and raw_qty:
            qty_val, qty_unit = parse_quantity(raw_qty)
            if qty_val is None:
                qty_val = _to_float(raw_qty) or 1.0

        record = OrderHistory(
            user_id=user_id,
            source=source,
            order_date=_parse_date(raw_date),
            raw_name=name.strip(),
            quantity=qty_val or 1.0,
            unit=qty_unit,
            price=_to_float(raw_price),
            raw_payload=row.dropna().astype(str).to_dict(),
        )
        db.add(record)
        inserted += 1

    db.commit()
    return inserted

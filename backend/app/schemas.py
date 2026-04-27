from datetime import date, datetime
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr, Field


# ---------- auth ----------
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: Optional[str] = None
    phone: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: Optional[str] = None
    phone: Optional[str] = None

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- order history ----------
class OrderHistoryOut(BaseModel):
    id: int
    source: str
    order_date: date
    raw_name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    price: Optional[float] = None

    class Config:
        from_attributes = True


# ---------- products ----------
class NormalizedProductOut(BaseModel):
    id: int
    canonical_name: str
    aliases: List[str] = []
    avg_quantity: Optional[float] = None
    base_unit: Optional[str] = None
    purchase_count: int
    last_purchased_at: Optional[date] = None
    avg_interval_days: Optional[float] = None

    class Config:
        from_attributes = True


# ---------- predictions ----------
class PredictRequest(BaseModel):
    month: Optional[date] = None  # default: next month


class PredictionOut(BaseModel):
    canonical_name: str
    predicted_quantity: float
    base_unit: Optional[str] = None
    confidence: float
    reasoning: Optional[str] = None
    month: date

    class Config:
        from_attributes = True


# ---------- deals ----------
class FindDealsRequest(BaseModel):
    canonical_names: Optional[List[str]] = None  # default: this month's predictions
    platforms: Optional[List[str]] = None        # default: all three


class DealOut(BaseModel):
    id: int
    canonical_name: str
    platform: str
    matched_title: str
    pack_size_value: Optional[float] = None
    pack_size_unit: Optional[str] = None
    price: Optional[float] = None
    mrp: Optional[float] = None
    unit_price: Optional[float] = None
    product_url: Optional[str] = None
    image_url: Optional[str] = None
    match_score: Optional[float] = None
    is_best_price: bool

    class Config:
        from_attributes = True


# ---------- whatsapp ----------
class SendWhatsAppRequest(BaseModel):
    to_number: Optional[str] = None     # default: user's stored phone
    only_best_price: bool = True
    canonical_names: Optional[List[str]] = None


class SendWhatsAppResponse(BaseModel):
    sent: bool
    message_sid: Optional[str] = None
    body_preview: str


# ---------- upload ----------
class UploadResponse(BaseModel):
    saved_filename: str
    source: str
    rows_ingested: int


# ---------- parse ----------
class ParseResponse(BaseModel):
    products_normalized: int
    aliases_added: int

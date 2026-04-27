from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, Numeric,
    ForeignKey, Boolean, JSON, UniqueConstraint, func
)
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    phone = Column(String(20))
    created_at = Column(DateTime, server_default=func.now())

    orders = relationship("OrderHistory", back_populates="user", cascade="all, delete")


class OrderHistory(Base):
    __tablename__ = "order_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    source = Column(String(50), nullable=False)
    order_date = Column(Date, nullable=False)
    raw_name = Column(Text, nullable=False)
    quantity = Column(Numeric(12, 3), default=1)
    unit = Column(String(20))
    price = Column(Numeric(12, 2))
    raw_payload = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="orders")


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(Text, nullable=False)
    category = Column(String(100))
    base_unit = Column(String(20))
    created_at = Column(DateTime, server_default=func.now())


class NormalizedProduct(Base):
    __tablename__ = "normalized_products"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"))
    canonical_name = Column(Text, nullable=False)
    aliases = Column(JSON, default=list)
    avg_quantity = Column(Numeric(12, 3))
    base_unit = Column(String(20))
    purchase_count = Column(Integer, default=0)
    last_purchased_at = Column(Date)
    avg_interval_days = Column(Numeric(8, 2))
    created_at = Column(DateTime, server_default=func.now())


class MonthlyPrediction(Base):
    __tablename__ = "monthly_predictions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    month = Column(Date, nullable=False)
    canonical_name = Column(Text, nullable=False)
    predicted_quantity = Column(Numeric(12, 3), nullable=False)
    base_unit = Column(String(20))
    confidence = Column(Numeric(4, 3))
    reasoning = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (UniqueConstraint("user_id", "month", "canonical_name"),)


class Deal(Base):
    __tablename__ = "deals"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    canonical_name = Column(Text, nullable=False)
    platform = Column(String(50), nullable=False)
    matched_title = Column(Text, nullable=False)
    pack_size_value = Column(Numeric(12, 3))
    pack_size_unit = Column(String(20))
    price = Column(Numeric(12, 2))
    mrp = Column(Numeric(12, 2))
    unit_price = Column(Numeric(12, 4))
    product_url = Column(Text)
    image_url = Column(Text)
    match_score = Column(Numeric(4, 3))
    is_best_price = Column(Boolean, default=False)
    fetched_at = Column(DateTime, server_default=func.now())


class MessageLog(Base):
    __tablename__ = "message_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    channel = Column(String(20), default="whatsapp")
    to_number = Column(String(20), nullable=False)
    body = Column(Text, nullable=False)
    twilio_sid = Column(String(64))
    status = Column(String(40))
    error_message = Column(Text)
    sent_at = Column(DateTime, server_default=func.now())

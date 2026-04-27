"""Twilio WhatsApp delivery for the user's deals summary."""
from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

from ..config import settings
from ..models import Deal, MessageLog
from ..schemas import SendWhatsAppResponse


PLATFORM_LABELS = {
    "amazon_fresh": "Amazon Fresh",
    "blinkit":      "Blinkit",
    "bigbasket":    "BigBasket",
}


def _format_message(deals: List[Deal], only_best_price: bool) -> str:
    if only_best_price:
        deals = [d for d in deals if d.is_best_price]
    if not deals:
        return "No deals found yet — run /find-deals first."

    by_product = {}
    for d in deals:
        by_product.setdefault(d.canonical_name, []).append(d)

    lines = ["*Your Grocery AI plan*", ""]
    for product, items in by_product.items():
        lines.append(f"• {product}")
        for d in items:
            label = PLATFORM_LABELS.get(d.platform, d.platform)
            tag = "  ⭐ BEST" if d.is_best_price else ""
            price_str = f"₹{float(d.price):.0f}" if d.price else "—"
            pack = ""
            if d.pack_size_value and d.pack_size_unit:
                pack = f" ({d.pack_size_value}{d.pack_size_unit})"
            lines.append(f"   - {label}{pack}: {price_str}{tag}")
            if d.product_url:
                lines.append(f"     {d.product_url}")
        lines.append("")
    lines.append("Reply ORDER to confirm.")
    return "\n".join(lines)


def _normalize_to(number: str) -> str:
    n = number.strip()
    return n if n.startswith("whatsapp:") else f"whatsapp:{n}"


def send_deal_summary(
    db: Session,
    user_id: int,
    to_number: str,
    only_best_price: bool,
    canonical_names: Optional[List[str]],
) -> SendWhatsAppResponse:
    q = db.query(Deal).filter(Deal.user_id == user_id)
    if canonical_names:
        q = q.filter(Deal.canonical_name.in_(canonical_names))
    deals = q.order_by(Deal.canonical_name, Deal.is_best_price.desc()).all()

    body = _format_message(deals, only_best_price)
    body_preview = body[:160]

    if not (settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN):
        # Dev mode — log without sending.
        log = MessageLog(
            user_id=user_id, to_number=to_number, body=body,
            status="dry_run", error_message="Twilio creds not configured",
        )
        db.add(log)
        db.commit()
        return SendWhatsAppResponse(sent=False, body_preview=body_preview)

    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    try:
        msg = client.messages.create(
            from_=settings.TWILIO_WHATSAPP_FROM,
            to=_normalize_to(to_number),
            body=body,
        )
        log = MessageLog(
            user_id=user_id, to_number=to_number, body=body,
            twilio_sid=msg.sid, status=msg.status,
        )
        db.add(log)
        db.commit()
        return SendWhatsAppResponse(sent=True, message_sid=msg.sid, body_preview=body_preview)
    except TwilioRestException as e:
        log = MessageLog(
            user_id=user_id, to_number=to_number, body=body,
            status="failed", error_message=str(e),
        )
        db.add(log)
        db.commit()
        return SendWhatsAppResponse(sent=False, body_preview=body_preview)

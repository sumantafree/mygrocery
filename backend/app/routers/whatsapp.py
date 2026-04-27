from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import User
from ..schemas import SendWhatsAppRequest, SendWhatsAppResponse
from ..services.whatsapp_service import send_deal_summary

router = APIRouter()


@router.post("/send-whatsapp", response_model=SendWhatsAppResponse)
def send_whatsapp(
    payload: SendWhatsAppRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    to_number = payload.to_number or current.phone
    if not to_number:
        raise HTTPException(400, "No phone number provided and user has no stored phone")

    return send_deal_summary(
        db,
        user_id=current.id,
        to_number=to_number,
        only_best_price=payload.only_best_price,
        canonical_names=payload.canonical_names,
    )

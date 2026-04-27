from datetime import date
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import User
from ..schemas import PredictRequest, PredictionOut
from ..services.predictor import predict_month

router = APIRouter()


@router.post("/predict", response_model=List[PredictionOut])
def predict(
    payload: PredictRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    target_month = payload.month or _next_month_start(date.today())
    return predict_month(db, current.id, target_month)


def _next_month_start(today: date) -> date:
    if today.month == 12:
        return date(today.year + 1, 1, 1)
    return date(today.year, today.month + 1, 1)

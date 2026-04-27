from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import NormalizedProduct, User
from ..schemas import NormalizedProductOut

router = APIRouter()


@router.get("/products", response_model=List[NormalizedProductOut])
def list_products(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    rows = (
        db.query(NormalizedProduct)
        .filter(NormalizedProduct.user_id == current.id)
        .order_by(NormalizedProduct.purchase_count.desc())
        .all()
    )
    return rows

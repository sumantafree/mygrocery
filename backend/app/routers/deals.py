from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import User
from ..schemas import FindDealsRequest, DealOut
from ..services.price_compare import find_best_deals

router = APIRouter()


@router.post("/find-deals", response_model=List[DealOut])
async def find_deals(
    payload: FindDealsRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """Scrape Amazon Fresh, Blinkit, BigBasket for each requested product
    (or this user's current monthly predictions), then mark the cheapest
    per-unit deal as best_price.
    """
    deals = await find_best_deals(
        db,
        user_id=current.id,
        canonical_names=payload.canonical_names,
        platforms=payload.platforms or ["amazon_fresh", "blinkit", "bigbasket"],
    )
    return deals

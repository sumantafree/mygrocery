from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import User
from ..schemas import ParseResponse
from ..services.normalizer import normalize_user_orders

router = APIRouter()


@router.post("/parse", response_model=ParseResponse)
def parse_history(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    """Run the normalization engine over this user's order_history.

    Clusters raw product names (Amazon "Aashirvaad Atta 5 Kg", Blinkit "atta 5kg",
    Reliance "AASHIRVAAD WHOLE WHEAT 5KG") into one canonical product, learns the
    average pack size, purchase count, and avg purchase interval.
    """
    result = normalize_user_orders(db, current.id)
    return ParseResponse(**result)

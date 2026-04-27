"""Monthly grocery prediction.

For each normalized product, predict the quantity needed for the target month
using two signals:
    1. Cadence — avg purchase interval. If a customer buys atta every 21 days,
       in a 30-day month they need ~1.43 packs.
    2. Long-run rate — total quantity ever purchased / months observed.

We blend them with a confidence score driven by purchase_count and stability of
the interval (lower variance ⇒ higher confidence).
"""
from __future__ import annotations

from datetime import date, timedelta
from statistics import mean, pstdev
from typing import List

from sqlalchemy.orm import Session

from ..models import MonthlyPrediction, NormalizedProduct, OrderHistory


def _month_days(month_start: date) -> int:
    if month_start.month == 12:
        nxt = date(month_start.year + 1, 1, 1)
    else:
        nxt = date(month_start.year, month_start.month + 1, 1)
    return (nxt - month_start).days


def _months_observed(orders: List[OrderHistory]) -> float:
    if not orders:
        return 1.0
    earliest = min(o.order_date for o in orders)
    span_days = max((date.today() - earliest).days, 30)
    return span_days / 30.0


def _confidence(purchase_count: int, intervals: List[int]) -> float:
    base = min(purchase_count / 6.0, 1.0)        # 6+ purchases ⇒ saturated
    if len(intervals) >= 2:
        m = mean(intervals)
        s = pstdev(intervals)
        cv = s / m if m else 1.0                 # coefficient of variation
        stability = max(0.0, 1.0 - min(cv, 1.0))
    else:
        stability = 0.4
    return round(0.6 * base + 0.4 * stability, 3)


def predict_month(db: Session, user_id: int, month_start: date) -> List[MonthlyPrediction]:
    products = (
        db.query(NormalizedProduct)
        .filter(NormalizedProduct.user_id == user_id)
        .all()
    )
    if not products:
        return []

    days_in_month = _month_days(month_start)

    # Wipe previous predictions for this month so /predict is idempotent.
    db.query(MonthlyPrediction).filter(
        MonthlyPrediction.user_id == user_id,
        MonthlyPrediction.month == month_start,
    ).delete()
    db.flush()

    out: List[MonthlyPrediction] = []
    for p in products:
        # Pull the user's history for any alias of this canonical product.
        aliases = list(p.aliases or [])
        if p.canonical_name and p.canonical_name not in aliases:
            aliases.append(p.canonical_name)
        history = (
            db.query(OrderHistory)
            .filter(OrderHistory.user_id == user_id, OrderHistory.raw_name.in_(aliases))
            .all()
        )
        if not history:
            continue

        sorted_dates = sorted(o.order_date for o in history)
        intervals = [
            (sorted_dates[i] - sorted_dates[i - 1]).days
            for i in range(1, len(sorted_dates))
        ]
        intervals = [d for d in intervals if d > 0]
        avg_qty = float(p.avg_quantity or 1.0)

        if intervals:
            avg_interval = mean(intervals)
            cycles_in_month = days_in_month / avg_interval if avg_interval else 1.0
            qty_cadence = cycles_in_month * avg_qty
        else:
            qty_cadence = avg_qty

        total_qty = sum(float(o.quantity or 0) for o in history)
        rate_per_month = total_qty / max(_months_observed(history), 1.0)

        # Blend cadence (weight 0.6) and long-run rate (0.4).
        predicted = round(0.6 * qty_cadence + 0.4 * rate_per_month, 3)
        if predicted <= 0:
            continue

        confidence = _confidence(p.purchase_count, intervals)
        reasoning = (
            f"Bought {p.purchase_count}× over avg every "
            f"{round(mean(intervals), 1) if intervals else '?'}d "
            f"@ {avg_qty}{p.base_unit or ''} per pack."
        )

        row = MonthlyPrediction(
            user_id=user_id,
            month=month_start,
            canonical_name=p.canonical_name,
            predicted_quantity=predicted,
            base_unit=p.base_unit,
            confidence=confidence,
            reasoning=reasoning,
        )
        db.add(row)
        out.append(row)

    db.commit()
    for r in out:
        db.refresh(r)
    return out

"""Price comparison engine.

For each canonical product (or the user's current monthly predictions if none
provided), call each platform scraper, fuzzy-match titles, normalize pack sizes
to a common unit (kg / l / pcs), then mark the lowest-unit-price match per
product across platforms as `is_best_price`.
"""
from __future__ import annotations

import asyncio
from datetime import date, datetime
from typing import List, Optional

from rapidfuzz import fuzz
from sqlalchemy.orm import Session

from ..models import Deal, MonthlyPrediction, NormalizedProduct
from ..scrapers.amazon import AmazonFreshScraper
from ..scrapers.bigbasket import BigBasketScraper
from ..scrapers.blinkit import BlinkitScraper

PLATFORMS = {
    "amazon_fresh": AmazonFreshScraper,
    "blinkit": BlinkitScraper,
    "bigbasket": BigBasketScraper,
}


def _to_base(value: Optional[float], unit: Optional[str]) -> tuple[Optional[float], Optional[str]]:
    """Normalize a pack size to a base unit (kg / l / pcs)."""
    if value is None or unit is None:
        return None, None
    u = unit.lower()
    if u in ("g", "gm", "gms", "gram", "grams"):
        return value / 1000.0, "kg"
    if u in ("kg",):
        return float(value), "kg"
    if u in ("ml",):
        return value / 1000.0, "l"
    if u in ("l", "ltr", "litre", "litres"):
        return float(value), "l"
    if u in ("pc", "pcs", "piece", "pieces", "pack", "packet", "packets"):
        return float(value), "pcs"
    return float(value), u


def _unit_price(price: Optional[float], pack_value: Optional[float], pack_unit: Optional[str]) -> Optional[float]:
    base_v, _ = _to_base(pack_value, pack_unit)
    if price is None or not base_v:
        return None
    return round(price / base_v, 4)


async def _run_scrapers(query: str, platforms: List[str]) -> List[dict]:
    tasks = []
    for p in platforms:
        cls = PLATFORMS.get(p)
        if not cls:
            continue
        tasks.append(cls().search(query))
    nested = await asyncio.gather(*tasks, return_exceptions=True)

    flat: List[dict] = []
    for platform, result in zip(platforms, nested):
        if isinstance(result, Exception):
            continue
        for item in result or []:
            item.setdefault("platform", platform)
            flat.append(item)
    return flat


def _resolve_targets(
    db: Session, user_id: int, canonical_names: Optional[List[str]]
) -> List[str]:
    if canonical_names:
        return canonical_names

    # Default: this user's most recent month's predictions.
    latest_month = (
        db.query(MonthlyPrediction.month)
        .filter(MonthlyPrediction.user_id == user_id)
        .order_by(MonthlyPrediction.month.desc())
        .first()
    )
    if latest_month:
        rows = (
            db.query(MonthlyPrediction.canonical_name)
            .filter(
                MonthlyPrediction.user_id == user_id,
                MonthlyPrediction.month == latest_month[0],
            )
            .all()
        )
        return [r[0] for r in rows]

    # Fall back to top normalized products.
    rows = (
        db.query(NormalizedProduct.canonical_name)
        .filter(NormalizedProduct.user_id == user_id)
        .order_by(NormalizedProduct.purchase_count.desc())
        .limit(15)
        .all()
    )
    return [r[0] for r in rows]


async def find_best_deals(
    db: Session,
    user_id: int,
    canonical_names: Optional[List[str]],
    platforms: List[str],
) -> List[Deal]:
    targets = _resolve_targets(db, user_id, canonical_names)
    if not targets:
        return []

    # Clear deals for the targets we are about to refresh.
    db.query(Deal).filter(
        Deal.user_id == user_id,
        Deal.canonical_name.in_(targets),
    ).delete(synchronize_session=False)
    db.flush()

    saved: List[Deal] = []

    for canonical in targets:
        items = await _run_scrapers(canonical, platforms)

        scored = []
        for item in items:
            score = fuzz.token_set_ratio(canonical.lower(), item["title"].lower()) / 100.0
            if score < 0.55:
                continue
            up = _unit_price(item.get("price"), item.get("pack_value"), item.get("pack_unit"))
            scored.append({**item, "match_score": round(score, 3), "unit_price": up})

        if not scored:
            continue

        # Best price = lowest non-null unit_price; fall back to lowest sticker price.
        with_unit = [s for s in scored if s["unit_price"] is not None]
        ranking_pool = with_unit or scored
        best = min(
            ranking_pool,
            key=lambda s: s["unit_price"] if s["unit_price"] is not None else (s.get("price") or 1e9),
        )

        for s in scored:
            row = Deal(
                user_id=user_id,
                canonical_name=canonical,
                platform=s["platform"],
                matched_title=s["title"],
                pack_size_value=s.get("pack_value"),
                pack_size_unit=s.get("pack_unit"),
                price=s.get("price"),
                mrp=s.get("mrp"),
                unit_price=s.get("unit_price"),
                product_url=s.get("url"),
                image_url=s.get("image"),
                match_score=s["match_score"],
                is_best_price=(s is best),
            )
            db.add(row)
            saved.append(row)

    db.commit()
    for r in saved:
        db.refresh(r)
    return saved

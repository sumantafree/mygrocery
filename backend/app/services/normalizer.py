"""Normalize raw product names from order_history into canonical products.

Uses RapidFuzz token-set ratio for high-recall fuzzy matching, then
sentence-transformers embeddings for a semantic confirmation pass. The
embedding model is loaded lazily so the API stays fast on cold start.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from statistics import mean
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz, process
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import NormalizedProduct, OrderHistory


_STOPWORDS = {
    "pack", "of", "kg", "kgs", "g", "gm", "gms", "ml", "l", "ltr", "litre",
    "pcs", "piece", "pieces", "packet", "packets", "the", "and", "with",
    "premium", "fresh", "natural", "organic", "best", "value", "combo",
}
_BRAND_HINTS = {"aashirvaad", "fortune", "tata", "amul", "mother dairy",
                "saffola", "patanjali", "britannia", "haldiram", "nestle"}

_FUZZY_THRESHOLD = 82      # rapidfuzz score
_EMBED_THRESHOLD = 0.72    # cosine similarity
_embedder = None


def _get_embedder():
    global _embedder
    if _embedder is None:
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


def _strip_pack_size(name: str) -> str:
    name = re.sub(
        r"\d+(?:\.\d+)?\s*(?:kg|g|gm|gms|grams?|l|ltr|litres?|ml|pcs?|pieces?|pack|packets?)",
        " ",
        name,
        flags=re.IGNORECASE,
    )
    name = re.sub(r"[^a-zA-Z\s]", " ", name)
    tokens = [t.lower() for t in name.split() if t.lower() not in _STOPWORDS]
    return " ".join(tokens).strip()


def _avg_interval_days(dates: List[date]) -> Optional[float]:
    if len(dates) < 2:
        return None
    sorted_d = sorted(dates)
    deltas = [(sorted_d[i] - sorted_d[i - 1]).days for i in range(1, len(sorted_d))]
    deltas = [d for d in deltas if d > 0]
    return float(mean(deltas)) if deltas else None


def _cluster(raw_names: List[str]) -> Dict[str, List[str]]:
    """Group raw names into clusters keyed by a chosen canonical name."""
    cleaned = {raw: _strip_pack_size(raw) for raw in raw_names}
    clusters: Dict[str, List[str]] = {}

    for raw, clean in cleaned.items():
        if not clean:
            clusters.setdefault(raw, []).append(raw)
            continue
        match: Optional[Tuple[str, float, int]] = process.extractOne(
            clean, list(clusters.keys()), scorer=fuzz.token_set_ratio
        )
        if match and match[1] >= _FUZZY_THRESHOLD:
            clusters[match[0]].append(raw)
        else:
            clusters[clean] = [raw]

    # Semantic merge pass — combine clusters whose canonical names embed close.
    keys = list(clusters.keys())
    if len(keys) > 1:
        try:
            model = _get_embedder()
            from sentence_transformers import util
            emb = model.encode(keys, convert_to_tensor=True, normalize_embeddings=True)
            sims = util.cos_sim(emb, emb).cpu().numpy()
            merged: Dict[str, List[str]] = {}
            taken = [False] * len(keys)
            for i, key in enumerate(keys):
                if taken[i]:
                    continue
                bucket = list(clusters[key])
                taken[i] = True
                for j in range(i + 1, len(keys)):
                    if not taken[j] and sims[i][j] >= _EMBED_THRESHOLD:
                        bucket.extend(clusters[keys[j]])
                        taken[j] = True
                merged[key] = bucket
            clusters = merged
        except Exception:
            # If embeddings fail (offline / model missing) keep fuzzy result.
            pass

    return clusters


def _pick_display_name(cluster_members: List[str]) -> str:
    """Pick the longest member as the human-friendly canonical name,
    preferring members that contain a known brand hint.
    """
    branded = [m for m in cluster_members if any(b in m.lower() for b in _BRAND_HINTS)]
    candidates = branded or cluster_members
    return max(candidates, key=len).title()


def normalize_user_orders(db: Session, user_id: int) -> dict:
    orders = db.query(OrderHistory).filter(OrderHistory.user_id == user_id).all()
    if not orders:
        return {"products_normalized": 0, "aliases_added": 0}

    raw_names = list({o.raw_name for o in orders})
    clusters = _cluster(raw_names)

    by_raw_name = {raw: o for o in orders for raw in [o.raw_name]}
    grouped: Dict[str, List[OrderHistory]] = defaultdict(list)
    for canonical, raws in clusters.items():
        for raw in raws:
            for o in orders:
                if o.raw_name == raw:
                    grouped[canonical].append(o)

    # Wipe & rewrite this user's normalized table — idempotent.
    db.query(NormalizedProduct).filter(NormalizedProduct.user_id == user_id).delete()
    db.flush()

    products_normalized = 0
    aliases_added = 0

    for canonical_key, items in grouped.items():
        if not items:
            continue
        display_name = _pick_display_name([i.raw_name for i in items])
        aliases = sorted({i.raw_name for i in items})
        units = [i.unit for i in items if i.unit]
        unit = max(set(units), key=units.count) if units else None
        qtys = [float(i.quantity) for i in items if i.quantity is not None]
        avg_qty = mean(qtys) if qtys else None
        dates = [i.order_date for i in items if i.order_date]
        interval = _avg_interval_days(dates)

        np_row = NormalizedProduct(
            user_id=user_id,
            canonical_name=display_name,
            aliases=aliases,
            avg_quantity=avg_qty,
            base_unit=unit,
            purchase_count=len(items),
            last_purchased_at=max(dates) if dates else None,
            avg_interval_days=interval,
        )
        db.add(np_row)
        products_normalized += 1
        aliases_added += len(aliases)

    db.commit()
    return {"products_normalized": products_normalized, "aliases_added": aliases_added}

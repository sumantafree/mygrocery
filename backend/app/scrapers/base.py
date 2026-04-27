"""Common Playwright machinery for the e-commerce scrapers.

Each subclass implements `search(query) -> List[dict]` returning items shaped:
    {
        "title":      str,
        "price":      float | None,        # ₹
        "mrp":        float | None,
        "pack_value": float | None,
        "pack_unit":  str   | None,        # kg, g, l, ml, pcs
        "url":        str   | None,
        "image":      str   | None,
    }

Sites change layouts often. Selectors below are best-effort and intentionally
defensive; failure to extract a field returns None rather than raising.
"""
from __future__ import annotations

import asyncio
import re
from typing import List, Optional

from playwright.async_api import async_playwright, Browser, BrowserContext

from ..config import settings


_PACK_REGEX = re.compile(
    r"(\d+(?:\.\d+)?)\s*(kg|kgs|g|gm|gms|grams?|l|ltr|litres?|ml|pcs?|pieces?|pack|packets?)",
    re.IGNORECASE,
)


def parse_pack(text: str) -> tuple[Optional[float], Optional[str]]:
    if not text:
        return None, None
    m = _PACK_REGEX.search(text)
    if not m:
        return None, None
    val = float(m.group(1))
    unit = m.group(2).lower()
    unit_map = {
        "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
        "kg": "kg", "kgs": "kg",
        "ml": "ml",
        "l": "l", "ltr": "l", "litre": "l", "litres": "l",
        "pc": "pcs", "pcs": "pcs", "piece": "pcs", "pieces": "pcs",
        "pack": "pcs", "packet": "pcs", "packets": "pcs",
    }
    return val, unit_map.get(unit, unit)


def parse_price(text: str) -> Optional[float]:
    if not text:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)*)", text.replace("₹", "").replace(",", ""))
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


class BaseScraper:
    name: str = "base"
    timeout_ms: int = 20_000
    max_results: int = 8

    async def _new_context(self, p) -> tuple[Browser, BrowserContext]:
        browser = await p.chromium.launch(headless=settings.SCRAPER_HEADLESS)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            ),
            locale="en-IN",
        )
        context.set_default_timeout(self.timeout_ms)
        return browser, context

    async def search(self, query: str) -> List[dict]:
        async with async_playwright() as p:
            browser, ctx = await self._new_context(p)
            try:
                page = await ctx.new_page()
                items = await self._search(page, query)
            except Exception:
                items = []
            finally:
                await ctx.close()
                await browser.close()
            return items[: self.max_results]

    async def _search(self, page, query: str) -> List[dict]:
        raise NotImplementedError

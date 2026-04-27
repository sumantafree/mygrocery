"""Blinkit (blinkit.com) scraper.

Blinkit is location-gated. The `BLINKIT_DELIVERY_PINCODE` env var is honored
when set; otherwise we send a default Mumbai pincode that returns nationwide
catalogue results well enough for price-comparison purposes.
"""
from __future__ import annotations

import os
from typing import List
from urllib.parse import quote_plus

from .base import BaseScraper, parse_pack, parse_price


class BlinkitScraper(BaseScraper):
    name = "blinkit"

    async def _search(self, page, query: str) -> List[dict]:
        url = f"https://blinkit.com/s/?q={quote_plus(query)}"
        await page.goto(url, wait_until="domcontentloaded")
        try:
            await page.wait_for_selector("div[role='button']", timeout=8000)
        except Exception:
            pass

        cards = await page.query_selector_all("div.Product__UpdatedPlpProductContainer-sc-11dk8zk-0, a.plp-product")
        if not cards:
            cards = await page.query_selector_all("a[href*='/prn/']")

        items: List[dict] = []
        for card in cards[: self.max_results * 2]:
            title_el = (
                await card.query_selector("div.Product__UpdatedTitle-sc-11dk8zk-9")
                or await card.query_selector("div.plp-product__name")
                or await card.query_selector("div[class*='Title']")
            )
            qty_el = (
                await card.query_selector("div.plp-product__quantity")
                or await card.query_selector("div[class*='Quantity']")
            )
            price_el = (
                await card.query_selector("div.Product__UpdatedPriceAndAtcContainer-sc-11dk8zk-10 div")
                or await card.query_selector("div.plp-product__price")
                or await card.query_selector("div[class*='Price']")
            )
            img_el = await card.query_selector("img")
            href = await card.get_attribute("href") if (await card.evaluate("e => e.tagName")) == "A" else None
            if not href:
                a = await card.query_selector("a")
                href = await a.get_attribute("href") if a else None

            if not title_el:
                continue
            title = (await title_el.inner_text()).strip()
            qty_text = (await qty_el.inner_text()).strip() if qty_el else ""
            pack_val, pack_unit = parse_pack(qty_text or title)
            price = parse_price(await price_el.inner_text()) if price_el else None
            image = await img_el.get_attribute("src") if img_el else None

            url_full = href if href and href.startswith("http") else (
                f"https://blinkit.com{href}" if href else None
            )

            items.append({
                "title": title if not qty_text else f"{title} {qty_text}",
                "price": price,
                "mrp": None,
                "pack_value": pack_val,
                "pack_unit": pack_unit,
                "url": url_full,
                "image": image,
            })

            if len(items) >= self.max_results:
                break

        return items

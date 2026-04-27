"""Amazon Fresh (amazon.in) scraper."""
from __future__ import annotations

from typing import List
from urllib.parse import quote_plus

from .base import BaseScraper, parse_pack, parse_price


class AmazonFreshScraper(BaseScraper):
    name = "amazon_fresh"

    async def _search(self, page, query: str) -> List[dict]:
        url = f"https://www.amazon.in/s?k={quote_plus(query)}&i=nowstore"
        await page.goto(url, wait_until="domcontentloaded")

        cards = await page.query_selector_all("div.s-result-item[data-asin]:not([data-asin=''])")
        items: List[dict] = []

        for card in cards[: self.max_results * 2]:
            title_el = await card.query_selector("h2 a span")
            link_el = await card.query_selector("h2 a")
            price_whole = await card.query_selector("span.a-price > span.a-offscreen")
            mrp_el = await card.query_selector("span.a-price.a-text-price > span.a-offscreen")
            img_el = await card.query_selector("img.s-image")

            if not title_el or not link_el:
                continue

            title = (await title_el.inner_text()).strip()
            href = await link_el.get_attribute("href") or ""
            url_full = f"https://www.amazon.in{href}" if href.startswith("/") else href
            price = parse_price(await price_whole.inner_text()) if price_whole else None
            mrp = parse_price(await mrp_el.inner_text()) if mrp_el else None
            pack_val, pack_unit = parse_pack(title)
            image = await img_el.get_attribute("src") if img_el else None

            items.append({
                "title": title,
                "price": price,
                "mrp": mrp,
                "pack_value": pack_val,
                "pack_unit": pack_unit,
                "url": url_full,
                "image": image,
            })

            if len(items) >= self.max_results:
                break

        return items

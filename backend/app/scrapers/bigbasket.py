"""BigBasket (bigbasket.com) scraper."""
from __future__ import annotations

from typing import List
from urllib.parse import quote_plus

from .base import BaseScraper, parse_pack, parse_price


class BigBasketScraper(BaseScraper):
    name = "bigbasket"

    async def _search(self, page, query: str) -> List[dict]:
        url = f"https://www.bigbasket.com/ps/?q={quote_plus(query)}"
        await page.goto(url, wait_until="domcontentloaded")
        try:
            await page.wait_for_selector("section.SKUDeck___StyledDiv-sc-1e5d9gk-0, li[qa='product']", timeout=8000)
        except Exception:
            pass

        cards = await page.query_selector_all(
            "section.SKUDeck___StyledDiv-sc-1e5d9gk-0, li[qa='product'], div[class*='SKUDeck']"
        )
        items: List[dict] = []

        for card in cards[: self.max_results * 2]:
            title_el = (
                await card.query_selector("h3 a")
                or await card.query_selector("a[qa='product_link']")
                or await card.query_selector("div.Description___StyledDiv-sc-82a36a-0 a")
            )
            qty_el = (
                await card.query_selector("button.PackChanger___StyledDiv-sc-newjpv-0 span")
                or await card.query_selector("span[class*='PackSize']")
            )
            price_el = (
                await card.query_selector("td.Pricing___StyledTd-sc-pldi2d-0")
                or await card.query_selector("span[class*='Pricing']")
                or await card.query_selector("div[class*='Price']")
            )
            mrp_el = await card.query_selector("td.Pricing___StyledTd-sc-pldi2d-1, span[class*='Mrp']")
            img_el = await card.query_selector("img")

            if not title_el:
                continue

            title = (await title_el.inner_text()).strip()
            href = await title_el.get_attribute("href") or ""
            url_full = (
                href if href.startswith("http")
                else f"https://www.bigbasket.com{href}" if href else None
            )
            qty_text = (await qty_el.inner_text()).strip() if qty_el else ""
            pack_val, pack_unit = parse_pack(qty_text or title)
            price = parse_price(await price_el.inner_text()) if price_el else None
            mrp = parse_price(await mrp_el.inner_text()) if mrp_el else None
            image = await img_el.get_attribute("src") if img_el else None

            items.append({
                "title": title if not qty_text else f"{title} {qty_text}",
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

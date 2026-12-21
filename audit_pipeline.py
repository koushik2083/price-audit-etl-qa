import re
import sqlite3
import logging
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

DB_PATH = "price_audit.db"
SCHEMA_PATH = "schema.sql"
BASE_URL = "https://books.toscrape.com/"

# Log any QA failures to a file instead of silently dropping them
logging.basicConfig(
    filename="qa_errors.log",
    level=logging.WARNING,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
    print("Database initialized.")


def scrape_books(pages: int = 2) -> list[dict]:
    """Scrape book title, SKU, price, stock status, and category."""
    records = []
    session = requests.Session()
    session.headers.update({"User-Agent": "PriceAuditPortfolioBot/1.0"})

    for page_num in range(1, pages + 1):
        url = urljoin(BASE_URL, f"catalogue/page-{page_num}.html")
        try:
            response = session.get(url, timeout=15)
            response.raise_for_status()
        except requests.RequestException as exc:
            logging.warning(f"Failed to fetch {url}: {exc}")
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        cards = soup.select("article.product_pod")

        for card in cards:
            link_tag = card.select_one("h3 a")
            title = link_tag.get("title", "").strip() if link_tag else ""
            href = link_tag.get("href", "") if link_tag else ""

            # Derive a stable SKU from the book's URL slug ID (e.g., _1000 -> BK-1000)
            sku_match = re.search(r"_(\d+)/", href)
            sku = f"BK-{sku_match.group(1)}" if sku_match else ""

            # Parse price (strip currency symbol and encoding artifacts like 'Â')
            price_tag = card.select_one("p.price_color")
            raw_price = price_tag.get_text(strip=True) if price_tag else ""
            cleaned_price = re.sub(r"[^0-9.]", "", raw_price)
            price = float(cleaned_price) if cleaned_price else None

            # Parse stock status
            stock_tag = card.select_one("p.instock.availability")
            stock_text = stock_tag.get_text(strip=True).lower() if stock_tag else ""
            in_stock = 1 if "in stock" in stock_text else 0

            records.append(
                {
                    "sku": sku,
                    "title": title,
                    "category": "Books",
                    "price": price,
                    "in_stock": in_stock,
                }
            )

    print(f"Scraped {len(records)} records from {pages} page(s).")
    return records


def validate_record(item: dict) -> tuple[bool, str]:
    """Automated QA checks before data enters the database."""
    if not item.get("sku") or not str(item["sku"]).strip():
        return False, "Missing or empty SKU"
    if not item.get("title") or not str(item["title"]).strip():
        return False, f"Missing title for SKU {item.get('sku')}"
    if not isinstance(item.get("price"), (int, float)) or item["price"] <= 0:
        return False, f"Invalid price ({item.get('price')}) for SKU {item.get('sku')}"
    if item.get("in_stock") not in (0, 1, True, False):
        return False, f"Invalid stock flag for SKU {item.get('sku')}"
    return True, ""


def save_snapshot(records: list[dict]):
    now = datetime.now(timezone.utc).isoformat()
    passed, failed = 0, 0

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        for item in records:
            is_valid, reason = validate_record(item)
            if not is_valid:
                logging.warning(reason)
                failed += 1
                continue

            cursor.execute(
                """
                INSERT OR IGNORE INTO products (sku, title, category)
                VALUES (?, ?, ?)
                """,
                (item["sku"], item["title"], item.get("category", "General")),
            )
            cursor.execute(
                "SELECT product_id FROM products WHERE sku = ?", (item["sku"],)
            )
            product_id = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO price_snapshots (product_id, price, in_stock, scraped_at)
                VALUES (?, ?, ?, ?)
                """,
                (product_id, float(item["price"]), int(item["in_stock"]), now),
            )
            passed += 1

    print(f"Pipeline run complete | Passed: {passed} | Failed QA: {failed}")


if __name__ == "__main__":
    init_db()
    live_data = scrape_books(pages=2)  # Fetches 40 books (20 per page)
    save_snapshot(live_data)
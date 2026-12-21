# Price & Stock Audit ETL + QA Pipeline

An end-to-end Python and SQLite pipeline that scrapes product pricing and stock availability from [Books to Scrape](https://books.toscrape.com/), enforces automated data-quality checks before loading, stores normalized time-series snapshots, and runs analytical SQL queries to track price and inventory changes.

## Architecture
`Scraper (requests + BeautifulSoup)` → `Automated QA Validation Gate` → `Normalized SQLite DB` → `Analytical SQL Queries`

## Key Features
- **Normalized Schema (`schema.sql`):** Separates master product records (`products`) from timestamped snapshots (`price_snapshots`) using `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `NOT NULL`, and `CHECK` constraints.
- **Automated QA Gate (`audit_pipeline.py`):** Validates SKUs, titles, positive numeric prices, and stock flags prior to insertion. Invalid records are logged to `qa_errors.log` without crashing the run.
- **SQL Analytics (`analysis_queries.sql`):** Includes `LAG()` window functions to detect price drops and out-of-stock transitions between runs, category-level aggregations (`GROUP BY` / `HAVING`), and run-level audit checks.

## How to Run Locally
```bash
pip install requests beautifulsoup4
python audit_pipeline.py
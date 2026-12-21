-- 1. Latest price & stock summary for every product
SELECT
    p.sku,
    p.title,
    ps.price AS latest_price,
    CASE WHEN ps.in_stock = 1 THEN 'In Stock' ELSE 'Out of Stock' END AS status,
    ps.scraped_at
FROM products p
JOIN price_snapshots ps ON p.product_id = ps.product_id
WHERE ps.snapshot_id IN (
    SELECT MAX(snapshot_id)
    FROM price_snapshots
    GROUP BY product_id
)
ORDER BY ps.price DESC;


-- 2. Detect price changes between consecutive runs using LAG()
WITH price_history AS (
    SELECT
        p.sku,
        p.title,
        ps.price AS current_price,
        LAG(ps.price) OVER (
            PARTITION BY p.product_id
            ORDER BY ps.scraped_at
        ) AS previous_price,
        ps.scraped_at
    FROM products p
    JOIN price_snapshots ps ON p.product_id = ps.product_id
)
SELECT
    sku,
    title,
    previous_price,
    current_price,
    ROUND(current_price - previous_price, 2) AS price_diff,
    scraped_at
FROM price_history
WHERE previous_price IS NOT NULL
  AND current_price <> previous_price
ORDER BY price_diff ASC;


-- 3. Inventory & pricing summary by category
SELECT
    p.category,
    COUNT(DISTINCT p.product_id) AS total_products,
    ROUND(AVG(ps.price), 2) AS avg_price,
    MIN(ps.price) AS min_price,
    MAX(ps.price) AS max_price,
    ROUND(100.0 * SUM(ps.in_stock) / COUNT(*), 1) AS in_stock_pct
FROM products p
JOIN price_snapshots ps ON p.product_id = ps.product_id
GROUP BY p.category
HAVING COUNT(*) >= 1;


-- 4. Flag products that went out of stock since the previous run
WITH stock_history AS (
    SELECT
        p.sku,
        p.title,
        ps.in_stock AS current_stock,
        LAG(ps.in_stock) OVER (
            PARTITION BY p.product_id
            ORDER BY ps.scraped_at
        ) AS previous_stock,
        ps.scraped_at
    FROM products p
    JOIN price_snapshots ps ON p.product_id = ps.product_id
)
SELECT sku, title, scraped_at
FROM stock_history
WHERE previous_stock = 1
  AND current_stock = 0;


-- 5. Quick data quality audit: snapshot counts per run timestamp
SELECT
    scraped_at,
    COUNT(*) AS records_loaded,
    ROUND(AVG(price), 2) AS run_avg_price
FROM price_snapshots
GROUP BY scraped_at
ORDER BY scraped_at DESC;
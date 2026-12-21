-- Normalized product master table
CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku        TEXT NOT NULL UNIQUE,
    title      TEXT NOT NULL,
    category   TEXT NOT NULL
);

-- Time-series snapshots for tracking price & stock changes
CREATE TABLE IF NOT EXISTS price_snapshots (
    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id  INTEGER NOT NULL,
    price       REAL NOT NULL CHECK (price > 0),
    in_stock    INTEGER NOT NULL CHECK (in_stock IN (0, 1)),
    scraped_at  TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);
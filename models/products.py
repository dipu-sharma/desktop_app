# models/products.py

TABLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL DEFAULT 'Test',
    category TEXT NOT NULL DEFAULT 'General',
    manufacturer TEXT,
    batch_number TEXT,
    hsn_number TEXT,
    packaging TEXT,
    prescription_required INTEGER,
    tax_id INTEGER,
    product_mrp REAL NOT NULL DEFAULT 0,
    product_price REAL NOT NULL DEFAULT 0,
    product_unit_price REAL NOT NULL DEFAULT 0,
    packing_size TEXT,
    product_unit TEXT,
    product_expiry TEXT NOT NULL DEFAULT '2026-12-31',
    business_type TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (business_type) REFERENCES business_types(name)
);

CREATE TABLE IF NOT EXISTS inventory (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id TEXT NOT NULL,
    minimum_stock INTEGER NOT NULL DEFAULT 10,
    current_stock INTEGER NOT NULL DEFAULT 0,
    reorder_level INTEGER NOT NULL DEFAULT 15,
    last_updated TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);
"""
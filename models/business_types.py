# models/business_types.py

TABLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS business_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

INSERT OR IGNORE INTO business_types (name) VALUES ('Grocery Store');
INSERT OR IGNORE INTO business_types (name) VALUES ('Clothes');
INSERT OR IGNORE INTO business_types (name) VALUES ('Pharma');
INSERT OR IGNORE INTO business_types (name) VALUES ('Restaurant');
INSERT OR IGNORE INTO business_types (name) VALUES ('Bakery Store');
INSERT OR IGNORE INTO business_types (name) VALUES ('Retail Shop');

"""
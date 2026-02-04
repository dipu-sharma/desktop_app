# models/users.py

TABLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','pharmacist','cashier')),
    business_type TEXT NOT NULL DEFAULT 'Retail Shop', -- Default business type
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (business_type) REFERENCES business_types(name)
);
"""
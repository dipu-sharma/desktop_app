# models/payments.py

TABLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    method TEXT NOT NULL,  -- cash, card, upi, insurance
    payment_date TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    reference TEXT,
    FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE
);
"""
import sqlite3
import configparser
import os

DB_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), 'ds_app.db'))

def get_connection():
    # config = configparser.ConfigParser()
    # config.read('config.ini')
    # password = config['database']['password']

    conn = sqlite3.connect(DB_FILE)
    # conn.execute(f"PRAGMA key = '{password}';") # Removed as it's not an encrypted DB
    conn.row_factory = sqlite3.Row
    # Enable FK constraints for SQLite
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def get_backup_password():
    config = configparser.ConfigParser()
    config.read('config.ini')
    return config['backup']['password']

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # Business Types
    cur.execute("""
    CREATE TABLE IF NOT EXISTS business_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

    # Insert default business types
    default_businesses = ["Grocery Store", "Clothes", "Pharma", "Restaurant", "Bakery Store"]
    for business in default_businesses:
        cur.execute("INSERT OR IGNORE INTO business_types (name) VALUES (?)", (business,))

    # Categories
    cur.execute("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        parent_id INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (parent_id) REFERENCES categories(id)
    )
    """)
    # Add parent_id to categories table if not exists
    cur.execute("PRAGMA table_info(categories);")
    columns = cur.fetchall()
    if not any(col[1] == 'parent_id' for col in columns):
        cur.execute("ALTER TABLE categories ADD COLUMN parent_id INTEGER;")
        cur.execute("CREATE INDEX idx_parent_id ON categories (parent_id);") # Add index for FK


    # UNITS
    cur.execute("""
    CREATE TABLE IF NOT EXISTS units (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

    # Taxes
    cur.execute("""
    CREATE TABLE IF NOT EXISTS taxes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        rate REAL NOT NULL,
        description TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

    # Medicines / Products
    cur.execute("""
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
    )
    """)
    # Add new columns to products table if not exists
    cur.execute("PRAGMA table_info(products);")
    columns = cur.fetchall()
    if not any(col[1] == 'hsn_number' for col in columns):
        cur.execute("ALTER TABLE products ADD COLUMN hsn_number TEXT;")
    if not any(col[1] == 'packaging' for col in columns):
        cur.execute("ALTER TABLE products ADD COLUMN packaging TEXT;")
    if not any(col[1] == 'prescription_required' for col in columns):
        cur.execute("ALTER TABLE products ADD COLUMN prescription_required INTEGER;") # NULL is allowed
    if not any(col[1] == 'tax_id' for col in columns):
        cur.execute("ALTER TABLE products ADD COLUMN tax_id INTEGER;") # NULL is allowed
        cur.execute("CREATE INDEX idx_tax_id ON products (tax_id);") # Add index for FK


    # Inventory / Stock
    cur.execute("""
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT NOT NULL,
        minimum_stock INTEGER NOT NULL DEFAULT 10,
        current_stock INTEGER NOT NULL DEFAULT 0,
        reorder_level INTEGER NOT NULL DEFAULT 15,
        last_updated TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    )
    """)

    # Customers / Patients
    cur.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        gender TEXT,
        dob TEXT,
        address TEXT,
        email TEXT,
        phone TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

    # Suppliers
    cur.execute("""
    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        contact_person TEXT,
        address TEXT,
        email TEXT,
        phone TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

    # Purchases (stock in)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS purchases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        supplier_id INTEGER NOT NULL,
        purchase_date TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        total_amount REAL NOT NULL,
        notes TEXT,
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
    )
    """)

    # Purchase Items
    cur.execute("""
    CREATE TABLE IF NOT EXISTS purchase_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        purchase_id INTEGER NOT NULL,
        product_id TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (purchase_id) REFERENCES purchases(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    """)

    # Check if product_id column exists in purchase_items, add if not
    cur.execute("PRAGMA table_info(purchase_items);")
    columns = cur.fetchall()
    if not any(col[1] == 'product_id' for col in columns):
        cur.execute("ALTER TABLE purchase_items ADD COLUMN product_id TEXT;")

    # Bills (sales header)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        bill_date TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        total_amount REAL NOT NULL,
        payment_status TEXT NOT NULL DEFAULT 'unpaid',
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    )
    """)

    # Bill Items (sales details)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bill_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bill_id INTEGER NOT NULL,
        product_id TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    """)

    # Payments
    cur.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bill_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        method TEXT NOT NULL,  -- cash, card, upi, insurance
        payment_date TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        reference TEXT,
        FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE
    )
    """)

    # Doctors
    cur.execute("""
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        specialization TEXT,
        phone TEXT,
        email TEXT
    )
    """)

    # Prescriptions
    cur.execute("""
    CREATE TABLE IF NOT EXISTS prescriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        doctor_id INTEGER,
        date TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        notes TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers(id),
        FOREIGN KEY (doctor_id) REFERENCES doctors(id)
    )
    """)

    # Prescription Items
    cur.execute("""
    CREATE TABLE IF NOT EXISTS prescription_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prescription_id INTEGER NOT NULL,
        product_id TEXT NOT NULL,
        dosage TEXT,
        duration TEXT,
        FOREIGN KEY (prescription_id) REFERENCES prescriptions(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    """)

    # Users / Staff
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin','pharmacist','cashier')),
        business_type TEXT NOT NULL DEFAULT 'Retail Shop', -- Default business type
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (business_type) REFERENCES business_types(name)
    )
    """)
    # Add business_type to users table if not exists
    cur.execute("PRAGMA table_info(users);")
    columns = cur.fetchall()
    if not any(col[1] == 'business_type' for col in columns):
        cur.execute("ALTER TABLE users ADD COLUMN business_type TEXT NOT NULL DEFAULT 'Retail Shop';")
        cur.execute("CREATE INDEX idx_user_business_type ON users (business_type);") # Add index for FK
        cur.execute("UPDATE users SET business_type = 'Retail Shop' WHERE business_type IS NULL;") # Set default for existing users


    conn.commit()
    conn.close()

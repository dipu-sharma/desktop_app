import ctypes
import sqlite3
import sqlcipher3.dbapi2 as sqlite3_cipher
import configparser
import os
import threading
from typing import List, Dict, Any, Tuple, Callable

import sys

FILE_ATTRIBUTE_HIDDEN = 0x02


def _hide_path_windows(path: str):
    """Set the Windows HIDDEN attribute on a file or directory when running installed/bundled."""
    if os.name == 'nt' and hasattr(sys, '_MEIPASS') and os.path.exists(path):
        try:
            ctypes.windll.kernel32.SetFileAttributesW(str(path), FILE_ATTRIBUTE_HIDDEN)
        except Exception:
            pass


def get_base_path():
    """Get the correct base path for both normal and PyInstaller bundled environment"""
    if hasattr(sys, '_MEIPASS'):
        # When running as a bundle, store the DB in the user's AppData folder
        # to avoid permission issues in Program Files.
        app_data = os.getenv('APPDATA')
        if app_data:
            path = os.path.join(app_data, 'DS_APP')
            if not os.path.exists(path):
                os.makedirs(path)
            _hide_path_windows(path)
            return path
        return os.path.dirname(sys.executable)
    return os.path.abspath(os.path.dirname(__file__))

DB_FILE = os.path.join(get_base_path(), 'ds_app.db')


def _read_config() -> configparser.ConfigParser:
    config = configparser.ConfigParser()
    base_dir = getattr(sys, '_MEIPASS', os.path.abspath(os.path.dirname(__file__)))
    config_path = os.path.join(base_dir, 'config.ini')
    if not os.path.exists(config_path):
        config_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'config.ini')
    config.read(config_path)
    return config


def get_db_password() -> str:
    config = _read_config()
    if 'database' in config and 'password' in config['database']:
        return config['database']['password']
    return get_backup_password()


_thread_local = threading.local()


class _ReusableConnection:
    """Thin proxy around a thread-local SQLCipher connection so close() keeps the connection warm."""
    def __init__(self, conn):
        self._conn = conn

    def __getattr__(self, name):
        return getattr(self._conn, name)

    @property
    def row_factory(self):
        return self._conn.row_factory

    @row_factory.setter
    def row_factory(self, value):
        self._conn.row_factory = value

    def close(self):
        # Keep the thread-local connection open to avoid re-running SQLCipher KDF on every query.
        pass

    def force_close(self):
        self._conn.close()


def close_cached_connection():
    """Close the current thread's cached connection if open."""
    cached = getattr(_thread_local, 'conn_entry', None)
    if cached is not None:
        try:
            cached[1].force_close()
        except Exception:
            pass
        _thread_local.conn_entry = None


def get_connection():
    cached = getattr(_thread_local, 'conn_entry', None)
    if cached is not None and cached[0] == DB_FILE:
        conn = cached[1]
        conn.row_factory = sqlite3_cipher.Row
        return conn

    if cached is not None:
        close_cached_connection()

    db_password = get_db_password().replace("'", "''")
    raw_conn = sqlite3_cipher.connect(DB_FILE, timeout=20)
    raw_conn.execute(f"PRAGMA key = '{db_password}';")
    raw_conn.row_factory = sqlite3_cipher.Row
    raw_conn.execute("PRAGMA foreign_keys = ON;")
    raw_conn.execute("PRAGMA journal_mode = WAL;")
    wrapped = _ReusableConnection(raw_conn)
    _thread_local.conn_entry = (DB_FILE, wrapped)
    return wrapped


def get_backup_password():
    config = _read_config()
    if 'backup' not in config or 'password' not in config['backup']:
        raise KeyError("Missing [backup] password in config.ini")
    return config['backup']['password']

def _get_db_version(cur: sqlite3.Cursor) -> int:
    cur.execute("CREATE TABLE IF NOT EXISTS schema_version (id INTEGER PRIMARY KEY DEFAULT 1, version INTEGER DEFAULT 0);")
    cur.execute("INSERT OR IGNORE INTO schema_version (id, version) VALUES (1, 0);")
    cur.execute("SELECT version FROM schema_version WHERE id = 1;")
    version = cur.fetchone()['version']
    return version

def _set_db_version(cur: sqlite3.Cursor, version: int):
    cur.execute("UPDATE schema_version SET version = ? WHERE id = 1;", (version,))

# --- Migration Functions ---

def migration_v1_initial_schema(cur: sqlite3.Cursor):
    """Initial schema creation including all tables and columns up to business_type."""
    print("Applying migration v1: Initial schema creation...")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS business_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)
    default_businesses = ["Grocery Store", "Clothes", "Pharma", "Restaurant", "Bakery Store", "Retail Shop"]
    for business in default_businesses:
        cur.execute("INSERT OR IGNORE INTO business_types (name) VALUES (?)", (business,))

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

    cur.execute("""
    CREATE TABLE IF NOT EXISTS units (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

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

    cur.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bill_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        method TEXT NOT NULL,
        payment_date TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        reference TEXT,
        FOREIGN KEY (bill_id) REFERENCES bills(id) ON DELETE CASCADE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        specialization TEXT,
        phone TEXT,
        email TEXT
    )
    """)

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

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin','pharmacist','cashier')),
        business_type TEXT NOT NULL DEFAULT 'Retail Shop',
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (business_type) REFERENCES business_types(name)
    )
    """)

def migration_v2_add_sub_business_type_to_users(cur: sqlite3.Cursor):
    """Adds sub_business_type column to the users table."""
    print("Applying migration v2: Adding sub_business_type to users table...")
    cur.execute("PRAGMA table_info(users);")
    columns = cur.fetchall()
    if not any(col[1] == 'sub_business_type' for col in columns):
        cur.execute("ALTER TABLE users ADD COLUMN sub_business_type TEXT NOT NULL DEFAULT 'Retail';")
        # For existing data, set the default
        cur.execute("UPDATE users SET sub_business_type = 'Retail' WHERE sub_business_type IS NULL;")


def migration_v3_add_app_settings_table(cur: sqlite3.Cursor):
    """Adds app_settings table for application-wide settings like install_date."""
    print("Applying migration v3: Adding app_settings table...")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS app_settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)


def migration_v8_create_candidates_table(cur: sqlite3.Cursor):
    """Creates the candidates table."""
    print("Applying migration v8: Creating candidates table...")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_name TEXT NOT NULL,
        contact TEXT,
        email TEXT UNIQUE,
        location TEXT,
        experience_years INTEGER,
        notice_period_days INTEGER,
        ctc REAL,
        ectc REAL,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)


def migration_v9_inventory_fix(cur: sqlite3.Cursor):
    """Ensures inventory table has unique product_id and merges duplicates."""
    print("Applying migration v9: Fixing inventory duplicates and adding UNIQUE constraint...")
    
    # 1. Create a temporary table with merged data
    cur.execute("""
    CREATE TABLE inventory_new (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT NOT NULL UNIQUE,
        minimum_stock INTEGER NOT NULL DEFAULT 10,
        current_stock INTEGER NOT NULL DEFAULT 0,
        reorder_level INTEGER NOT NULL DEFAULT 15,
        last_updated TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    )
    """)
    
    # 2. Insert merged data from old table
    cur.execute("""
    INSERT INTO inventory_new (product_id, current_stock, minimum_stock, reorder_level)
    SELECT product_id, SUM(current_stock), MIN(minimum_stock), MAX(reorder_level)
    FROM inventory
    GROUP BY product_id
    """)
    
    # 3. Swap tables
    cur.execute("DROP TABLE inventory")
    cur.execute("ALTER TABLE inventory_new RENAME TO inventory")

def migration_v10_add_gst_dl_to_customers(cur: sqlite3.Cursor):
    """Adds gst_number and dl_number columns to the customers table."""
    print("Applying migration v10: Adding gst_number and dl_number to customers table...")
    cur.execute("PRAGMA table_info(customers);")
    columns = cur.fetchall()
    if not any(col[1] == 'gst_number' for col in columns):
        cur.execute("ALTER TABLE customers ADD COLUMN gst_number TEXT;")
    if not any(col[1] == 'dl_number' for col in columns):
        cur.execute("ALTER TABLE customers ADD COLUMN dl_number TEXT;")

def migration_v11_add_gst_dl_to_suppliers(cur: sqlite3.Cursor):
    """Adds gst_number and dl_number columns to the suppliers table."""
    print("Applying migration v11: Adding gst_number and dl_number to suppliers table...")
    cur.execute("PRAGMA table_info(suppliers);")
    columns = cur.fetchall()
    if not any(col[1] == 'gst_number' for col in columns):
        cur.execute("ALTER TABLE suppliers ADD COLUMN gst_number TEXT;")
    if not any(col[1] == 'dl_number' for col in columns):
        cur.execute("ALTER TABLE suppliers ADD COLUMN dl_number TEXT;")

def migration_v12_add_bill_drafts_table(cur: sqlite3.Cursor):
    """Adds bill_drafts and bill_draft_items tables for saving incomplete bills."""
    print("Applying migration v12: Adding bill_drafts and bill_draft_items tables...")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bill_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        customer_name TEXT,
        customer_phone TEXT,
        draft_date TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS bill_draft_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        draft_id INTEGER NOT NULL,
        product_id TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY (draft_id) REFERENCES bill_drafts(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    """)

def migration_v13_erp_billing_inventory(cur: sqlite3.Cursor):
    """Adds invoice/tax/discount columns, stock_movements ledger, and expenses table."""
    print("Applying migration v13: Adding ERP billing, stock movements, and expenses...")
    cur.execute("PRAGMA table_info(bills);")
    bill_cols = {col[1] for col in cur.fetchall()}
    for col_def in [
        ("subtotal_amount", "REAL NOT NULL DEFAULT 0"),
        ("tax_amount", "REAL NOT NULL DEFAULT 0"),
        ("discount_amount", "REAL NOT NULL DEFAULT 0"),
        ("invoice_number", "TEXT"),
    ]:
        if col_def[0] not in bill_cols:
            cur.execute(f"ALTER TABLE bills ADD COLUMN {col_def[0]} {col_def[1]};")

    cur.execute("PRAGMA table_info(bill_items);")
    bi_cols = {col[1] for col in cur.fetchall()}
    for col_def in [
        ("tax_rate", "REAL NOT NULL DEFAULT 0"),
        ("tax_amount", "REAL NOT NULL DEFAULT 0"),
    ]:
        if col_def[0] not in bi_cols:
            cur.execute(f"ALTER TABLE bill_items ADD COLUMN {col_def[0]} {col_def[1]};")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS stock_movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT NOT NULL,
        movement_type TEXT NOT NULL,
        quantity_delta INTEGER NOT NULL,
        reference_id INTEGER,
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        description TEXT,
        amount REAL NOT NULL,
        expense_date TEXT NOT NULL DEFAULT (date('now','localtime')),
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

def migration_v14_gst_and_estimate_bills(cur: sqlite3.Cursor):
    """Adds bill_type to bills and GST/estimate columns to purchases and purchase_items."""
    print("Applying migration v14: Adding GST/Estimate bill_type and purchase tax columns...")
    cur.execute("PRAGMA table_info(bills);")
    bill_cols = {col[1] for col in cur.fetchall()}
    if "bill_type" not in bill_cols:
        cur.execute("ALTER TABLE bills ADD COLUMN bill_type TEXT NOT NULL DEFAULT 'GST_INVOICE';")

    cur.execute("PRAGMA table_info(purchases);")
    purch_cols = {col[1] for col in cur.fetchall()}
    for col_def in [
        ("bill_type", "TEXT NOT NULL DEFAULT 'GST_INVOICE'"),
        ("subtotal_amount", "REAL NOT NULL DEFAULT 0"),
        ("tax_amount", "REAL NOT NULL DEFAULT 0"),
        ("discount_amount", "REAL NOT NULL DEFAULT 0"),
        ("invoice_number", "TEXT"),
    ]:
        if col_def[0] not in purch_cols:
            cur.execute(f"ALTER TABLE purchases ADD COLUMN {col_def[0]} {col_def[1]};")

    cur.execute("PRAGMA table_info(purchase_items);")
    pi_cols = {col[1] for col in cur.fetchall()}
    for col_def in [
        ("tax_rate", "REAL NOT NULL DEFAULT 0"),
        ("tax_amount", "REAL NOT NULL DEFAULT 0"),
    ]:
        if col_def[0] not in pi_cols:
            cur.execute(f"ALTER TABLE purchase_items ADD COLUMN {col_def[0]} {col_def[1]};")


def migration_v15_marg_erp_batches_and_returns(cur: sqlite3.Cursor):
    """Adds product_batches (FEFO) and returns/return_items (Credit & Debit Notes) tables."""
    print("Applying migration v15: Adding Marg ERP batches and returns tables...")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS product_batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id TEXT NOT NULL,
        batch_number TEXT NOT NULL,
        expiry_date TEXT,
        mrp REAL NOT NULL DEFAULT 0,
        purchase_rate REAL NOT NULL DEFAULT 0,
        sale_rate REAL NOT NULL DEFAULT 0,
        quantity INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        UNIQUE(product_id, batch_number),
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    )
    """)

    for tbl in ("bill_items", "purchase_items"):
        cur.execute(f"PRAGMA table_info({tbl});")
        cols = {col[1] for col in cur.fetchall()}
        if "batch_number" not in cols:
            cur.execute(f"ALTER TABLE {tbl} ADD COLUMN batch_number TEXT;")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS returns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        return_type TEXT NOT NULL CHECK(return_type IN ('SALES_RETURN', 'PURCHASE_RETURN')),
        reference_id INTEGER NOT NULL,
        party_id INTEGER,
        return_number TEXT,
        subtotal_amount REAL NOT NULL DEFAULT 0,
        tax_amount REAL NOT NULL DEFAULT 0,
        total_amount REAL NOT NULL DEFAULT 0,
        reason TEXT,
        return_date TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS return_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        return_id INTEGER NOT NULL,
        product_id TEXT NOT NULL,
        batch_number TEXT,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        tax_rate REAL NOT NULL DEFAULT 0,
        tax_amount REAL NOT NULL DEFAULT 0,
        FOREIGN KEY (return_id) REFERENCES returns(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    """)


def migration_v16_marg_igst_schedule_credit(cur: sqlite3.Cursor):
    """Adds IGST/CGST/SGST supply columns, customer credit_limit, and product salt/schedule_type."""
    print("Applying migration v16: Adding IGST/CGST/SGST, credit_limit, salt_composition, schedule_type...")
    for tbl in ("bills", "purchases"):
        cur.execute(f"PRAGMA table_info({tbl});")
        cols = {col[1] for col in cur.fetchall()}
        for col_def in [
            ("supply_type", "TEXT NOT NULL DEFAULT 'INTRA'"),
            ("cgst_amount", "REAL NOT NULL DEFAULT 0"),
            ("sgst_amount", "REAL NOT NULL DEFAULT 0"),
            ("igst_amount", "REAL NOT NULL DEFAULT 0"),
        ]:
            if col_def[0] not in cols:
                cur.execute(f"ALTER TABLE {tbl} ADD COLUMN {col_def[0]} {col_def[1]};")

    cur.execute("PRAGMA table_info(customers);")
    cust_cols = {col[1] for col in cur.fetchall()}
    if "credit_limit" not in cust_cols:
        cur.execute("ALTER TABLE customers ADD COLUMN credit_limit REAL NOT NULL DEFAULT 0;")

    cur.execute("PRAGMA table_info(products);")
    prod_cols = {col[1] for col in cur.fetchall()}
    for col_def in [
        ("salt_composition", "TEXT"),
        ("schedule_type", "TEXT NOT NULL DEFAULT 'Normal'"),
    ]:
        if col_def[0] not in prod_cols:
            cur.execute(f"ALTER TABLE products ADD COLUMN {col_def[0]} {col_def[1]};")


# Define migration steps in order
_migrations: List[Tuple[int, Callable[[sqlite3.Cursor], None]]] = [
    (1, migration_v1_initial_schema),
    (2, migration_v2_add_sub_business_type_to_users),
    (3, migration_v3_add_app_settings_table),
    (8, migration_v8_create_candidates_table),
    (9, migration_v9_inventory_fix),
    (10, migration_v10_add_gst_dl_to_customers),
    (11, migration_v11_add_gst_dl_to_suppliers),
    (12, migration_v12_add_bill_drafts_table),
    (13, migration_v13_erp_billing_inventory),
    (14, migration_v14_gst_and_estimate_bills),
    (15, migration_v15_marg_erp_batches_and_returns),
    (16, migration_v16_marg_igst_schedule_credit),
]

def _migrate_plaintext_db_if_needed():
    """If DB_FILE exists as an unencrypted SQLite file, convert it to an encrypted SQLCipher DB."""
    if not os.path.exists(DB_FILE) or os.path.getsize(DB_FILE) < 16:
        return
    with open(DB_FILE, 'rb') as f:
        header = f.read(16)
    if header != b'SQLite format 3\x00':
        return

    close_cached_connection()

    temp_encrypted = DB_FILE + '.encrypting'
    if os.path.exists(temp_encrypted):
        os.remove(temp_encrypted)

    src_conn = sqlite3.connect(DB_FILE)
    dest_conn = sqlite3_cipher.connect(temp_encrypted)
    try:
        db_password = get_db_password().replace("'", "''")
        dest_conn.execute(f"PRAGMA key = '{db_password}';")
        schema_dump = "".join(src_conn.iterdump())
        dest_conn.executescript(schema_dump)
        dest_conn.commit()
    finally:
        dest_conn.close()
        src_conn.close()

    os.replace(temp_encrypted, DB_FILE)
    for suffix in ('-wal', '-shm'):
        wal_path = DB_FILE + suffix
        if os.path.exists(wal_path):
            try:
                os.remove(wal_path)
            except OSError:
                pass


def init_db():
    _migrate_plaintext_db_if_needed()
    conn = get_connection()
    cur = conn.cursor()

    db_version = _get_db_version(cur)
    print(f"Current database version: {db_version}")

    for version_num, migrate_func in _migrations:
        if version_num > db_version:
            migrate_func(cur)
            _set_db_version(cur, version_num)
            db_version = version_num # Update current version after each migration
            conn.commit() # Commit after each migration

    conn.commit()
    conn.close()
    _hide_path_windows(DB_FILE)
    _hide_path_windows(DB_FILE + '-wal')
    _hide_path_windows(DB_FILE + '-shm')
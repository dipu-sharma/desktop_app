import hashlib
import hmac
import os
import tkinter as tk # New Import
from db_config import get_connection
from typing import Iterable, Optional, Sequence, Any, Dict, Union, List, Tuple
from datetime import datetime, timedelta


def is_password_hashed(stored_password: str) -> bool:
    """Return True if the stored password uses the scrypt$<salt>$<hash> format."""
    if not stored_password or not isinstance(stored_password, str):
        return False
    parts = stored_password.split("$")
    return len(parts) == 3 and parts[0] == "scrypt"


def hash_password(password: str) -> str:
    """Hash a plaintext password using scrypt with a random 16-byte salt."""
    salt = os.urandom(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return f"scrypt${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_password: str) -> bool:
    """Verify a plaintext password against a scrypt hash or legacy plaintext value."""
    if not stored_password:
        return False
    if is_password_hashed(stored_password):
        try:
            _, salt_hex, hash_hex = stored_password.split("$")
            salt = bytes.fromhex(salt_hex)
            expected = bytes.fromhex(hash_hex)
            actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
            return hmac.compare_digest(actual, expected)
        except Exception:
            return False
    return hmac.compare_digest(password, stored_password)


def execute_transaction(queries_with_params: List[Tuple[str, Sequence[Any]]]) -> bool:
    """Executes multiple queries within a single transaction."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        for query, params in queries_with_params:
            cur.execute(query, params)
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def execute_query(
    query: str,
    params: Optional[Sequence[Any]] = None,
    fetch: bool = False,
    many: bool = False
) -> Union[List[Dict], int, None]:
    """
    Execute a query and return:
      - list of dicts if fetch=True
      - lastrowid if INSERT/UPDATE/DELETE
      - None if nothing
    """
    conn = get_connection()
    # Set row factory so we can easily convert to dict
    conn.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cur = conn.cursor()

    if params is None:
        params = ()

    if many:
        cur.executemany(query, params)
    else:
        cur.execute(query, params)

    rows = cur.fetchall() if fetch else None
    last_id = cur.lastrowid

    conn.commit()
    conn.close()

    if fetch:
        return rows
    return last_id


def fetch_one(query: str, params: Optional[Sequence[Any]] = None) -> Optional[Dict]:
    # Execute the query and fetch only one row
    rows = execute_query(query, params=params, fetch=True)
    if rows:
        return rows[0]
    return None


def fetch_all(query: str, params: Optional[Sequence[Any]] = None, limit: Optional[int] = None, offset: Optional[int] = None) -> List[Dict]:
    # Construct modified query with LIMIT and OFFSET if provided
    modified_query = query
    modified_params = list(params) if params is not None else []

    if limit is not None:
        modified_query += " LIMIT ?"
        modified_params.append(limit)
        if offset is not None:
            modified_query += " OFFSET ?"
            modified_params.append(offset)
    elif offset is not None: # If offset is provided without limit, it's typically ignored by SQLite, or needs a large limit
        # To make OFFSET work, a LIMIT is usually required.
        # We can add a very large LIMIT if only OFFSET is specified to effectively just apply the offset.
        modified_query += " LIMIT -1 OFFSET ?" # -1 means no limit
        modified_params.append(offset)

    rows = execute_query(modified_query, params=modified_params, fetch=True)
    return rows if rows else []


def format_currency(v: float) -> str:
    try:
        return f"₹{float(v):,.2f}"
    except Exception:
        return str(v)


# ---------- Business helpers ----------

def get_install_date() -> Optional[datetime]:
    row = fetch_one("SELECT value FROM app_settings WHERE key = 'install_date'")
    if row:
        return datetime.strptime(row['value'], '%Y-%m-%d %H:%M:%S')
    return None

def set_install_date_if_not_exists():
    install_date = get_install_date()
    if install_date is None:
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        execute_query(
            "INSERT INTO app_settings (key, value) VALUES ('install_date', ?)",
            (current_time,)
        )

def get_customer_bills(customer_id: int):
    return fetch_all("""
        SELECT b.id, b.bill_date, b.total_amount, b.payment_status
        FROM bills b
        WHERE b.customer_id = ?
        ORDER BY b.bill_date DESC, b.id DESC
    """, (customer_id,))


def get_last_bill(customer_id: int):
    bill = fetch_one("""
        SELECT b.id, b.bill_date, b.total_amount, b.payment_status
        FROM bills b
        WHERE b.customer_id = ?
        ORDER BY b.bill_date DESC, b.id DESC
        LIMIT 1
    """, (customer_id,))
    if not bill:
        return None

    items = fetch_all("""
        SELECT bi.quantity, bi.price, p.name AS product_name, p.id AS product_id
        FROM bill_items bi
        JOIN products p ON p.id = bi.product_id
        WHERE bi.bill_id = ?
    """, (bill["id"],))

    bill["items"] = items
    return bill


def create_bill(customer_id: Optional[int], items: Iterable[dict]) -> int:
    items_list = list(items)
    total = sum(float(it["price"]) * int(it["quantity"]) for it in items_list)
    conn = get_connection()
    try:
        cur = conn.cursor()
        for it in items_list:
            qty = int(it["quantity"])
            if qty <= 0:
                raise ValueError(f"Quantity must be positive for product {it['product_id']}.")
            cur.execute("SELECT current_stock FROM inventory WHERE product_id = ?", (it["product_id"],))
            inv_row = cur.fetchone()
            available = inv_row["current_stock"] if inv_row else 0
            if available < qty:
                raise ValueError(f"Insufficient stock for product {it['product_id']} (available: {available}, requested: {qty}).")

        cur.execute(
            "INSERT INTO bills (customer_id, total_amount, payment_status) VALUES (?, ?, 'unpaid')",
            (customer_id, total)
        )
        bill_id = cur.lastrowid
        for it in items_list:
            cur.execute("""
                INSERT INTO bill_items (bill_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (bill_id, it["product_id"], int(it["quantity"]), float(it["price"])))
            # reduce stock
            cur.execute("UPDATE inventory SET current_stock = current_stock - ? WHERE product_id = ?", (int(it["quantity"]), it["product_id"]))
        conn.commit()
        return bill_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_bill(bill_id: int, customer_id: Optional[int], items: Iterable[dict]) -> bool:
    items_list = list(items)
    conn = get_connection()
    try:
        cur = conn.cursor()
        # 1. Reverse old stock changes
        cur.execute("SELECT product_id, quantity FROM bill_items WHERE bill_id = ?", (bill_id,))
        old_items = cur.fetchall()
        for item in old_items:
            cur.execute("UPDATE inventory SET current_stock = current_stock + ? WHERE product_id = ?", (item["quantity"], item["product_id"]))

        # 2. Validate stock for new items
        for it in items_list:
            qty = int(it["quantity"])
            if qty <= 0:
                raise ValueError(f"Quantity must be positive for product {it['product_id']}.")
            cur.execute("SELECT current_stock FROM inventory WHERE product_id = ?", (it["product_id"],))
            inv_row = cur.fetchone()
            available = inv_row["current_stock"] if inv_row else 0
            if available < qty:
                raise ValueError(f"Insufficient stock for product {it['product_id']} (available: {available}, requested: {qty}).")
        
        # 3. Delete old items
        cur.execute("DELETE FROM bill_items WHERE bill_id = ?", (bill_id,))
        
        # 4. Update bill header
        total = sum(float(it["price"]) * int(it["quantity"]) for it in items_list)
        cur.execute("UPDATE bills SET customer_id = ?, total_amount = ? WHERE id = ?", (customer_id, total, bill_id))
        
        # 5. Insert new items and update stock
        for it in items_list:
            cur.execute("""
                INSERT INTO bill_items (bill_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (bill_id, it["product_id"], int(it["quantity"]), float(it["price"])))
            cur.execute("UPDATE inventory SET current_stock = current_stock - ? WHERE product_id = ?", (int(it["quantity"]), it["product_id"]))
        
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def create_purchase(supplier_id: int, items: Iterable[dict], notes: str = "") -> int:
    total = sum(float(it["price"]) * int(it["quantity"]) for it in items)
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO purchases (supplier_id, total_amount, notes) VALUES (?, ?, ?)",
            (supplier_id, total, notes)
        )
        pid = cur.lastrowid
        for it in items:
            cur.execute("""
                INSERT INTO purchase_items (purchase_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (pid, it["product_id"], int(it["quantity"]), float(it["price"])))
            # increase stock
            cur.execute("UPDATE inventory SET current_stock = current_stock + ? WHERE product_id = ?", (int(it["quantity"]), it["product_id"]))
        conn.commit()
        return pid
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_purchase(purchase_id: int, supplier_id: int, items: Iterable[dict], notes: str = "") -> bool:
    conn = get_connection()
    try:
        cur = conn.cursor()
        # 1. Reverse old stock changes
        cur.execute("SELECT product_id, quantity FROM purchase_items WHERE purchase_id = ?", (purchase_id,))
        old_items = cur.fetchall()
        for item in old_items:
            cur.execute("UPDATE inventory SET current_stock = current_stock - ? WHERE product_id = ?", (item["quantity"], item["product_id"]))
        
        # 2. Delete old items
        cur.execute("DELETE FROM purchase_items WHERE purchase_id = ?", (purchase_id,))
        
        # 3. Update purchase header
        total = sum(float(it["price"]) * int(it["quantity"]) for it in items)
        cur.execute("UPDATE purchases SET supplier_id = ?, total_amount = ?, notes = ? WHERE id = ?", (supplier_id, total, notes, purchase_id))
        
        # 4. Insert new items and update stock
        for it in items:
            cur.execute("""
                INSERT INTO purchase_items (purchase_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (purchase_id, it["product_id"], int(it["quantity"]), float(it["price"])))
            cur.execute("UPDATE inventory SET current_stock = current_stock + ? WHERE product_id = ?", (int(it["quantity"]), it["product_id"]))
        
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def sync_all_inventory():
    """Recalculates all inventory stock from scratch based on purchases and bills in a single transaction."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE inventory SET current_stock = 0")
        cur.execute("""
            UPDATE inventory
            SET current_stock = current_stock + COALESCE(
                (SELECT SUM(quantity) FROM purchase_items WHERE product_id = inventory.product_id), 0
            ) - COALESCE(
                (SELECT SUM(quantity) FROM bill_items WHERE product_id = inventory.product_id), 0
            )
        """)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_payment(bill_id: int, amount: float, method: str, reference: str = "") -> int:
    pay_id = execute_query("""
        INSERT INTO payments (bill_id, amount, method, reference) VALUES (?, ?, ?, ?)
    """, (bill_id, float(amount), method, reference))

    # Update status if fully paid
    totals = fetch_one("""
        SELECT
          (SELECT COALESCE(SUM(amount),0) FROM payments WHERE bill_id = ?) AS paid,
          (SELECT total_amount FROM bills WHERE id = ?) AS total
    """, (bill_id, bill_id))

    if totals:
        paid = float(totals["paid"])
        total = float(totals["total"])
        if paid >= total:
            execute_query("UPDATE bills SET payment_status = 'paid' WHERE id = ?", (bill_id,))
        elif paid > 0:
            execute_query("UPDATE bills SET payment_status = 'partially_paid' WHERE id = ?", (bill_id,))

    return pay_id


def get_product_stock(product_id: str) -> Optional[int]:
    prod = fetch_one("SELECT current_stock FROM inventory WHERE product_id = ?", (product_id,))
    if prod:
        return prod["current_stock"]
    return None


def update_product_stock(product_id: str, new_stock: int) -> bool:
    res = execute_query("UPDATE inventory SET current_stock = ? WHERE product_id = ?", (new_stock, product_id))
    return res is not None


def get_single_product(product_id: str) -> Optional[Dict]:
    return fetch_one("SELECT * FROM products WHERE id = ?", (product_id,))


def search_products(term: str) -> Iterable[Dict]:
    like_term = f"%{term}%"
    return fetch_all("""
        SELECT * FROM products
        WHERE id LIKE ? OR name LIKE ? OR manufacturer LIKE ? OR category LIKE ? OR batch_number LIKE ? OR product_expiry LIKE ?
        ORDER BY name ASC
        LIMIT 100
    """, (like_term, like_term, like_term, like_term, like_term, like_term))

import sys
import os

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

def center_toplevel_window(window, width, height):
    """Center a Tkinter Toplevel window on the screen and ensure it stays above its parent."""
    if not isinstance(window, (tk.Tk, tk.Toplevel)):
        return
    window.update_idletasks() # Ensure window dimensions are updated
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()
    x = int((screen_w / 2) - (width / 2))
    y = int((screen_h / 2) - (height / 2))
    window.geometry(f"{width}x{height}+{x}+{y}")

    def _bring_to_front():
        if not window.winfo_exists():
            return
        try:
            if window.master is not None:
                parent = window.master.winfo_toplevel()
                if parent is not window and parent.winfo_exists() and parent.state() != "withdrawn":
                    window.transient(parent)
        except Exception:
            pass
        window.deiconify()
        window.lift()
        window.attributes("-topmost", True)
        window.focus_force()
        window.after(200, lambda: window.winfo_exists() and window.attributes("-topmost", False))

    window.after(10, _bring_to_front)


import customtkinter as ctk
from CTkMessagebox import CTkMessagebox

def get_bill_balance(bill_id: int) -> float:
    """Returns the remaining balance to be paid for a bill."""
    data = fetch_one("""
        SELECT 
            total_amount - (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE bill_id = ?) as balance
        FROM bills WHERE id = ?
    """, (bill_id, bill_id))
    return float(data["balance"]) if data else 0.0

def show_auto_closing_messagebox(title, message, timeout=2000, master=None):
    """
    Displays a CTkMessagebox that automatically closes after a specified time.
    """
    msg = CTkMessagebox(master=master, title=title, message=message, icon="check", option_1="OK")
    if master:
        master.after(timeout, msg.destroy)
    else:
        # Fallback if no master, though not ideal
        msg.after(timeout, msg.destroy)

def save_draft(customer_id: Optional[int], customer_name: str, customer_phone: str, items: Iterable[dict]) -> int:
    """Saves a bill as a draft."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO bill_drafts (customer_id, customer_name, customer_phone) VALUES (?, ?, ?)",
            (customer_id, customer_name, customer_phone)
        )
        draft_id = cur.lastrowid
        for it in items:
            cur.execute("""
                INSERT INTO bill_draft_items (draft_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (draft_id, it["product_id"], int(it["quantity"]), float(it["price"])))
        conn.commit()
        return draft_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_all_drafts():
    """Returns a list of all saved draft bills."""
    return fetch_all("SELECT * FROM bill_drafts ORDER BY draft_date DESC")

def get_draft_details(draft_id: int):
    """Returns the details and items of a specific draft."""
    draft = fetch_one("SELECT * FROM bill_drafts WHERE id = ?", (draft_id,))
    if not draft:
        return None
    items = fetch_all("""
        SELECT bdi.*, p.name as product_name 
        FROM bill_draft_items bdi 
        JOIN products p ON p.id = bdi.product_id 
        WHERE bdi.draft_id = ?
    """, (draft_id,))
    draft["items"] = items
    return draft

def delete_draft(draft_id: int):
    """Deletes a draft bill."""
    execute_query("DELETE FROM bill_drafts WHERE id = ?", (draft_id,))

def get_dashboard_stats():
    """Fetches real-time statistics for the dashboard."""
    stats = {}
    
    # 1. Total Products
    res = fetch_one("SELECT COUNT(*) as total FROM products")
    stats['total_products'] = res['total'] if res else 0
    
    # 2. Low Stock Items
    res = fetch_one("SELECT COUNT(*) as low FROM inventory WHERE current_stock <= minimum_stock")
    stats['low_stock'] = res['low'] if res else 0
    
    # 3. Today's Revenue
    res = fetch_one("SELECT SUM(amount) as revenue FROM payments WHERE DATE(payment_date) = DATE('now', 'localtime')")
    stats['today_revenue'] = res['revenue'] if res and res['revenue'] else 0
    
    # 4. Pending Bills (Unpaid/Partial)
    res = fetch_one("SELECT COUNT(*) as pending FROM bills WHERE payment_status != 'paid'")
    stats['pending_bills'] = res['pending'] if res else 0
    
    return stats

def get_recent_transactions(limit=5):
    """Fetches the most recent sales transactions."""
    return fetch_all("""
        SELECT b.id, b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS name, b.total_amount, b.payment_status
        FROM bills b
        LEFT JOIN customers c ON b.customer_id = c.id
        ORDER BY b.id DESC
        LIMIT ?
    """, (limit,))

# Trial Management
TRIAL_DAYS = 7

def is_trial_expired() -> bool:
    install_date = get_install_date()
    if install_date:
        today = datetime.now()
        elapsed_days = (today - install_date).days
        return elapsed_days >= TRIAL_DAYS
    return False # If install_date not set, assume trial not started/expired

def get_remaining_trial_days() -> int:
    install_date = get_install_date()
    if install_date:
        today = datetime.now()
        elapsed_days = (today - install_date).days
        remaining_days = TRIAL_DAYS - elapsed_days
        return max(0, remaining_days)
    return TRIAL_DAYS # If install_date not set, return full trial days


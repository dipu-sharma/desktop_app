from datetime import datetime, timedelta
from typing import Iterable, Optional, Dict, List, Tuple
from db_config import get_connection
from services.db_helpers import fetch_one, fetch_all, execute_query


def _resolve_purchase_items_and_totals(cur, items_list: List[dict], discount: float = 0.0, bill_type: str = "GST_INVOICE") -> Tuple[List[dict], float, float, float, float]:
    enriched = []
    subtotal = 0.0
    total_tax = 0.0
    is_estimate = (bill_type == "ESTIMATE")
    for it in items_list:
        qty = int(it["quantity"])
        price = float(it["price"])
        line_sub = qty * price
        if is_estimate:
            tax_rate = 0.0
        elif "tax_rate" in it and it["tax_rate"] is not None:
            tax_rate = float(it["tax_rate"])
        else:
            cur.execute(
                "SELECT COALESCE(t.rate, 0) AS rate FROM products p LEFT JOIN taxes t ON p.tax_id = t.id WHERE p.id = ?",
                (it["product_id"],),
            )
            row = cur.fetchone()
            tax_rate = float(row["rate"]) if row else 0.0
        line_tax = round(line_sub * (tax_rate / 100.0), 2)
        subtotal += line_sub
        total_tax += line_tax
        enriched.append({
            "product_id": it["product_id"],
            "quantity": qty,
            "price": price,
            "tax_rate": tax_rate,
            "tax_amount": line_tax,
        })
    discount_val = max(0.0, float(discount or 0.0))
    grand_total = round(max(0.0, subtotal + total_tax - discount_val), 2)
    return enriched, round(subtotal, 2), round(total_tax, 2), round(discount_val, 2), grand_total


def create_purchase(supplier_id: int, items: Iterable[dict], notes: str = "", discount: float = 0.0, bill_type: str = "GST_INVOICE") -> int:
    items_list = list(items)
    norm_type = "ESTIMATE" if bill_type == "ESTIMATE" else "GST_INVOICE"
    conn = get_connection()
    try:
        cur = conn.cursor()
        enriched, subtotal, total_tax, discount_val, total = _resolve_purchase_items_and_totals(cur, items_list, discount, norm_type)
        cur.execute(
            """INSERT INTO purchases (supplier_id, bill_type, subtotal_amount, tax_amount, discount_amount, total_amount, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (supplier_id, norm_type, subtotal, total_tax, discount_val, total, notes),
        )
        pid = cur.lastrowid
        prefix = "PEST" if norm_type == "ESTIMATE" else "PINV"
        inv_number = f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{pid:04d}"
        cur.execute("UPDATE purchases SET invoice_number = ? WHERE id = ?", (inv_number, pid))

        for it in enriched:
            cur.execute(
                "INSERT INTO purchase_items (purchase_id, product_id, quantity, price, tax_rate, tax_amount) VALUES (?, ?, ?, ?, ?, ?)",
                (pid, it["product_id"], it["quantity"], it["price"], it["tax_rate"], it["tax_amount"]),
            )
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock + ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (it["quantity"], it["product_id"]),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'PURCHASE', ?, ?, ?)",
                (it["product_id"], it["quantity"], pid, notes or inv_number),
            )
        conn.commit()
        return pid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_purchase(purchase_id: int, supplier_id: int, items: Iterable[dict], notes: str = "", discount: float = 0.0, bill_type: str = "GST_INVOICE") -> bool:
    items_list = list(items)
    norm_type = "ESTIMATE" if bill_type == "ESTIMATE" else "GST_INVOICE"
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT product_id, quantity FROM purchase_items WHERE purchase_id = ?", (purchase_id,))
        for item in cur.fetchall():
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock - ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (item["quantity"], item["product_id"]),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'EDIT_REVERSAL', ?, ?, ?)",
                (item["product_id"], -item["quantity"], purchase_id, f"Edit Purchase #{purchase_id}"),
            )

        cur.execute("DELETE FROM purchase_items WHERE purchase_id = ?", (purchase_id,))
        enriched, subtotal, total_tax, discount_val, total = _resolve_purchase_items_and_totals(cur, items_list, discount, norm_type)
        prefix = "PEST" if norm_type == "ESTIMATE" else "PINV"
        inv_number = f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{purchase_id:04d}"
        cur.execute(
            "UPDATE purchases SET supplier_id = ?, bill_type = ?, invoice_number = ?, subtotal_amount = ?, tax_amount = ?, discount_amount = ?, total_amount = ?, notes = ? WHERE id = ?",
            (supplier_id, norm_type, inv_number, subtotal, total_tax, discount_val, total, notes, purchase_id),
        )

        for it in enriched:
            cur.execute(
                "INSERT INTO purchase_items (purchase_id, product_id, quantity, price, tax_rate, tax_amount) VALUES (?, ?, ?, ?, ?, ?)",
                (purchase_id, it["product_id"], it["quantity"], it["price"], it["tax_rate"], it["tax_amount"]),
            )
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock + ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (it["quantity"], it["product_id"]),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'PURCHASE', ?, ?, ?)",
                (it["product_id"], it["quantity"], purchase_id, notes or inv_number),
            )

        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def sync_all_inventory():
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


def get_product_stock(product_id: str) -> Optional[int]:
    prod = fetch_one("SELECT current_stock FROM inventory WHERE product_id = ?", (product_id,))
    return prod["current_stock"] if prod else None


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


def adjust_stock(product_id: str, new_stock: int, min_stock: Optional[int] = None, reason: str = "Manual Adjustment") -> bool:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT current_stock FROM inventory WHERE product_id = ?", (product_id,))
        row = cur.fetchone()
        old_stock = int(row["current_stock"]) if row else 0
        delta = int(new_stock) - old_stock

        if min_stock is not None:
            cur.execute(
                "UPDATE inventory SET current_stock = ?, minimum_stock = ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (int(new_stock), int(min_stock), product_id),
            )
        else:
            cur.execute(
                "UPDATE inventory SET current_stock = ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (int(new_stock), product_id),
            )

        if delta != 0:
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, notes) VALUES (?, 'ADJUSTMENT', ?, ?)",
                (product_id, delta, reason),
            )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_stock_movements(limit: int = 100) -> List[Dict]:
    return fetch_all("""
        SELECT sm.id, sm.product_id, COALESCE(p.name, sm.product_id) AS product_name,
               sm.movement_type, sm.quantity_delta, sm.reference_id, sm.notes, sm.created_at
        FROM stock_movements sm
        LEFT JOIN products p ON p.id = sm.product_id
        ORDER BY sm.id DESC
        LIMIT ?
    """, (limit,))


def get_stock_alerts() -> Dict[str, int]:
    low_row = fetch_one("SELECT COUNT(*) AS cnt FROM inventory WHERE current_stock > 0 AND current_stock <= minimum_stock")
    out_row = fetch_one("SELECT COUNT(*) AS cnt FROM inventory WHERE current_stock <= 0")
    exp_cutoff = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    exp_row = fetch_one(
        "SELECT COUNT(*) AS cnt FROM products WHERE product_expiry IS NOT NULL AND product_expiry != '' AND product_expiry <= ?",
        (exp_cutoff,),
    )
    return {
        "low_stock": int(low_row["cnt"]) if low_row else 0,
        "out_of_stock": int(out_row["cnt"]) if out_row else 0,
        "expiring_soon": int(exp_row["cnt"]) if exp_row else 0,
    }

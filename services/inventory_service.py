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


def _detect_purchase_supply_split(cur, supplier_id: int, total_tax: float) -> Tuple[str, float, float, float]:
    if total_tax <= 0 or not supplier_id:
        half = round(total_tax / 2.0, 2)
        return "INTRA", half, round(total_tax - half, 2), 0.0

    cur.execute("SELECT value FROM app_settings WHERE key = 'firm_profile'")
    frow = cur.fetchone()
    firm_gstin = ""
    if frow and frow["value"]:
        try:
            import json
            firm_gstin = (json.loads(frow["value"]).get("gstin") or "").strip().upper()
        except Exception:
            pass

    cur.execute("SELECT gst_number FROM suppliers WHERE id = ?", (supplier_id,))
    srow = cur.fetchone()
    sup_gstin = (srow["gst_number"] if srow and srow["gst_number"] else "").strip().upper()

    if len(firm_gstin) >= 2 and len(sup_gstin) >= 2 and firm_gstin[:2] != sup_gstin[:2]:
        return "INTER", 0.0, 0.0, round(total_tax, 2)
    half = round(total_tax / 2.0, 2)
    return "INTRA", half, round(total_tax - half, 2), 0.0


def create_purchase(supplier_id: int, items: Iterable[dict], notes: str = "", discount: float = 0.0, bill_type: str = "GST_INVOICE") -> int:
    items_list = list(items)
    norm_type = "ESTIMATE" if bill_type == "ESTIMATE" else "GST_INVOICE"
    conn = get_connection()
    try:
        cur = conn.cursor()
        enriched, subtotal, total_tax, discount_val, total = _resolve_purchase_items_and_totals(cur, items_list, discount, norm_type)
        supply_type, cgst, sgst, igst = _detect_purchase_supply_split(cur, supplier_id, total_tax)
        cur.execute(
            """INSERT INTO purchases (supplier_id, bill_type, supply_type, cgst_amount, sgst_amount, igst_amount, subtotal_amount, tax_amount, discount_amount, total_amount, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (supplier_id, norm_type, supply_type, cgst, sgst, igst, subtotal, total_tax, discount_val, total, notes),
        )
        pid = cur.lastrowid
        prefix = "PEST" if norm_type == "ESTIMATE" else "PINV"
        inv_number = f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{pid:04d}"
        cur.execute("UPDATE purchases SET invoice_number = ? WHERE id = ?", (inv_number, pid))

        for it in enriched:
            batch_no = it.get("batch_number")
            cur.execute(
                "INSERT INTO purchase_items (purchase_id, product_id, batch_number, quantity, price, tax_rate, tax_amount) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (pid, it["product_id"], batch_no, it["quantity"], it["price"], it["tax_rate"], it["tax_amount"]),
            )
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock + ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (it["quantity"], it["product_id"]),
            )
            if batch_no:
                _upsert_batch_cur(
                    cur,
                    it["product_id"],
                    batch_no,
                    it.get("expiry_date") or "",
                    it["quantity"],
                    purchase_rate=it["price"],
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
        WHERE id LIKE ? OR name LIKE ? OR manufacturer LIKE ? OR category LIKE ? OR batch_number LIKE ? OR product_expiry LIKE ? OR COALESCE(salt_composition, '') LIKE ?
        ORDER BY name ASC
        LIMIT 100
    """, (like_term, like_term, like_term, like_term, like_term, like_term, like_term))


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


def _upsert_batch_cur(cur, product_id: str, batch_number: str, expiry_date: str, qty_delta: int, mrp: float = 0.0, purchase_rate: float = 0.0, sale_rate: float = 0.0):
    cur.execute(
        "SELECT id, quantity FROM product_batches WHERE product_id = ? AND batch_number = ?",
        (product_id, batch_number),
    )
    row = cur.fetchone()
    if row:
        new_qty = max(0, int(row["quantity"]) + int(qty_delta))
        cur.execute(
            "UPDATE product_batches SET quantity = ?, expiry_date = COALESCE(NULLIF(?, ''), expiry_date) WHERE id = ?",
            (new_qty, expiry_date, row["id"]),
        )
    else:
        cur.execute(
            """INSERT INTO product_batches (product_id, batch_number, expiry_date, mrp, purchase_rate, sale_rate, quantity)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (product_id, batch_number, expiry_date, float(mrp), float(purchase_rate), float(sale_rate), max(0, int(qty_delta))),
        )


def add_or_update_batch(product_id: str, batch_number: str, expiry_date: str, qty_delta: int, mrp: float = 0.0, purchase_rate: float = 0.0, sale_rate: float = 0.0) -> bool:
    """Create or adjust a product batch and synchronize total inventory."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        _upsert_batch_cur(cur, product_id, batch_number.strip(), expiry_date.strip(), qty_delta, mrp, purchase_rate, sale_rate)
        if qty_delta != 0:
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock + ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (int(qty_delta), product_id),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, notes) VALUES (?, 'BATCH_ADJUST', ?, ?)",
                (product_id, int(qty_delta), f"Batch {batch_number}"),
            )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_product_batches(product_id: str) -> List[Dict]:
    """Return all batches for a product ordered by FEFO (earliest expiry first)."""
    return fetch_all(
        """SELECT * FROM product_batches
           WHERE product_id = ?
           ORDER BY COALESCE(NULLIF(expiry_date, ''), '9999-12-31') ASC, id ASC""",
        (product_id,),
    )


def get_expiring_batches(days: int = 30) -> List[Dict]:
    cutoff = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    return fetch_all(
        """SELECT pb.*, p.name AS product_name
           FROM product_batches pb
           JOIN products p ON p.id = pb.product_id
           WHERE pb.quantity > 0 AND pb.expiry_date IS NOT NULL AND pb.expiry_date != '' AND pb.expiry_date <= ?
           ORDER BY pb.expiry_date ASC""",
        (cutoff,),
    )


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

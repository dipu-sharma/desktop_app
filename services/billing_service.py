from datetime import datetime
from typing import Iterable, Optional, List, Tuple
from db_config import get_connection
from services.db_helpers import fetch_one, fetch_all, execute_query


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

    bill["items"] = fetch_all("""
        SELECT bi.quantity, bi.price, p.name AS product_name, p.id AS product_id
        FROM bill_items bi
        JOIN products p ON p.id = bi.product_id
        WHERE bi.bill_id = ?
    """, (bill["id"],))
    return bill


def _resolve_bill_items_and_totals(cur, items_list: List[dict], discount: float = 0.0, bill_type: str = "GST_INVOICE") -> Tuple[List[dict], float, float, float, float]:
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
            "batch_number": it.get("batch_number"),
            "quantity": qty,
            "free_qty": max(0, int(it.get("free_qty") or 0)),
            "price": price,
            "tax_rate": tax_rate,
            "tax_amount": line_tax,
        })
    discount_val = max(0.0, float(discount or 0.0))
    grand_total = round(max(0.0, subtotal + total_tax - discount_val), 2)
    return enriched, round(subtotal, 2), round(total_tax, 2), round(discount_val, 2), grand_total


def _detect_supply_split(cur, customer_id: Optional[int], total_tax: float) -> Tuple[str, float, float, float]:
    """Return (supply_type, cgst, sgst, igst) comparing firm GSTIN state code vs customer GSTIN."""
    if total_tax <= 0 or not customer_id:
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

    cur.execute("SELECT gst_number FROM customers WHERE id = ?", (customer_id,))
    crow = cur.fetchone()
    cust_gstin = (crow["gst_number"] if crow and crow["gst_number"] else "").strip().upper()

    if len(firm_gstin) >= 2 and len(cust_gstin) >= 2 and firm_gstin[:2] != cust_gstin[:2]:
        return "INTER", 0.0, 0.0, round(total_tax, 2)
    half = round(total_tax / 2.0, 2)
    return "INTRA", half, round(total_tax - half, 2), 0.0


def check_customer_credit_limit(customer_id: Optional[int], new_bill_amount: float) -> Tuple[bool, float, float]:
    """Return (allowed, credit_limit, projected_due). credit_limit == 0 means unlimited."""
    if not customer_id:
        return True, 0.0, 0.0
    cust = fetch_one("SELECT COALESCE(credit_limit, 0) AS credit_limit FROM customers WHERE id = ?", (customer_id,))
    limit = float(cust["credit_limit"]) if cust else 0.0
    if limit <= 0:
        return True, 0.0, 0.0
    due_row = fetch_one("""
        SELECT COALESCE(SUM(b.total_amount), 0) - COALESCE((
            SELECT SUM(p.amount) FROM payments p JOIN bills b2 ON b2.id = p.bill_id WHERE b2.customer_id = ?
        ), 0) AS due
        FROM bills b WHERE b.customer_id = ?
    """, (customer_id, customer_id))
    current_due = float(due_row["due"]) if due_row else 0.0
    projected = round(current_due + float(new_bill_amount), 2)
    return projected <= limit, limit, projected


def create_bill(customer_id: Optional[int], items: Iterable[dict], discount: float = 0.0, bill_type: str = "GST_INVOICE") -> int:
    items_list = list(items)
    norm_type = "ESTIMATE" if bill_type == "ESTIMATE" else "GST_INVOICE"
    conn = get_connection()
    try:
        cur = conn.cursor()
        for it in items_list:
            qty = int(it["quantity"])
            free_q = max(0, int(it.get("free_qty") or 0))
            if qty <= 0:
                raise ValueError(f"Quantity must be positive for product {it['product_id']}.")
            cur.execute("SELECT current_stock FROM inventory WHERE product_id = ?", (it["product_id"],))
            inv_row = cur.fetchone()
            available = inv_row["current_stock"] if inv_row else 0
            if available < (qty + free_q):
                raise ValueError(f"Insufficient stock for product {it['product_id']} (available: {available}, requested: {qty + free_q}).")

        enriched, subtotal, total_tax, discount_val, total = _resolve_bill_items_and_totals(cur, items_list, discount, norm_type)
        supply_type, cgst, sgst, igst = _detect_supply_split(cur, customer_id, total_tax)
        cur.execute(
            """INSERT INTO bills (customer_id, bill_type, supply_type, cgst_amount, sgst_amount, igst_amount, subtotal_amount, tax_amount, discount_amount, total_amount, payment_status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'unpaid')""",
            (customer_id, norm_type, supply_type, cgst, sgst, igst, subtotal, total_tax, discount_val, total),
        )
        bill_id = cur.lastrowid
        prefix = "EST" if norm_type == "ESTIMATE" else "INV"
        inv_number = f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{bill_id:04d}"
        cur.execute("UPDATE bills SET invoice_number = ? WHERE id = ?", (inv_number, bill_id))

        for it in enriched:
            batch_no = it.get("batch_number")
            deduct_qty = it["quantity"] + it.get("free_qty", 0)
            if batch_no:
                cur.execute(
                    "UPDATE product_batches SET quantity = MAX(0, quantity - ?) WHERE product_id = ? AND batch_number = ?",
                    (deduct_qty, it["product_id"], batch_no),
                )
            else:
                # FEFO auto-deduction across available batches if batch records exist
                cur.execute(
                    """SELECT id, batch_number, quantity FROM product_batches
                       WHERE product_id = ? AND quantity > 0
                       ORDER BY COALESCE(NULLIF(expiry_date, ''), '9999-12-31') ASC, id ASC""",
                    (it["product_id"],),
                )
                rem = deduct_qty
                for b in cur.fetchall():
                    if rem <= 0:
                        break
                    take = min(rem, int(b["quantity"]))
                    if not batch_no:
                        batch_no = b["batch_number"]
                    cur.execute("UPDATE product_batches SET quantity = quantity - ? WHERE id = ?", (take, b["id"]))
                    rem -= take

            cur.execute("""
                INSERT INTO bill_items (bill_id, product_id, batch_number, quantity, price, tax_rate, tax_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (bill_id, it["product_id"], batch_no, it["quantity"], it["price"], it["tax_rate"], it["tax_amount"]))
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock - ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (deduct_qty, it["product_id"]),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'SALE', ?, ?, ?)",
                (it["product_id"], -deduct_qty, bill_id, inv_number),
            )
        conn.commit()
        return bill_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_bill(bill_id: int, customer_id: Optional[int], items: Iterable[dict], discount: float = 0.0, bill_type: str = "GST_INVOICE") -> bool:
    items_list = list(items)
    norm_type = "ESTIMATE" if bill_type == "ESTIMATE" else "GST_INVOICE"
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT product_id, quantity FROM bill_items WHERE bill_id = ?", (bill_id,))
        for item in cur.fetchall():
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock + ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (item["quantity"], item["product_id"]),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'EDIT_REVERSAL', ?, ?, ?)",
                (item["product_id"], item["quantity"], bill_id, f"Edit Bill #{bill_id}"),
            )

        for it in items_list:
            qty = int(it["quantity"])
            free_q = max(0, int(it.get("free_qty") or 0))
            if qty <= 0:
                raise ValueError(f"Quantity must be positive for product {it['product_id']}.")
            cur.execute("SELECT current_stock FROM inventory WHERE product_id = ?", (it["product_id"],))
            inv_row = cur.fetchone()
            available = inv_row["current_stock"] if inv_row else 0
            if available < (qty + free_q):
                raise ValueError(f"Insufficient stock for product {it['product_id']} (available: {available}, requested: {qty + free_q}).")

        cur.execute("DELETE FROM bill_items WHERE bill_id = ?", (bill_id,))
        enriched, subtotal, total_tax, discount_val, total = _resolve_bill_items_and_totals(cur, items_list, discount, norm_type)
        prefix = "EST" if norm_type == "ESTIMATE" else "INV"
        inv_number = f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{bill_id:04d}"
        cur.execute(
            "UPDATE bills SET customer_id = ?, bill_type = ?, invoice_number = ?, subtotal_amount = ?, tax_amount = ?, discount_amount = ?, total_amount = ? WHERE id = ?",
            (customer_id, norm_type, inv_number, subtotal, total_tax, discount_val, total, bill_id),
        )

        for it in enriched:
            cur.execute("""
                INSERT INTO bill_items (bill_id, product_id, quantity, price, tax_rate, tax_amount)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (bill_id, it["product_id"], it["quantity"], it["price"], it["tax_rate"], it["tax_amount"]))
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock - ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (it["quantity"], it["product_id"]),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'SALE', ?, ?, ?)",
                (it["product_id"], -it["quantity"], bill_id, f"Updated Bill #{bill_id}"),
            )

        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_payment(bill_id: int, amount: float, method: str, reference: str = "") -> int:
    pay_id = execute_query(
        "INSERT INTO payments (bill_id, amount, method, reference) VALUES (?, ?, ?, ?)",
        (bill_id, float(amount), method, reference),
    )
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


def get_bill_balance(bill_id: int) -> float:
    data = fetch_one("""
        SELECT total_amount - (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE bill_id = ?) as balance
        FROM bills WHERE id = ?
    """, (bill_id, bill_id))
    return float(data["balance"]) if data else 0.0


def save_draft(customer_id: Optional[int], customer_name: str, customer_phone: str, items: Iterable[dict]) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO bill_drafts (customer_id, customer_name, customer_phone) VALUES (?, ?, ?)",
            (customer_id, customer_name, customer_phone),
        )
        draft_id = cur.lastrowid
        for it in items:
            cur.execute(
                "INSERT INTO bill_draft_items (draft_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                (draft_id, it["product_id"], int(it["quantity"]), float(it["price"])),
            )
        conn.commit()
        return draft_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_drafts():
    return fetch_all("SELECT * FROM bill_drafts ORDER BY draft_date DESC")


def get_draft_details(draft_id: int):
    draft = fetch_one("SELECT * FROM bill_drafts WHERE id = ?", (draft_id,))
    if not draft:
        return None
    draft["items"] = fetch_all("""
        SELECT bdi.*, p.name as product_name
        FROM bill_draft_items bdi
        JOIN products p ON p.id = bdi.product_id
        WHERE bdi.draft_id = ?
    """, (draft_id,))
    return draft


def delete_draft(draft_id: int):
    execute_query("DELETE FROM bill_drafts WHERE id = ?", (draft_id,))


def get_recent_transactions(limit=5):
    return fetch_all("""
        SELECT b.id, b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS name, b.total_amount, b.payment_status
        FROM bills b
        LEFT JOIN customers c ON b.customer_id = c.id
        ORDER BY b.id DESC
        LIMIT ?
    """, (limit,))

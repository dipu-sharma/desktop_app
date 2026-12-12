from datetime import datetime
import json
import uuid
from typing import Optional, Dict, List
from services.db_helpers import fetch_one, fetch_all, execute_query


def get_dashboard_stats() -> Dict:
    stats = {}
    res = fetch_one("SELECT COUNT(*) as total FROM products")
    stats["total_products"] = res["total"] if res else 0

    res = fetch_one("SELECT COUNT(*) as low FROM inventory WHERE current_stock <= minimum_stock")
    stats["low_stock"] = res["low"] if res else 0

    res = fetch_one("SELECT SUM(amount) as revenue FROM payments WHERE DATE(payment_date) = DATE('now', 'localtime')")
    stats["today_revenue"] = res["revenue"] if res and res["revenue"] else 0

    res = fetch_one("SELECT COUNT(*) as pending FROM bills WHERE payment_status != 'paid'")
    stats["pending_bills"] = res["pending"] if res else 0
    return stats


def add_expense(category: str, description: str, amount: float, expense_date: Optional[str] = None) -> int:
    exp_date = expense_date or datetime.now().strftime("%Y-%m-%d")
    return execute_query(
        "INSERT INTO expenses (category, description, amount, expense_date) VALUES (?, ?, ?, ?)",
        (category.strip(), description.strip(), float(amount), exp_date),
    )


def get_expenses(start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[Dict]:
    if start_date and end_date:
        return fetch_all(
            "SELECT * FROM expenses WHERE date(expense_date) BETWEEN ? AND ? ORDER BY expense_date DESC, id DESC",
            (start_date, end_date),
        )
    return fetch_all("SELECT * FROM expenses ORDER BY expense_date DESC, id DESC")


def delete_expense(expense_id: int) -> None:
    execute_query("DELETE FROM expenses WHERE id = ?", (expense_id,))


def get_profit_loss_summary(start_date: str, end_date: str) -> Dict[str, float]:
    sales_row = fetch_one(
        "SELECT COALESCE(SUM(total_amount), 0) AS sales, COALESCE(SUM(tax_amount), 0) AS tax, COALESCE(SUM(discount_amount), 0) AS discounts FROM bills WHERE date(bill_date) BETWEEN ? AND ?",
        (start_date, end_date),
    )
    purch_row = fetch_one(
        "SELECT COALESCE(SUM(total_amount), 0) AS purchases FROM purchases WHERE date(purchase_date) BETWEEN ? AND ?",
        (start_date, end_date),
    )
    exp_row = fetch_one(
        "SELECT COALESCE(SUM(amount), 0) AS expenses FROM expenses WHERE date(expense_date) BETWEEN ? AND ?",
        (start_date, end_date),
    )
    total_sales = float(sales_row["sales"]) if sales_row else 0.0
    total_tax = float(sales_row["tax"]) if sales_row else 0.0
    total_discounts = float(sales_row["discounts"]) if sales_row else 0.0
    total_purchases = float(purch_row["purchases"]) if purch_row else 0.0
    total_expenses = float(exp_row["expenses"]) if exp_row else 0.0
    net_profit = round(total_sales - total_purchases - total_expenses, 2)
    return {
        "total_sales": round(total_sales, 2),
        "total_tax": round(total_tax, 2),
        "total_discounts": round(total_discounts, 2),
        "total_purchases": round(total_purchases, 2),
        "total_expenses": round(total_expenses, 2),
        "net_profit": net_profit,
    }


def get_gstr1_report(start_date: str, end_date: str) -> Dict:
    """GSTR-1: Outward GST supplies (excludes ESTIMATE bills). Splits B2B vs B2C, CGST/SGST vs IGST, and HSN summary."""
    rows = fetch_all("""
        SELECT b.id, COALESCE(b.invoice_number, 'INV-' || b.id) AS invoice_number,
               b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS customer_name,
               COALESCE(c.gst_number, '') AS gst_number,
               COALESCE(b.supply_type, 'INTRA') AS supply_type,
               b.cgst_amount, b.sgst_amount, b.igst_amount,
               CASE WHEN b.subtotal_amount > 0 THEN b.subtotal_amount ELSE b.total_amount - b.tax_amount END AS taxable_value,
               b.tax_amount, b.total_amount
        FROM bills b
        LEFT JOIN customers c ON b.customer_id = c.id
        WHERE COALESCE(b.bill_type, 'GST_INVOICE') = 'GST_INVOICE'
          AND date(b.bill_date) BETWEEN ? AND ?
        ORDER BY b.bill_date DESC, b.id DESC
    """, (start_date, end_date))

    b2b = [r for r in rows if (r.get("gst_number") or "").strip()]
    b2c = [r for r in rows if not (r.get("gst_number") or "").strip()]

    hsn_rows = fetch_all("""
        SELECT COALESCE(NULLIF(TRIM(p.hsn_number), ''), 'UNCLASSIFIED') AS hsn,
               bi.tax_rate,
               SUM(bi.quantity) AS total_qty,
               SUM(bi.quantity * bi.price) AS taxable_value,
               SUM(bi.tax_amount) AS tax_amount
        FROM bill_items bi
        JOIN bills b ON b.id = bi.bill_id
        JOIN products p ON p.id = bi.product_id
        WHERE COALESCE(b.bill_type, 'GST_INVOICE') = 'GST_INVOICE'
          AND date(b.bill_date) BETWEEN ? AND ?
        GROUP BY hsn, bi.tax_rate
        ORDER BY hsn ASC, bi.tax_rate ASC
    """, (start_date, end_date))

    for h in hsn_rows:
        t_amt = float(h["tax_amount"] or 0)
        h["cgst"] = round(t_amt / 2.0, 2)
        h["sgst"] = round(t_amt / 2.0, 2)

    taxable = round(sum(float(r["taxable_value"] or 0) for r in rows), 2)
    total_tax = round(sum(float(r["tax_amount"] or 0) for r in rows), 2)
    invoice_val = round(sum(float(r["total_amount"] or 0) for r in rows), 2)

    cgst_sum = 0.0
    sgst_sum = 0.0
    igst_sum = 0.0
    for r in rows:
        t = float(r["tax_amount"] or 0)
        c_v = float(r.get("cgst_amount") or 0)
        s_v = float(r.get("sgst_amount") or 0)
        i_v = float(r.get("igst_amount") or 0)
        if (c_v + s_v + i_v) > 0:
            cgst_sum += c_v
            sgst_sum += s_v
            igst_sum += i_v
        elif r.get("supply_type") == "INTER":
            igst_sum += t
        else:
            cgst_sum += t / 2.0
            sgst_sum += t / 2.0

    return {
        "summary": {
            "total_invoices": len(rows),
            "b2b_count": len(b2b),
            "b2c_count": len(b2c),
            "taxable_value": taxable,
            "total_tax": total_tax,
            "cgst": round(cgst_sum, 2),
            "sgst": round(sgst_sum, 2),
            "igst": round(igst_sum, 2),
            "invoice_value": invoice_val,
        },
        "rows": rows,
        "b2b": b2b,
        "b2c": b2c,
        "hsn_summary": hsn_rows,
    }


def get_gstr2_report(start_date: str, end_date: str) -> Dict:
    """GSTR-2: Inward GST supplies / Input Tax Credit (excludes ESTIMATE purchases)."""
    rows = fetch_all("""
        SELECT p.id, COALESCE(p.invoice_number, 'PINV-' || p.id) AS invoice_number,
               p.purchase_date, s.name AS supplier_name,
               COALESCE(s.gst_number, '') AS gst_number,
               COALESCE(p.supply_type, 'INTRA') AS supply_type,
               p.cgst_amount, p.sgst_amount, p.igst_amount,
               CASE WHEN p.subtotal_amount > 0 THEN p.subtotal_amount ELSE p.total_amount - p.tax_amount END AS taxable_value,
               p.tax_amount, p.total_amount
        FROM purchases p
        JOIN suppliers s ON p.supplier_id = s.id
        WHERE COALESCE(p.bill_type, 'GST_INVOICE') = 'GST_INVOICE'
          AND date(p.purchase_date) BETWEEN ? AND ?
        ORDER BY p.purchase_date DESC, p.id DESC
    """, (start_date, end_date))

    taxable = round(sum(float(r["taxable_value"] or 0) for r in rows), 2)
    total_itc = round(sum(float(r["tax_amount"] or 0) for r in rows), 2)
    invoice_val = round(sum(float(r["total_amount"] or 0) for r in rows), 2)

    cgst_sum = 0.0
    sgst_sum = 0.0
    igst_sum = 0.0
    for r in rows:
        t = float(r["tax_amount"] or 0)
        c_v = float(r.get("cgst_amount") or 0)
        s_v = float(r.get("sgst_amount") or 0)
        i_v = float(r.get("igst_amount") or 0)
        if (c_v + s_v + i_v) > 0:
            cgst_sum += c_v
            sgst_sum += s_v
            igst_sum += i_v
        elif r.get("supply_type") == "INTER":
            igst_sum += t
        else:
            cgst_sum += t / 2.0
            sgst_sum += t / 2.0

    return {
        "summary": {
            "total_invoices": len(rows),
            "taxable_value": taxable,
            "total_itc": total_itc,
            "cgst": round(cgst_sum, 2),
            "sgst": round(sgst_sum, 2),
            "igst": round(igst_sum, 2),
            "invoice_value": invoice_val,
        },
        "rows": rows,
    }


def get_gstr3b_summary(start_date: str, end_date: str) -> Dict:
    """GSTR-3B: Net GST Payable = (Output Tax - Credit Notes) - (Input ITC - Debit Notes)."""
    g1 = get_gstr1_report(start_date, end_date)["summary"]
    g2 = get_gstr2_report(start_date, end_date)["summary"]

    cn_row = fetch_one(
        "SELECT COALESCE(SUM(tax_amount), 0) AS tax FROM returns WHERE return_type = 'SALES_RETURN' AND date(return_date) BETWEEN ? AND ?",
        (start_date, end_date),
    )
    dn_row = fetch_one(
        "SELECT COALESCE(SUM(tax_amount), 0) AS tax FROM returns WHERE return_type = 'PURCHASE_RETURN' AND date(return_date) BETWEEN ? AND ?",
        (start_date, end_date),
    )
    cn_tax = float(cn_row["tax"]) if cn_row else 0.0
    dn_tax = float(dn_row["tax"]) if dn_row else 0.0

    output_tax = round(max(0.0, g1["total_tax"] - cn_tax), 2)
    input_itc = round(max(0.0, g2["total_itc"] - dn_tax), 2)
    net_payable = round(max(0.0, output_tax - input_itc), 2)
    itc_carry_forward = round(max(0.0, input_itc - output_tax), 2)
    return {
        "outward_taxable": g1["taxable_value"],
        "output_tax": output_tax,
        "output_cgst": g1["cgst"],
        "output_sgst": g1["sgst"],
        "output_igst": g1.get("igst", 0.0),
        "credit_note_tax": round(cn_tax, 2),
        "inward_taxable": g2["taxable_value"],
        "input_itc": input_itc,
        "input_cgst": g2["cgst"],
        "input_sgst": g2["sgst"],
        "input_igst": g2.get("igst", 0.0),
        "debit_note_tax": round(dn_tax, 2),
        "net_gst_payable": net_payable,
        "net_cgst_payable": round(max(0.0, g1["cgst"] - g2["cgst"]), 2),
        "net_sgst_payable": round(max(0.0, g1["sgst"] - g2["sgst"]), 2),
        "net_igst_payable": round(max(0.0, g1.get("igst", 0.0) - g2.get("igst", 0.0)), 2),
        "itc_carry_forward": itc_carry_forward,
    }


def export_gstr1_json(start_date: str, end_date: str) -> Dict:
    """Build GST-portal-style JSON payload for GSTR-1."""
    rep = get_gstr1_report(start_date, end_date)
    return {
        "fp": start_date[:7].replace("-", ""),
        "summary": rep["summary"],
        "b2b": [
            {
                "ctin": r["gst_number"],
                "inv": [{
                    "inum": r["invoice_number"],
                    "idt": str(r["bill_date"])[:10],
                    "val": r["total_amount"],
                    "txval": r["taxable_value"],
                    "tax": r["tax_amount"],
                }],
            }
            for r in rep["b2b"]
        ],
        "b2cs": [
            {
                "inum": r["invoice_number"],
                "idt": str(r["bill_date"])[:10],
                "txval": r["taxable_value"],
                "camt": round(float(r["tax_amount"]) / 2.0, 2),
                "samt": round(float(r["tax_amount"]) / 2.0, 2),
            }
            for r in rep["b2c"]
        ],
        "hsn": rep["hsn_summary"],
    }


def create_sales_return(bill_id: int, items: List[Dict], reason: str = "") -> int:
    """Create a Sales Return (Credit Note), restore stock, and log stock movement."""
    from db_config import get_connection
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT customer_id, bill_type FROM bills WHERE id = ?", (bill_id,))
        bill = cur.fetchone()
        if not bill:
            raise ValueError(f"Bill #{bill_id} not found.")
        is_est = bill["bill_type"] == "ESTIMATE"

        subtotal = 0.0
        total_tax = 0.0
        enriched = []
        for it in items:
            qty = int(it["quantity"])
            if qty <= 0:
                raise ValueError("Return quantity must be positive.")
            price = float(it["price"])
            line_sub = qty * price
            if is_est:
                rate = 0.0
            else:
                cur.execute(
                    "SELECT COALESCE(t.rate, 0) AS rate FROM products p LEFT JOIN taxes t ON p.tax_id = t.id WHERE p.id = ?",
                    (it["product_id"],),
                )
                trow = cur.fetchone()
                rate = float(trow["rate"]) if trow else 0.0
            line_tax = round(line_sub * (rate / 100.0), 2)
            subtotal += line_sub
            total_tax += line_tax
            enriched.append({**it, "quantity": qty, "price": price, "tax_rate": rate, "tax_amount": line_tax})

        grand_total = round(subtotal + total_tax, 2)
        cur.execute(
            """INSERT INTO returns (return_type, reference_id, party_id, subtotal_amount, tax_amount, total_amount, reason)
               VALUES ('SALES_RETURN', ?, ?, ?, ?, ?, ?)""",
            (bill_id, bill["customer_id"], round(subtotal, 2), round(total_tax, 2), grand_total, reason),
        )
        ret_id = cur.lastrowid
        ret_no = f"CN-{datetime.now().strftime('%Y%m%d')}-{ret_id:04d}"
        cur.execute("UPDATE returns SET return_number = ? WHERE id = ?", (ret_no, ret_id))

        for it in enriched:
            cur.execute(
                """INSERT INTO return_items (return_id, product_id, batch_number, quantity, price, tax_rate, tax_amount)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (ret_id, it["product_id"], it.get("batch_number"), it["quantity"], it["price"], it["tax_rate"], it["tax_amount"]),
            )
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock + ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (it["quantity"], it["product_id"]),
            )
            if it.get("batch_number"):
                cur.execute(
                    "UPDATE product_batches SET quantity = quantity + ? WHERE product_id = ? AND batch_number = ?",
                    (it["quantity"], it["product_id"], it["batch_number"]),
                )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'SALES_RETURN', ?, ?, ?)",
                (it["product_id"], it["quantity"], ret_id, ret_no),
            )

        conn.commit()
        return ret_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_purchase_return(purchase_id: int, items: List[Dict], reason: str = "") -> int:
    """Create a Purchase Return (Debit Note), deduct stock, and log stock movement."""
    from db_config import get_connection
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT supplier_id, bill_type FROM purchases WHERE id = ?", (purchase_id,))
        purch = cur.fetchone()
        if not purch:
            raise ValueError(f"Purchase #{purchase_id} not found.")
        is_est = purch["bill_type"] == "ESTIMATE"

        subtotal = 0.0
        total_tax = 0.0
        enriched = []
        for it in items:
            qty = int(it["quantity"])
            if qty <= 0:
                raise ValueError("Return quantity must be positive.")
            cur.execute("SELECT current_stock FROM inventory WHERE product_id = ?", (it["product_id"],))
            inv = cur.fetchone()
            avail = int(inv["current_stock"]) if inv else 0
            if avail < qty:
                raise ValueError(f"Insufficient stock for purchase return of {it['product_id']} (available: {avail}).")
            price = float(it["price"])
            line_sub = qty * price
            if is_est:
                rate = 0.0
            else:
                cur.execute(
                    "SELECT COALESCE(t.rate, 0) AS rate FROM products p LEFT JOIN taxes t ON p.tax_id = t.id WHERE p.id = ?",
                    (it["product_id"],),
                )
                trow = cur.fetchone()
                rate = float(trow["rate"]) if trow else 0.0
            line_tax = round(line_sub * (rate / 100.0), 2)
            subtotal += line_sub
            total_tax += line_tax
            enriched.append({**it, "quantity": qty, "price": price, "tax_rate": rate, "tax_amount": line_tax})

        grand_total = round(subtotal + total_tax, 2)
        cur.execute(
            """INSERT INTO returns (return_type, reference_id, party_id, subtotal_amount, tax_amount, total_amount, reason)
               VALUES ('PURCHASE_RETURN', ?, ?, ?, ?, ?, ?)""",
            (purchase_id, purch["supplier_id"], round(subtotal, 2), round(total_tax, 2), grand_total, reason),
        )
        ret_id = cur.lastrowid
        ret_no = f"DN-{datetime.now().strftime('%Y%m%d')}-{ret_id:04d}"
        cur.execute("UPDATE returns SET return_number = ? WHERE id = ?", (ret_no, ret_id))

        for it in enriched:
            cur.execute(
                """INSERT INTO return_items (return_id, product_id, batch_number, quantity, price, tax_rate, tax_amount)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (ret_id, it["product_id"], it.get("batch_number"), it["quantity"], it["price"], it["tax_rate"], it["tax_amount"]),
            )
            cur.execute(
                "UPDATE inventory SET current_stock = current_stock - ?, last_updated = datetime('now','localtime') WHERE product_id = ?",
                (it["quantity"], it["product_id"]),
            )
            cur.execute(
                "INSERT INTO stock_movements (product_id, movement_type, quantity_delta, reference_id, notes) VALUES (?, 'PURCHASE_RETURN', ?, ?, ?)",
                (it["product_id"], -it["quantity"], ret_id, ret_no),
            )

        conn.commit()
        return ret_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_returns(return_type: Optional[str] = None) -> List[Dict]:
    if return_type:
        return fetch_all("SELECT * FROM returns WHERE return_type = ? ORDER BY id DESC", (return_type,))
    return fetch_all("SELECT * FROM returns ORDER BY id DESC")


def get_party_ledger(party_type: str, party_id: int) -> Dict:
    """Return chronological Debit/Credit entries and running balance for a customer or supplier."""
    entries = []
    if party_type == "customer":
        for b in fetch_all("SELECT id, invoice_number, bill_date, total_amount FROM bills WHERE customer_id = ?", (party_id,)):
            entries.append({
                "date": b["bill_date"],
                "ref": b["invoice_number"] or f"INV-{b['id']}",
                "particular": "Sales Invoice",
                "debit": float(b["total_amount"]),
                "credit": 0.0,
            })
        for p in fetch_all(
            "SELECT p.id, p.payment_date, p.amount, p.method, b.invoice_number FROM payments p JOIN bills b ON b.id = p.bill_id WHERE b.customer_id = ?",
            (party_id,),
        ):
            entries.append({
                "date": p["payment_date"],
                "ref": p["invoice_number"] or f"PAY-{p['id']}",
                "particular": f"Payment ({p['method']})",
                "debit": 0.0,
                "credit": float(p["amount"]),
            })
        for r in fetch_all(
            "SELECT return_number, return_date, total_amount FROM returns WHERE return_type = 'SALES_RETURN' AND party_id = ?",
            (party_id,),
        ):
            entries.append({
                "date": r["return_date"],
                "ref": r["return_number"],
                "particular": "Credit Note (Sales Return)",
                "debit": 0.0,
                "credit": float(r["total_amount"]),
            })
    else:
        for p in fetch_all("SELECT id, invoice_number, purchase_date, total_amount FROM purchases WHERE supplier_id = ?", (party_id,)):
            entries.append({
                "date": p["purchase_date"],
                "ref": p["invoice_number"] or f"PINV-{p['id']}",
                "particular": "Purchase Bill",
                "debit": 0.0,
                "credit": float(p["total_amount"]),
            })
        for r in fetch_all(
            "SELECT return_number, return_date, total_amount FROM returns WHERE return_type = 'PURCHASE_RETURN' AND party_id = ?",
            (party_id,),
        ):
            entries.append({
                "date": r["return_date"],
                "ref": r["return_number"],
                "particular": "Debit Note (Purchase Return)",
                "debit": float(r["total_amount"]),
                "credit": 0.0,
            })

    entries.sort(key=lambda e: str(e["date"]))
    balance = 0.0
    for e in entries:
        balance = round(balance + e["debit"] - e["credit"], 2)
        e["balance"] = balance
    return {"entries": entries, "closing_balance": balance}


def get_outstanding_aging() -> List[Dict]:
    """Return customer outstanding receivables bucketed by 0-30d, 31-60d, and 60+d."""
    rows = fetch_all("""
        SELECT c.id, c.name, b.bill_date,
               b.total_amount - COALESCE((SELECT SUM(p.amount) FROM payments p WHERE p.bill_id = b.id), 0) AS due
        FROM bills b
        JOIN customers c ON c.id = b.customer_id
        WHERE b.payment_status != 'paid'
    """)
    now = datetime.now()
    by_cust: Dict[int, Dict] = {}
    for r in rows:
        due = float(r["due"] or 0)
        if due <= 0:
            continue
        cid = r["id"]
        if cid not in by_cust:
            by_cust[cid] = {"id": cid, "name": r["name"], "d0_30": 0.0, "d31_60": 0.0, "d60_plus": 0.0, "total_due": 0.0}
        try:
            bdate = datetime.strptime(str(r["bill_date"])[:10], "%Y-%m-%d")
            age = (now - bdate).days
        except Exception:
            age = 0
        if age <= 30:
            by_cust[cid]["d0_30"] += due
        elif age <= 60:
            by_cust[cid]["d31_60"] += due
        else:
            by_cust[cid]["d60_plus"] += due
        by_cust[cid]["total_due"] += due
    return sorted(by_cust.values(), key=lambda x: x["total_due"], reverse=True)


DEFAULT_DASHBOARD_SHORTCUTS = [
    {"id": "def_1", "label": "New Sale", "icon": "💰", "target": "Sales", "key": "F2", "color": "#3b82f6"},
    {"id": "def_2", "label": "New Purchase", "icon": "🛒", "target": "Purchases", "key": "F6", "color": "#10b981"},
    {"id": "def_3", "label": "Party Ledger", "icon": "📒", "target": "Ledger & Returns", "key": "F5", "color": "#f59e0b"},
    {"id": "def_4", "label": "GSTR Reports", "icon": "📊", "target": "Reports", "key": "F8", "color": "#8b5cf6"},
]


def get_dashboard_shortcuts() -> List[Dict]:
    """Return user-configured dashboard shortcuts from app_settings (or defaults)."""
    row = fetch_one("SELECT value FROM app_settings WHERE key = 'dashboard_shortcuts'")
    if row and row.get("value"):
        try:
            data = json.loads(row["value"])
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return [dict(item) for item in DEFAULT_DASHBOARD_SHORTCUTS]


def save_dashboard_shortcuts(shortcuts: List[Dict]) -> None:
    payload = json.dumps(shortcuts)
    execute_query(
        "INSERT INTO app_settings (key, value) VALUES ('dashboard_shortcuts', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (payload,),
    )


def add_dashboard_shortcut(label: str, target: str, icon: str = "⚡", key: str = "", color: str = "#3b82f6") -> Dict:
    shortcuts = get_dashboard_shortcuts()
    new_item = {
        "id": uuid.uuid4().hex[:8],
        "label": label.strip() or target,
        "icon": icon.strip() or "⚡",
        "target": target,
        "key": key.strip(),
        "color": color,
    }
    shortcuts.append(new_item)
    save_dashboard_shortcuts(shortcuts)
    return new_item


def update_dashboard_shortcut(shortcut_id: str, label: str, target: str, icon: str = "⚡", key: str = "", color: str = "#3b82f6") -> Optional[Dict]:
    shortcuts = get_dashboard_shortcuts()
    updated = None
    for sc in shortcuts:
        if sc.get("id") == shortcut_id:
            sc["label"] = label.strip() or target
            sc["target"] = target
            sc["icon"] = icon.strip() or "⚡"
            sc["key"] = key.strip()
            sc["color"] = color
            updated = sc
            break
    if updated is not None:
        save_dashboard_shortcuts(shortcuts)
    return updated


DEFAULT_FIRM_PROFILE = {
    "firm_name": "DS_APP Enterprises",
    "address": "",
    "phone": "",
    "gstin": "",
    "dl_number": "",
    "state": "",
}


def get_firm_profile() -> Dict[str, str]:
    row = fetch_one("SELECT value FROM app_settings WHERE key = 'firm_profile'")
    if row and row.get("value"):
        try:
            data = json.loads(row["value"])
            if isinstance(data, dict):
                merged = dict(DEFAULT_FIRM_PROFILE)
                merged.update(data)
                return merged
        except Exception:
            pass
    return dict(DEFAULT_FIRM_PROFILE)


def save_firm_profile(profile: Dict[str, str]) -> None:
    payload = json.dumps({k: str(profile.get(k, "")).strip() for k in DEFAULT_FIRM_PROFILE})
    execute_query(
        "INSERT INTO app_settings (key, value) VALUES ('firm_profile', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (payload,),
    )


def get_schedule_h_register(start_date: str, end_date: str) -> List[Dict]:
    """Return Schedule H / H1 / Rx drug sales register for statutory compliance."""
    return fetch_all("""
        SELECT b.id AS bill_id, COALESCE(b.invoice_number, 'INV-' || b.id) AS invoice_number,
               b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS customer_name,
               COALESCE(c.phone, '-') AS customer_phone,
               p.name AS product_name, COALESCE(bi.batch_number, p.batch_number, '-') AS batch_number,
               COALESCE(p.schedule_type, 'Rx') AS schedule_type,
               bi.quantity
        FROM bill_items bi
        JOIN bills b ON b.id = bi.bill_id
        JOIN products p ON p.id = bi.product_id
        LEFT JOIN customers c ON c.id = b.customer_id
        WHERE (COALESCE(p.prescription_required, 0) = 1 OR COALESCE(p.schedule_type, 'Normal') IN ('H', 'H1', 'X'))
          AND date(b.bill_date) BETWEEN ? AND ?
        ORDER BY b.bill_date DESC, b.id DESC
    """, (start_date, end_date))


def delete_dashboard_shortcut(shortcut_id: str) -> bool:
    shortcuts = get_dashboard_shortcuts()
    filtered = [s for s in shortcuts if s.get("id") != shortcut_id]
    if len(filtered) == len(shortcuts):
        return False
    save_dashboard_shortcuts(filtered)
    return True


DEFAULT_SIDEBAR_LABELS_RETAIL = {
    "dashboard": "🏠 Dashboard",
    "products": "📦 Products",
    "sales": "💰 Sales",
    "inventory": "📋 Inventory",
    "reports": "📊 Reports",
    "expenses": "🧾 Expenses",
    "ledger_returns": "📒 Ledger & Returns",
    "customers": "👥 Customers",
    "suppliers": "🏢 Suppliers",
    "purchases": "🛒 Purchases",
    "payments": "💳 Payments",
    "settings": "⚙️ Settings",
}

DEFAULT_SIDEBAR_LABELS_WHOLESALE = {
    **DEFAULT_SIDEBAR_LABELS_RETAIL,
    "sales": "💰 Wholesale Billing",
    "customers": "🤝 Buyer (Customers)",
    "suppliers": "🚛 Seller (Suppliers)",
}


def get_sidebar_menu_labels(is_wholesale: bool = False) -> Dict[str, str]:
    """Return sidebar menu display labels, merging user overrides from app_settings."""
    defaults = dict(DEFAULT_SIDEBAR_LABELS_WHOLESALE if is_wholesale else DEFAULT_SIDEBAR_LABELS_RETAIL)
    row = fetch_one("SELECT value FROM app_settings WHERE key = 'sidebar_menu_labels'")
    if row and row.get("value"):
        try:
            data = json.loads(row["value"])
            if isinstance(data, dict):
                for k, v in data.items():
                    if k in defaults and isinstance(v, str) and v.strip():
                        defaults[k] = v.strip()
        except Exception:
            pass
    return defaults


def save_sidebar_menu_labels(labels: Dict[str, str]) -> None:
    """Persist custom sidebar menu labels to app_settings."""
    cleaned = {
        k: str(v).strip()
        for k, v in labels.items()
        if k in DEFAULT_SIDEBAR_LABELS_RETAIL and str(v).strip()
    }
    payload = json.dumps(cleaned)
    execute_query(
        "INSERT INTO app_settings (key, value) VALUES ('sidebar_menu_labels', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (payload,),
    )


def reset_sidebar_menu_labels() -> None:
    """Remove custom sidebar menu labels so defaults are restored."""
    execute_query("DELETE FROM app_settings WHERE key = 'sidebar_menu_labels'")

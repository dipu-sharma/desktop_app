from datetime import datetime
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
    """GSTR-1: Outward GST supplies (excludes ESTIMATE bills). Splits B2B vs B2C and HSN summary."""
    rows = fetch_all("""
        SELECT b.id, COALESCE(b.invoice_number, 'INV-' || b.id) AS invoice_number,
               b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS customer_name,
               COALESCE(c.gst_number, '') AS gst_number,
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

    return {
        "summary": {
            "total_invoices": len(rows),
            "b2b_count": len(b2b),
            "b2c_count": len(b2c),
            "taxable_value": taxable,
            "total_tax": total_tax,
            "cgst": round(total_tax / 2.0, 2),
            "sgst": round(total_tax / 2.0, 2),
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

    return {
        "summary": {
            "total_invoices": len(rows),
            "taxable_value": taxable,
            "total_itc": total_itc,
            "cgst": round(total_itc / 2.0, 2),
            "sgst": round(total_itc / 2.0, 2),
            "invoice_value": invoice_val,
        },
        "rows": rows,
    }


def get_gstr3b_summary(start_date: str, end_date: str) -> Dict:
    """GSTR-3B: Net GST Payable = Output Tax (GSTR-1) - Input Tax Credit (GSTR-2)."""
    g1 = get_gstr1_report(start_date, end_date)["summary"]
    g2 = get_gstr2_report(start_date, end_date)["summary"]
    output_tax = g1["total_tax"]
    input_itc = g2["total_itc"]
    net_payable = round(max(0.0, output_tax - input_itc), 2)
    itc_carry_forward = round(max(0.0, input_itc - output_tax), 2)
    return {
        "outward_taxable": g1["taxable_value"],
        "output_tax": output_tax,
        "output_cgst": g1["cgst"],
        "output_sgst": g1["sgst"],
        "inward_taxable": g2["taxable_value"],
        "input_itc": input_itc,
        "input_cgst": g2["cgst"],
        "input_sgst": g2["sgst"],
        "net_gst_payable": net_payable,
        "net_cgst_payable": round(net_payable / 2.0, 2),
        "net_sgst_payable": round(net_payable / 2.0, 2),
        "itc_carry_forward": itc_carry_forward,
    }

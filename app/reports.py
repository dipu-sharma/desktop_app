import csv
import tkinter.filedialog
import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from customtkinter import CTkFont
from datetime import datetime, timedelta
from utils import fetch_all, fetch_one, center_toplevel_window, format_currency, get_profit_loss_summary, get_gstr1_report, get_gstr2_report, get_gstr3b_summary, export_gstr1_json, get_schedule_h_register
from app.custome_widget.tree_view import CTKTreeview
import traceback

class ReportsWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        
        # Styling
        self.accent_color = "#3b82f6"
        self.text_main = "#1e293b"
        self.text_muted = "#64748b"
        self.card_bg = "#ffffff"
        self.border_color = "#e2e8f0"

        self.setup_ui()

    def setup_ui(self):
        # Header with Tabs
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(20, 10))
        
        ctk.CTkLabel(header, text="📊 Analytics & Reports", font=ctk.CTkFont(size=20, weight="bold"), text_color=self.text_main).pack(side="left")

        # Tab Navigation
        tab_nav = ctk.CTkFrame(self.master, fg_color="transparent")
        tab_nav.pack(fill="x", padx=25, pady=5)
        
        self.tab_btns = {}
        for tab in ["Sales Report", "Purchase Report", "Inventory Status", "Profit & Loss", "GSTR Reports", "Schedule H/H1"]:
            btn = ctk.CTkButton(
                tab_nav, text=tab, width=150, height=38, corner_radius=10,
                fg_color="transparent", text_color=self.text_muted, hover_color="#f1f5f9",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda t=tab: self.switch_tab(t)
            )
            btn.pack(side="left", padx=(0, 8))
            self.tab_btns[tab] = btn

        # Date Filter Row
        filter_card = ctk.CTkFrame(self.master, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        filter_card.pack(fill="x", padx=25, pady=10)
        
        inner_filter = ctk.CTkFrame(filter_card, fg_color="transparent")
        inner_filter.pack(padx=20, pady=15)

        ctk.CTkLabel(inner_filter, text="Range:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
        self.start_date = ctk.CTkEntry(inner_filter, width=120, height=32); self.start_date.pack(side="left", padx=5)
        self.start_date.insert(0, (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
        
        ctk.CTkLabel(inner_filter, text="to").pack(side="left", padx=5)
        self.end_date = ctk.CTkEntry(inner_filter, width=120, height=32); self.end_date.pack(side="left", padx=5)
        self.end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))

        ctk.CTkButton(inner_filter, text="🔄 Generate", width=100, fg_color=self.accent_color, command=self.refresh_report).pack(side="left", padx=20)
        ctk.CTkButton(inner_filter, text="📥 Export CSV", width=110, fg_color="#f8fafc", text_color=self.text_main, border_width=1, border_color=self.border_color, command=self.export_current_csv).pack(side="right")
        ctk.CTkButton(inner_filter, text="📄 Export GSTR-1 JSON", width=145, fg_color="#eff6ff", text_color="#2563eb", border_width=1, border_color="#bfdbfe", command=self.export_gstr1_json_file).pack(side="right", padx=(0, 8))

        # Main Report Content
        self.content_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)

        self.current_tab = "Sales Report"
        self.switch_tab("Sales Report")

    def switch_tab(self, tab_name):
        self.current_tab = tab_name
        for widget in self.content_frame.winfo_children(): widget.destroy()
        for name, btn in self.tab_btns.items():
            if name == tab_name: btn.configure(fg_color=self.card_bg, text_color=self.accent_color, border_width=1, border_color=self.border_color)
            else: btn.configure(fg_color="transparent", text_color=self.text_muted, border_width=0)
        
        self.refresh_report()

    def refresh_report(self):
        # Clear content sub-widgets
        for widget in self.content_frame.winfo_children(): widget.destroy()
        
        if self.current_tab == "Sales Report": self.load_sales_report()
        elif self.current_tab == "Purchase Report": self.load_purchase_report()
        elif self.current_tab == "Profit & Loss": self.load_profit_loss_report()
        elif self.current_tab == "GSTR Reports": self.load_gstr_report()
        elif self.current_tab == "Schedule H/H1": self.load_schedule_h_report()
        else: self.load_inventory_report()

    def _create_stat_card(self, parent, title, value, color):
        card = ctk.CTkFrame(parent, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        ctk.CTkLabel(card, text=title, text_color=self.text_muted, font=ctk.CTkFont(size=12)).pack(pady=(15, 0))
        ctk.CTkLabel(card, text=value, text_color=color, font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(0, 15))
        return card

    def load_sales_report(self):
        stats_row = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        stats_row.pack(fill="x", padx=25, pady=10)
        stats_row.grid_columnconfigure((0,1,2,3), weight=1)

        # Logic to fetch real stats
        sd = self.start_date.get(); ed = self.end_date.get()
        res = fetch_one("SELECT COALESCE(SUM(total_amount), 0) as total, COALESCE(SUM(tax_amount), 0) as tax_total, COUNT(*) as count FROM bills WHERE date(bill_date) BETWEEN ? AND ?", (sd, ed))
        total_amt = res['total'] or 0
        tax_total = res['tax_total'] or 0
        bill_count = res['count'] or 0

        self._create_stat_card(stats_row, "Total Sales", format_currency(total_amt), self.accent_color).grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        self._create_stat_card(stats_row, "Invoices", str(bill_count), "#10b981").grid(row=0, column=1, padx=10, sticky="nsew")
        self._create_stat_card(stats_row, "Avg Ticket", format_currency(total_amt/bill_count if bill_count > 0 else 0), "#f59e0b").grid(row=0, column=2, padx=10, sticky="nsew")
        self._create_stat_card(stats_row, "Tax Coll.", format_currency(tax_total), self.text_muted).grid(row=0, column=3, padx=(10, 0), sticky="nsew")

        # Detailed Table
        table_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)
        
        cols = ("id", "date", "customer", "amount", "status")
        tree = CTKTreeview(table_card, columns=cols, height=15)
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        rows = fetch_all("SELECT b.id, b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS name, b.total_amount, b.payment_status FROM bills b LEFT JOIN customers c ON b.customer_id = c.id WHERE date(b.bill_date) BETWEEN ? AND ? ORDER BY b.id DESC", (sd, ed))
        for r in rows:
            tree.insert("", "end", values=(r['id'], r['bill_date'], r['name'], format_currency(r['total_amount']), r['payment_status'].upper()))
        tree.refresh_view()

    def load_purchase_report(self):
        # Placeholder for Purchase Report
        sd = self.start_date.get(); ed = self.end_date.get()
        res = fetch_one("SELECT SUM(total_amount) as total FROM purchases WHERE date(purchase_date) BETWEEN ? AND ?", (sd, ed))
        
        summary = ctk.CTkLabel(self.content_frame, text=f"Total Purchases: {format_currency(res['total'] or 0)}", font=ctk.CTkFont(size=18, weight="bold"))
        summary.pack(pady=20)
        
        table_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)
        
        tree = CTKTreeview(table_card, columns=("id", "date", "supplier", "amount"), height=15)
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        rows = fetch_all("SELECT p.id, p.purchase_date, s.name, p.total_amount FROM purchases p JOIN suppliers s ON p.supplier_id = s.id WHERE date(p.purchase_date) BETWEEN ? AND ? ORDER BY p.id DESC", (sd, ed))
        for r in rows: tree.insert("", "end", values=(r['id'], r['purchase_date'], r['name'], format_currency(r['total_amount'])))
        tree.refresh_view()

    def load_inventory_report(self):
        # Placeholder for Stock Report
        table_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)
        
        tree = CTKTreeview(table_card, columns=("id", "product", "current_stock", "value"), height=15)
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        rows = fetch_all("SELECT p.id, p.name, i.current_stock, (i.current_stock * p.product_price) as val FROM products p JOIN inventory i ON p.id = i.product_id ORDER BY i.current_stock ASC")
        for r in rows: tree.insert("", "end", values=(r['id'], r['name'], r['current_stock'], format_currency(r['val'])))
        tree.refresh_view()

    def load_profit_loss_report(self):
        sd = self.start_date.get(); ed = self.end_date.get()
        pl = get_profit_loss_summary(sd, ed)

        stats_row = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        stats_row.pack(fill="x", padx=25, pady=10)
        stats_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        net_color = "#10b981" if pl["net_profit"] >= 0 else "#ef4444"
        self._create_stat_card(stats_row, "Gross Sales", format_currency(pl["total_sales"]), self.accent_color).grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        self._create_stat_card(stats_row, "Purchases (COGS)", format_currency(pl["total_purchases"]), "#f59e0b").grid(row=0, column=1, padx=10, sticky="nsew")
        self._create_stat_card(stats_row, "Operating Expenses", format_currency(pl["total_expenses"]), "#ef4444").grid(row=0, column=2, padx=10, sticky="nsew")
        self._create_stat_card(stats_row, "Net Profit / Loss", format_currency(pl["net_profit"]), net_color).grid(row=0, column=3, padx=(10, 0), sticky="nsew")

        table_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)
        tree = CTKTreeview(table_card, columns=("metric", "amount"), column_widths={"metric": 350, "amount": 200}, height=12)
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        for label, val in [
            ("Total Sales Revenue", pl["total_sales"]),
            ("Tax Collected (GST)", pl["total_tax"]),
            ("Discounts Granted", pl["total_discounts"]),
            ("Total Purchases", pl["total_purchases"]),
            ("Operating Expenses", pl["total_expenses"]),
            ("Net Profit / Loss", pl["net_profit"]),
        ]:
            tree.insert("", "end", values=(label, format_currency(val)))
        tree.refresh_view()

    def load_gstr_report(self):
        sd = self.start_date.get(); ed = self.end_date.get()
        sub_nav = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        sub_nav.pack(fill="x", padx=25, pady=(5, 5))

        gstr_var = ctk.StringVar(value=getattr(self, "current_gstr_tab", "GSTR-1 (Sales)"))
        seg = ctk.CTkSegmentedButton(
            sub_nav,
            values=["GSTR-1 (Sales)", "GSTR-2 (Purchases / ITC)", "GSTR-3B (Net Summary)"],
            variable=gstr_var,
            command=lambda v: self._render_gstr_subtab(v, gstr_body, sd, ed),
        )
        seg.pack(side="left")

        gstr_body = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        gstr_body.pack(fill="both", expand=True)
        self._render_gstr_subtab(gstr_var.get(), gstr_body, sd, ed)

    def _render_gstr_subtab(self, sub_name, parent, sd, ed):
        self.current_gstr_tab = sub_name
        for w in parent.winfo_children():
            w.destroy()

        stats_row = ctk.CTkFrame(parent, fg_color="transparent")
        stats_row.pack(fill="x", padx=25, pady=10)
        stats_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        table_card = ctk.CTkFrame(parent, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)

        if sub_name == "GSTR-1 (Sales)":
            rep = get_gstr1_report(sd, ed)
            s = rep["summary"]
            self._create_stat_card(stats_row, "GST Invoices", f"{s['total_invoices']} (B2B: {s['b2b_count']})", self.accent_color).grid(row=0, column=0, padx=(0, 10), sticky="nsew")
            self._create_stat_card(stats_row, "Taxable Value", format_currency(s["taxable_value"]), "#10b981").grid(row=0, column=1, padx=10, sticky="nsew")
            self._create_stat_card(stats_row, "CGST + SGST", f"{format_currency(s['cgst'])} + {format_currency(s['sgst'])}", "#f59e0b").grid(row=0, column=2, padx=10, sticky="nsew")
            self._create_stat_card(stats_row, "Total Output GST", format_currency(s["total_tax"]), "#ef4444").grid(row=0, column=3, padx=(10, 0), sticky="nsew")

            tree = CTKTreeview(table_card, columns=("invoice", "date", "customer", "gstin", "taxable", "gst", "total"), height=14)
            tree.pack(fill="both", expand=True, padx=20, pady=20)
            for r in rep["rows"]:
                tree.insert("", "end", values=(
                    r["invoice_number"], r["bill_date"], r["customer_name"],
                    r["gst_number"] or "B2C", format_currency(r["taxable_value"]),
                    format_currency(r["tax_amount"]), format_currency(r["total_amount"])
                ))
            tree.refresh_view()

        elif sub_name == "GSTR-2 (Purchases / ITC)":
            rep = get_gstr2_report(sd, ed)
            s = rep["summary"]
            self._create_stat_card(stats_row, "Purchase Invoices", str(s["total_invoices"]), self.accent_color).grid(row=0, column=0, padx=(0, 10), sticky="nsew")
            self._create_stat_card(stats_row, "Taxable Value", format_currency(s["taxable_value"]), "#10b981").grid(row=0, column=1, padx=10, sticky="nsew")
            self._create_stat_card(stats_row, "CGST + SGST ITC", f"{format_currency(s['cgst'])} + {format_currency(s['sgst'])}", "#f59e0b").grid(row=0, column=2, padx=10, sticky="nsew")
            self._create_stat_card(stats_row, "Total Input ITC", format_currency(s["total_itc"]), "#10b981").grid(row=0, column=3, padx=(10, 0), sticky="nsew")

            tree = CTKTreeview(table_card, columns=("invoice", "date", "supplier", "gstin", "taxable", "itc", "total"), height=14)
            tree.pack(fill="both", expand=True, padx=20, pady=20)
            for r in rep["rows"]:
                tree.insert("", "end", values=(
                    r["invoice_number"], r["purchase_date"], r["supplier_name"],
                    r["gst_number"] or "-", format_currency(r["taxable_value"]),
                    format_currency(r["tax_amount"]), format_currency(r["total_amount"])
                ))
            tree.refresh_view()

        else:
            g3 = get_gstr3b_summary(sd, ed)
            self._create_stat_card(stats_row, "Output GST (Sales)", format_currency(g3["output_tax"]), "#ef4444").grid(row=0, column=0, padx=(0, 10), sticky="nsew")
            self._create_stat_card(stats_row, "Input ITC (Purchases)", format_currency(g3["input_itc"]), "#10b981").grid(row=0, column=1, padx=10, sticky="nsew")
            self._create_stat_card(stats_row, "Net GST Payable", format_currency(g3["net_gst_payable"]), self.accent_color).grid(row=0, column=2, padx=10, sticky="nsew")
            self._create_stat_card(stats_row, "ITC Carry Forward", format_currency(g3["itc_carry_forward"]), "#f59e0b").grid(row=0, column=3, padx=(10, 0), sticky="nsew")

            tree = CTKTreeview(table_card, columns=("component", "cgst", "sgst", "total"), column_widths={"component": 280, "cgst": 150, "sgst": 150, "total": 150}, height=12)
            tree.pack(fill="both", expand=True, padx=20, pady=20)
            for name, cgst, sgst, tot in [
                ("Outward Supplies Tax (GSTR-1)", g3["output_cgst"], g3["output_sgst"], g3["output_tax"]),
                ("Outward IGST (Inter-State)", 0.0, 0.0, g3.get("output_igst", 0.0)),
                ("Eligible Input Tax Credit (GSTR-2)", g3["input_cgst"], g3["input_sgst"], g3["input_itc"]),
                ("Input IGST Credit", 0.0, 0.0, g3.get("input_igst", 0.0)),
                ("Net GST Payable", g3["net_cgst_payable"], g3["net_sgst_payable"], g3["net_gst_payable"]),
                ("Net IGST Payable", 0.0, 0.0, g3.get("net_igst_payable", 0.0)),
                ("Excess ITC Carried Forward", 0.0, 0.0, g3["itc_carry_forward"]),
            ]:
                tree.insert("", "end", values=(name, format_currency(cgst), format_currency(sgst), format_currency(tot)))
            tree.refresh_view()

    def load_schedule_h_report(self):
        sd = self.start_date.get(); ed = self.end_date.get()
        rows = get_schedule_h_register(sd, ed)
        table_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)
        tree = CTKTreeview(table_card, columns=("invoice", "date", "patient", "phone", "product", "batch", "schedule", "qty"), height=16)
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        for r in rows:
            tree.insert("", "end", values=(
                r["invoice_number"], r["bill_date"], r["customer_name"], r["customer_phone"],
                r["product_name"], r["batch_number"], r["schedule_type"], r["quantity"]
            ))
        tree.refresh_view()

    def export_current_csv(self):
        path = tkinter.filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        sd = self.start_date.get(); ed = self.end_date.get()
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if self.current_tab == "Sales Report":
                w.writerow(["Bill ID", "Date", "Customer", "Amount", "Status"])
                for r in fetch_all("SELECT b.id, b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS name, b.total_amount, b.payment_status FROM bills b LEFT JOIN customers c ON b.customer_id = c.id WHERE date(b.bill_date) BETWEEN ? AND ? ORDER BY b.id DESC", (sd, ed)):
                    w.writerow([r["id"], r["bill_date"], r["name"], r["total_amount"], r["payment_status"]])
            elif self.current_tab == "Purchase Report":
                w.writerow(["Purchase ID", "Date", "Supplier", "Amount"])
                for r in fetch_all("SELECT p.id, p.purchase_date, s.name, p.total_amount FROM purchases p JOIN suppliers s ON p.supplier_id = s.id WHERE date(p.purchase_date) BETWEEN ? AND ? ORDER BY p.id DESC", (sd, ed)):
                    w.writerow([r["id"], r["purchase_date"], r["name"], r["total_amount"]])
            elif self.current_tab == "Profit & Loss":
                pl = get_profit_loss_summary(sd, ed)
                w.writerow(["Metric", "Amount"])
                for k, v in pl.items():
                    w.writerow([k, v])
            elif self.current_tab == "GSTR Reports":
                sub = getattr(self, "current_gstr_tab", "GSTR-1 (Sales)")
                if sub == "GSTR-1 (Sales)":
                    rep = get_gstr1_report(sd, ed)
                    w.writerow(["Invoice No", "Date", "Customer", "GSTIN", "Taxable Value", "Tax Amount", "Total"])
                    for r in rep["rows"]:
                        w.writerow([r["invoice_number"], r["bill_date"], r["customer_name"], r["gst_number"] or "B2C", r["taxable_value"], r["tax_amount"], r["total_amount"]])
                elif sub == "GSTR-2 (Purchases / ITC)":
                    rep = get_gstr2_report(sd, ed)
                    w.writerow(["Invoice No", "Date", "Supplier", "GSTIN", "Taxable Value", "ITC Amount", "Total"])
                    for r in rep["rows"]:
                        w.writerow([r["invoice_number"], r["purchase_date"], r["supplier_name"], r["gst_number"] or "-", r["taxable_value"], r["tax_amount"], r["total_amount"]])
                else:
                    g3 = get_gstr3b_summary(sd, ed)
                    w.writerow(["Metric", "Amount"])
                    for k, v in g3.items():
                        w.writerow([k, v])
            else:
                w.writerow(["Product ID", "Product", "Current Stock", "Stock Value"])
                for r in fetch_all("SELECT p.id, p.name, i.current_stock, (i.current_stock * p.product_price) as val FROM products p JOIN inventory i ON p.id = i.product_id ORDER BY i.current_stock ASC"):
                    w.writerow([r["id"], r["name"], r["current_stock"], r["val"]])
        CTkMessagebox(master=self.master, title="Exported", message=f"Report saved to {path}")

    def export_gstr1_json_file(self):
        import json
        path = tkinter.filedialog.asksaveasfilename(defaultextension=".json", initialfile="GSTR1.json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        sd = self.start_date.get(); ed = self.end_date.get()
        payload = export_gstr1_json(sd, ed)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        CTkMessagebox(master=self.master, title="GSTR-1 JSON", message=f"GSTR-1 JSON exported to {path}")

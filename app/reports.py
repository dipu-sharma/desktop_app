import customtkinter as ctk
from customtkinter import CTkFont
from datetime import datetime, timedelta
from utils import fetch_all, fetch_one, center_toplevel_window, format_currency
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
        for tab in ["Sales Report", "Purchase Report", "Inventory Status"]:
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
        ctk.CTkButton(inner_filter, text="📥 Export PDF", width=100, fg_color="#f8fafc", text_color=self.text_main, border_width=1, border_color=self.border_color).pack(side="right")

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
        res = fetch_one("SELECT SUM(total_amount) as total, COUNT(*) as count FROM bills WHERE date(bill_date) BETWEEN ? AND ?", (sd, ed))
        total_amt = res['total'] or 0
        bill_count = res['count'] or 0

        self._create_stat_card(stats_row, "Total Sales", format_currency(total_amt), self.accent_color).grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        self._create_stat_card(stats_row, "Invoices", str(bill_count), "#10b981").grid(row=0, column=1, padx=10, sticky="nsew")
        self._create_stat_card(stats_row, "Avg Ticket", format_currency(total_amt/bill_count if bill_count > 0 else 0), "#f59e0b").grid(row=0, column=2, padx=10, sticky="nsew")
        self._create_stat_card(stats_row, "Tax Coll.", format_currency(total_amt * 0.1), self.text_muted).grid(row=0, column=3, padx=(10, 0), sticky="nsew")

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

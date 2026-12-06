import customtkinter as ctk
import tkinter.filedialog
from CTkMessagebox import CTkMessagebox
from customtkinter import CTkFont
import csv
import traceback

from utils import fetch_all, execute_query, center_toplevel_window, format_currency, sync_all_inventory, show_auto_closing_messagebox, adjust_stock, get_stock_alerts, get_stock_movements
from app.custome_widget.tree_view import CTKTreeview

class InventoryWindow:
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
        self.load_inventory()

    def setup_ui(self):
        # Header
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(20, 10))
        
        ctk.CTkLabel(header, text="📦 Real-time Inventory", font=ctk.CTkFont(size=20, weight="bold"), text_color=self.text_main).pack(side="left")

        ctk.CTkButton(
            header, text="🔄 Refresh & Sync", width=120, height=35, corner_radius=8,
            fg_color="#10b981", hover_color="#059669", font=ctk.CTkFont(size=12, weight="bold"),
            command=self.sync_inventory
        ).pack(side="right")

        ctk.CTkButton(
            header, text="📜 Stock Ledger", width=130, height=35, corner_radius=8,
            fg_color="#eff6ff", text_color="#2563eb", hover_color="#dbeafe", font=ctk.CTkFont(size=12, weight="bold"),
            command=self.open_stock_ledger
        ).pack(side="right", padx=(0, 8))

        # Alert summary badges
        alerts = get_stock_alerts()
        alert_bar = ctk.CTkFrame(self.master, fg_color="transparent")
        alert_bar.pack(fill="x", padx=25, pady=(0, 4))
        for label, cnt, bg, fg in [
            ("Low Stock", alerts["low_stock"], "#fffbeb", "#b45309"),
            ("Out of Stock", alerts["out_of_stock"], "#fef2f2", "#dc2626"),
            ("Expiring ≤ 30d", alerts["expiring_soon"], "#eff6ff", "#2563eb"),
        ]:
            ctk.CTkLabel(
                alert_bar,
                text=f"{label}: {cnt}",
                fg_color=bg,
                text_color=fg,
                corner_radius=8,
                padx=12,
                pady=4,
                font=ctk.CTkFont(size=12, weight="bold"),
            ).pack(side="left", padx=(0, 10))

        # Top Controls Card
        controls = ctk.CTkFrame(self.master, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        controls.pack(fill="x", padx=25, pady=10)

        ctk.CTkLabel(controls, text="Search Inventory:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(20, 10), pady=15)
        self.search_entry = ctk.CTkEntry(controls, placeholder_text="Filter by name, category or batch...", width=300, height=35)
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<KeyRelease>", lambda e: self.filter_inventory())

        ctk.CTkButton(
            controls, text="📤 Export CSV", width=120, height=35, corner_radius=8,
            fg_color="#f8fafc", text_color=self.text_main, border_width=1, border_color=self.border_color,
            hover_color="#f1f5f9", font=ctk.CTkFont(size=12, weight="bold"),
            command=self.export_inventory
        ).pack(side="right", padx=20)

        # Table Card
        table_card = ctk.CTkFrame(self.master, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)

        cols = ("id", "name", "batch", "category", "current_stock", "min_stock", "status")
        col_widths = {"id": 70, "name": 200, "batch": 120, "category": 120, "current_stock": 90, "min_stock": 90, "status": 130}
        self.tree = CTKTreeview(table_card, columns=cols, column_widths=col_widths, height=20)
        self.tree.pack(fill="both", expand=True, padx=20, pady=20)

        # Bottom Actions
        actions = ctk.CTkFrame(self.master, fg_color="transparent")
        actions.pack(fill="x", padx=25, pady=(5, 25))

        ctk.CTkButton(
            actions, text="✏️ Update Stock Levels", width=180, height=40, corner_radius=8,
            fg_color=self.accent_color, hover_color="#2563eb", font=ctk.CTkFont(size=13, weight="bold"),
            command=self.update_stock_dialog
        ).pack(side="left")

    def load_inventory(self):
        try:
            # Sync missing inventory records first
            execute_query("""
                INSERT OR IGNORE INTO inventory (product_id, current_stock, minimum_stock)
                SELECT id, 0, 10 FROM products
            """)

            # Query products with their batch numbers and inventory stock
            query = """
                SELECT p.id, p.name, p.batch_number as batch, c.name as category, 
                       COALESCE(i.current_stock, 0) as current_stock, 
                       COALESCE(i.minimum_stock, 10) as min_stock
                FROM products p
                LEFT JOIN inventory i ON p.id = i.product_id
                LEFT JOIN categories c ON p.category = c.id
                ORDER BY p.name ASC
            """
            self.raw_data = fetch_all(query)
            self.display_data(self.raw_data)
        except Exception as e:
            traceback.print_exc()
            CTkMessagebox(master=self.master, title="Error", message=f"Failed to load inventory: {e}")

    def sync_inventory(self):
        if sync_all_inventory():
            self.load_inventory()
            show_auto_closing_messagebox(title="Success", message="Inventory recalculated from purchase and sales history.", master=self.master)

    def display_data(self, rows):
        self.tree._data = []
        for r in rows:
            stock = r['current_stock']
            min_s = r['min_stock']
            status = "✅ Healthy" if stock >= min_s else "⚠️ Low Stock"
            if stock <= 0: status = "❌ Out of Stock"
            
            self.tree.insert("", "end", values=(r['id'], r['name'], r.get('batch','-'), r.get('category','-'), stock, min_s, status))
        self.tree.refresh_view()

    def filter_inventory(self):
        term = self.search_entry.get().lower()
        filtered = [r for r in self.raw_data if term in r['name'].lower() or term in (r['category'] or "").lower() or term in (r.get('batch') or "").lower()]
        self.display_data(filtered)

    def update_stock_dialog(self):
        sel = self.tree.selection()
        if not sel:
            return CTkMessagebox(master=self.master, title="Wait", message="Please select a product from the list.")
        
        row_data = self.tree.item(sel[0], "values")
        p_id = row_data[0]
        p_name = row_data[1]

        dialog = ctk.CTkToplevel(self.master)
        dialog.title(f"Update Stock: {p_name}")
        center_toplevel_window(dialog, 400, 300)
        self.master.after(100, dialog.grab_set)

        ctk.CTkLabel(dialog, text=f"Product: {p_name}", font=ctk.CTkFont(weight="bold")).pack(pady=(30, 10))
        
        ctk.CTkLabel(dialog, text="Current Stock:").pack()
        stock_ent = ctk.CTkEntry(dialog, width=200)
        stock_ent.pack(pady=5)
        stock_ent.insert(0, str(row_data[4]))

        ctk.CTkLabel(dialog, text="Minimum (Alert) Stock:").pack()
        min_ent = ctk.CTkEntry(dialog, width=200)
        min_ent.pack(pady=5)
        min_ent.insert(0, str(row_data[5]))

        ctk.CTkLabel(dialog, text="Adjustment Reason:").pack()
        reason_ent = ctk.CTkEntry(dialog, width=200, placeholder_text="Manual Adjustment")
        reason_ent.pack(pady=5)

        def save():
            try:
                new_s = int(stock_ent.get())
                new_m = int(min_ent.get())
                reason = reason_ent.get().strip() or "Manual Adjustment"
                adjust_stock(p_id, new_s, new_m, reason)
                self.load_inventory()
                dialog.destroy()
                show_auto_closing_messagebox(title="Success", message="Stock levels updated.", master=self.master)
            except:
                CTkMessagebox(master=dialog, title="Error", message="Please enter valid numbers.")

        ctk.CTkButton(dialog, text="Save Changes", command=save, fg_color=self.accent_color).pack(pady=20)

    def open_stock_ledger(self):
        dialog = ctk.CTkToplevel(self.master)
        dialog.title("Stock Movement Ledger")
        center_toplevel_window(dialog, 820, 520)
        self.master.after(100, dialog.grab_set)

        cols = ("id", "date", "product", "type", "delta", "notes")
        widths = {"id": 50, "date": 150, "product": 180, "type": 110, "delta": 70, "notes": 180}
        tree = CTKTreeview(dialog, columns=cols, column_widths=widths)
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        for m in get_stock_movements(100):
            delta = m["quantity_delta"]
            delta_str = f"+{delta}" if delta > 0 else str(delta)
            tree.insert("", "end", values=(m["id"], m["created_at"], m["product_name"], m["movement_type"], delta_str, m.get("notes") or "-"))
        tree.refresh_view()

    def export_inventory(self):
        file_path = tkinter.filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files","*.csv")])
        if file_path:
            try:
                with open(file_path, "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "Name", "Batch", "Category", "Current Stock", "Minimum Stock"])
                    for r in self.raw_data:
                        writer.writerow([r['id'], r['name'], r.get('batch','-'), r.get('category','-'), r['current_stock'], r['min_stock']])
                show_auto_closing_messagebox(title="Success", message=f"Exported to {file_path}", master=self.master)
            except Exception as e:
                CTkMessagebox(master=self.master, title="Error", message=str(e))

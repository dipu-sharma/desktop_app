# app/products.py
import customtkinter as ctk
import tkinter.filedialog
from CTkMessagebox import CTkMessagebox
import csv
from datetime import datetime
import re
import traceback

from utils import execute_query, fetch_one, fetch_all, center_toplevel_window, show_auto_closing_messagebox
from app.custome_widget.tree_view import CTKTreeview

from ui_theme import Theme

class ProductsWindow:
    def __init__(self, master, app=None):
        self.master = master
        self.app = app
        
        # UI Setup
        self.setup_ui()
        self.load_products()

    def get_next_id(self) -> str:
        row = fetch_one("SELECT id FROM products WHERE id LIKE 'P%' ORDER BY CAST(SUBSTR(id,2) AS INTEGER) DESC LIMIT 1")
        last_id = row["id"] if row else None
        if not last_id: return "P001"
        try: num = int(last_id[1:]) + 1
        except Exception: num = 1
        return f"P{num:03d}"

    def setup_ui(self):
        # Header
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=35, pady=(30, 15))
        
        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(
            title_box, 
            text="📦 Product Inventory", 
            font=Theme.get_font(size=22, weight="bold"), 
            text_color=Theme.TEXT_MAIN
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box,
            text="Manage catalog pricing, batch numbers, expiry dates & stock thresholds",
            font=Theme.get_font(size=12),
            text_color=Theme.TEXT_MUTED
        ).pack(anchor="w")
        
        ctk.CTkButton(
            header, 
            text="➕ Add New Product", 
            width=180, 
            height=42, 
            corner_radius=10,
            fg_color=Theme.ACCENT, 
            hover_color="#2563eb", 
            font=Theme.get_font(size=14, weight="bold"),
            command=self.add_product_dialog
        ).pack(side="right")

        # Main Content Card
        self.card = ctk.CTkFrame(self.master, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER)
        self.card.pack(fill="both", expand=True, padx=35, pady=10)

        # Search Bar & Controls Row
        search_row = ctk.CTkFrame(self.card, fg_color="transparent")
        search_row.pack(fill="x", padx=25, pady=20)
        
        self.search_entry = ctk.CTkEntry(
            search_row, 
            placeholder_text="Search name, category, batch...", 
            width=400, 
            height=40,
            corner_radius=10,
            border_width=1,
            border_color=Theme.BORDER
        )
        self.search_entry.pack(side="left")
        self.search_entry.bind("<KeyRelease>", lambda e: self.search_products())

        ctk.CTkButton(
            search_row, text="📊 Columns", width=110, height=40, corner_radius=10,
            fg_color="#f8fafc", text_color=Theme.TEXT_MAIN, border_width=1, border_color=Theme.BORDER,
            font=Theme.get_font(weight="bold"),
            command=self.toggle_column_selector
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            search_row, text="📤 Export", width=110, height=40, corner_radius=10,
            fg_color="#f8fafc", text_color=Theme.TEXT_MAIN, border_width=1, border_color=Theme.BORDER,
            font=Theme.get_font(weight="bold"),
            command=self.export_csv
        ).pack(side="right")

        # Table
        self.columns = [
            "id", "name", "category", "manufacturer", "batch_number", "hsn_number", 
            "packaging", "product_mrp", "product_price", "product_unit_price", 
            "packing_size", "product_unit", "product_expiry", "prescription_required", "tax_id", "actions"
        ]
        self.visible_columns = ["id", "name", "category", "batch_number", "product_mrp", "product_expiry", "actions"]

        product_column_widths = {
            "id": 80, "name": 220, "category": 120, "batch_number": 120,
            "product_mrp": 100, "product_expiry": 120, "actions": 120
        }
        
        self.tree = CTKTreeview(self.card, columns=self.columns, column_widths=product_column_widths, action_callback=self.on_action)
        self.tree.set_visible_columns(self.visible_columns)
        self.tree.pack(fill="both", expand=True, padx=25, pady=(0, 25))


    def on_action(self, key, row):
        if key == "edit": self._open_form_with_id(row[0])
        elif key == "delete": self._delete_with_id(row[0], row[1])

    def _open_form_with_id(self, p_id):
        values = fetch_one("SELECT * FROM products WHERE id = ?", (p_id,))
        if values: self._create_form_dialog("Edit Product", values=values, save_callback=self._update_existing)

    def _delete_with_id(self, p_id, name):
        if CTkMessagebox(master=self.master, title="Confirm", message=f"Delete product {name} ({p_id})?", option_1="No", option_2="Yes").get() == "Yes":
            execute_query("DELETE FROM products WHERE id=?", (p_id,))
            execute_query("DELETE FROM inventory WHERE product_id=?", (p_id,))
            self.load_products()

    def toggle_column_selector(self):
        selector = ctk.CTkToplevel(self.master); selector.title("Columns"); center_toplevel_window(selector, 300, 500); self.master.after(100, selector.grab_set)
        scroll = ctk.CTkScrollableFrame(selector); scroll.pack(fill="both", expand=True, padx=10, pady=10)
        self.column_vars = {}
        for col in self.columns:
            if col == "actions": continue
            var = ctk.BooleanVar(value=col in self.visible_columns); self.column_vars[col] = var
            Theme.styled_checkbox(scroll, text=col.replace("_", " ").capitalize(), variable=var).pack(anchor="w", pady=5)
        def apply():
            self.visible_columns = [col for col, var in self.column_vars.items() if var.get()] + ["actions"]
            self.tree.set_visible_columns(self.visible_columns); selector.destroy()
        ctk.CTkButton(selector, text="✅ Apply", command=apply).pack(pady=10)

    def load_products(self, search_query=""):
        self.tree._data = []
        all_cols = "p.id, p.name, c.name as category, p.manufacturer, p.batch_number, p.hsn_number, p.packaging, p.product_mrp, p.product_price, p.product_unit_price, p.packing_size, u.name as product_unit, p.product_expiry, p.prescription_required, t.name as tax_id"
        query = f"SELECT {all_cols} FROM products p LEFT JOIN categories c ON p.category = c.id LEFT JOIN units u ON p.product_unit = u.id LEFT JOIN taxes t ON p.tax_id = t.id"
        
        if search_query:
            like = f"%{search_query}%"
            rows = fetch_all(query + " WHERE p.name LIKE ? OR c.name LIKE ? OR p.batch_number LIKE ? ORDER BY p.id ASC", (like, like, like))
        else:
            rows = fetch_all(query + " ORDER BY p.id ASC")

        for row in rows:
            display = [row.get(col, "") if col != "actions" else [("✏️", "edit"), ("🗑️", "delete")] for col in self.columns]
            self.tree.insert("", "end", values=display)
        self.tree.refresh_view()

    def search_products(self): self.load_products(self.search_entry.get().strip())

    def add_product_dialog(self): self._create_form_dialog("Add Product", save_callback=self._save_new)

    def _get_tax_options(self):
        taxes = fetch_all("SELECT id, name, rate FROM taxes ORDER BY name ASC")
        return [f"{t['name']} ({t['rate']:.2f}%)" for t in taxes] if taxes else ["No Tax"]

    def _get_category_options(self):
        cats = fetch_all("SELECT name FROM categories ORDER BY name ASC")
        return [c["name"] for c in cats] if cats else ["No Category"]

    def _get_unit_options(self):
        units = fetch_all("SELECT name FROM units ORDER BY name ASC")
        return [u["name"] for u in units] if units else ["No Unit"]

    def _get_tax_id_from_name(self, v):
        if v == "No Tax": return None
        match = re.match(r"^(.*) \(([\d.]+)%\)$", v)
        if match:
            db = fetch_one("SELECT id FROM taxes WHERE name = ? AND rate = ?", (match.group(1).strip(), float(match.group(2))))
            return db["id"] if db else None
        return None

    def _get_category_id_from_name(self, n):
        db = fetch_one("SELECT id FROM categories WHERE name = ?", (n,))
        return db["id"] if db else None

    def _get_unit_id_from_name(self, n):
        db = fetch_one("SELECT id FROM units WHERE name = ?", (n,))
        return db["id"] if db else None

    def _create_form_dialog(self, title, values=None, save_callback=None):
        dialog = ctk.CTkToplevel(self.master); dialog.title(title); center_toplevel_window(dialog, 550, 750); self.master.after(100, dialog.grab_set)
        
        container = ctk.CTkFrame(dialog, fg_color="transparent"); container.pack(fill="both", expand=True, padx=30, pady=30)
        frame = ctk.CTkScrollableFrame(container, fg_color="transparent"); frame.pack(fill="both", expand=True)

        fields = [
            ("id", "Product ID"), ("name", "Product Name"), ("category", "Category", "opt"), 
            ("manufacturer", "Manufacturer"), ("batch_number", "Batch No"), ("hsn_number", "HSN Code"),
            ("packaging", "Packaging"), ("product_mrp", "MRP"), ("product_price", "Sale Price"),
            ("product_unit_price", "Purchase Price"), ("packing_size", "Packing Size"), 
            ("product_unit", "Unit", "opt"), ("product_expiry", "Expiry (YYYY-MM-DD)"),
            ("prescription_required", "Rx Required", "check"), ("tax_id", "Tax Rate", "opt")
        ]

        ents = {}; vars = {}
        for i, info in enumerate(fields):
            key = info[0]; lbl = info[1]; type = info[2] if len(info) > 2 else "entry"
            ctk.CTkLabel(frame, text=lbl, font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(5, 2))
            if type == "entry":
                ents[key] = ctk.CTkEntry(frame, height=35); ents[key].pack(fill="x", pady=(0, 10))
                if values: ents[key].insert(0, values[key] or "")
                elif key == "id": ents[key].insert(0, self.get_next_id())
                if key == "id": ents[key].configure(state="disabled")
            elif type == "check":
                vars[key] = ctk.BooleanVar(value=bool(values[key]) if values else False)
                Theme.styled_checkbox(frame, text="Enable / Required", variable=vars[key]).pack(anchor="w", pady=(2, 10))
            elif type == "opt":
                opts = self._get_tax_options() if key == "tax_id" else (self._get_category_options() if key == "category" else self._get_unit_options())
                vars[key] = ctk.StringVar(value=opts[0])
                ctk.CTkOptionMenu(frame, variable=vars[key], values=opts, height=35).pack(fill="x", pady=(0, 10))

        def save():
            data = {k: e.get() for k, e in ents.items()}; data.update({k: v.get() for k, v in vars.items()})
            save_callback(data, dialog)

        ctk.CTkButton(container, text="💾 Save Product", height=45, fg_color="#10b981", command=save).pack(fill="x", pady=(20, 0))

    def _save_new(self, data, dialog):
        try:
            new_id = self.get_next_id()
            biz_type = getattr(self.app, 'current_business_type', None)
            
            execute_query("INSERT INTO products (id, name, category, manufacturer, batch_number, hsn_number, packaging, product_mrp, product_price, product_unit_price, packing_size, product_unit, product_expiry, prescription_required, tax_id, business_type) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", 
                (new_id, data["name"], self._get_category_id_from_name(data["category"]), data["manufacturer"], data["batch_number"], data["hsn_number"], data["packaging"], float(data["product_mrp"] or 0), float(data["product_price"] or 0), float(data["product_unit_price"] or 0), data["packing_size"], self._get_unit_id_from_name(data["product_unit"]), data["product_expiry"], 1 if data["prescription_required"] else 0, self._get_tax_id_from_name(data["tax_id"]), biz_type))
            
            execute_query("INSERT OR IGNORE INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, 0, 10)", (new_id,))
            
            self.load_products(); dialog.destroy(); 
            show_auto_closing_messagebox(master=self.master, title="Success", message="Product added!")
        except Exception as e: 
            traceback.print_exc()
            CTkMessagebox(master=self.master, title="Error", message=f"Database Error: {str(e)}")

    def _update_existing(self, data, dialog):
        try:
            execute_query("UPDATE products SET name=?, category=?, manufacturer=?, batch_number=?, hsn_number=?, packaging=?, product_mrp=?, product_price=?, product_unit_price=?, packing_size=?, product_unit=?, product_expiry=?, prescription_required=?, tax_id=? WHERE id=?", 
                (data["name"], self._get_category_id_from_name(data["category"]), data["manufacturer"], data["batch_number"], data["hsn_number"], data["packaging"], float(data["product_mrp"] or 0), float(data["product_price"] or 0), float(data["product_unit_price"] or 0), data["packing_size"], self._get_unit_id_from_name(data["product_unit"]), data["product_expiry"], 1 if data["prescription_required"] else 0, self._get_tax_id_from_name(data["tax_id"]), data["id"]))
            self.load_products(); dialog.destroy(); 
            show_auto_closing_messagebox(master=self.master, title="Success", message="Product updated!")
        except Exception as e: CTkMessagebox(master=self.master, title="Error", message=str(e))

    def export_csv(self):
        f = tkinter.filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if f:
            rows = fetch_all("SELECT * FROM products ORDER BY id ASC")
            with open(f, "w", newline="") as file:
                w = csv.writer(file); w.writerow(self.columns[:-1])
                for r in rows: w.writerow([r.get(c, "") for c in self.columns[:-1]])
            CTkMessagebox(master=self.master, title="Success", message="Exported successfully")

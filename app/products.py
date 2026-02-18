# app/products.py
import customtkinter as ctk
import tkinter.filedialog
from CTkMessagebox import CTkMessagebox
import csv
from datetime import datetime
import re
import traceback

from utils import execute_query, fetch_one, fetch_all, center_toplevel_window
from app.custome_widget.tree_view import CTKTreeview

class ProductsWindow:
    def __init__(self, master, app=None):
        self.master = master
        self.app = app
        self.master.title("Product Management")
        center_toplevel_window(self.master, 1000, 640)
        self.master.minsize(900, 560)
        ctk.set_appearance_mode("light")

        # UI
        self.setup_ui()

        # Data
        try:
            self.load_products()
        except Exception as e:
            traceback.print_exc()
            CTkMessagebox(
                master=self.master,
                title="DB Error",
                message=f"Failed to initialize products view:\n{e}",
                icon="cancel",
            )

    def get_next_id(self) -> str:
        row = fetch_one("SELECT id FROM products WHERE id LIKE 'P%' ORDER BY CAST(SUBSTR(id,2) AS INTEGER) DESC LIMIT 1")
        last_id = row["id"] if row else None
        if not last_id: return "P001"
        try: num = int(last_id[1:]) + 1
        except Exception: num = 1
        return f"P{num:03d}"

    def setup_ui(self):
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(header, text="📦 Product Management", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="Back To Main", command=self.master.destroy).pack(side="right")

        # Controls
        controls = ctk.CTkFrame(self.master, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=(0, 8))

        self.search_entry = ctk.CTkEntry(controls, width=200, placeholder_text="Name or Category")
        self.search_entry.pack(side="left", padx=6)
        ctk.CTkButton(controls, text="Search", command=self.search_products, width=80).pack(side="left", padx=4)
        ctk.CTkButton(controls, text="Add New", command=self.add_product_dialog, width=80).pack(side="right", padx=4)
        ctk.CTkButton(controls, text="Columns", command=self.toggle_column_selector, width=80).pack(side="right", padx=4)

        # Table container
        container = ctk.CTkFrame(self.master)
        container.pack(fill="both", expand=True, padx=12, pady=6)

        # Use clean internal keys for columns
        self.columns = [
            "id", "name", "category", "manufacturer", "batch_number", "hsn_number", 
            "packaging", "product_mrp", "product_price", "product_unit_price", 
            "packing_size", "product_unit", "product_expiry", "prescription_required", "tax_id"
        ]
        
        # Initial visible columns
        self.visible_columns = ["id", "name", "category", "product_mrp", "product_price", "product_expiry"]

        product_column_widths = {
            "id": 60, "name": 150, "category": 100, "product_mrp": 80, 
            "product_price": 80, "product_expiry": 100, "prescription_required": 80
        }
        
        self.tree = CTKTreeview(container, columns=self.columns, column_widths=product_column_widths)
        self.tree.set_visible_columns(self.visible_columns)
        self.tree.pack(fill="both", expand=True)

        btns = ctk.CTkFrame(self.master, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=8)
        ctk.CTkButton(btns, text="Edit Selected", command=self.edit_selected).pack(side="left", padx=4)
        ctk.CTkButton(btns, text="Delete Selected", command=self.delete_selected).pack(side="left", padx=4)

    def toggle_column_selector(self):
        selector = ctk.CTkToplevel(self.master)
        selector.title("Select Columns")
        selector.geometry("300x500")
        # Delay grab_set to ensure window is viewable
        self.master.after(100, selector.grab_set)

        scroll = ctk.CTkScrollableFrame(selector)
        scroll.pack(fill="both", expand=True, padx=10, pady=10)

        self.column_vars = {}
        for col in self.columns:
            var = ctk.BooleanVar(value=col in self.visible_columns)
            self.column_vars[col] = var
            cb = ctk.CTkCheckBox(scroll, text=col.replace("_", " ").capitalize(), variable=var)
            cb.pack(anchor="w", pady=5)

        def apply():
            self.visible_columns = [col for col, var in self.column_vars.items() if var.get()]
            self.tree.set_visible_columns(self.visible_columns)
            selector.destroy()

        ctk.CTkButton(selector, text="Apply", command=apply).pack(pady=10)

    def load_products(self, search_query=""):
        self.tree._data = []
        # Explicitly alias every column to match self.columns
        all_columns = (
            "p.id, p.name, c.name as category, p.manufacturer, p.batch_number, p.hsn_number, "
            "p.packaging, p.product_mrp, p.product_price, p.product_unit_price, p.packing_size, "
            "u.name as product_unit, p.product_expiry, p.prescription_required, t.name as tax_id"
        )
        query = f"SELECT {all_columns} FROM products p LEFT JOIN categories c ON p.category = c.id LEFT JOIN units u ON p.product_unit = u.id LEFT JOIN taxes t ON p.tax_id = t.id"
        
        if search_query:
            like = f"%{search_query}%"
            rows = fetch_all(query + " WHERE p.name LIKE ? OR c.name LIKE ? ORDER BY p.id ASC", (like, like))
        else:
            rows = fetch_all(query + " ORDER BY p.id ASC")

        for row in rows:
            # Row is a dict from execute_query. Map it to our internal columns list order.
            display = []
            for col in self.columns:
                display.append(row.get(col, ""))
            self.tree.insert("", "end", values=display)
        self.tree.refresh_view()

    def search_products(self):
        self.load_products(self.search_entry.get().strip())

    def add_product_dialog(self):
        self._create_form_dialog("Add Product", save_callback=self._save_new)

    def edit_selected(self):
        sel = self.tree.selection()
        if not sel: return
        product_id = self.tree.item(sel[0], "values")[0]
        values = fetch_one("SELECT * FROM products WHERE id = ?", (product_id,))
        if values: self._create_form_dialog("Edit Product", values=values, save_callback=self._update_existing)

    def _get_tax_options(self):
        taxes = fetch_all("SELECT id, name, rate FROM taxes ORDER BY name ASC")
        return [f"{t['name']} ({t['rate']:.2f}%)" for t in taxes] if taxes else ["No Tax"]

    def _get_category_options(self):
        cats = fetch_all("SELECT name FROM categories ORDER BY name ASC")
        return [c["name"] for c in cats] if cats else ["No Category"]

    def _get_unit_options(self):
        units = fetch_all("SELECT name FROM units ORDER BY name ASC")
        return [u["name"] for u in units] if units else ["No Unit"]

    def _get_tax_id_from_name(self, tax_name_with_rate):
        if tax_name_with_rate == "No Tax": return None
        match = re.match(r"^(.*) \(([\d.]+)%\)$", tax_name_with_rate)
        if match:
            tax_db = fetch_one("SELECT id FROM taxes WHERE name = ? AND rate = ?", (match.group(1).strip(), float(match.group(2))))
            return tax_db["id"] if tax_db else None
        return None

    def _get_category_id_from_name(self, name):
        db = fetch_one("SELECT id FROM categories WHERE name = ?", (name,))
        return db["id"] if db else None

    def _get_unit_id_from_name(self, name):
        db = fetch_one("SELECT id FROM units WHERE name = ?", (name,))
        return db["id"] if db else None

    def _create_form_dialog(self, title, values=None, save_callback=None):
        dialog = ctk.CTkToplevel(self.master)
        dialog.title(title)
        dialog.geometry("550x700")
        self.master.after(100, dialog.grab_set)

        frame = ctk.CTkScrollableFrame(dialog)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        labels_info = [
            ("id", "ID"), ("name", "Name"), ("category", "Category", "option"), 
            ("manufacturer", "Manufacturer"), ("batch_number", "Batch"), ("hsn_number", "HSN"),
            ("packaging", "Packaging"), ("product_mrp", "MRP"), ("product_price", "Price"),
            ("product_unit_price", "Unit Price"), ("packing_size", "Size"), 
            ("product_unit", "Unit", "option"), ("product_expiry", "Expiry (YYYY-MM-DD)"),
            ("prescription_required", "Prescription", "check"), ("tax_id", "Tax", "option")
        ]

        entries = {}; vars = {}
        for i, info in enumerate(labels_info):
            key = info[0]; label = info[1]; type = info[2] if len(info) > 2 else "entry"
            ctk.CTkLabel(frame, text=label).grid(row=i, column=0, sticky="w", pady=5)
            if type == "entry":
                entries[key] = ctk.CTkEntry(frame, width=300)
                entries[key].grid(row=i, column=1, padx=10, pady=5)
                if values: entries[key].insert(0, values[key] or "")
                if key == "id": entries[key].configure(state="disabled")
                elif not values and key == "id": entries[key].insert(0, self.get_next_id())
            elif type == "check":
                vars[key] = ctk.BooleanVar(value=bool(values[key]) if values else False)
                ctk.CTkCheckBox(frame, text="", variable=vars[key]).grid(row=i, column=1, sticky="w", padx=10)
            elif type == "option":
                opts = self._get_tax_options() if key == "tax_id" else (self._get_category_options() if key == "category" else self._get_unit_options())
                vars[key] = ctk.StringVar(value=opts[0])
                ctk.CTkOptionMenu(frame, variable=vars[key], values=opts).grid(row=i, column=1, padx=10, pady=5)

        def save():
            data = {k: e.get() for k, e in entries.items()}
            data.update({k: v.get() for k, v in vars.items()})
            save_callback(data, dialog)

        ctk.CTkButton(dialog, text="Save", command=save).pack(pady=10)

    def _save_new(self, data, dialog):
        try:
            execute_query("INSERT INTO products (id, name, category, manufacturer, batch_number, hsn_number, packaging, product_mrp, product_price, product_unit_price, packing_size, product_unit, product_expiry, prescription_required, tax_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", 
                (self.get_next_id(), data["name"], self._get_category_id_from_name(data["category"]), data["manufacturer"], data["batch_number"], data["hsn_number"], data["packaging"], float(data["product_mrp"]), float(data["product_price"]), float(data["product_unit_price"]), data["packing_size"], self._get_unit_id_from_name(data["product_unit"]), data["product_expiry"], 1 if data["prescription_required"] else 0, self._get_tax_id_from_name(data["tax_id"])))
            
            # Initialize inventory for the new product
            execute_query("INSERT OR IGNORE INTO inventory (product_id, current_stock, minimum_stock) VALUES (?, 0, 10)", (data["id"],))
            
            self.load_products(); dialog.destroy()
            CTkMessagebox(master=self.master, title="Success", message="Product saved!")
        except Exception as e: CTkMessagebox(master=self.master, title="Error", message=str(e), icon="cancel")

    def _update_existing(self, data, dialog):
        try:
            execute_query("UPDATE products SET name=?, category=?, manufacturer=?, batch_number=?, hsn_number=?, packaging=?, product_mrp=?, product_price=?, product_unit_price=?, packing_size=?, product_unit=?, product_expiry=?, prescription_required=?, tax_id=? WHERE id=?", 
                (data["name"], self._get_category_id_from_name(data["category"]), data["manufacturer"], data["batch_number"], data["hsn_number"], data["packaging"], float(data["product_mrp"]), float(data["product_price"]), float(data["product_unit_price"]), data["packing_size"], self._get_unit_id_from_name(data["product_unit"]), data["product_expiry"], 1 if data["prescription_required"] else 0, self._get_tax_id_from_name(data["tax_id"]), data["id"]))
            self.load_products(); dialog.destroy()
            CTkMessagebox(master=self.master, title="Success", message="Product updated!")
        except Exception as e: CTkMessagebox(master=self.master, title="Error", message=str(e), icon="cancel")

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel: return
        product_id = self.tree.item(sel[0], "values")[0]
        if CTkMessagebox(master=self.master, title="Confirm", message=f"Delete {product_id}?", option_1="No", option_2="Yes").get() == "Yes":
            execute_query("DELETE FROM products WHERE id=?", (product_id,))
            self.load_products()

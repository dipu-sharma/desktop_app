# app/products.py
#!/usr/bin/env python3
import faulthandler

faulthandler.enable()

import customtkinter as ctk
import tkinter.filedialog
from CTkMessagebox import CTkMessagebox
import csv
from datetime import datetime, date
import re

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
            self.seed_if_empty()
            self.load_products()
        except Exception as e:
            CTkMessagebox(
                title="DB Error",
                message=f"Failed to initialize products view:\n{e}",
                icon="cancel",
            )

    # -------------------- DB helpers --------------------
    def seed_if_empty(self):
        row = fetch_one("SELECT COUNT(*) AS cnt FROM products")
        cnt = (
            int(row["cnt"])
            if row and "cnt" in row
            else (int(list(row.values())[0]) if row else 0)
        )

    def get_next_id(self) -> str:
        row = fetch_one(
            "SELECT id FROM products WHERE id LIKE 'P%' "
            "ORDER BY CAST(SUBSTR(id,2) AS INTEGER) DESC LIMIT 1"
        )
        last_id = None
        if row:
            last_id = row.get("id") if isinstance(row, dict) else list(row.values())[0]
        if not last_id:
            return "P001"
        try:
            num = int(last_id[1:]) + 1
        except Exception:
            num = 1
        return f"P{num:03d}"

    # -------------------- UI --------------------
    def setup_ui(self):
        # Header
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=12, pady=10)

        ctk.CTkLabel(
            header,
            text="📦 Product Management",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(side="left")
        ctk.CTkButton(header, text="Back To Main", command=self.master.destroy).pack(
            side="right"
        )

        # Controls
        controls = ctk.CTkFrame(self.master, fg_color="transparent")
        controls.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkLabel(controls, text="Search:").pack(side="left")
        self.search_entry = ctk.CTkEntry(
            controls, width=200, placeholder_text="Name or Category"
        )
        self.search_entry.pack(side="left", padx=6)
        self.search_entry.bind("<Return>", lambda e: self.search_products())
        ctk.CTkButton(controls, text="Search", command=self.search_products).pack(
            side="left", padx=4
        )
        ctk.CTkButton(controls, text="Clear", command=self.clear_search).pack(
            side="left", padx=4
        )
        ctk.CTkButton(controls, text="Add New", command=self.add_product_dialog).pack(
            side="right", padx=4
        )
        ctk.CTkButton(controls, text="Export CSV", command=self.export_csv).pack(
            side="right", padx=4
        )

        # Table container
        container = ctk.CTkFrame(self.master)
        container.pack(fill="both", expand=True, padx=12, pady=6)

        columns = (
            "id",
            "name",
            "category",
            "manufacturer",
            "batch_number",
            "hsn_number",
            "packaging",
            "product_mrp",
            "product_price",
            "product_unit_price",
            "packing_size",
            "product_unit",
            "product_expiry",
            "prescription_required",
            "tax_id",
        )
        product_column_widths = {
            "id": 60,
            "name": 150,
            "category": 100,
            "product_mrp": 70,
            "product_expiry": 90,
            "prescription_required": 70,
            "tax_id": 50,
        }
        self.tree = CTKTreeview(
            container,
            columns=columns,
            show="headings",
            column_widths=product_column_widths,
        )
        self.tree.pack(fill="both", expand=True)

        self.tree.bind(
            "<Double-1>", lambda e: self.edit_selected()
        )  # Keep for double click to edit

        # Buttons
        btns = ctk.CTkFrame(self.master, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=8)
        ctk.CTkButton(btns, text="Edit Selected", command=self.edit_selected).pack(
            side="left", padx=4
        )
        ctk.CTkButton(btns, text="Delete Selected", command=self.delete_selected).pack(
            side="left", padx=4
        )

    # -------------------- Data load --------------------
    def load_products(self, search_query=""):
        self.tree._data = []  # Clear internal data
        self.tree.refresh_view()  # Clear and redraw

        all_columns = "id,name,category,manufacturer,batch_number,hsn_number,packaging,product_mrp,product_price,product_unit_price,packing_size,product_unit,product_expiry,prescription_required,tax_id"
        if search_query:
            like = f"%{search_query}%"
            rows = fetch_all(
                f"SELECT {all_columns} FROM products "
                "WHERE name LIKE ? OR category LIKE ? ORDER BY id ASC",
                (like, like),
            )
        else:
            rows = fetch_all(f"SELECT {all_columns} FROM products ORDER BY id ASC")

        for row in rows:
            if isinstance(row, dict):
                display = (
                    row.get("id"),
                    row.get("name"),
                    row.get("category"),
                    row.get("manufacturer"),
                    row.get("batch_number"),
                    row.get("hsn_number"),
                    row.get("packaging"),
                    f"{float(row.get('product_mrp',0)):.2f}",
                    f"{float(row.get('product_price',0)):.2f}",
                    f"{float(row.get('product_unit_price',0)):.2f}",
                    row.get("packing_size"),
                    row.get("product_unit"),
                    row.get("product_expiry"),
                    "Yes" if row.get("prescription_required") else "No",
                    row.get("tax_id"),
                )
            else:  # Fallback for tuple rows (less likely with fetch_all returning dict by default)
                display = (
                    row[0],
                    row[1],
                    row[2],
                    row[3],
                    row[4],
                    row[5],
                    row[6],
                    f"{float(row[7]):.2f}",
                    f"{float(row[8]):.2f}",
                    f"{float(row[9]):.2f}",
                    row[10],
                    row[11],
                    row[12],
                    "Yes" if row[13] else "No",
                    row[14],
                )
            self.tree.insert("", ctk.END, values=display)
        self.tree.refresh_view()  # Refresh after inserting all rows

    def clear_search(self):
        self.search_entry.delete(0, "end")
        self.load_products()

    def search_products(self):
        self.load_products(self.search_entry.get().strip())

    # -------------------- Dialogs --------------------
    def _get_tax_options(self):
        """Fetches tax names from the taxes table for the dropdown."""
        taxes = fetch_all("SELECT id, name, rate FROM taxes ORDER BY name ASC")
        return (
            [f"{t['name']} ({t['rate']:.2f}%)" for t in taxes] if taxes else ["No Tax"]
        )

    def _get_category_options(self):
        """Fetches category names from the categories table for the dropdown."""
        categories = fetch_all("SELECT name FROM categories ORDER BY name ASC")
        return [c["name"] for c in categories] if categories else ["No Category"]

    def _get_unit_options(self):
        """Fetches unit names from the units table for the dropdown."""
        units = fetch_all("SELECT name FROM units ORDER BY name ASC")
        return [u["name"] for u in units] if units else ["No Unit"]

    def _get_tax_id_from_name(self, tax_name_with_rate):
        """Extracts tax ID from the formatted tax name string.
        Needs to reverse the formatting done by _get_tax_options."""
        if tax_name_with_rate == "No Tax":
            return None
        # Use regex to extract name and rate from "Tax Name (Rate%)" format
        match = re.match(r"^(.*) \(([\d.]+)%\)$", tax_name_with_rate)
        if match:
            tax_name = match.group(1).strip()
            tax_rate = float(match.group(2))
            tax_db = fetch_one(
                "SELECT id, name, rate FROM taxes WHERE name = ? AND rate = ?",
                (tax_name, tax_rate),
            )
            return tax_db["id"] if tax_db else None
        return None

    def _create_form_dialog(self, title, values=None, save_callback=None):
        dialog = ctk.CTkToplevel(self.master)
        dialog.title(title)
        dialog.geometry("550x750") # Adjusted geometry
        # dialog.grab_set()

        dialog.grid_rowconfigure(0, weight=1)  # Scrollable frame takes expandable space
        dialog.grid_rowconfigure(1, weight=0)  # Button frame takes minimal space
        dialog.grid_columnconfigure(0, weight=1)

        frame = ctk.CTkScrollableFrame(dialog)
        frame.grid(row=0, column=0, sticky="nsew", padx=20, pady=20) # Added padding to frame

        labels_info = [
            ("ID", "entry", "id"),
            ("Name", "entry", "name"),
            ("Category", "optionmenu", "category"),
            ("Manufacturer", "entry", "manufacturer"),
            ("Batch Number", "entry", "batch_number"),
            ("HSN Number", "entry", "hsn_number"),
            ("Packaging", "entry", "packaging"),
            ("MRP", "entry", "product_mrp"),
            ("Product Price", "entry", "product_price"),
            ("Unit Price", "entry", "product_unit_price"),
            ("Packing Size", "entry", "packing_size"),
            ("Product Unit", "optionmenu", "product_unit"), # Changed from "entry" to "optionmenu"
            ("Expiry", "entry", "product_expiry"),
        ]

        current_business_type = getattr(
            self.app, "current_business_type", "Retail Shop"
        )

        if current_business_type == "Retail Shop" or current_business_type == "Pharma":
            labels_info.append(
                ("Prescription Required", "checkbox", "prescription_required")
            )

        labels_info.append(("Tax", "optionmenu", "tax_id"))

        tax_display_options = self._get_tax_options()
        category_display_options = self._get_category_options()
        unit_display_options = self._get_unit_options() # NEW: Get unit options

        entries = {}
        option_menus = {}
        checkboxes = {}

        row_idx = 0
        for lbl_text, widget_type, db_key in labels_info:
            ctk.CTkLabel(frame, text=lbl_text, font=("Arial", 14)).grid( # Increased font
                row=row_idx, column=0, sticky="w", padx=5, pady=8 # Increased padx, pady
            )
            if widget_type == "entry":
                ent = ctk.CTkEntry(frame, width=300, height=30, font=("Arial", 14)) # Increased width, height, font
                ent.grid(row=row_idx, column=1, sticky="ew", padx=12, pady=8) # Increased padx, pady
                entries[db_key] = ent
            elif widget_type == "checkbox":
                cb_var = ctk.BooleanVar(value=False)
                cb = ctk.CTkCheckBox(frame, text="", variable=cb_var, height=30, font=("Arial", 14)) # Increased height, font
                cb.grid(row=row_idx, column=1, sticky="w", padx=12, pady=8) # Increased padx, pady
                checkboxes[db_key] = cb_var
            elif widget_type == "optionmenu":
                if db_key == "tax_id":
                    options = tax_display_options
                elif db_key == "category":
                    options = category_display_options
                elif db_key == "product_unit": # NEW: For product unit
                    options = unit_display_options
                else:
                    options = []

                option_var = ctk.StringVar(value=options[0] if options else "")
                om = ctk.CTkOptionMenu(frame, variable=option_var, values=options, width=300, height=30, font=("Arial", 14)) # Increased width, height, font
                om.grid(row=row_idx, column=1, sticky="ew", padx=12, pady=8) # Increased padx, pady
                option_menus[db_key] = option_var

            row_idx += 1
        frame.columnconfigure(1, weight=1)

        # Populate fields if editing existing product
        if values:
            entries["id"].insert(0, values["id"])
            entries["id"].configure(state="disabled")
            for db_key, entry_widget in entries.items():
                if db_key in values:
                    # For entries, insert text
                    if db_key in entries: # This inner check is redundant but kept for consistency
                        entry_widget.insert(0, values[db_key])
            
            # For option_menus, set the variable
            if "product_unit" in values and "product_unit" in option_menus: # NEW: Set product unit
                if values["product_unit"] in unit_display_options:
                    option_menus["product_unit"].set(values["product_unit"])
                else:
                    option_menus["product_unit"].set("No Unit") # Default if not found

            if (
                "prescription_required" in values
                and "prescription_required" in checkboxes
            ):
                checkboxes["prescription_required"].set(
                    bool(values["prescription_required"])
                )

            if "tax_id" in values and "tax_id" in option_menus:
                tax = fetch_one(
                    "SELECT id, name, rate FROM taxes WHERE id = ?", (values["tax_id"],)
                )
                if tax:
                    formatted_tax_name = f"{tax['name']} ({tax['rate']:.2f}%)"
                    if formatted_tax_name in tax_display_options:
                        option_menus["tax_id"].set(formatted_tax_name)
                    else:
                        option_menus["tax_id"].set("No Tax")
                else:
                    option_menus["tax_id"].set("No Tax")

            if "category" in values and "category" in option_menus:
                if values["category"] in category_display_options:
                    option_menus["category"].set(values["category"])
                else:
                    option_menus["category"].set("No Category")
        else:
            entries["id"].insert(0, self.get_next_id())
            entries["id"].configure(state="disabled")

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20)) # Increased padx, pady
        ctk.CTkButton(btn_frame, text="Cancel", command=dialog.destroy, font=("Arial", 14), height=35).pack( # Increased font, height
            side="right", padx=8
        )
        action_text = "Update" if values else "Save"
        ctk.CTkButton(
            btn_frame,
            text=action_text,
            command=lambda: save_callback(entries, checkboxes, option_menus, dialog),
            font=("Arial", 14), height=35 # Increased font, height
        ).pack(side="right", padx=8)

    def add_product_dialog(self):
        self._create_form_dialog("Add Product", save_callback=self._save_new)

    def edit_selected(self):
        sel_indices = self.tree.selection()  # Get selected item indices
        if not sel_indices:
            CTkMessagebox(title="Warning", message="No item selected", icon="warning")
            return

        # Get values from the selected row using CTKTreeview's item method
        selected_row_values = self.tree.item(sel_indices[0], "values")
        product_id = selected_row_values[0]  # Assuming ID is the first column

        values = fetch_one(
            f"""
            SELECT id, name, category, manufacturer, batch_number, hsn_number, packaging, 
                   product_mrp, product_price, product_unit_price, packing_size, product_unit, 
                   product_expiry, prescription_required, tax_id 
            FROM products WHERE id = ?""",
            (product_id,),
        )
        if values:
            self._create_form_dialog(
                "Edit Product", values=values, save_callback=self._update_existing
            )
        else:
            CTkMessagebox(
                title="Error",
                message="Could not retrieve product details for editing.",
                icon="cancel",
            )

    # -------------------- Validation & CRUD --------------------
    def _validate(self, data):
        if not data["name"].strip():
            return "Name is required."
        if not data["category"].strip():
            return "Category is required."
        if not data["batch_number"].strip():
            return "Batch Number is required."
        if not data["hsn_number"].strip():
            return "HSN Number is required."

        try:
            mrp = float(data["product_mrp"])
            if mrp < 0:
                return "MRP must be ≥ 0."
        except Exception:
            return "MRP must be a number."

        try:
            price = float(data["product_price"])
            if price < 0:
                return "Product Price must be ≥ 0."
        except Exception:
            return "Product Price must be ≥ 0."

        try:
            unit_price = float(data["product_unit_price"])
            if unit_price < 0:
                return "Unit Price must be ≥ 0."
        except Exception:
            return "Unit Price must be a number."

        if not data["packaging"].strip():
            return "Packaging is required."
        if not data["product_unit"].strip():
            return "Product Unit is required."

        try:
            datetime.strptime(data["product_expiry"], "%Y-%m-%d")
        except Exception:
            return "Expiry must be in YYYY-MM-DD format."

        if data["tax_id"] is None:
            return "Please select a valid Tax."

        return None

    def _save_new(self, entries, checkboxes, option_menus, dialog):
        data = {
            "id": entries["id"].get(),
            "name": entries["name"].get().strip(),
            "category": option_menus["category"]
            .get()
            .strip(),  # Get value from option_menus
            "manufacturer": entries["manufacturer"].get().strip(),
            "batch_number": entries["batch_number"].get().strip(),
            "hsn_number": entries["hsn_number"].get().strip(),
            "packaging": entries["packaging"].get().strip(),
            "product_mrp": entries["product_mrp"].get(),
            "product_price": entries["product_price"].get(),
            "product_unit_price": entries["product_unit_price"].get(),
            "packing_size": entries["packing_size"].get().strip(),
            "product_unit": option_menus["product_unit"].get().strip(), # Updated to get from option_menus
            "product_expiry": entries["product_expiry"].get().strip(),
            "prescription_required": (
                checkboxes["prescription_required"].get()
                if "prescription_required" in checkboxes
                else False
            ),
            "tax_id": (
                self._get_tax_id_from_name(option_menus["tax_id"].get())
                if "tax_id" in option_menus
                else None
            ),
        }

        err = self._validate(data)
        if err:
            CTkMessagebox(title="Validation", message=err, icon="cancel")
            return

        try:
            execute_query(
                """INSERT INTO products (
                    id, name, category, manufacturer, batch_number, hsn_number, packaging, 
                    product_mrp, product_price, product_unit_price, packing_size, product_unit, 
                    product_expiry, prescription_required, tax_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    data["id"],
                    data["name"],
                    data["category"],
                    data["manufacturer"],
                    data["batch_number"],
                    data["hsn_number"],
                    data["packaging"],
                    float(data["product_mrp"]),
                    float(data["product_price"]),
                    float(data["product_unit_price"]),
                    data["packing_size"],
                    data["product_unit"],
                    data["product_expiry"],
                    1 if data["prescription_required"] else 0,
                    data["tax_id"],
                ),
            )
            self.load_products()
            dialog.destroy()
            CTkMessagebox(title="Saved", message="Product added successfully.")
        except Exception as e:
            CTkMessagebox(title="Error", message=str(e), icon="cancel")

    def _update_existing(self, entries, checkboxes, option_menus, dialog):
        data = {
            "id": entries["id"].get(),
            "name": entries["name"].get().strip(),
            "category": option_menus["category"]
            .get()
            .strip(),  # Get value from option_menus
            "manufacturer": entries["manufacturer"].get().strip(),
            "batch_number": entries["batch_number"].get().strip(),
            "hsn_number": entries["hsn_number"].get().strip(),
            "packaging": entries["packaging"].get().strip(),
            "product_mrp": entries["product_mrp"].get(),
            "product_price": entries["product_price"].get(),
            "product_unit_price": entries["product_unit_price"].get(),
            "packing_size": entries["packing_size"].get().strip(),
            "product_unit": option_menus["product_unit"].get().strip(), # Updated to get from option_menus
            "product_expiry": entries["product_expiry"].get().strip(),
            "prescription_required": (
                checkboxes["prescription_required"].get()
                if "prescription_required" in checkboxes
                else False
            ),
            "tax_id": (
                self._get_tax_id_from_name(option_menus["tax_id"].get())
                if "tax_id" in option_menus
                else None
            ),
        }

        err = self._validate(data)
        if err:
            CTkMessagebox(title="Validation", message=err, icon="cancel")
            return

        try:
            execute_query(
                """UPDATE products SET 
                    name=?, category=?, manufacturer=?, batch_number=?, hsn_number=?, packaging=?, 
                    product_mrp=?, product_price=?, product_unit_price=?, packing_size=?, product_unit=?, 
                    product_expiry=?, prescription_required=?, tax_id=? 
                WHERE id=?""",
                (
                    data["name"],
                    data["category"],
                    data["manufacturer"],
                    data["batch_number"],
                    data["hsn_number"],
                    data["packaging"],
                    float(data["product_mrp"]),
                    float(data["product_price"]),
                    float(data["product_unit_price"]),
                    data["packing_size"],
                    data["product_unit"],
                    data["product_expiry"],
                    1 if data["prescription_required"] else 0,
                    data["tax_id"],
                    data["id"],
                ),
            )
            self.load_products()
            dialog.destroy()
            CTkMessagebox(title="Updated", message="Product updated successfully.")
        except Exception as e:
            CTkMessagebox(title="Error", message=str(e), icon="cancel")

    def delete_selected(self):
        sel_indices = self.tree.selection()  # Get selected item indices
        if not sel_indices:
            CTkMessagebox(title="Warning", message="No item selected", icon="warning")
            return

        # Get values from the selected row
        selected_row_values = self.tree.item(sel_indices[0], "values")
        product_id_to_delete = selected_row_values[0]  # Assuming ID is the first column
        product_name_to_delete = selected_row_values[
            1
        ]  # Assuming Name is the second column

        msg_box = CTkMessagebox(
            title="Confirm",
            message=f"Delete {product_name_to_delete} ({product_id_to_delete})?",
            option_1="No",
            option_2="Yes",
        )
        if msg_box.get() == "Yes":
            try:
                execute_query(
                    "DELETE FROM products WHERE id=?", (product_id_to_delete,)
                )
                # Remove from CTKTreeview's internal data and refresh view
                self.tree.delete(sel_indices[0])
                self.tree.refresh_view()
                self.load_products()
                CTkMessagebox(title="Deleted", message="Product deleted.")
            except Exception as e:
                CTkMessagebox(title="Error", message=str(e), icon="cancel")

    def export_csv(self):
        file_path = tkinter.filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV", "*.csv")]
        )
        if not file_path:
            return
        try:
            all_columns_csv = [
                "ID",
                "Name",
                "Category",
                "Manufacturer",
                "Batch Number",
                "HSN Number",
                "Packaging",
                "MRP",
                "Product Price",
                "Unit Price",
                "Packing Size",
                "Product Unit",
                "Expiry",
                "Prescription Required",
                "Tax ID",
            ]
            all_columns_db = "id,name,category,manufacturer,batch_number,hsn_number,packaging,product_mrp,product_price,product_unit_price,packing_size,product_unit,product_expiry,prescription_required,tax_id"
            rows = fetch_all(f"SELECT {all_columns_db} FROM products ORDER BY id ASC")
            with open(file_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(all_columns_csv)
                for r in rows:
                    if isinstance(r, dict):
                        writer.writerow(
                            [
                                r.get("id"),
                                r.get("name"),
                                r.get("category"),
                                r.get("manufacturer"),
                                r.get("batch_number"),
                                r.get("hsn_number"),
                                r.get("packaging"),
                                f"{float(r.get('product_mrp',0)):.2f}",
                                f"{float(r.get('product_price',0)):.2f}",
                                f"{float(r.get('product_unit_price',0)):.2f}",
                                r.get("packing_size"),
                                r.get("product_unit"),
                                r.get("product_expiry"),
                                "Yes" if r.get("prescription_required") else "No",
                                r.get("tax_id"),
                            ]
                        )
                    else:  # Fallback for tuple rows
                        writer.writerow(
                            [
                                r[0],
                                r[1],
                                r[2],
                                r[3],
                                r[4],
                                r[5],
                                r[6],
                                f"{float(r[7]):.2f}",
                                f"{float(r[8]):.2f}",
                                f"{float(r[9]):.2f}",
                                r[10],
                                r[11],
                                r[12],
                                "Yes" if r[13] else "No",
                                r[14],
                            ]
                        )
            CTkMessagebox(title="Export", message="Exported successfully")
        except Exception as e:
            CTkMessagebox(title="Error", message=str(e), icon="cancel")

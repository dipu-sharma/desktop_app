import customtkinter as ctk

# from tkinter import ttk # Removed ttk import
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, create_purchase, format_currency, center_toplevel_window
from app.custome_widget.tree_view import CTKTreeview


class PurchasesWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Purchases (Stock In)")
        center_toplevel_window(self.root, 920, 560)

        main = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        main.pack(fill=ctk.BOTH, expand=True)

        # Supplier + notes
        head = ctk.CTkFrame(main, fg_color="transparent")
        head.pack(fill=ctk.X)
        ctk.CTkLabel(head, text="Supplier:").pack(side=ctk.LEFT)
        self.supplier_var = ctk.StringVar()
        self.supplier_cb = ctk.CTkComboBox(
            head, variable=self.supplier_var, state="readonly", width=40, values=[]
        )  # values will be set later
        self.supplier_cb.pack(side=ctk.LEFT, padx=6)

        ctk.CTkLabel(head, text="Notes:").pack(side=ctk.LEFT, padx=6)
        self.notes_var = ctk.StringVar()
        ctk.CTkEntry(head, textvariable=self.notes_var).pack(
            side=ctk.LEFT, fill=ctk.X, expand=True
        )

        # Items grid - Replaced ttk.Treeview with CTKTreeview
        column_widths = {
            "product": 280,
            "qty": 80,
            "price": 100,
            "subtotal": 120,
            "mid": 1,  # hidden technical column, keep it small
        }
        self.items = CTKTreeview(
            main,
            columns=("product", "qty", "price", "subtotal", "mid"),
            show="headings",
            height=12,
            column_widths=column_widths,
        )
        # CTKTreeview handles headings and column setup internally
        self.items.pack(fill=ctk.BOTH, expand=True)
        # Hidden technical column 'mid' is handled by storing data directly in CTKTreeview

        buttons = ctk.CTkFrame(main, fg_color="transparent")
        buttons.pack(fill=ctk.X, pady=6)
        ctk.CTkButton(buttons, text="Add Item", command=self.add_item_dialog).pack(
            side=ctk.LEFT
        )
        ctk.CTkButton(
            buttons, text="Remove Selected", command=self.remove_selected
        ).pack(side=ctk.LEFT, padx=6)
        ctk.CTkButton(buttons, text="Save Purchase", command=self.save_purchase).pack(
            side=ctk.RIGHT
        )

        self.total_lbl = ctk.CTkLabel(main, text="Total: ₹0.00", anchor="e")
        self.total_lbl.pack(fill=ctk.X)

        self.load_suppliers()

    def load_suppliers(self):
        rows = fetch_all("SELECT id, name FROM suppliers ORDER BY name")
        self.suppliers = rows
        # CTkComboBox takes values as a list directly
        self.supplier_cb.configure(values=[f"{r['id']} - {r['name']}" for r in rows])

    def add_item_dialog(self):
        products = fetch_all(
            "SELECT id, name, product_price FROM products ORDER BY name"
        )
        if not products:
            return CTkMessagebox(
                title="Purchases", message="No products found. Add products first."
            )

        win = ctk.CTkToplevel(self.root)
        win.title("Add Item")
        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill=ctk.BOTH, expand=True)

        ctk.CTkLabel(frm, text="Product:").grid(row=0, column=0, sticky="w")
        med_var = ctk.StringVar()
        med_cb = ctk.CTkComboBox(
            frm,
            textvariable=med_var,
            state="readonly",
            width=40,
            values=[f"{m['id']} - {m['name']}" for m in products],
        )
        med_cb.grid(row=0, column=1, sticky="ew", padx=6)

        ctk.CTkLabel(frm, text="Quantity:").grid(row=1, column=0, sticky="w")
        qty_var = ctk.StringVar(value="1")
        ctk.CTkEntry(frm, textvariable=qty_var).grid(
            row=1, column=1, sticky="ew", padx=6
        )

        ctk.CTkLabel(frm, text="Price (per unit):").grid(row=2, column=0, sticky="w")
        price_var = ctk.StringVar(
            value=str(products[0]["product_price"] if products else "0")
        )
        ctk.CTkEntry(frm, textvariable=price_var).grid(
            row=2, column=1, sticky="ew", padx=6
        )

        frm.columnconfigure(1, weight=1)

        def add():
            if not med_var.get():
                return CTkMessagebox(
                    title="Validation", message="Select product.", icon="cancel"
                )
            mid = med_var.get().split(" - ")[0]
            name = next((m["name"] for m in products if m["id"] == mid), mid)
            try:
                qty = int(qty_var.get())
                price = float(price_var.get())
                if qty <= 0 or price < 0:
                    raise ValueError()
            except Exception:
                return CTkMessagebox(
                    title="Validation",
                    message="Invalid quantity or price.",
                    icon="cancel",
                )
            subtotal = qty * price
            self.items.insert(
                "", ctk.END, values=(name, qty, f"{price}", f"{subtotal}", mid)
            )
            self.items.refresh_view()  # Refresh CTKTreeview after insert
            self.update_total()
            win.destroy()

        btns = ctk.CTkFrame(frm, fg_color="transparent")
        btns.grid(row=10, column=0, columnspan=2, sticky="e", pady=8)
        ctk.CTkButton(btns, text="Add", command=add).pack(side=ctk.RIGHT, padx=4)
        ctk.CTkButton(btns, text="Cancel", command=win.destroy).pack(side=ctk.RIGHT)

    def remove_selected(self):
        sel_indices = self.items.selection()
        if not sel_indices:
            return  # No item selected

        # CTKTreeview selection returns index, so we need to remove by index
        # Iterate in reverse order to avoid issues with changing indices
        for index in sorted(sel_indices, reverse=True):
            self.items.delete(index)

        self.items.refresh_view()  # Refresh after deletion
        self.update_total()

    def update_total(self):
        total = 0.0
        # Iterate through the internal data of CTKTreeview to calculate total
        for item_values in self.items._data:
            # Assuming values are (product_name, qty, price, subtotal, mid)
            qty_index = 1  # Index for quantity
            price_index = 2  # Index for price
            try:
                qty = int(item_values[qty_index])
                price = float(item_values[price_index])
                total += qty * price
            except (ValueError, IndexError):
                # Handle cases where data might be malformed or indices are wrong
                pass
        self.total_lbl.configure(
            text=f"Total: {format_currency(total)}"
        )  # Use .configure

    def save_purchase(self):
        if not self.supplier_var.get():
            return CTkMessagebox(
                title="Validation", message="Select a supplier", icon="cancel"
            )
        if not self.items._data:  # Check internal _data for items
            return CTkMessagebox(
                title="Validation", message="Add at least one item", icon="cancel"
            )

        supplier_id = int(self.supplier_var.get().split(" - ")[0])
        notes = self.notes_var.get().strip()
        items = []
        # Iterate through the internal data of CTKTreeview
        for item_values in self.items._data:
            # Assuming values are (product_name, qty, price, subtotal, mid)
            product_id_index = 4  # Index for 'mid' (product_id)
            quantity_index = 1  # Index for quantity
            price_index = 2  # Index for price
            items.append(
                {
                    "product_id": int(item_values[product_id_index]),
                    "quantity": int(item_values[quantity_index]),
                    "price": float(item_values[price_index]),
                }
            )
        pid = create_purchase(supplier_id, items, notes)
        CTkMessagebox(
            title="Purchases", message=f"Purchase saved (ID: {pid}). Stock updated."
        )
        # clear
        self.items._data = []  # Clear internal data
        self.items.refresh_view()  # Refresh view
        self.update_total()

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import (
    fetch_all,
    execute_query,
    get_last_bill,
    get_customer_bills,
    format_currency,
    center_toplevel_window,
)
from app.custome_widget.tree_view import CTKTreeview


class CustomersWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Customers")
        center_toplevel_window(self.root, 900, 520)

        # Left: list + actions
        left = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        left.pack(side=ctk.LEFT, fill=ctk.BOTH, expand=True)

        toolbar = ctk.CTkFrame(left, fg_color="transparent")
        toolbar.pack(fill=ctk.X)
        ctk.CTkButton(toolbar, text="Add", command=self.add_customer).pack(
            side=ctk.LEFT, padx=4
        )
        ctk.CTkButton(toolbar, text="Edit", command=self.edit_customer).pack(
            side=ctk.LEFT, padx=4
        )
        ctk.CTkButton(toolbar, text="Delete", command=self.delete_customer).pack(
            side=ctk.LEFT, padx=4
        )
        ctk.CTkButton(toolbar, text="Refresh", command=self.load_customers).pack(
            side=ctk.LEFT, padx=4
        )

        search_frm = ctk.CTkFrame(left, fg_color="transparent")
        search_frm.pack(fill=ctk.X, pady=4)
        ctk.CTkLabel(search_frm, text="Search:").pack(side=ctk.LEFT)
        self.search_var = ctk.StringVar()
        ent = ctk.CTkEntry(search_frm, textvariable=self.search_var)
        ent.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=4)
        ent.bind("<Return>", lambda e: self.load_customers())

        # Replaced ttk.Treeview with CTKTreeview for main customer list
        customer_tree_widths = {"id": 120, "name": 160, "phone": 160, "email": 160}
        self.tree = CTKTreeview(
            left,
            columns=("id", "name", "phone", "email"),
            show="headings",
            height=18,
            column_widths=customer_tree_widths,
        )
        self.tree.pack(fill=ctk.BOTH, expand=True)
        self.tree.bind(
            "<<TreeviewSelect>>", self.on_select_customer
        )  # Keep bind for selection event

        # Right: last bill
        right = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        right.pack(side=ctk.RIGHT, fill=ctk.BOTH, expand=True)

        ctk.CTkLabel(
            right,
            text="Last Bill (Selected Customer)",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w")
        self.bill_info = ctk.CTkTextbox(right, height=8)
        self.bill_info.pack(fill=ctk.X, pady=6)

        ctk.CTkLabel(right, text="Items:").pack(anchor="w")
        # Replaced ttk.Treeview with CTKTreeview for bill items
        bill_items_widths = {"medicine": 240, "qty": 60, "price": 90, "subtotal": 100}
        self.items = CTKTreeview(
            right,
            columns=("medicine", "qty", "price", "subtotal"),
            show="headings",
            height=10,
            column_widths=bill_items_widths,
        )
        self.items.pack(fill=ctk.BOTH, expand=True, padx=8)

        bottom = ctk.CTkFrame(right, fg_color="transparent")
        bottom.pack(fill=ctk.X, pady=6)
        ctk.CTkButton(
            bottom, text="View All Bills", command=self.show_all_bills_dialog
        ).pack(side=ctk.RIGHT)

        self.load_customers()

    def load_customers(self):
        q = self.search_var.get().strip()
        if q:
            rows = fetch_all(
                """
                SELECT id, name, phone, email
                FROM customers
                WHERE name LIKE ? OR phone LIKE ? OR email LIKE ?
                ORDER BY created_at DESC
            """,
                (f"%{q}%", f"%{q}%", f"%{q}%"),
            )
        else:
            rows = fetch_all(
                "SELECT id, name, phone, email FROM customers ORDER BY created_at DESC"
            )

        self.tree._data = []  # Clear internal data
        for r in rows:
            self.tree.insert(
                "",
                ctk.END,
                values=(r["id"], r["name"], r.get("phone", ""), r.get("email", "")),
            )
        self.tree.refresh_view()  # Refresh after inserting all rows

        self.clear_bill_preview()

    def get_selected_customer_id(self):
        sel_indices = self.tree.selection()
        if not sel_indices:
            return None
        # CTKTreeview selection returns index, item returns values directly
        values = self.tree.item(sel_indices[0], "values")
        return int(values[0])

    def on_select_customer(self, _evt=None):
        cid = self.get_selected_customer_id()
        if cid is None:
            self.clear_bill_preview()
            return
        bill = get_last_bill(cid)
        self.render_last_bill(bill)

    def clear_bill_preview(self):
        self.bill_info.delete("0.0", ctk.END)  # CTkTextbox uses "0.0"
        self.items._data = []  # Clear internal data
        self.items.refresh_view()  # Refresh view

    def render_last_bill(self, bill):
        self.clear_bill_preview()
        if not bill:
            self.bill_info.insert(ctk.END, "No bills found for this customer.")
            return
        info = (
            f"Bill ID: {bill['id']}\n"
            f"Date: {bill['bill_date']}\n"
            f"Total: {format_currency(bill['total_amount'])}\n"
            f"Status: {bill['payment_status']}\n"
        )
        self.bill_info.insert(ctk.END, info)
        for it in bill["items"]:
            subtotal = float(it["price"]) * int(it["quantity"])
            self.items.insert(
                "",
                ctk.END,
                values=(
                    f"{it['medicine_name']} ({it['medicine_id']})",
                    it["quantity"],
                    format_currency(it["price"]),
                    format_currency(subtotal),
                ),
            )
        self.items.refresh_view()  # Refresh after inserting all rows

    def show_all_bills_dialog(self):
        cid = self.get_selected_customer_id()
        if cid is None:
            CTkMessagebox(title="Customers", message="Please select a customer.")
            return
        bills = get_customer_bills(cid)
        win = ctk.CTkToplevel(self.root)
        win.title("All Bills")
        # Replaced ttk.Treeview with CTKTreeview for all bills dialog
        all_bills_widths = {"id": 80, "date": 160, "total": 120, "status": 100}
        tree = CTKTreeview(
            win,
            columns=("id", "date", "total", "status"),
            show="headings",
            height=15,
            column_widths=all_bills_widths,
        )
        tree.pack(fill=ctk.BOTH, expand=True)
        for b in bills:
            tree.insert(
                "",
                ctk.END,
                values=(
                    b["id"],
                    b["bill_date"],
                    format_currency(b["total_amount"]),
                    b["payment_status"],
                ),
            )
        tree.refresh_view()  # Refresh after inserting all rows

    # ---------- CRUD ----------
    def add_customer(self):
        self._customer_form_dialog("Add Customer")

    def edit_customer(self):
        cid = self.get_selected_customer_id()
        if cid is None:
            CTkMessagebox(title="Customers", message="Select a row to edit.")
            return
        self._customer_form_dialog("Edit Customer", cid)

    def delete_customer(self):
        cid = self.get_selected_customer_id()
        if cid is None:
            CTkMessagebox(title="Customers", message="Select a row to delete.")
            return
        msg_box = CTkMessagebox(
            title="Confirm",
            message="Delete this customer?",
            option_1="No",
            option_2="Yes",
        )
        if msg_box.get() == "Yes":
            execute_query("DELETE FROM customers WHERE id = ?", (cid,))
            self.load_customers()

    def _customer_form_dialog(self, title, cid=None):
        data = {
            "name": "",
            "gender": "",
            "dob": "",
            "address": "",
            "email": "",
            "phone": "",
        }
        if cid:
            row = fetch_all("SELECT * FROM customers WHERE id = ?", (cid,))
            if row:
                data.update(row[0])

        win = ctk.CTkToplevel(self.root)
        win.title(title)
        win.geometry("500x500") # Adjusted geometry
        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill=ctk.BOTH, expand=True, padx=20, pady=20) # Added padding to frame

        entries = {}
        for i, (label, key) in enumerate(
            [
                ("Name", "name"),
                ("Gender", "gender"),
                ("DOB (YYYY-MM-DD)", "dob"),
                ("Address", "address"),
                ("Email", "email"),
                ("Phone", "phone"),
            ]
        ):
            ctk.CTkLabel(frm, text=label, font=("Arial", 14)).grid(row=i, column=0, sticky="w", pady=8, padx=5) # Increased font, pady, padx
            ent = ctk.CTkEntry(frm, width=300, height=30, font=("Arial", 14)) # Increased width, height, font
            ent.grid(row=i, column=1, sticky="ew", pady=8, padx=12) # Increased pady, padx
            ent.insert(0, data.get(key, "") or "")
            entries[key] = ent
        frm.columnconfigure(1, weight=1)

        def save():
            vals = {k: entries[k].get().strip() for k in entries}
            if not vals["name"]:
                CTkMessagebox(
                    title="Validation", message="Name is required.", icon="cancel"
                )
                return
            if cid:
                execute_query(
                    """
                    UPDATE customers
                    SET name=?, gender=?, dob=?, address=?, email=?, phone=?, updated_at=datetime('now','localtime')
                    WHERE id=?
                """,
                    (
                        vals["name"],
                        vals["gender"],
                        vals["dob"],
                        vals["address"],
                        vals["email"],
                        vals["phone"],
                        cid,
                    ),
                )
            else:
                execute_query(
                    """
                    INSERT INTO customers (name, gender, dob, address, email, phone)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        vals["name"],
                        vals["gender"],
                        vals["dob"],
                        vals["address"],
                        vals["email"],
                        vals["phone"],
                    ),
                )
            win.destroy()
            self.load_customers()

        btns = ctk.CTkFrame(frm, fg_color="transparent")
        btns.grid(row=10, column=0, columnspan=2, sticky="e", pady=15) # Increased pady
        ctk.CTkButton(btns, text="Save", command=save, font=("Arial", 14), height=35).pack(side=ctk.RIGHT, padx=8) # Increased font, padx, height
        ctk.CTkButton(btns, text="Cancel", command=win.destroy, font=("Arial", 14), height=35).pack(side=ctk.RIGHT) # Increased font, height

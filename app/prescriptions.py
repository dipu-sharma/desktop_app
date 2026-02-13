import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window
from app.custome_widget.tree_view import CTKTreeview


class PrescriptionsWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Prescriptions")
        center_toplevel_window(self.root, 900, 540)

        header = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        header.pack(fill=ctk.X)
        ctk.CTkLabel(header, text="Customer:").pack(side=ctk.LEFT)
        # self.customer_var = ctk.StringVar() # No longer needed
        self.customer_cb = ctk.CTkComboBox(
            header, state="readonly", width=40, values=[]
        )  # Removed textvariable
        self.customer_cb.pack(side=ctk.LEFT, padx=6)

        ctk.CTkLabel(header, text="Doctor:").pack(side=ctk.LEFT)
        # self.doctor_var = ctk.StringVar() # No longer needed
        self.doctor_cb = ctk.CTkComboBox(
            header, state="readonly", width=30, values=[]
        )  # Removed textvariable
        self.doctor_cb.pack(side=ctk.LEFT, padx=6)

        ctk.CTkLabel(header, text="Notes:").pack(side=ctk.LEFT)
        self.notes_var = ctk.StringVar()
        ctk.CTkEntry(header, textvariable=self.notes_var).pack(
            side=ctk.LEFT, fill=ctk.X, expand=True, padx=6
        )

        ctk.CTkLabel(root, text="Products (dosage/duration)").pack(anchor="w", padx=8)
        # Replaced ttk.Treeview with CTKTreeview
        column_widths = {"product": 320, "dosage": 160, "duration": 160, "mid": 1}
        self.items = CTKTreeview(
            root,
            columns=("product", "dosage", "duration", "mid"),
            show="headings",
            height=14,
            column_widths=column_widths,
        )
        self.items.pack(fill=ctk.BOTH, expand=True, padx=8)

        btns = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        btns.pack(fill=ctk.X)
        ctk.CTkButton(btns, text="Add Item", command=self.add_item_dialog).pack(
            side=ctk.LEFT
        )
        ctk.CTkButton(btns, text="Remove", command=self.remove_selected).pack(
            side=ctk.LEFT, padx=6
        )
        ctk.CTkButton(btns, text="Save Prescription", command=self.save_rx).pack(
            side=ctk.RIGHT
        )

        self.load_refs()

    def load_refs(self):
        customers = fetch_all("SELECT id, name FROM customers ORDER BY name")
        doctors = fetch_all("SELECT id, name FROM doctors ORDER BY name")
        customer_names = [f"{c['id']} - {c['name']}" for c in customers]
        doctor_names = [f"{d['id']} - {d['name']}" for d in doctors]

        self.customer_cb.configure(values=customer_names)
        if customer_names:
            self.customer_cb.set(customer_names[0])  # Set initial value

        self.doctor_cb.configure(values=doctor_names)
        if doctor_names:
            self.doctor_cb.set(doctor_names[0])  # Set initial value

        self.products = fetch_all("SELECT id, name FROM products ORDER BY name")

    def add_item_dialog(self):
        if not self.products:
            return CTkMessagebox(
                title="Prescriptions", message="No products available."
            )
        win = ctk.CTkToplevel(self.root)
        win.title("Add RX Item")
        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill=ctk.BOTH, expand=True)

        ctk.CTkLabel(frm, text="Product:").grid(row=0, column=0, sticky="w")
        # med_var = ctk.StringVar() # No longer needed
        product_options = [f"{m['id']} - {m['name']}" for m in self.products]
        med_cb = ctk.CTkComboBox(
            frm, state="readonly", width=40, values=product_options
        )  # Removed textvariable
        if product_options:
            med_cb.set(product_options[0])  # Set initial value
        med_cb.grid(row=0, column=1, sticky="ew", padx=6)

        ctk.CTkLabel(frm, text="Dosage:").grid(row=1, column=0, sticky="w")
        dose_var = ctk.StringVar()
        ctk.CTkEntry(frm, textvariable=dose_var).grid(
            row=1, column=1, sticky="ew", padx=6
        )

        ctk.CTkLabel(frm, text="Duration:").grid(row=2, column=0, sticky="w")
        dur_var = ctk.StringVar()
        ctk.CTkEntry(frm, textvariable=dur_var).grid(
            row=2, column=1, sticky="ew", padx=6
        )

        frm.columnconfigure(1, weight=1)

        def add():
            # if not med_var.get(): return CTkMessagebox(title="Validation", message="Select product.", icon="cancel")
            if not med_cb.get():
                return CTkMessagebox(
                    title="Validation", message="Select product.", icon="cancel"
                )
            mid = med_cb.get().split(" - ")[0]  # Use med_cb.get()
            name = next((m["name"] for m in self.products if m["id"] == mid), mid)
            self.items.insert(
                "",
                ctk.END,
                values=(name, dose_var.get().strip(), dur_var.get().strip(), mid),
            )
            self.items.refresh_view()  # Refresh CTKTreeview after insert
            win.destroy()

        btns = ctk.CTkFrame(frm, fg_color="transparent")
        btns.grid(row=10, column=0, columnspan=2, sticky="e", pady=8)
        ctk.CTkButton(btns, text="Add", command=add).pack(side=ctk.RIGHT, padx=4)
        ctk.CTkButton(btns, text="Cancel", command=win.destroy).pack(side=ctk.RIGHT)

    def remove_selected(self):
        sel_indices = self.items.selection()
        if not sel_indices:
            return  # No item selected

        # Iterate in reverse order to avoid issues with changing indices
        for index in sorted(sel_indices, reverse=True):
            self.items.delete(index)

        self.items.refresh_view()  # Refresh after deletion

    def save_rx(self):
        # if not self.customer_var.get(): return CTkMessagebox(title="Validation", message="Select customer", icon="cancel")
        if not self.customer_cb.get():
            return CTkMessagebox(
                title="Validation", message="Select customer", icon="cancel"
            )
        cid = int(self.customer_cb.get().split(" - ")[0])  # Use self.customer_cb.get()
        did = None
        # if self.doctor_var.get():
        if self.doctor_cb.get():  # Use self.doctor_cb.get()
            did = int(self.doctor_cb.get().split(" - ")[0])  # Use self.doctor_cb.get()
        notes = self.notes_var.get().strip()

        rx_id = execute_query(
            "INSERT INTO prescriptions (customer_id, doctor_id, notes) VALUES (?, ?, ?)",
            (cid, did, notes),
        )
        rows = []
        # Iterate through the internal data of CTKTreeview
        for item_values in self.items._data:
            # Assuming values are (product, dosage, duration, mid)
            product_id_index = 3  # Index for 'mid'
            dosage_index = 1  # Index for dosage
            duration_index = 2  # Index for duration
            rows.append(
                (
                    rx_id,
                    item_values[product_id_index],
                    item_values[dosage_index],
                    item_values[duration_index],
                )
            )
        if rows:
            execute_query(
                """
                INSERT INTO prescription_items (prescription_id, product_id, dosage, duration)
                VALUES (?, ?, ?, ?)
            """,
                params=rows,
                many=True,
            )
        CTkMessagebox(title="Prescriptions", message=f"Saved prescription #{rx_id}")
        self.items._data = []  # Clear internal data
        self.items.refresh_view()  # Refresh view

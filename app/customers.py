import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import (
    fetch_all,
    fetch_one,
    execute_query,
    get_last_bill,
    get_customer_bills,
    format_currency,
    center_toplevel_window,
    show_auto_closing_messagebox,
)
from app.custome_widget.tree_view import CTKTreeview
from app.enums import SubBusinessType

class CustomersWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        self.client_label = "Retailer" if is_wholesale else "Customer"
        
        self.root.title(f"{self.client_label}s")
        center_toplevel_window(self.root, 900, 520)

        # Styling
        self.accent_color = "#3b82f6"
        self.text_main = "#1e293b"
        self.text_muted = "#64748b"
        self.card_bg = "#ffffff"
        self.border_color = "#e2e8f0"

        # Left: list + actions
        left = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        left.pack(side=ctk.LEFT, fill=ctk.BOTH, expand=True, padx=10, pady=10)

        toolbar = ctk.CTkFrame(left, fg_color="transparent")
        toolbar.pack(fill=ctk.X, pady=(0, 10))
        
        ctk.CTkButton(toolbar, text=f"➕ Add", width=80, command=self.add_customer, fg_color=self.accent_color).pack(side=ctk.LEFT, padx=2)
        ctk.CTkButton(toolbar, text=f"✏️ Edit", width=80, command=self.edit_customer, fg_color="#f1f5f9", text_color=self.text_main).pack(side=ctk.LEFT, padx=2)
        ctk.CTkButton(toolbar, text="🗑️ Delete", width=80, command=self.delete_customer, fg_color="#fff1f2", text_color="#e11d48").pack(side=ctk.LEFT, padx=2)
        ctk.CTkButton(toolbar, text="🔄", width=40, command=self.load_customers, fg_color="#f8fafc", text_color=self.text_main).pack(side=ctk.RIGHT, padx=2)

        search_frm = ctk.CTkFrame(left, fg_color=self.card_bg, corner_radius=8, border_width=1, border_color=self.border_color)
        search_frm.pack(fill=ctk.X, pady=(0, 10))
        ctk.CTkLabel(search_frm, text="🔍", font=ctk.CTkFont(size=14)).pack(side=ctk.LEFT, padx=10)
        self.search_var = ctk.StringVar()
        ent = ctk.CTkEntry(search_frm, textvariable=self.search_var, placeholder_text="Search name or phone...", border_width=0, fg_color="transparent")
        ent.pack(side=ctk.LEFT, fill=ctk.X, expand=True, padx=5, pady=5)
        ent.bind("<KeyRelease>", lambda e: self.load_customers())

        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        if is_wholesale:
            customer_tree_widths = {"id": 60, "name": 180, "phone": 120, "gst": 140, "dl": 140, "actions": 80}
            self.tree = CTKTreeview(
                left,
                columns=("id", "name", "phone", "gst", "dl", "actions"),
                show="headings",
                height=18,
                column_widths=customer_tree_widths,
                action_callback=self.on_action
            )
        else:
            customer_tree_widths = {"id": 60, "name": 160, "phone": 140, "email": 160, "actions": 80}
            self.tree = CTKTreeview(
                left,
                columns=("id", "name", "phone", "email", "actions"),
                show="headings",
                height=18,
                column_widths=customer_tree_widths,
                action_callback=self.on_action
            )
        self.tree.pack(fill=ctk.BOTH, expand=True)

        # Right: last bill
        right = ctk.CTkFrame(root, corner_radius=12, fg_color=self.card_bg, border_width=1, border_color=self.border_color)
        right.pack(side=ctk.RIGHT, fill=ctk.BOTH, expand=True, padx=10, pady=10)

        ctk.CTkLabel(
            right,
            text="📜 Last Bill Preview",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(15, 10))
        
        self.bill_info = ctk.CTkTextbox(right, height=100, fg_color="#f8fafc", border_width=1, border_color=self.border_color)
        self.bill_info.pack(fill=ctk.X, padx=20, pady=5)

        ctk.CTkLabel(right, text="Items:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=20, pady=(10, 5))
        
        bill_items_widths = {"medicine": 200, "qty": 50, "price": 80, "subtotal": 80}
        self.items = CTKTreeview(
            right,
            columns=("medicine", "qty", "price", "subtotal"),
            show="headings",
            height=8,
            column_widths=bill_items_widths,
        )
        self.items.pack(fill=ctk.BOTH, expand=True, padx=20, pady=(0, 10))

        ctk.CTkButton(
            right, text="📂 View All Bills", fg_color="transparent", text_color=self.accent_color,
            font=ctk.CTkFont(size=12, weight="bold"), command=self.show_all_bills_dialog
        ).pack(pady=10)

        self.load_customers()

    def on_action(self, key, row):
        if key == "edit": self._customer_form_dialog(f"Edit {self.client_label}", row[0])
        elif key == "delete": self.delete_customer_with_id(row[0])

    def load_customers(self):
        q = self.search_var.get().strip()
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        
        if is_wholesale:
            if q:
                rows = fetch_all(
                    "SELECT id, name, phone, gst_number, dl_number FROM customers WHERE name LIKE ? OR phone LIKE ? OR gst_number LIKE ? ORDER BY id DESC",
                    (f"%{q}%", f"%{q}%", f"%{q}%"),
                )
            else:
                rows = fetch_all("SELECT id, name, phone, gst_number, dl_number FROM customers ORDER BY id DESC")
        else:
            if q:
                rows = fetch_all(
                    "SELECT id, name, phone, email FROM customers WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? ORDER BY id DESC",
                    (f"%{q}%", f"%{q}%", f"%{q}%"),
                )
            else:
                rows = fetch_all("SELECT id, name, phone, email FROM customers ORDER BY id DESC")

        self.tree._data = []
        for r in rows:
            actions = [("✏️", "edit"), ("🗑️", "delete")]
            if is_wholesale:
                self.tree.insert("", ctk.END, values=(r["id"], r["name"], r.get("phone", ""), r.get("gst_number", "") or "-", r.get("dl_number", "") or "-", actions))
            else:
                self.tree.insert("", ctk.END, values=(r["id"], r["name"], r.get("phone", ""), r.get("email", ""), actions))
        self.tree.refresh_view()
        self.clear_bill_preview()

    def get_selected_customer_id(self):
        sel = self.tree.selection()
        return int(self.tree.item(sel[0], "values")[0]) if sel else None

    def clear_bill_preview(self):
        self.bill_info.delete("0.0", ctk.END)
        self.items._data = []
        self.items.refresh_view()

    def render_last_bill(self, bill):
        self.clear_bill_preview()
        if not bill:
            self.bill_info.insert(ctk.END, "No recent bills found.")
            return
        info = f"Invoice ID: #{bill['id']}\nDate: {bill['bill_date']}\nTotal: {format_currency(bill['total_amount'])}\nStatus: {bill['payment_status'].upper()}"
        self.bill_info.insert(ctk.END, info)
        for it in bill["items"]:
            subt = float(it["price"]) * int(it["quantity"])
            self.items.insert("", ctk.END, values=(it['product_name'], it["quantity"], f"₹{it['price']:.2f}", f"₹{subt:.2f}"))
        self.items.refresh_view()

    def show_all_bills_dialog(self):
        cid = self.get_selected_customer_id()
        if not cid: return CTkMessagebox(master=self.root, title="Wait", message=f"Select a {self.client_label.lower()}.")
        bills = get_customer_bills(cid)
        win = ctk.CTkToplevel(self.root); win.title("Billing History"); center_toplevel_window(win, 500, 500)
        tree = CTKTreeview(win, columns=("id", "date", "total", "status"), column_widths={"id": 60, "date": 150, "total": 120, "status": 100}, height=15)
        tree.pack(fill=ctk.BOTH, expand=True, padx=20, pady=20)
        for b in bills: tree.insert("", "end", values=(b["id"], b["bill_date"], format_currency(b["total_amount"]), b["payment_status"].upper()))
        tree.refresh_view()

    def add_customer(self): self._customer_form_dialog(f"Add {self.client_label}")
    def edit_customer(self): 
        cid = self.get_selected_customer_id()
        if cid: self._customer_form_dialog(f"Edit {self.client_label}", cid)

    def delete_customer_with_id(self, cid):
        if CTkMessagebox(master=self.root, title="Confirm", message=f"Delete this {self.client_label.lower()}?", option_1="No", option_2="Yes").get() == "Yes":
            execute_query("DELETE FROM customers WHERE id = ?", (cid,))
            self.load_customers()

    def delete_customer(self):
        cid = self.get_selected_customer_id()
        if cid: self.delete_customer_with_id(cid)

    def _customer_form_dialog(self, title, cid=None):
        data = fetch_one("SELECT * FROM customers WHERE id = ?", (cid,)) if cid else {}
        win = ctk.CTkToplevel(self.root); win.title(title); win.geometry("500x600"); center_toplevel_window(win, 500, 600)
        frm = ctk.CTkFrame(win, fg_color="transparent"); frm.pack(fill=ctk.BOTH, expand=True, padx=30, pady=20)
        
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        
        if is_wholesale:
            fields = [
                ("Ledger Name", "name"), 
                ("Contact Details", "phone"), 
                ("GST Number (Optional)", "gst_number"), 
                ("DL No (Optional)", "dl_number"), 
                ("Address", "address")
            ]
        else:
            fields = [
                ("Name", "name"), 
                ("Gender", "gender"), 
                ("DOB (YYYY-MM-DD)", "dob"), 
                ("Address", "address"), 
                ("Email", "email"), 
                ("Phone", "phone")
            ]
            
        ents = {}
        for i, (lbl, key) in enumerate(fields):
            ctk.CTkLabel(frm, text=lbl, font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(5, 2))
            if key == "address":
                ent = ctk.CTkTextbox(frm, height=80, border_width=1)
                ent.pack(fill="x", pady=(0, 10))
                if key in data and data[key]: ent.insert("0.0", data[key])
            else:
                ent = ctk.CTkEntry(frm, height=35); ent.pack(fill="x", pady=(0, 10))
                if key in data and data[key]: ent.insert(0, data[key])
            ents[key] = ent

        def save():
            v = {}
            for k, e in ents.items():
                if isinstance(e, ctk.CTkTextbox):
                    v[k] = e.get("0.0", "end").strip()
                else:
                    v[k] = e.get().strip()
            
            if not v["name"]: return CTkMessagebox(master=win, title="Error", message="Name required.")
            
            if is_wholesale:
                # Wholesale specific columns
                if cid:
                    execute_query(
                        "UPDATE customers SET name=?, phone=?, gst_number=?, dl_number=?, address=?, updated_at=datetime('now','localtime') WHERE id=?",
                        (v["name"], v["phone"], v.get("gst_number", ""), v.get("dl_number", ""), v["address"], cid)
                    )
                else:
                    execute_query(
                        "INSERT INTO customers (name, phone, gst_number, dl_number, address) VALUES (?,?,?,?,?)",
                        (v["name"], v["phone"], v.get("gst_number", ""), v.get("dl_number", ""), v["address"])
                    )
            else:
                # Retail standard columns
                if cid: 
                    execute_query(
                        "UPDATE customers SET name=?, gender=?, dob=?, address=?, email=?, phone=?, updated_at=datetime('now','localtime') WHERE id=?", 
                        (v["name"], v["gender"], v["dob"], v["address"], v["email"], v["phone"], cid)
                    )
                else: 
                    execute_query(
                        "INSERT INTO customers (name, gender, dob, address, email, phone) VALUES (?,?,?,?,?,?)", 
                        (v["name"], v["gender"], v["dob"], v["address"], v["email"], v["phone"])
                    )
            
            win.destroy()
            self.load_customers()
            show_auto_closing_messagebox(master=self.root, title="Success", message=f"{self.client_label} saved successfully!")

        ctk.CTkButton(win, text=f"💾 Save {self.client_label}", fg_color=self.accent_color, height=45, command=save).pack(pady=(0, 30), padx=30, fill="x")

import customtkinter as ctk
# from tkinter import ttk # Removed ttk import
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, record_payment, format_currency, center_toplevel_window
from custom_widgets import CTKTreeview # Import CTKTreeview

class PaymentsWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Payments")
        center_toplevel_window(self.root, 720, 420)

        top = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent"); top.pack(fill=ctk.X)
        ctk.CTkLabel(top, text="Bill:").pack(side=ctk.LEFT)
        # self.bill_var = ctk.StringVar() # No longer needed
        self.bill_cb = ctk.CTkComboBox(top, state="readonly", width=50, values=[]) # Removed textvariable
        self.bill_cb.pack(side=ctk.LEFT, padx=6)

        ctk.CTkLabel(top, text="Amount:").pack(side=ctk.LEFT, padx=(12,4))
        self.amount_var = ctk.StringVar()
        ctk.CTkEntry(top, textvariable=self.amount_var, width=12).pack(side=ctk.LEFT)

        ctk.CTkLabel(top, text="Method:").pack(side=ctk.LEFT, padx=(12,4))
        # self.method_var = ctk.StringVar(value="cash") # No longer needed
        self.method_cb = ctk.CTkComboBox(top, state="readonly",
                                      values=["cash","card","upi","insurance"], width=12) # Removed textvariable
        self.method_cb.pack(side=ctk.LEFT)
        self.method_cb.set("cash") # Set initial value

        ctk.CTkLabel(top, text="Ref:").pack(side=ctk.LEFT, padx=(12,4))
        self.ref_var = ctk.StringVar()
        ctk.CTkEntry(top, textvariable=self.ref_var, width=16).pack(side=ctk.LEFT)

        ctk.CTkButton(top, text="Record Payment", command=self.save_payment).pack(side=ctk.RIGHT)

        # Replaced ttk.Treeview with CTKTreeview
        column_widths = {
            "id": 60,
            "bill": 80,
            "amount": 100,
            "method": 100,
            "date": 160,
            "ref": 140
        }
        self.tree = CTKTreeview(root, columns=("id","bill","amount","method","date","ref"), show="headings", height=14, column_widths=column_widths)
        self.tree.pack(fill=ctk.BOTH, expand=True, padx=8, pady=8)

        self.load_bills(); self.load_payments()

    def load_bills(self):
        rows = fetch_all("""
            SELECT id, bill_date, total_amount, payment_status FROM bills ORDER BY bill_date DESC, id DESC LIMIT 200
        """)
        bill_options = [f"{r['id']} - {r['bill_date']} - {format_currency(r['total_amount'])} ({r['payment_status']})" for r in rows]
        self.bill_cb.configure(values=bill_options)
        if bill_options:
            self.bill_cb.set(bill_options[0]) # Set initial value

    def load_payments(self):
        self.tree._data = [] # Clear internal data
        self.tree.refresh_view() # Clear and redraw

        rows = fetch_all("SELECT id, bill_id as bill, amount, method, payment_date as date, reference as ref FROM payments ORDER BY payment_date DESC")
        for r in rows:
            self.tree.insert("", ctk.END, values=(r["id"], r["bill"], format_currency(r["amount"]), r["method"], r["date"], r.get("ref","")))
        self.tree.refresh_view() # Refresh after inserting all rows

    def save_payment(self):
        # if not self.bill_var.get(): return CTkMessagebox(title="Validation", message="Select a bill", icon="cancel")
        if not self.bill_cb.get(): return CTkMessagebox(title="Validation", message="Select a bill", icon="cancel")
        try:
            amount = float(self.amount_var.get())
            if amount <= 0: raise ValueError()
        except Exception:
            return CTkMessagebox(title="Validation", message="Invalid amount.", icon="cancel")
        # bill_id = int(self.bill_var.get().split(" - ")[0])
        bill_id = int(self.bill_cb.get().split(" - ")[0])
        # pid = record_payment(bill_id, amount, self.method_var.get(), self.ref_var.get().strip())
        pid = record_payment(bill_id, amount, self.method_cb.get(), self.ref_var.get().strip())
        CTkMessagebox(title="Payments", message=f"Payment #{pid} recorded.")
        self.amount_var.set(""); self.ref_var.set("")
        self.load_bills(); self.load_payments()

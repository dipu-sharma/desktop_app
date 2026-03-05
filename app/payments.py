import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, record_payment, format_currency, center_toplevel_window, show_auto_closing_messagebox, get_bill_balance
from app.custome_widget.tree_view import CTKTreeview

class PaymentsWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Payments Management")
        self.root.configure(fg_color="#f8fafc")
        center_toplevel_window(self.root, 1100, 650)

        # Main container with padding
        self.main_container = ctk.CTkFrame(root, fg_color="transparent")
        self.main_container.pack(fill=ctk.BOTH, expand=True, padx=25, pady=25)

        # Header
        self.header_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.header_frame.pack(fill=ctk.X, pady=(0, 20))
        
        self.title_label = ctk.CTkLabel(
            self.header_frame, 
            text="Payment Transactions", 
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#1e293b"
        )
        self.title_label.pack(side=ctk.LEFT)

        # Content area (Split into 2 columns)
        self.content_frame = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.content_frame.pack(fill=ctk.BOTH, expand=True)

        # LEFT COLUMN: Record Payment Form
        self.form_frame = ctk.CTkFrame(self.content_frame, fg_color="#ffffff", corner_radius=12, border_width=1, border_color="#e2e8f0", width=350)
        self.form_frame.pack(side=ctk.LEFT, fill=ctk.Y, padx=(0, 20))
        self.form_frame.pack_propagate(False)

        ctk.CTkLabel(
            self.form_frame, 
            text="New Payment", 
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#334155"
        ).pack(pady=(20, 15), padx=20, anchor="w")

        # Bill Selection
        self.create_label(self.form_frame, "Select Bill")
        self.bill_cb = ctk.CTkComboBox(
            self.form_frame, 
            state="readonly", 
            width=310,
            height=40,
            corner_radius=8,
            command=self.on_bill_selected
        )
        self.bill_cb.pack(pady=(0, 15), padx=20)

        # Balance Info Display
        self.balance_frame = ctk.CTkFrame(self.form_frame, fg_color="#f1f5f9", corner_radius=8)
        self.balance_frame.pack(fill=ctk.X, padx=20, pady=(0, 15))
        
        self.balance_label = ctk.CTkLabel(
            self.balance_frame, 
            text="Outstanding Balance: ₹0.00", 
            font=ctk.CTkFont(size=13, weight="normal"),
            text_color="#475569"
        )
        self.balance_label.pack(pady=10)

        # Amount
        self.create_label(self.form_frame, "Amount")
        self.amount_var = ctk.StringVar()
        self.amount_entry = ctk.CTkEntry(
            self.form_frame, 
            textvariable=self.amount_var, 
            width=310,
            height=40,
            corner_radius=8,
            placeholder_text="0.00"
        )
        self.amount_entry.pack(pady=(0, 15), padx=20)

        # Payment Method
        self.create_label(self.form_frame, "Payment Method")
        self.method_cb = ctk.CTkComboBox(
            self.form_frame, 
            state="readonly",
            values=["Cash", "Card", "UPI", "Bank Transfer", "Insurance"], 
            width=310,
            height=40,
            corner_radius=8
        )
        self.method_cb.pack(pady=(0, 15), padx=20)
        self.method_cb.set("Cash")

        # Reference
        self.create_label(self.form_frame, "Reference / Transaction ID")
        self.ref_var = ctk.StringVar()
        self.ref_entry = ctk.CTkEntry(
            self.form_frame, 
            textvariable=self.ref_var, 
            width=310,
            height=40,
            corner_radius=8,
            placeholder_text="Optional"
        )
        self.ref_entry.pack(pady=(0, 25), padx=20)

        # Save Button
        self.save_btn = ctk.CTkButton(
            self.form_frame, 
            text="Record Payment", 
            height=45,
            width=310,
            corner_radius=8,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=self.save_payment
        )
        self.save_btn.pack(pady=(0, 20), padx=20)

        # RIGHT COLUMN: History
        self.history_frame = ctk.CTkFrame(self.content_frame, fg_color="#ffffff", corner_radius=12, border_width=1, border_color="#e2e8f0")
        self.history_frame.pack(side=ctk.LEFT, fill=ctk.BOTH, expand=True)

        ctk.CTkLabel(
            self.history_frame, 
            text="Recent History", 
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#334155"
        ).pack(pady=(20, 10), padx=20, anchor="w")

        column_widths = {
            "id": 60,
            "bill_id": 80,
            "amount": 120,
            "method": 120,
            "date": 180,
            "reference": 150
        }
        self.tree = CTKTreeview(
            self.history_frame, 
            columns=("id", "bill_id", "amount", "method", "date", "reference"), 
            show="headings", 
            column_widths=column_widths,
            fg_color="transparent"
        )
        self.tree.pack(fill=ctk.BOTH, expand=True, padx=15, pady=(0, 15))

        self.load_bills()
        self.load_payments()

    def create_label(self, parent, text):
        label = ctk.CTkLabel(
            parent, 
            text=text, 
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#64748b"
        )
        label.pack(padx=20, anchor="w", pady=(0, 2))
        return label

    def on_bill_selected(self, event=None):
        try:
            bill_str = self.bill_cb.get()
            if bill_str:
                bill_id = int(bill_str.split(" - ")[0])
                balance = get_bill_balance(bill_id)
                self.balance_label.configure(text=f"Outstanding Balance: {format_currency(balance)}")
                self.amount_var.set(str(balance) if balance > 0 else "")
        except Exception:
            self.balance_label.configure(text="Outstanding Balance: ₹0.00")

    def load_bills(self):
        rows = fetch_all("""
            SELECT id, bill_date, total_amount, payment_status 
            FROM bills 
            WHERE payment_status != 'paid'
            ORDER BY bill_date DESC, id DESC 
            LIMIT 200
        """)
        bill_options = [f"{r['id']} - {r['bill_date']} - {format_currency(r['total_amount'])}" for r in rows]
        self.bill_cb.configure(values=bill_options)
        if bill_options:
            self.bill_cb.set(bill_options[0])
            self.on_bill_selected()
        else:
            self.bill_cb.set("")
            self.balance_label.configure(text="No pending bills")

    def load_payments(self):
        self.tree._data = [] 
        rows = fetch_all("""
            SELECT id, bill_id, amount, method, payment_date as date, reference as ref 
            FROM payments 
            ORDER BY payment_date DESC
            LIMIT 100
        """)
        for r in rows:
            self.tree.insert("", ctk.END, values=(
                r["id"], 
                f"#{r['bill_id']}", 
                format_currency(r["amount"]), 
                r["method"].capitalize(), 
                r["date"], 
                r.get("ref", "") or "-"
            ))
        self.tree.refresh_view()

    def save_payment(self):
        bill_val = self.bill_cb.get()
        if not bill_val:
            return CTkMessagebox(title="Validation Error", message="Please select a bill to record payment.", icon="cancel")
        
        try:
            amount = float(self.amount_var.get())
            if amount <= 0: raise ValueError()
            
            bill_id = int(bill_val.split(" - ")[0])
            balance = get_bill_balance(bill_id)
            
            if amount > balance + 0.01: # Small buffer for float precision
                 if not CTkMessagebox(title="Excess Payment", 
                                   message=f"Amount {format_currency(amount)} exceeds balance {format_currency(balance)}. Continue?", 
                                   icon="warning", option_1="Yes", option_2="No").get() == "Yes":
                     return

        except ValueError:
            return CTkMessagebox(title="Validation Error", message="Please enter a valid positive numeric amount.", icon="cancel")

        method = self.method_cb.get().lower()
        ref = self.ref_var.get().strip()

        try:
            pid = record_payment(bill_id, amount, method, ref)
            show_auto_closing_messagebox(title="Success", message=f"Payment #{pid} recorded successfully.", master=self.root)
            
            self.amount_var.set("")
            self.ref_var.set("")
            self.load_bills()
            self.load_payments()
        except Exception as e:
            CTkMessagebox(title="Error", message=f"Failed to record payment: {str(e)}", icon="cancel")

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from datetime import datetime
from ui_theme import Theme
from utils import add_expense, get_expenses, delete_expense, format_currency, show_auto_closing_messagebox
from app.custome_widget.tree_view import CTKTreeview


class ExpensesWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.categories = ["Rent", "Utilities", "Salaries", "Supplies", "Maintenance", "Marketing", "Other"]
        self.setup_ui()
        self.load_expenses()

    def setup_ui(self):
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=35, pady=(25, 10))

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(
            title_box,
            text="🧾 Operating Expenses",
            font=Theme.get_font(size=22, weight="bold"),
            text_color=Theme.TEXT_MAIN,
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box,
            text="Track overhead costs for accurate ERP Profit & Loss reporting",
            font=Theme.get_font(size=12),
            text_color=Theme.TEXT_MUTED,
        ).pack(anchor="w")

        self.total_lbl = ctk.CTkLabel(
            header,
            text="Total: ₹0.00",
            fg_color=Theme.DANGER_LIGHT,
            text_color=Theme.DANGER_HOVER,
            corner_radius=10,
            padx=14,
            pady=8,
            font=Theme.get_font(size=14, weight="bold"),
        )
        self.total_lbl.pack(side="right")

        content = ctk.CTkFrame(self.master, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=35, pady=10)
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=2)
        content.grid_rowconfigure(0, weight=1)

        # Left Form Card
        form = ctk.CTkFrame(content, fg_color=Theme.BG_CARD, corner_radius=14, border_width=1, border_color=Theme.BORDER)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 14), pady=5)

        ctk.CTkLabel(form, text="Record Expense", font=Theme.get_font(size=17, weight="bold"), text_color=Theme.TEXT_MAIN).pack(anchor="w", padx=22, pady=(22, 14))

        ctk.CTkLabel(form, text="Category", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).pack(anchor="w", padx=22)
        self.cat_var = ctk.StringVar(value=self.categories[0])
        ctk.CTkOptionMenu(form, values=self.categories, variable=self.cat_var, height=38, corner_radius=8).pack(fill="x", padx=22, pady=(4, 14))

        ctk.CTkLabel(form, text="Amount (₹)", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).pack(anchor="w", padx=22)
        self.amount_entry = ctk.CTkEntry(form, placeholder_text="0.00", height=38, corner_radius=8, fg_color=Theme.INPUT_BG)
        self.amount_entry.pack(fill="x", padx=22, pady=(4, 14))

        ctk.CTkLabel(form, text="Date (YYYY-MM-DD)", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).pack(anchor="w", padx=22)
        self.date_entry = ctk.CTkEntry(form, height=38, corner_radius=8, fg_color=Theme.INPUT_BG)
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.date_entry.pack(fill="x", padx=22, pady=(4, 14))

        ctk.CTkLabel(form, text="Description", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).pack(anchor="w", padx=22)
        self.desc_entry = ctk.CTkEntry(form, placeholder_text="e.g. Monthly shop rent", height=38, corner_radius=8, fg_color=Theme.INPUT_BG)
        self.desc_entry.pack(fill="x", padx=22, pady=(4, 22))

        ctk.CTkButton(
            form,
            text="➕ Add Expense",
            height=44,
            corner_radius=10,
            fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER,
            font=Theme.get_font(size=14, weight="bold"),
            command=self.save_expense,
        ).pack(fill="x", padx=22, pady=(0, 22))

        # Right Table Card
        table_card = ctk.CTkFrame(content, fg_color=Theme.BG_CARD, corner_radius=14, border_width=1, border_color=Theme.BORDER)
        table_card.grid(row=0, column=1, sticky="nsew", pady=5)

        cols = ("id", "date", "category", "description", "amount", "actions")
        widths = {"id": 60, "date": 110, "category": 110, "description": 200, "amount": 110, "actions": 80}
        self.tree = CTKTreeview(table_card, columns=cols, column_widths=widths, action_callback=self.on_action)
        self.tree.pack(fill="both", expand=True, padx=20, pady=20)

    def save_expense(self):
        try:
            amt = float(self.amount_entry.get().strip())
            if amt <= 0:
                raise ValueError("Amount must be greater than zero.")
            exp_date = self.date_entry.get().strip() or datetime.now().strftime("%Y-%m-%d")
            datetime.strptime(exp_date, "%Y-%m-%d")
            add_expense(self.cat_var.get(), self.desc_entry.get(), amt, exp_date)
            self.amount_entry.delete(0, "end")
            self.desc_entry.delete(0, "end")
            self.load_expenses()
            show_auto_closing_messagebox(master=self.master, title="Saved", message="Expense recorded.")
        except Exception as e:
            CTkMessagebox(master=self.master, title="Validation Error", message=f"Invalid expense entry: {e}", icon="cancel")

    def load_expenses(self):
        self.tree._data = []
        rows = get_expenses()
        total = 0.0
        for r in rows:
            total += float(r["amount"])
            self.tree.insert("", "end", values=(
                r["id"],
                r["expense_date"],
                r["category"],
                r["description"] or "-",
                format_currency(r["amount"]),
                [("🗑️", "delete")],
            ))
        self.tree.refresh_view()
        self.total_lbl.configure(text=f"Total: {format_currency(total)}")

    def on_action(self, key, row_data):
        if key == "delete":
            exp_id = row_data[0]
            if CTkMessagebox(master=self.master, title="Confirm", message=f"Delete expense #{exp_id}?", option_1="No", option_2="Yes").get() == "Yes":
                delete_expense(exp_id)
                self.load_expenses()

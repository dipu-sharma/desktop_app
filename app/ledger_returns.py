import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from ui_theme import Theme
from utils import (
    fetch_all,
    format_currency,
    get_party_ledger,
    get_outstanding_aging,
    create_sales_return,
    create_purchase_return,
    get_returns,
    show_auto_closing_messagebox,
)
from app.custome_widget.tree_view import CTKTreeview


class LedgerReturnsWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.setup_ui()

    def setup_ui(self):
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=35, pady=(25, 10))

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(
            title_box,
            text="📒 Party Ledger, Aging & Returns",
            font=Theme.get_font(size=22, weight="bold"),
            text_color=Theme.TEXT_MAIN,
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_box,
            text="Debit/Credit statements, 30/60+ day receivable aging, Credit Notes & Debit Notes",
            font=Theme.get_font(size=12),
            text_color=Theme.TEXT_MUTED,
        ).pack(anchor="w")

        self.tab_var = ctk.StringVar(value="Party Ledger")
        seg = ctk.CTkSegmentedButton(
            header,
            values=["Party Ledger", "Outstanding Aging", "Credit / Debit Notes"],
            variable=self.tab_var,
            command=self.switch_tab,
        )
        seg.pack(side="right")

        self.body = ctk.CTkFrame(self.master, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=35, pady=10)
        self.switch_tab("Party Ledger")

    def switch_tab(self, tab_name):
        for w in self.body.winfo_children():
            w.destroy()
        if tab_name == "Party Ledger":
            self._build_ledger_tab()
        elif tab_name == "Outstanding Aging":
            self._build_aging_tab()
        else:
            self._build_returns_tab()

    def _build_ledger_tab(self):
        top = ctk.CTkFrame(self.body, fg_color=Theme.BG_CARD, corner_radius=12, border_width=1, border_color=Theme.BORDER)
        top.pack(fill="x", pady=(0, 12))

        self.party_type_var = ctk.StringVar(value="Customer")
        ctk.CTkSegmentedButton(
            top, values=["Customer", "Supplier"], variable=self.party_type_var, command=lambda _v: self._reload_parties()
        ).pack(side="left", padx=20, pady=14)

        self.party_var = ctk.StringVar(value="Select Party")
        self.party_menu = ctk.CTkOptionMenu(top, variable=self.party_var, values=["Select Party"], width=260, command=lambda _v: self._load_party_statement())
        self.party_menu.pack(side="left", padx=10, pady=14)

        self.closing_lbl = ctk.CTkLabel(
            top,
            text="Closing Balance: ₹0.00",
            fg_color=Theme.ACCENT_LIGHT,
            text_color=Theme.ACCENT_HOVER,
            corner_radius=8,
            padx=12,
            pady=6,
            font=Theme.get_font(size=13, weight="bold"),
        )
        self.closing_lbl.pack(side="right", padx=20)

        card = ctk.CTkFrame(self.body, fg_color=Theme.BG_CARD, corner_radius=12, border_width=1, border_color=Theme.BORDER)
        card.pack(fill="both", expand=True)
        self.ledger_tree = CTKTreeview(
            card,
            columns=("date", "ref", "particular", "debit", "credit", "balance"),
            column_widths={"date": 150, "ref": 140, "particular": 220, "debit": 110, "credit": 110, "balance": 120},
        )
        self.ledger_tree.pack(fill="both", expand=True, padx=20, pady=20)
        self._reload_parties()

    def _reload_parties(self):
        tbl = "customers" if self.party_type_var.get() == "Customer" else "suppliers"
        rows = fetch_all(f"SELECT id, name FROM {tbl} ORDER BY name ASC")
        vals = [f"{r['id']} - {r['name']}" for r in rows] or ["No records"]
        self.party_menu.configure(values=vals)
        self.party_var.set(vals[0])
        if rows:
            self._load_party_statement()

    def _load_party_statement(self):
        val = self.party_var.get()
        if " - " not in val:
            return
        pid = int(val.split(" - ")[0])
        ptype = "customer" if self.party_type_var.get() == "Customer" else "supplier"
        res = get_party_ledger(ptype, pid)
        self.ledger_tree._data = []
        for e in res["entries"]:
            self.ledger_tree.insert("", "end", values=(
                e["date"], e["ref"], e["particular"],
                format_currency(e["debit"]), format_currency(e["credit"]), format_currency(e["balance"])
            ))
        self.ledger_tree.refresh_view()
        self.closing_lbl.configure(text=f"Closing Balance: {format_currency(res['closing_balance'])}")

    def _build_aging_tab(self):
        card = ctk.CTkFrame(self.body, fg_color=Theme.BG_CARD, corner_radius=12, border_width=1, border_color=Theme.BORDER)
        card.pack(fill="both", expand=True)
        tree = CTKTreeview(
            card,
            columns=("id", "customer", "0_30_days", "31_60_days", "60+_days", "total_due"),
            column_widths={"id": 60, "customer": 240, "0_30_days": 130, "31_60_days": 130, "60+_days": 130, "total_due": 140},
        )
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        for r in get_outstanding_aging():
            tree.insert("", "end", values=(
                r["id"], r["name"], format_currency(r["d0_30"]), format_currency(r["d31_60"]),
                format_currency(r["d60_plus"]), format_currency(r["total_due"])
            ))
        tree.refresh_view()

    def _build_returns_tab(self):
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_columnconfigure(1, weight=2)
        self.body.grid_rowconfigure(0, weight=1)

        form = ctk.CTkFrame(self.body, fg_color=Theme.BG_CARD, corner_radius=12, border_width=1, border_color=Theme.BORDER)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        ctk.CTkLabel(form, text="Issue Credit / Debit Note", font=Theme.get_font(size=16, weight="bold")).pack(anchor="w", padx=20, pady=(20, 12))
        self.ret_type_var = ctk.StringVar(value="Sales Return (CN)")
        ctk.CTkSegmentedButton(form, values=["Sales Return (CN)", "Purchase Return (DN)"], variable=self.ret_type_var).pack(fill="x", padx=20, pady=(0, 12))

        self.ref_id_ent = ctk.CTkEntry(form, placeholder_text="Bill ID / Purchase ID (e.g. 1)", height=36)
        self.ref_id_ent.pack(fill="x", padx=20, pady=6)
        self.prod_id_ent = ctk.CTkEntry(form, placeholder_text="Product ID (e.g. P001)", height=36)
        self.prod_id_ent.pack(fill="x", padx=20, pady=6)
        self.qty_ent = ctk.CTkEntry(form, placeholder_text="Return Quantity", height=36)
        self.qty_ent.pack(fill="x", padx=20, pady=6)
        self.price_ent = ctk.CTkEntry(form, placeholder_text="Unit Price (₹)", height=36)
        self.price_ent.pack(fill="x", padx=20, pady=6)
        self.reason_ent = ctk.CTkEntry(form, placeholder_text="Reason (e.g. Damaged / Expired)", height=36)
        self.reason_ent.pack(fill="x", padx=20, pady=6)

        ctk.CTkButton(
            form, text="✅ Record Return", height=42, fg_color=Theme.ACCENT, hover_color=Theme.ACCENT_HOVER,
            font=Theme.get_font(weight="bold"), command=self._submit_return
        ).pack(fill="x", padx=20, pady=(16, 20))

        table_card = ctk.CTkFrame(self.body, fg_color=Theme.BG_CARD, corner_radius=12, border_width=1, border_color=Theme.BORDER)
        table_card.grid(row=0, column=1, sticky="nsew")
        self.ret_tree = CTKTreeview(
            table_card,
            columns=("note_no", "type", "ref_id", "date", "total", "reason"),
            column_widths={"note_no": 130, "type": 130, "ref_id": 70, "date": 150, "total": 110, "reason": 160},
        )
        self.ret_tree.pack(fill="both", expand=True, padx=20, pady=20)
        self._load_returns()

    def _load_returns(self):
        self.ret_tree._data = []
        for r in get_returns():
            self.ret_tree.insert("", "end", values=(
                r["return_number"], r["return_type"], r["reference_id"], r["return_date"],
                format_currency(r["total_amount"]), r.get("reason") or "-"
            ))
        self.ret_tree.refresh_view()

    def _submit_return(self):
        try:
            ref_id = int(self.ref_id_ent.get().strip())
            pid = self.prod_id_ent.get().strip()
            qty = int(self.qty_ent.get().strip())
            price = float(self.price_ent.get().strip())
            reason = self.reason_ent.get().strip()
            items = [{"product_id": pid, "quantity": qty, "price": price}]
            if self.ret_type_var.get().startswith("Sales"):
                create_sales_return(ref_id, items, reason)
            else:
                create_purchase_return(ref_id, items, reason)
            self._load_returns()
            show_auto_closing_messagebox(master=self.master, title="Saved", message="Return note recorded and stock updated.")
        except Exception as e:
            CTkMessagebox(master=self.master, title="Return Error", message=str(e), icon="cancel")

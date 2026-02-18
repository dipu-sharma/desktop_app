import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from customtkinter import CTkFont
from datetime import datetime, timedelta
from utils import fetch_all, fetch_one, center_toplevel_window, format_currency, execute_query, create_bill, update_bill
from app.custome_widget.tree_view import CTKTreeview
import traceback

class SalesWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.edit_id = None
        
        self.is_wholesaler = getattr(self.app, 'current_sub_business_type', 'Retail') == 'Wholesale'
        self.client_label = "Retailer" if self.is_wholesaler else "Customer"
        
        self.accent_color = "#3b82f6"
        self.text_main = "#1e293b"
        self.text_muted = "#64748b"
        self.card_bg = "#ffffff"
        self.border_color = "#e2e8f0"

        self.setup_ui()

    def setup_ui(self):
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(20, 10))
        
        title_text = "💰 Wholesale POS" if self.is_wholesaler else "💰 Retail POS"
        self.title_lbl = ctk.CTkLabel(header, text=title_text, font=ctk.CTkFont(size=20, weight="bold"), text_color=self.text_main)
        self.title_lbl.pack(side="left")

        tab_nav = ctk.CTkFrame(self.master, fg_color="transparent")
        tab_nav.pack(fill="x", padx=25, pady=5)
        
        self.tab_btns = {}
        for tab in ["New Sale", "Sales History"]:
            btn = ctk.CTkButton(
                tab_nav, text=tab, width=140, height=38, corner_radius=10,
                fg_color="transparent", text_color=self.text_muted, hover_color="#f1f5f9",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda t=tab: self.switch_tab(t)
            )
            btn.pack(side="left", padx=(0, 8))
            self.tab_btns[tab] = btn

        self.content_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)
        self.switch_tab("New Sale")

    def switch_tab(self, tab_name):
        for widget in self.content_frame.winfo_children(): widget.destroy()
        for name, btn in self.tab_btns.items():
            if name == tab_name: btn.configure(fg_color=self.card_bg, text_color=self.accent_color, border_width=1, border_color=self.border_color)
            else: btn.configure(fg_color="transparent", text_color=self.text_muted, border_width=0)
        if tab_name == "New Sale": self.setup_new_sale()
        else: self.setup_history()

    def setup_new_sale(self):
        self.content_frame.grid_columnconfigure(0, weight=3); self.content_frame.grid_columnconfigure(1, weight=2); self.content_frame.grid_rowconfigure(0, weight=1)
        
        cart_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        cart_card.grid(row=0, column=0, sticky="nsew", padx=(25, 10), pady=10)
        
        cart_header = ctk.CTkFrame(cart_card, fg_color="transparent")
        cart_header.pack(fill="x", padx=20, pady=15)
        ctk.CTkLabel(cart_header, text="🛒 Items in Cart", font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        ctk.CTkButton(cart_header, text="➕ Add", width=80, height=32, fg_color=self.accent_color, command=self.add_product_dialog).pack(side="right")
        ctk.CTkButton(cart_header, text="✏️ Edit", width=80, height=32, fg_color="#f1f5f9", text_color=self.text_main, command=self.edit_item_dialog).pack(side="right", padx=5)
        ctk.CTkButton(cart_header, text="🗑️", width=40, height=32, fg_color="#fff1f2", text_color="#e11d48", command=self.remove_item).pack(side="right", padx=5)

        self.cart_tree = CTKTreeview(cart_card, columns=("product", "qty", "price", "total", "pid"), column_widths={"product": 250, "qty": 80, "price": 100, "total": 120, "pid": 0}, height=15)
        self.cart_tree.set_visible_columns(["product", "qty", "price", "total"])
        self.cart_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        right_panel = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 25), pady=10)

        client_card = ctk.CTkFrame(right_panel, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        client_card.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(client_card, text=f"👤 {self.client_label} Details", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=20, pady=(15, 10))
        self.client_name = ctk.CTkEntry(client_card, placeholder_text="Name", height=38); self.client_name.pack(fill="x", padx=20, pady=5)
        self.client_phone = ctk.CTkEntry(client_card, placeholder_text="Phone", height=38); self.client_phone.pack(fill="x", padx=20, pady=(5, 20))

        total_card = ctk.CTkFrame(right_panel, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        total_card.pack(fill="both", expand=True)
        ctk.CTkLabel(total_card, text="💳 Summary", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=20, pady=(15, 10))
        self.subtotal_lbl = self._create_summary_row(total_card, "Subtotal", "₹0.00")
        self.tax_lbl = self._create_summary_row(total_card, "Tax", "₹0.00")
        ctk.CTkFrame(total_card, height=1, fg_color=self.border_color).pack(fill="x", padx=20, pady=15)
        self.grand_total_lbl = ctk.CTkLabel(total_card, text="₹0.00", font=ctk.CTkFont(size=32, weight="bold"), text_color=self.accent_color)
        self.grand_total_lbl.pack(pady=10)

        self.process_btn = ctk.CTkButton(total_card, text="🚀 Complete Sale", height=50, corner_radius=10, fg_color="#10b981", hover_color="#059669", font=ctk.CTkFont(size=15, weight="bold"), command=self.handle_checkout)
        self.process_btn.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(total_card, text="🆕 New Order", height=40, corner_radius=10, fg_color="#f8fafc", text_color=self.text_main, border_width=1, border_color=self.border_color, command=self.reset_form).pack(fill="x", padx=20, pady=(0, 20))

        if self.edit_id:
            self.title_lbl.configure(text=f"✏️ Editing Bill #{self.edit_id}")
            self.process_btn.configure(text="💾 Update Invoice")

    def _create_summary_row(self, parent, label, value):
        row = ctk.CTkFrame(parent, fg_color="transparent"); row.pack(fill="x", padx=20, pady=2)
        ctk.CTkLabel(row, text=label, text_color=self.text_muted).pack(side="left")
        val_lbl = ctk.CTkLabel(row, text=value, font=ctk.CTkFont(weight="bold")); val_lbl.pack(side="right"); return val_lbl

    def reset_form(self): self.edit_id = None; self.switch_tab("New Sale")

    def handle_checkout(self):
        if not self.cart_tree._data: return CTkMessagebox(master=self.master, title="Wait", message="Cart is empty.")
        name = self.client_name.get().strip() or "Walk-in Customer"; phone = self.client_phone.get().strip()
        try:
            cust = fetch_one("SELECT id FROM customers WHERE name = ? OR phone = ?", (name, phone))
            c_id = cust["id"] if cust else execute_query("INSERT INTO customers (name, phone) VALUES (?, ?)", (name, phone))
            items = [{"product_id": r[4], "quantity": int(r[1]), "price": float(r[2])} for r in self.cart_tree._data]
            if self.edit_id: update_bill(self.edit_id, c_id, items); CTkMessagebox(master=self.master, title="Updated", message=f"Invoice #{self.edit_id} updated.")
            else: b_id = create_bill(c_id, items); CTkMessagebox(master=self.master, title="Success", message=f"Invoice #{b_id} created.")
            self.reset_form()
        except Exception as e: traceback.print_exc(); CTkMessagebox(master=self.master, title="Error", message=str(e))

    def setup_history(self):
        card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        card.pack(fill="both", expand=True, padx=25, pady=20)
        
        ctk.CTkLabel(card, text="Recent Transactions", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=15)

        cols = ("id", "date", "customer", "amount", "actions")
        self.hist_tree = CTKTreeview(card, columns=cols, column_widths={"id": 70, "date": 180, "customer": 250, "amount": 120, "actions": 120}, action_callback=self.on_history_action)
        self.hist_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        bills = fetch_all("SELECT b.id, b.bill_date, c.name, b.total_amount FROM bills b JOIN customers c ON b.customer_id = c.id ORDER BY b.id DESC LIMIT 100")
        for b in bills:
            # Enhanced Icons: Blue for view, Amber for edit
            actions = [("👁️", "view"), ("✏️", "edit")]
            self.hist_tree.insert("", "end", values=(b["id"], b["bill_date"], b["name"], f"₹{b['total_amount']:,.2f}", actions))
        self.hist_tree.refresh_view()

    def on_history_action(self, key, row_data):
        b_id = row_data[0]
        if key == "view": self.view_bill_details(b_id)
        elif key == "edit": self.load_bill_for_edit(b_id)

    def view_bill_details(self, b_id):
        dialog = ctk.CTkToplevel(self.master); dialog.title(f"Invoice #{b_id}"); center_toplevel_window(dialog, 550, 700); self.master.after(100, dialog.grab_set)
        dialog.configure(fg_color="#f8fafc")
        
        bill = fetch_one("SELECT b.*, c.name, c.phone FROM bills b JOIN customers c ON b.customer_id = c.id WHERE b.id = ?", (b_id,))
        items = fetch_all("SELECT bi.*, p.name FROM bill_items bi JOIN products p ON bi.product_id = p.id WHERE bi.bill_id = ?", (b_id,))
        
        # Paper-like container
        paper = ctk.CTkFrame(dialog, fg_color="white", corner_radius=0, border_width=1, border_color="#e2e8f0")
        paper.pack(fill="both", expand=True, padx=40, pady=40)
        
        ctk.CTkLabel(paper, text="INVOICE", font=ctk.CTkFont(size=24, weight="bold"), text_color=self.accent_color).pack(pady=(30, 5))
        ctk.CTkLabel(paper, text=f"No: #{b_id}  |  Date: {bill['bill_date']}", text_color=self.text_muted).pack()
        
        info = ctk.CTkFrame(paper, fg_color="transparent"); info.pack(fill="x", padx=30, pady=30)
        ctk.CTkLabel(info, text=f"Bill To:\n{bill['name']}\n{bill['phone'] or ''}", justify="left", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        
        # Table Header
        t_head = ctk.CTkFrame(paper, fg_color="#f1f5f9", height=35); t_head.pack(fill="x", padx=20)
        ctk.CTkLabel(t_head, text="Item Description", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=10)
        ctk.CTkLabel(t_head, text="Amount", font=ctk.CTkFont(size=11, weight="bold")).pack(side="right", padx=10)
        
        # Items
        scroll = ctk.CTkScrollableFrame(paper, fg_color="transparent", height=250); scroll.pack(fill="x", padx=20)
        for it in items:
            row = ctk.CTkFrame(scroll, fg_color="transparent"); row.pack(fill="x", pady=5)
            ctk.CTkLabel(row, text=f"{it['name']} x {it['quantity']}", font=ctk.CTkFont(size=13)).pack(side="left")
            ctk.CTkLabel(row, text=f"₹{it['quantity']*it['price']:,.2f}", font=ctk.CTkFont(size=13, weight="bold")).pack(side="right")
            ctk.CTkFrame(scroll, height=1, fg_color="#f1f5f9").pack(fill="x")
            
        # Total
        footer = ctk.CTkFrame(paper, fg_color="transparent"); footer.pack(fill="x", padx=30, pady=30)
        ctk.CTkLabel(footer, text="TOTAL AMOUNT", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left")
        ctk.CTkLabel(footer, text=f"₹{bill['total_amount']:,.2f}", font=ctk.CTkFont(size=22, weight="bold"), text_color=self.accent_color).pack(side="right")
        
        ctk.CTkButton(dialog, text="Close Preview", fg_color=self.text_main, command=dialog.destroy).pack(pady=(0, 20))

    def load_bill_for_edit(self, b_id):
        try:
            bill = fetch_one("SELECT b.*, c.name, c.phone FROM bills b JOIN customers c ON b.customer_id = c.id WHERE b.id = ?", (b_id,))
            items = fetch_all("SELECT bi.*, p.name FROM bill_items bi JOIN products p ON bi.product_id = p.id WHERE bi.bill_id = ?", (b_id,))
            self.edit_id = b_id; self.switch_tab("New Sale")
            self.client_name.delete(0, "end"); self.client_name.insert(0, bill["name"])
            self.client_phone.delete(0, "end"); self.client_phone.insert(0, bill["phone"] or "")
            self.cart_tree._data = []
            for it in items: self.cart_tree.insert("", "end", values=(it["name"], it["quantity"], f"{it['price']:.2f}", f"{it['quantity']*it['price']:.2f}", it["product_id"]))
            self.cart_tree.refresh_view(); self.update_totals()
        except Exception as e: CTkMessagebox(master=self.master, title="Error", message=str(e))

    def _open_product_dialog(self, title, initial_values=None, callback=None):
        products = fetch_all("SELECT id, name, product_price, batch_number FROM products ORDER BY name")
        if not products: return CTkMessagebox(master=self.master, title="Error", message="No products.")
        dialog = ctk.CTkToplevel(self.master); dialog.title(title); center_toplevel_window(dialog, 450, 400); self.master.after(100, dialog.grab_set)
        cont = ctk.CTkFrame(dialog, fg_color="transparent"); cont.pack(fill="both", expand=True, padx=30, pady=30)
        ctk.CTkLabel(cont, text="Choose Product:").pack(anchor="w")
        prod_var = ctk.StringVar(value=f"{initial_values[4]} - {initial_values[0]}" if initial_values else "Select Product")
        options = [f"{p['id']} - {p['name']} ({p.get('batch_number','-')})" for p in products]
        prod_menu = ctk.CTkOptionMenu(cont, variable=prod_var, values=options, width=350); prod_menu.pack(pady=(0, 15))
        ctk.CTkLabel(cont, text="Quantity:").pack(anchor="w")
        qty_ent = ctk.CTkEntry(cont, height=35); qty_ent.pack(fill="x", pady=(0, 15)); qty_ent.insert(0, str(initial_values[1]) if initial_values else "1")
        ctk.CTkLabel(cont, text="Price:").pack(anchor="w")
        price_ent = ctk.CTkEntry(cont, height=35); price_ent.pack(fill="x", pady=(0, 25))
        if initial_values: price_ent.insert(0, str(initial_values[2]))
        def on_change(v):
            if not initial_values:
                p_id = v.split(" - ")[0]; p = next((m for m in products if str(m["id"]) == p_id), None)
                if p: price_ent.delete(0, "end"); price_ent.insert(0, str(p["product_price"]))
        prod_menu.configure(command=on_change)
        def submit():
            try:
                if prod_var.get() == "Select Product": return
                p_id = prod_var.get().split(" - ")[0]; name = prod_var.get().split(" - ")[1].split(" (")[0]
                qty = int(qty_ent.get()); price = float(price_ent.get()); callback(name, qty, price, p_id); dialog.destroy()
            except: CTkMessagebox(master=dialog, title="Error", message="Invalid entry.")
        ctk.CTkButton(cont, text="Confirm", fg_color=self.accent_color, command=submit).pack(fill="x")

    def add_product_dialog(self):
        def on_add(n, q, p, i): self.cart_tree.insert("", "end", values=(n, q, f"{p:.2f}", f"{q*p:.2f}", i)); self.cart_tree.refresh_view(); self.update_totals()
        self._open_product_dialog("Add Product", callback=on_add)

    def edit_item_dialog(self):
        sel = self.cart_tree.selection()
        if not sel: return
        idx = sel[0]; vals = self.cart_tree.item(idx, "values")
        def on_upd(n, q, p, i): self.cart_tree._data[idx] = [n, q, f"{p:.2f}", f"{q*p:.2f}", i]; self.cart_tree.refresh_view(); self.update_totals()
        self._open_product_dialog("Edit Item", initial_values=vals, callback=on_upd)

    def remove_item(self):
        sel = self.cart_tree.selection()
        if sel: self.cart_tree.delete(sel[0]); self.update_totals()

    def update_totals(self):
        total = sum(float(r[3]) for r in self.cart_tree._data)
        self.subtotal_lbl.configure(text=f"₹{total:,.2f}"); self.grand_total_lbl.configure(text=f"₹{total:,.2f}")

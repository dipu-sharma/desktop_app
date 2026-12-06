import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from customtkinter import CTkFont
from datetime import datetime, timedelta
from utils import fetch_all, fetch_one, center_toplevel_window, format_currency, execute_query, create_bill, update_bill, record_payment, show_auto_closing_messagebox, get_bill_balance, save_draft, get_all_drafts, get_draft_details, delete_draft
from app.custome_widget.tree_view import CTKTreeview
from app.enums import SubBusinessType, PaymentMethod
import traceback

from ui_theme import Theme

class SalesWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.edit_id = None
        self.active_draft_id = None
        
        # Check if wholesale from either sub_type or main business type
        sub_type = getattr(self.app, 'current_sub_business_type', '')
        main_type = getattr(self.app, 'current_business_type', '')
        self.is_wholesaler = (sub_type == SubBusinessType.WHOLESALE.value or SubBusinessType.WHOLESALE.value in main_type)
        
        self.client_label = "Retailer" if self.is_wholesaler else "Customer"
        self.billing_type_text = "Wholesale Billing" if self.is_wholesaler else "Retail Billing"
        
        self.setup_ui()

    def setup_ui(self):
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=35, pady=(30, 15))
        
        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left")
        title_text = f"💰 {self.billing_type_text}"
        self.title_lbl = ctk.CTkLabel(
            title_box, 
            text=title_text, 
            font=Theme.get_font(size=22, weight="bold"), 
            text_color=Theme.TEXT_MAIN
        )
        self.title_lbl.pack(anchor="w")
        ctk.CTkLabel(
            title_box,
            text="Create invoices, resume saved drafts, and review recent sales",
            font=Theme.get_font(size=12),
            text_color=Theme.TEXT_MUTED
        ).pack(anchor="w")

        tab_nav = ctk.CTkFrame(self.master, fg_color="transparent")
        tab_nav.pack(fill="x", padx=35, pady=5)
        
        self.tab_btns = {}
        for tab in ["New Sale", "Drafts", "Sales History"]:
            btn = ctk.CTkButton(
                tab_nav, text=tab, width=160, height=42, corner_radius=12,
                fg_color="transparent", text_color=Theme.TEXT_MUTED, hover_color="#f1f5f9",
                font=Theme.get_font(size=14, weight="bold"),
                command=lambda t=tab: self.switch_tab(t)
            )
            btn.pack(side="left", padx=(0, 10))
            self.tab_btns[tab] = btn

        self.content_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)
        self.switch_tab("New Sale")

    def switch_tab(self, tab_name):
        for widget in self.content_frame.winfo_children(): widget.destroy()
        for name, btn in self.tab_btns.items():
            if name == tab_name: btn.configure(fg_color=Theme.BG_CARD, text_color=Theme.ACCENT, border_width=1, border_color=Theme.BORDER)
            else: btn.configure(fg_color="transparent", text_color=Theme.TEXT_MUTED, border_width=0)
        
        if tab_name == "New Sale": self.setup_new_sale()
        elif tab_name == "Drafts": self.setup_drafts()
        else: self.setup_history()

    def setup_new_sale(self):
        self.content_frame.grid_columnconfigure(0, weight=3); self.content_frame.grid_columnconfigure(1, weight=2); self.content_frame.grid_rowconfigure(0, weight=1)
        
        cart_card = ctk.CTkFrame(self.content_frame, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER)
        cart_card.grid(row=0, column=0, sticky="nsew", padx=(35, 12), pady=15)
        
        cart_header = ctk.CTkFrame(cart_card, fg_color="transparent")
        cart_header.pack(fill="x", padx=25, pady=20)
        ctk.CTkLabel(cart_header, text="🛒 Items in Cart", font=Theme.get_font(size=16, weight="bold")).pack(side="left")
        
        ctk.CTkButton(cart_header, text="➕ Add", width=90, height=36, fg_color=Theme.ACCENT, command=self.add_product_dialog, font=Theme.get_font(weight="bold")).pack(side="right")
        ctk.CTkButton(cart_header, text="✏️ Edit", width=90, height=36, fg_color="#f8fafc", text_color=Theme.TEXT_MAIN, border_width=1, border_color=Theme.BORDER, command=self.edit_item_dialog, font=Theme.get_font(weight="bold")).pack(side="right", padx=8)
        ctk.CTkButton(cart_header, text="🗑️", width=45, height=36, fg_color="#fff1f2", text_color=Theme.DANGER, command=self.remove_item).pack(side="right", padx=5)

        self.cart_tree = CTKTreeview(cart_card, columns=("product", "qty", "price", "total", "pid"), column_widths={"product": 300, "qty": 100, "price": 120, "total": 140, "pid": 0}, height=15)
        self.cart_tree.set_visible_columns(["product", "qty", "price", "total"])
        self.cart_tree.pack(fill="both", expand=True, padx=25, pady=(0, 25))
        self.cart_tree.action_callback = None # No actions in cart tree, use buttons above

        right_panel = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(12, 35), pady=15)

        client_card = ctk.CTkFrame(right_panel, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER)
        client_card.pack(fill="x", pady=(0, 15))
        ctk.CTkLabel(client_card, text=f"👤 {self.client_label} Details", font=Theme.get_font(weight="bold")).pack(anchor="w", padx=25, pady=(20, 15))
        
        if self.is_wholesaler:
            customers = fetch_all("SELECT id, name FROM customers ORDER BY name ASC")
            options = [f"{c['id']} - {c['name']}" for c in customers]
            self.ledger_cb = ctk.CTkComboBox(client_card, values=options, height=45, width=320, corner_radius=10)
            self.ledger_cb.set("Select Ledger (Buyer)")
            self.ledger_cb.pack(fill="x", padx=25, pady=(5, 25))
            self.client_name = self.ledger_cb 
        else:
            self.client_name = ctk.CTkEntry(client_card, placeholder_text="Customer Name", height=45, corner_radius=10); self.client_name.pack(fill="x", padx=25, pady=8)
            self.client_phone = ctk.CTkEntry(client_card, placeholder_text="Phone Number", height=45, corner_radius=10); self.client_phone.pack(fill="x", padx=25, pady=(8, 25))

        total_card = ctk.CTkFrame(right_panel, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER)
        total_card.pack(fill="both", expand=True)
        ctk.CTkLabel(total_card, text="💳 Summary", font=Theme.get_font(weight="bold")).pack(anchor="w", padx=25, pady=(20, 10))

        type_row = ctk.CTkFrame(total_card, fg_color="transparent")
        type_row.pack(fill="x", padx=25, pady=(0, 8))
        ctk.CTkLabel(type_row, text="Bill Type", text_color=Theme.TEXT_MUTED, font=Theme.get_font()).pack(side="left")
        self.bill_type_var = ctk.StringVar(value="GST Invoice")
        self.bill_type_seg = ctk.CTkSegmentedButton(
            type_row,
            values=["GST Invoice", "Estimate Bill"],
            variable=self.bill_type_var,
            command=lambda _v: self.update_totals(),
        )
        self.bill_type_seg.pack(side="right")
        
        self.subtotal_lbl = self._create_summary_row(total_card, "Subtotal", "₹0.00")
        self.tax_lbl = self._create_summary_row(total_card, "Tax (GST)", "₹0.00")

        disc_row = ctk.CTkFrame(total_card, fg_color="transparent")
        disc_row.pack(fill="x", padx=25, pady=4)
        ctk.CTkLabel(disc_row, text="Discount (₹)", text_color=Theme.TEXT_MUTED, font=Theme.get_font()).pack(side="left")
        self.discount_entry = ctk.CTkEntry(disc_row, width=100, height=30, placeholder_text="0.00", justify="right")
        self.discount_entry.pack(side="right")
        self.discount_entry.insert(0, "0")
        self.discount_entry.bind("<KeyRelease>", lambda _e: self.update_totals())
        
        ctk.CTkFrame(total_card, height=1, fg_color=Theme.BORDER).pack(fill="x", padx=25, pady=20)
        
        self.grand_total_lbl = ctk.CTkLabel(total_card, text="₹0.00", font=Theme.get_font(size=36, weight="bold"), text_color=Theme.ACCENT)
        self.grand_total_lbl.pack(pady=15)

        self.process_btn = ctk.CTkButton(
            total_card, 
            text="🚀 Complete Transaction", 
            height=55, 
            corner_radius=12, 
            fg_color=Theme.SUCCESS, 
            hover_color="#059669", 
            font=Theme.get_font(size=16, weight="bold"), 
            command=self.handle_checkout
        )
        self.process_btn.pack(fill="x", padx=25, pady=10)

        # Save as Draft Button
        self.draft_btn = ctk.CTkButton(
            total_card, 
            text="💾 Save as Draft", 
            height=45, 
            corner_radius=12, 
            fg_color="#fef3c7", 
            text_color="#92400e", 
            border_width=1, 
            border_color="#fde68a",
            font=Theme.get_font(weight="bold"),
            command=self.handle_save_draft
        )
        self.draft_btn.pack(fill="x", padx=25, pady=5)
        
        ctk.CTkButton(
            total_card, 
            text="🆕 Reset Cart", 
            height=45, 
            corner_radius=12, 
            fg_color="#f8fafc", 
            text_color=Theme.TEXT_MAIN, 
            border_width=1, 
            border_color=Theme.BORDER, 
            command=self.reset_form,
            font=Theme.get_font(weight="bold")
        ).pack(fill="x", padx=25, pady=(5, 25))

        if self.edit_id:
            self.title_lbl.configure(text=f"✏️ Editing Invoice #{self.edit_id}")
            self.process_btn.configure(text="💾 Update Invoice")
            self.draft_btn.configure(state="disabled")
        
        if self.active_draft_id:
            self.title_lbl.configure(text=f"📝 Resuming Draft #{self.active_draft_id}")

    def _create_summary_row(self, parent, label, value):
        row = ctk.CTkFrame(parent, fg_color="transparent"); row.pack(fill="x", padx=25, pady=4)
        ctk.CTkLabel(row, text=label, text_color=Theme.TEXT_MUTED, font=Theme.get_font()).pack(side="left")
        val_lbl = ctk.CTkLabel(row, text=value, font=Theme.get_font(weight="bold")); val_lbl.pack(side="right"); return val_lbl

    def handle_save_draft(self):
        if not self.cart_tree._data:
            return CTkMessagebox(master=self.master, title="Empty Cart", message="Add some items before saving a draft.")
        
        c_id = None
        c_name = ""
        c_phone = ""

        if self.is_wholesaler:
            ledger_val = self.client_name.get().strip()
            if ledger_val and " - " in ledger_val:
                c_id = int(ledger_val.split(" - ")[0])
                c_name = ledger_val.split(" - ")[1]
        else:
            c_name = self.client_name.get().strip()
            c_phone = self.client_phone.get().strip()

        items = [{"product_id": r[4], "quantity": int(r[1]), "price": float(r[2])} for r in self.cart_tree._data]
        
        try:
            if self.active_draft_id:
                delete_draft(self.active_draft_id)
                
            draft_id = save_draft(c_id, c_name, c_phone, items)
            show_auto_closing_messagebox(master=self.master, title="Success", message=f"Draft #{draft_id} saved successfully.")
            self.reset_form()
        except Exception as e:
            CTkMessagebox(master=self.master, title="Error", message=f"Failed to save draft: {e}")

    def setup_drafts(self):
        card = ctk.CTkFrame(self.content_frame, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER)
        card.pack(fill="both", expand=True, padx=35, pady=20)
        
        ctk.CTkLabel(card, text="Saved Draft Bills", font=Theme.get_font(size=18, weight="bold")).pack(anchor="w", padx=25, pady=20)

        cols = ("id", "date", "customer", "actions")
        self.draft_tree = CTKTreeview(card, columns=cols, column_widths={"id": 80, "date": 200, "customer": 300, "actions": 150}, action_callback=self.on_draft_action)
        self.draft_tree.pack(fill="both", expand=True, padx=25, pady=(0, 25))
        
        drafts = get_all_drafts()
        for d in drafts:
            customer_info = d["customer_name"] or "Walk-in"
            if d["customer_phone"]: customer_info += f" ({d['customer_phone']})"
            actions = [("📂 Resume", "resume"), ("🗑️", "delete")]
            self.draft_tree.insert("", "end", values=(d["id"], d["draft_date"], customer_info, actions))
        self.draft_tree.refresh_view()

    def on_draft_action(self, key, row_data):
        draft_id = row_data[0]
        if key == "resume":
            self.load_draft_for_billing(draft_id)
        elif key == "delete":
            if CTkMessagebox(master=self.master, title="Confirm", message=f"Delete draft #{draft_id}?", option_1="No", option_2="Yes").get() == "Yes":
                delete_draft(draft_id)
                self.setup_drafts()

    def load_draft_for_billing(self, draft_id):
        details = get_draft_details(draft_id)
        if not details: return
        
        # We don't call reset_form because it switches tab
        self.edit_id = None
        self.active_draft_id = draft_id
        self.switch_tab("New Sale")
        
        if self.is_wholesaler and details["customer_id"]:
            self.ledger_cb.set(f"{details['customer_id']} - {details['customer_name']}")
        elif not self.is_wholesaler:
            self.client_name.delete(0, "end")
            self.client_name.insert(0, details["customer_name"] or "")
            self.client_phone.delete(0, "end")
            self.client_phone.insert(0, details["customer_phone"] or "")
            
        self.cart_tree._data = []
        for it in details["items"]:
            total = it["quantity"] * it["price"]
            self.cart_tree.insert("", "end", values=(it["product_name"], it["quantity"], f"{it['price']:.2f}", f"{total:.2f}", it["product_id"]))
        
        self.cart_tree.refresh_view()
        self.update_totals()

    def reset_form(self): self.edit_id = None; self.active_draft_id = None; self.switch_tab("New Sale")

    def handle_checkout(self):
        if not self.cart_tree._data:
            return CTkMessagebox(master=self.master, title="Wait", message="Cart is empty.")
        
        if self.edit_id:
            balance = get_bill_balance(self.edit_id)
            if balance <= 0:
                return CTkMessagebox(master=self.master, title="Already Paid", message="Payment already done for this invoice.")

        if self.is_wholesaler:
            ledger_val = self.client_name.get().strip()
            if not ledger_val or " - " not in ledger_val:
                return CTkMessagebox(master=self.master, title="Wait", message="Please select a valid Ledger (Buyer).")
            c_id = int(ledger_val.split(" - ")[0])
            name = ledger_val.split(" - ")[1]
            phone = "" 
        else:
            name = self.client_name.get().strip() or "Walk-in Customer"
            phone = self.client_phone.get().strip()
            cust = fetch_one("SELECT id FROM customers WHERE name = ? OR phone = ?", (name, phone))
            c_id = cust["id"] if cust else execute_query("INSERT INTO customers (name, phone) VALUES (?, ?)", (name, phone))

        subtotal, tax_amt, discount_amt, total_amount = self._calculate_cart_totals()

        payment_dialog = PaymentDialog(self.master, total_amount, name, self.is_wholesaler)
        self.master.wait_window(payment_dialog)

        if not payment_dialog.payment_confirmed:
            return

        try:
            items = [{"product_id": r[4], "quantity": int(r[1]), "price": float(r[2])} for r in self.cart_tree._data]
            b_type = "ESTIMATE" if self.bill_type_var.get() == "Estimate Bill" else "GST_INVOICE"
            
            if self.edit_id:
                update_bill(self.edit_id, c_id, items, discount=discount_amt, bill_type=b_type)
                b_id = self.edit_id
            else:
                b_id = create_bill(c_id, items, discount=discount_amt, bill_type=b_type)

            for p_method, p_amount, p_ref in payment_dialog.payments_to_record:
                if p_amount > 0:
                    record_payment(b_id, p_amount, p_method, p_ref)

            if self.active_draft_id:
                delete_draft(self.active_draft_id)

            show_auto_closing_messagebox(master=self.master, title="Success", message=f"Invoice #{b_id} processed successfully.")
            self.reset_form()
        except Exception as e:
            traceback.print_exc()
            CTkMessagebox(master=self.master, title="Error", message=str(e))

    def setup_history(self):
        card = ctk.CTkFrame(self.content_frame, fg_color=Theme.BG_CARD, corner_radius=12, border_width=1, border_color=Theme.BORDER)
        card.pack(fill="both", expand=True, padx=25, pady=20)
        
        ctk.CTkLabel(card, text="Recent Transactions", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=20, pady=15)

        cols = ("id", "date", "customer", "amount", "actions")
        self.hist_tree = CTKTreeview(card, columns=cols, column_widths={"id": 70, "date": 180, "customer": 250, "amount": 120, "actions": 120}, action_callback=self.on_history_action)
        self.hist_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        bills = fetch_all("SELECT b.id, b.bill_date, COALESCE(c.name, 'Walk-in Customer') AS name, b.total_amount FROM bills b LEFT JOIN customers c ON b.customer_id = c.id ORDER BY b.id DESC LIMIT 100")
        for b in bills:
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
        
        bill = fetch_one("SELECT b.*, COALESCE(c.name, 'Walk-in Customer') AS name, c.phone, COALESCE(c.gst_number, '') AS gst_number FROM bills b LEFT JOIN customers c ON b.customer_id = c.id WHERE b.id = ?", (b_id,))
        items = fetch_all("SELECT bi.*, p.name FROM bill_items bi JOIN products p ON bi.product_id = p.id WHERE bi.bill_id = ?", (b_id,))
        
        paper = ctk.CTkFrame(dialog, fg_color="white", corner_radius=0, border_width=1, border_color="#e2e8f0")
        paper.pack(fill="both", expand=True, padx=40, pady=40)
        
        is_est = (bill.get("bill_type") == "ESTIMATE")
        if is_est:
            title_text = "ESTIMATE / QUOTATION"
        else:
            title_text = "WHOLESALE GST INVOICE" if self.is_wholesaler else "RETAIL GST INVOICE"
        inv_no = bill.get("invoice_number") or f"#{b_id}"
        ctk.CTkLabel(paper, text=title_text, font=ctk.CTkFont(size=22, weight="bold"), text_color=Theme.ACCENT).pack(pady=(25, 5))
        ctk.CTkLabel(paper, text=f"No: {inv_no}  |  Date: {bill['bill_date']}", text_color=Theme.TEXT_MUTED).pack()
        
        info = ctk.CTkFrame(paper, fg_color="transparent"); info.pack(fill="x", padx=30, pady=24)
        client_tag = "Billed To (Retailer):" if self.is_wholesaler else "Billed To (Customer):"
        gst_line = f"\nGSTIN: {bill['gst_number']}" if bill.get("gst_number") else ""
        ctk.CTkLabel(info, text=f"{client_tag}\n{bill['name']}\n{bill['phone'] or ''}{gst_line}", justify="left", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        
        t_head = ctk.CTkFrame(paper, fg_color="#f1f5f9", height=35); t_head.pack(fill="x", padx=20)
        ctk.CTkLabel(t_head, text="Item Description", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=10)
        ctk.CTkLabel(t_head, text="Amount", font=ctk.CTkFont(size=11, weight="bold")).pack(side="right", padx=10)
        
        scroll = ctk.CTkScrollableFrame(paper, fg_color="transparent", height=250); scroll.pack(fill="x", padx=20)
        for it in items:
            row = ctk.CTkFrame(scroll, fg_color="transparent"); row.pack(fill="x", pady=5)
            ctk.CTkLabel(row, text=f"{it['name']} x {it['quantity']}", font=ctk.CTkFont(size=13)).pack(side="left")
            ctk.CTkLabel(row, text=f"₹{it['quantity']*it['price']:,.2f}", font=ctk.CTkFont(size=13, weight="bold")).pack(side="right")
            ctk.CTkFrame(scroll, height=1, fg_color="#f1f5f9").pack(fill="x")
            
        footer = ctk.CTkFrame(paper, fg_color="transparent"); footer.pack(fill="x", padx=30, pady=20)
        sub_val = float(bill.get("subtotal_amount") or 0) or sum(float(it["quantity"]) * float(it["price"]) for it in items)
        tax_val = float(bill.get("tax_amount") or 0)
        disc_val = float(bill.get("discount_amount") or 0)
        ctk.CTkLabel(footer, text=f"Subtotal: ₹{sub_val:,.2f}   |   Tax: ₹{tax_val:,.2f}   |   Discount: -₹{disc_val:,.2f}", text_color=Theme.TEXT_MUTED, font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(0, 8))
        tot_row = ctk.CTkFrame(footer, fg_color="transparent"); tot_row.pack(fill="x")
        ctk.CTkLabel(tot_row, text="TOTAL AMOUNT", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left")
        ctk.CTkLabel(tot_row, text=f"₹{bill['total_amount']:,.2f}", font=ctk.CTkFont(size=22, weight="bold"), text_color=Theme.ACCENT).pack(side="right")
        
        btn_row = ctk.CTkFrame(dialog, fg_color="transparent"); btn_row.pack(pady=(0, 20))
        ctk.CTkButton(btn_row, text="🖨️ Export HTML Invoice", fg_color=Theme.ACCENT, command=lambda: self._export_html_invoice(bill, items)).pack(side="left", padx=8)
        ctk.CTkButton(btn_row, text="Close Preview", fg_color=Theme.TEXT_MAIN, command=dialog.destroy).pack(side="left", padx=8)

    def _export_html_invoice(self, bill, items):
        import tkinter.filedialog, webbrowser, html as html_mod
        inv_no = bill.get("invoice_number") or f"INV-{bill['id']}"
        path = tkinter.filedialog.asksaveasfilename(defaultextension=".html", initialfile=f"{inv_no}.html", filetypes=[("HTML Invoice", "*.html")])
        if not path:
            return
        rows_html = "".join(
            f"<tr><td>{html_mod.escape(str(it['name']))}</td><td>{it['quantity']}</td><td>₹{float(it['price']):,.2f}</td><td>₹{float(it['quantity'])*float(it['price']):,.2f}</td></tr>"
            for it in items
        )
        sub_val = float(bill.get("subtotal_amount") or 0) or sum(float(it["quantity"]) * float(it["price"]) for it in items)
        tax_val = float(bill.get("tax_amount") or 0)
        disc_val = float(bill.get("discount_amount") or 0)
        content = f"""<!doctype html><html><head><meta charset='utf-8'><title>{html_mod.escape(inv_no)}</title>
        <style>body{{font-family:Segoe UI,sans-serif;max-width:720px;margin:40px auto;color:#1e293b}}table{{width:100%;border-collapse:collapse;margin:20px 0}}th,td{{border-bottom:1px solid #e2e8f0;padding:10px;text-align:left}}th{{background:#f8fafc}}.tot{{text-align:right;font-size:18px;font-weight:bold}}</style>
        </head><body><h2>DS_APP Invoice {html_mod.escape(inv_no)}</h2><p>Date: {html_mod.escape(str(bill['bill_date']))}<br>Customer: {html_mod.escape(str(bill['name']))}</p>
        <table><thead><tr><th>Item</th><th>Qty</th><th>Price</th><th>Amount</th></tr></thead><tbody>{rows_html}</tbody></table>
        <p class='tot'>Subtotal: ₹{sub_val:,.2f}<br>Tax: ₹{tax_val:,.2f}<br>Discount: -₹{disc_val:,.2f}<br>Grand Total: ₹{float(bill['total_amount']):,.2f}</p></body></html>"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        webbrowser.open(path)

    def load_bill_for_edit(self, b_id):
        try:
            bill = fetch_one("SELECT b.*, COALESCE(c.name, 'Walk-in Customer') AS name, c.phone FROM bills b LEFT JOIN customers c ON b.customer_id = c.id WHERE b.id = ?", (b_id,))
            items = fetch_all("SELECT bi.*, p.name FROM bill_items bi JOIN products p ON bi.product_id = p.id WHERE bi.bill_id = ?", (b_id,))
            self.edit_id = b_id; self.switch_tab("New Sale")
            if self.is_wholesaler:
                self.ledger_cb.set(f"{bill['customer_id']} - {bill['name']}")
            else:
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
        ctk.CTkButton(cont, text="Confirm", fg_color=Theme.ACCENT, command=submit).pack(fill="x")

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

    def _calculate_cart_totals(self):
        subtotal = 0.0
        total_tax = 0.0
        is_estimate = getattr(self, "bill_type_var", None) is not None and self.bill_type_var.get() == "Estimate Bill"
        for r in self.cart_tree._data:
            line_sub = float(r[3])
            subtotal += line_sub
            if not is_estimate:
                tax_row = fetch_one(
                    "SELECT COALESCE(t.rate, 0) AS rate FROM products p LEFT JOIN taxes t ON p.tax_id = t.id WHERE p.id = ?",
                    (r[4],),
                )
                rate = float(tax_row["rate"]) if tax_row else 0.0
                total_tax += round(line_sub * (rate / 100.0), 2)
        try:
            discount = max(0.0, float(self.discount_entry.get().strip() or 0))
        except Exception:
            discount = 0.0
        grand = max(0.0, subtotal + total_tax - discount)
        return round(subtotal, 2), round(total_tax, 2), round(discount, 2), round(grand, 2)

    def update_totals(self):
        subtotal, total_tax, _discount, grand = self._calculate_cart_totals()
        self.subtotal_lbl.configure(text=f"₹{subtotal:,.2f}")
        self.tax_lbl.configure(text=f"₹{total_tax:,.2f}")
        self.grand_total_lbl.configure(text=f"₹{grand:,.2f}")

class PaymentDialog(ctk.CTkToplevel):
    def __init__(self, master, amount, customer_name, is_wholesale=False):
        super().__init__(master)
        self.title("Secure Checkout")
        center_toplevel_window(self, 550, 750)
        self.after(100, self.grab_set)
        self.resizable(False, False)
        
        self.total_amount = amount
        self.customer_name = customer_name
        self.is_wholesale = is_wholesale
        self.payment_confirmed = False
        self.payments_to_record = [] 
        
        self.configure(fg_color=Theme.BG_MAIN)
        self.setup_ui()

    def setup_ui(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=35, pady=30)
        
        # Header
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))
        title = "Wholesale Checkout" if self.is_wholesale else "Retail Checkout"
        ctk.CTkLabel(header, text=title, font=Theme.get_font(size=24, weight="bold"), text_color=Theme.TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(header, text=f"Customer: {self.customer_name}", text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=14)).pack(anchor="w")
        
        # Amount Summary Card
        amount_card = ctk.CTkFrame(container, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER)
        amount_card.pack(fill="x", pady=(0, 25))
        
        ctk.CTkLabel(amount_card, text="TOTAL BILL AMOUNT", font=Theme.get_font(size=11, weight="bold"), text_color=Theme.TEXT_MUTED).pack(pady=(20, 0))
        ctk.CTkLabel(amount_card, text=f"₹{self.total_amount:,.2f}", font=Theme.get_font(size=42, weight="bold"), text_color=Theme.ACCENT).pack(pady=(0, 20))

        # Payment Selection Area
        ctk.CTkLabel(container, text="Select Payment Method:", font=Theme.get_font(weight="bold", size=14)).pack(anchor="w", pady=(0, 12))
        
        self.method_var = ctk.StringVar(value=PaymentMethod.CASH.value)
        methods_frame = ctk.CTkFrame(container, fg_color="transparent")
        methods_frame.pack(fill="x")
        
        display_methods = [
            (PaymentMethod.CASH.value, "💵 Cash"),
            (PaymentMethod.UPI.value, "📱 UPI/QR"),
            (PaymentMethod.CARD.value, "💳 Card"),
            ("credit", "🏦 Credit (Partial)")
        ]
        
        for i, (m_val, m_text) in enumerate(display_methods):
            methods_frame.grid_columnconfigure(i, weight=1)
            btn = ctk.CTkRadioButton(
                methods_frame, 
                text=m_text, 
                variable=self.method_var, 
                value=m_val, 
                command=self.toggle_payment_view,
                font=Theme.get_font(size=13)
            )
            btn.grid(row=0, column=i, pady=5)

        # Dynamic Payment View
        self.dynamic_frame = ctk.CTkFrame(container, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER, height=280)
        self.dynamic_frame.pack(fill="x", pady=20)
        self.dynamic_frame.pack_propagate(False)

        # Footer Actions
        footer = ctk.CTkFrame(container, fg_color="transparent")
        footer.pack(fill="x", side="bottom")
        
        self.btn_confirm = ctk.CTkButton(
            footer, 
            text="✅ FINALIZE TRANSACTION", 
            height=55, 
            corner_radius=12,
            fg_color=Theme.SUCCESS, 
            hover_color="#059669", 
            font=Theme.get_font(size=16, weight="bold"), 
            command=self.confirm
        )
        self.btn_confirm.pack(fill="x", pady=(0, 12))
        
        ctk.CTkButton(
            footer, 
            text="Cancel & Return", 
            height=40, 
            fg_color="transparent", 
            text_color=Theme.DANGER, 
            hover_color="#fef2f2", 
            font=Theme.get_font(weight="bold"),
            command=self.destroy
        ).pack(fill="x")

        self.toggle_payment_view()

    def toggle_payment_view(self):
        for widget in self.dynamic_frame.winfo_children():
            widget.destroy()
            
        method = self.method_var.get()
        
        if method == PaymentMethod.UPI.value:
            self._setup_upi_view()
        elif method == "credit":
            self._setup_credit_view()
        else:
            self._setup_standard_view(method)

    def _setup_upi_view(self):
        # QR Code Container
        qr_container = ctk.CTkFrame(self.dynamic_frame, fg_color="transparent")
        qr_container.pack(expand=True, fill="both", padx=20, pady=20)
        
        # Simulated QR Code (Modern Style)
        qr_box = ctk.CTkFrame(qr_container, width=160, height=160, fg_color="white", border_width=2, border_color=Theme.SIDEBAR_BG)
        qr_box.pack(pady=(0, 15))
        qr_box.pack_propagate(False)
        
        # Grid pattern to look like QR
        for r in range(8):
            for c in range(8):
                if (r+c) % 2 == 0 or (r < 3 and c < 3) or (r > 4 and c > 4) or (r < 3 and c > 4):
                    ctk.CTkFrame(qr_box, width=18, height=18, fg_color=Theme.SIDEBAR_BG if (r+c)%3!=0 else Theme.ACCENT, corner_radius=2).place(x=c*20+2, y=r*20+2)
        
        ctk.CTkLabel(qr_container, text=f"SCAN TO PAY ₹{self.total_amount:,.2f}", font=Theme.get_font(size=14, weight="bold"), text_color=Theme.TEXT_MAIN).pack()
        ctk.CTkLabel(qr_container, text="UPI ID: business@pay", font=Theme.get_font(size=12), text_color=Theme.TEXT_MUTED).pack()
        
        self.ref_entry = ctk.CTkEntry(qr_container, placeholder_text="Enter Transaction ID (UTR)", height=45, corner_radius=10)
        self.ref_entry.pack(fill="x", pady=(15, 0))

    def _setup_credit_view(self):
        content = ctk.CTkFrame(self.dynamic_frame, fg_color="transparent")
        content.pack(expand=True, fill="both", padx=40, pady=30)
        
        ctk.CTkLabel(content, text="PARTIAL PAYMENT / CREDIT", font=Theme.get_font(weight="bold")).pack(anchor="w")
        
        self.pay_now_entry = ctk.CTkEntry(content, height=50, font=Theme.get_font(size=20, weight="bold"), placeholder_text="Amount Paying Now")
        self.pay_now_entry.pack(fill="x", pady=10)
        self.pay_now_entry.insert(0, str(self.total_amount / 2)) # Default 50%
        
        self.balance_lbl = ctk.CTkLabel(content, text=f"Remaining Credit: ₹{self.total_amount / 2:,.2f}", text_color=Theme.DANGER, font=Theme.get_font(weight="bold"))
        self.balance_lbl.pack(anchor="w")
        
        self.pay_now_entry.bind("<KeyRelease>", self._update_credit_balance)
        
        self.credit_method = ctk.CTkComboBox(content, values=["Cash", "UPI", "Card"], height=40)
        self.credit_method.set("Cash")
        self.credit_method.pack(fill="x", pady=(20, 0))

    def _update_credit_balance(self, event=None):
        try:
            val = float(self.pay_now_entry.get() or 0)
            balance = self.total_amount - val
            self.balance_lbl.configure(text=f"Remaining Credit: ₹{max(0, balance):,.2f}")
        except: pass

    def _setup_standard_view(self, method):
        content = ctk.CTkFrame(self.dynamic_frame, fg_color="transparent")
        content.pack(expand=True, fill="both", padx=40, pady=40)
        
        label_text = "Received Amount:" if method == PaymentMethod.CASH.value else "Payment Ref:"
        ctk.CTkLabel(content, text=label_text, font=Theme.get_font(weight="bold", size=14)).pack(anchor="w")
        
        if method == PaymentMethod.CASH.value:
            self.cash_received = ctk.CTkEntry(content, height=55, font=Theme.get_font(size=24, weight="bold"))
            self.cash_received.pack(fill="x", pady=15)
            self.cash_received.insert(0, str(self.total_amount))
            self.cash_received.focus()
        else:
            self.ref_entry = ctk.CTkEntry(content, placeholder_text="Ref Number / Last 4 Digits", height=50)
            self.ref_entry.pack(fill="x", pady=15)

    def confirm(self):
        method = self.method_var.get()
        try:
            if method == "credit":
                pay_now = float(self.pay_now_entry.get())
                if pay_now >= self.total_amount:
                    return CTkMessagebox(master=self, title="Notice", message="For full payment, please select Cash/UPI/Card.")
                self.payments_to_record = [(self.credit_method.get().lower(), pay_now, "Partial Payment")]
            elif method == PaymentMethod.UPI.value:
                ref = self.ref_entry.get().strip()
                self.payments_to_record = [(PaymentMethod.UPI.value, self.total_amount, ref)]
            elif method == PaymentMethod.CASH.value:
                amt = float(self.cash_received.get())
                if amt < self.total_amount:
                    if CTkMessagebox(master=self, title="Amount Warning", message="Amount is less than total. Record as Partial Credit?", option_1="No", option_2="Yes").get() == "Yes":
                        self.payments_to_record = [(PaymentMethod.CASH.value, amt, "Partial Cash")]
                    else: return
                else:
                    self.payments_to_record = [(PaymentMethod.CASH.value, self.total_amount, "")]
            else: # Card
                ref = self.ref_entry.get().strip()
                self.payments_to_record = [(PaymentMethod.CARD.value, self.total_amount, ref)]
                
            self.payment_confirmed = True
            self.destroy()
        except Exception as e:
            return CTkMessagebox(master=self, title="Error", message=f"Invalid entry: {e}")

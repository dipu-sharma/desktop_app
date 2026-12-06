import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, fetch_one, create_purchase, update_purchase, format_currency, center_toplevel_window, show_auto_closing_messagebox
from app.custome_widget.tree_view import CTKTreeview
from app.enums import SubBusinessType
import traceback

class PurchasesWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.edit_id = None # Track if we are editing an existing purchase
        
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        self.supplier_label = "Manufacturer" if is_wholesale else "Supplier"
        
        # Colors & Styling
        self.accent_color = "#3b82f6"
        self.text_main = "#1e293b"
        self.text_muted = "#64748b"
        self.card_bg = "#ffffff"
        self.border_color = "#e2e8f0"

        # UI Setup
        self.setup_ui()
        self.load_suppliers()

    def setup_ui(self):
        # Top Container (Two Columns: New Order & Last Bill)
        top_grid = ctk.CTkFrame(self.master, fg_color="transparent")
        top_grid.pack(fill="x", padx=25, pady=(20, 10))
        top_grid.grid_columnconfigure(0, weight=2)
        top_grid.grid_columnconfigure(1, weight=1)

        # 1. Left: Order Details
        self.order_details_card = ctk.CTkFrame(top_grid, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        self.order_details_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        
        self.order_title = ctk.CTkLabel(self.order_details_card, text="📦 New Purchase Order", font=ctk.CTkFont(size=16, weight="bold"))
        self.order_title.pack(anchor="w", padx=20, pady=(15, 10))

        # Supplier
        supp_row = ctk.CTkFrame(self.order_details_card, fg_color="transparent")
        supp_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(supp_row, text=f"{self.supplier_label}:", width=80, anchor="w").pack(side="left")
        self.supplier_var = ctk.StringVar(value=f"Select {self.supplier_label}")
        self.supplier_menu = ctk.CTkOptionMenu(
            supp_row, variable=self.supplier_var, width=250,
            command=self.on_supplier_selected
        )
        self.supplier_menu.pack(side="left")

        # Notes & Bill Type
        notes_row = ctk.CTkFrame(self.order_details_card, fg_color="transparent")
        notes_row.pack(fill="x", padx=20, pady=(5, 10))
        ctk.CTkLabel(notes_row, text="Notes:", width=80, anchor="w").pack(side="left")
        self.notes_entry = ctk.CTkEntry(notes_row, placeholder_text="Order details...", height=35)
        self.notes_entry.pack(side="left", fill="x", expand=True)

        type_row = ctk.CTkFrame(self.order_details_card, fg_color="transparent")
        type_row.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkLabel(type_row, text="Bill Type:", width=80, anchor="w").pack(side="left")
        self.bill_type_var = ctk.StringVar(value="GST Invoice")
        self.bill_type_seg = ctk.CTkSegmentedButton(
            type_row,
            values=["GST Invoice", "Estimate Bill"],
            variable=self.bill_type_var,
            command=lambda _v: self.update_total(),
        )
        self.bill_type_seg.pack(side="left", padx=(0, 15))
        ctk.CTkLabel(type_row, text="Discount (₹):", anchor="w").pack(side="left", padx=(10, 5))
        self.discount_entry = ctk.CTkEntry(type_row, width=90, height=30, justify="right")
        self.discount_entry.insert(0, "0")
        self.discount_entry.pack(side="left")
        self.discount_entry.bind("<KeyRelease>", lambda _e: self.update_total())

        # 2. Right: Last Bill Info
        self.last_bill_card = ctk.CTkFrame(top_grid, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color, cursor="hand2")
        self.last_bill_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        self.last_bill_card.bind("<Button-1>", lambda e: self.load_purchase_for_edit())
        
        ctk.CTkLabel(self.last_bill_card, text="📜 Last Purchase Info", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=20, pady=(15, 5))
        self.last_bill_info = ctk.CTkLabel(self.last_bill_card, text=f"Select a {self.supplier_label.lower()} to view history", text_color=self.text_muted, justify="left", wraplength=250)
        self.last_bill_info.pack(anchor="w", padx=20, pady=5)
        self.last_bill_info.bind("<Button-1>", lambda e: self.load_purchase_for_edit())
        
        self.click_tip = ctk.CTkLabel(self.last_bill_card, text="(Click to edit this bill)", font=ctk.CTkFont(size=10, slant="italic"), text_color="gray")

        # Items Table Card
        table_card = ctk.CTkFrame(self.master, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)

        table_header = ctk.CTkFrame(table_card, fg_color="transparent")
        table_header.pack(fill="x", padx=20, pady=15)
        ctk.CTkLabel(table_header, text="Items List", font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        
        ctk.CTkButton(table_header, text="➕ Add Item", width=100, command=self.add_item_dialog, fg_color=self.accent_color).pack(side="right", padx=5)
        ctk.CTkButton(table_header, text="✏️ Edit Item", width=100, command=self.edit_item_dialog, fg_color="#f1f5f9", text_color=self.text_main).pack(side="right", padx=5)
        ctk.CTkButton(table_header, text="🗑️ Remove", width=80, command=self.remove_selected, fg_color="#fff1f2", text_color="#e11d48").pack(side="right", padx=5)

        self.cols = ("product", "qty", "price", "subtotal", "mid")
        col_widths = {"product": 300, "qty": 100, "price": 120, "subtotal": 150, "mid": 0}
        self.items_tree = CTKTreeview(table_card, columns=self.cols, column_widths=col_widths, height=12)
        self.items_tree.set_visible_columns(["product", "qty", "price", "subtotal"])
        self.items_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Bottom Summary
        summary = ctk.CTkFrame(self.master, fg_color="transparent")
        summary.pack(fill="x", padx=25, pady=(5, 25))

        self.total_lbl = ctk.CTkLabel(summary, text="Grand Total: ₹0.00", font=ctk.CTkFont(size=20, weight="bold"), text_color=self.accent_color)
        self.total_lbl.pack(side="left")

        self.save_btn = ctk.CTkButton(
            summary, text="✅ Save Purchase Order", width=200, height=45, corner_radius=10,
            fg_color="#10b981", hover_color="#059669", font=ctk.CTkFont(size=14, weight="bold"),
            command=self.save_purchase
        )
        self.save_btn.pack(side="right")

        self.new_btn = ctk.CTkButton(
            summary, text="🆕 New Order", width=120, height=45, corner_radius=10,
            fg_color="#f8fafc", text_color=self.text_main, border_width=1, border_color=self.border_color,
            command=self.reset_form
        )
        self.new_btn.pack(side="right", padx=10)

    def load_suppliers(self):
        try:
            rows = fetch_all("SELECT id, name FROM suppliers ORDER BY name")
            vals = [f"{r['id']} - {r['name']}" for r in rows]
            if vals: self.supplier_menu.configure(values=vals)
        except: pass

    def on_supplier_selected(self, val):
        self.edit_id = None
        self.order_title.configure(text="📦 New Purchase Order")
        self.save_btn.configure(text="✅ Save Purchase Order")
        
        try:
            s_id = val.split(" - ")[0]
            last_p = fetch_one("""
                SELECT id, purchase_date, total_amount, notes 
                FROM purchases 
                WHERE supplier_id = ? 
                ORDER BY purchase_date DESC LIMIT 1
            """, (s_id,))
            
            if last_p:
                self.last_purchase_data = last_p
                info = f"Order ID: #{last_p['id']}\nDate: {last_p['purchase_date']}\nAmount: {format_currency(last_p['total_amount'])}"
                self.last_bill_info.configure(text=info, text_color=self.text_main)
                self.click_tip.pack(anchor="w", padx=20)
            else:
                self.last_purchase_data = None
                self.last_bill_info.configure(text="No previous purchases found.", text_color=self.text_muted)
                self.click_tip.pack_forget()
        except:
            self.last_bill_info.configure(text="Error loading history.")

    def load_purchase_for_edit(self):
        if not hasattr(self, 'last_purchase_data') or not self.last_purchase_data:
            return

        p = self.last_purchase_data
        msg = CTkMessagebox(master=self.master, title="Edit Bill", message=f"Do you want to edit Purchase Order #{p['id']}?", option_1="No", option_2="Yes")
        if msg.get() != "Yes": return

        self.edit_id = p['id']
        self.order_title.configure(text=f"✏️ Editing Purchase Order #{self.edit_id}")
        self.save_btn.configure(text="💾 Update Purchase Order")
        
        # Load Notes
        self.notes_entry.delete(0, "end")
        self.notes_entry.insert(0, p['notes'] or "")

        # Load Items
        try:
            items = fetch_all("""
                SELECT pi.product_id, p.name, pi.quantity, pi.price 
                FROM purchase_items pi
                JOIN products p ON pi.product_id = p.id
                WHERE pi.purchase_id = ?
            """, (self.edit_id,))
            
            self.items_tree._data = []
            for it in items:
                subt = it['quantity'] * it['price']
                self.items_tree.insert("", "end", values=(it['name'], it['quantity'], f"{it['price']:.2f}", f"{subt:.2f}", it['product_id']))
            
            self.items_tree.refresh_view()
            self.update_total()
        except Exception as e:
            CTkMessagebox(master=self.master, title="Error", message=f"Failed to load items: {e}")

    def reset_form(self):
        self.edit_id = None
        self.order_title.configure(text="📦 New Purchase Order")
        self.save_btn.configure(text="✅ Save Purchase Order")
        self.items_tree._data = []
        self.items_tree.refresh_view()
        self.update_total()
        self.notes_entry.delete(0, "end")
        self.supplier_var.set(f"Select {self.supplier_label}")
        self.last_bill_info.configure(text=f"Select a {self.supplier_label.lower()} to view history", text_color=self.text_muted)
        self.click_tip.pack_forget()

    def _open_dialog(self, title, initial_values=None, callback=None):
        products = fetch_all("SELECT id, name, product_price FROM products ORDER BY name")
        if not products: return CTkMessagebox(master=self.master, title="Error", message="No products found.")

        dialog = ctk.CTkToplevel(self.master)
        dialog.title(title)
        center_toplevel_window(dialog, 450, 400)
        self.master.after(100, dialog.grab_set)

        container = ctk.CTkFrame(dialog, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=30)

        ctk.CTkLabel(container, text="Select Product:").pack(anchor="w")
        
        default_prod = "Select Product"
        if initial_values:
            default_prod = f"{initial_values[4]} - {initial_values[0]}"
            
        prod_var = ctk.StringVar(value=default_prod)
        prod_menu = ctk.CTkOptionMenu(container, variable=prod_var, values=[f"{m['id']} - {m['name']}" for m in products], width=350)
        prod_menu.pack(pady=(0, 15))

        ctk.CTkLabel(container, text="Quantity:").pack(anchor="w")
        qty_ent = ctk.CTkEntry(container, height=35)
        qty_ent.pack(fill="x", pady=(0, 15))
        qty_ent.insert(0, str(initial_values[1]) if initial_values else "1")

        ctk.CTkLabel(container, text="Purchase Price (per unit):").pack(anchor="w")
        price_ent = ctk.CTkEntry(container, height=35)
        price_ent.pack(fill="x", pady=(0, 25))
        if initial_values:
            price_ent.insert(0, str(initial_values[2]))

        def on_prod_change(v):
            if not initial_values: # Only auto-fill if adding new
                p_id = v.split(" - ")[0]
                p = next((m for m in products if str(m["id"]) == p_id), None)
                if p: 
                    price_ent.delete(0, "end")
                    price_ent.insert(0, str(p["product_price"]))
        prod_menu.configure(command=on_prod_change)

        def submit():
            try:
                if prod_var.get() == "Select Product": throw
                mid = prod_var.get().split(" - ")[0]
                name = prod_var.get().split(" - ")[1]
                qty = int(qty_ent.get())
                price = float(price_ent.get())
                callback(name, qty, price, mid)
                dialog.destroy()
            except: CTkMessagebox(master=dialog, title="Error", message="Invalid entry.")

        btn_txt = "Update Item" if initial_values else "Add Item"
        ctk.CTkButton(container, text=btn_txt, fg_color=self.accent_color, command=submit).pack(fill="x")

    def add_item_dialog(self):
        def on_add(name, qty, price, mid):
            subt = qty * price
            self.items_tree.insert("", "end", values=(name, qty, f"{price:.2f}", f"{subt:.2f}", mid))
            self.items_tree.refresh_view()
            self.update_total()
        self._open_dialog("Add Purchase Item", callback=on_add)

    def edit_item_dialog(self):
        sel = self.items_tree.selection()
        if not sel:
            return CTkMessagebox(master=self.master, title="Wait", message="Please select an item to edit.")
        
        idx = sel[0]
        vals = self.items_tree.item(idx, "values")
        
        def on_update(name, qty, price, mid):
            subt = qty * price
            self.items_tree._data[idx] = [name, qty, f"{price:.2f}", f"{subt:.2f}", mid]
            self.items_tree.refresh_view()
            self.update_total()
        
        self._open_dialog("Edit Item", initial_values=vals, callback=on_update)

    def remove_selected(self):
        sel = self.items_tree.selection()
        if sel: self.items_tree.delete(sel[0]); self.update_total()

    def update_total(self):
        subtotal = 0.0
        total_tax = 0.0
        is_estimate = getattr(self, "bill_type_var", None) is not None and self.bill_type_var.get() == "Estimate Bill"
        for row in self.items_tree._data:
            try:
                line_sub = float(row[3])
                subtotal += line_sub
                if not is_estimate:
                    tax_row = fetch_one(
                        "SELECT COALESCE(t.rate, 0) AS rate FROM products p LEFT JOIN taxes t ON p.tax_id = t.id WHERE p.id = ?",
                        (str(row[4]),),
                    )
                    rate = float(tax_row["rate"]) if tax_row else 0.0
                    total_tax += round(line_sub * (rate / 100.0), 2)
            except Exception:
                pass
        try:
            discount = max(0.0, float(self.discount_entry.get().strip() or 0))
        except Exception:
            discount = 0.0
        grand = max(0.0, subtotal + total_tax - discount)
        self.total_lbl.configure(
            text=f"Subtotal: {format_currency(subtotal)}  |  GST: {format_currency(total_tax)}  |  Grand Total: {format_currency(grand)}"
        )

    def save_purchase(self):
        if self.supplier_var.get() == f"Select {self.supplier_label}": return CTkMessagebox(master=self.master, title="Error", message=f"Select {self.supplier_label.lower()}.")
        if not self.items_tree._data: return CTkMessagebox(master=self.master, title="Error", message="Add items.")

        try:
            supplier_id = int(self.supplier_var.get().split(" - ")[0])
            notes = self.notes_entry.get().strip()
            p_type = "ESTIMATE" if self.bill_type_var.get() == "Estimate Bill" else "GST_INVOICE"
            try:
                discount_val = max(0.0, float(self.discount_entry.get().strip() or 0))
            except Exception:
                discount_val = 0.0
            items_list = [{"product_id": str(row[4]), "quantity": int(row[1]), "price": float(row[2])} for row in self.items_tree._data]
            
            if self.edit_id:
                update_purchase(self.edit_id, supplier_id, items_list, notes, discount=discount_val, bill_type=p_type)
                show_auto_closing_messagebox(title="Success", message=f"Purchase Order #{self.edit_id} updated successfully.", master=self.master)
            else:
                pid = create_purchase(supplier_id, items_list, notes, discount=discount_val, bill_type=p_type)
                show_auto_closing_messagebox(title="Success", message=f"Purchase Order #{pid} saved. Inventory updated.", master=self.master)
            
            self.reset_form()
        except Exception as e:
            traceback.print_exc()
            CTkMessagebox(master=self.master, title="Error", message=str(e))

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window, fetch_one, show_auto_closing_messagebox
from app.custome_widget.tree_view import CTKTreeview
from app.enums import SubBusinessType
import traceback

class SuppliersWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        self.supplier_label = "Manufacturer" if is_wholesale else "Supplier"
        
        # Styling
        self.accent_color = "#3b82f6"
        self.text_main = "#1e293b"
        self.text_muted = "#64748b"
        self.card_bg = "#ffffff"
        self.border_color = "#e2e8f0"

        self.current_page = 1
        self.items_per_page = 15
        
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        # Header
        header = ctk.CTkFrame(self.root, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(20, 10))
        ctk.CTkLabel(header, text=f"🏢 {self.supplier_label} Management", font=ctk.CTkFont(size=20, weight="bold"), text_color=self.text_main).pack(side="left")
        
        ctk.CTkButton(
            header, text=f"➕ Add New {self.supplier_label}", width=150, height=35, corner_radius=8,
            fg_color=self.accent_color, hover_color="#2563eb", font=ctk.CTkFont(size=12, weight="bold"),
            command=self.add_supplier
        ).pack(side="right")

        # Main Content Card
        self.card = ctk.CTkFrame(self.root, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        self.card.pack(fill="both", expand=True, padx=25, pady=10)

        # Search Bar inside card
        search_row = ctk.CTkFrame(self.card, fg_color="transparent")
        search_row.pack(fill="x", padx=20, pady=15)
        
        self.search_ent = ctk.CTkEntry(search_row, placeholder_text="Search by name or contact...", width=300, height=35)
        self.search_ent.pack(side="left")
        self.search_ent.bind("<KeyRelease>", lambda e: self.load_data(1))

        # Table
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        if is_wholesale:
            cols = ("id", "name", "contact", "phone", "gst", "dl", "actions")
            col_widths = {"id": 60, "name": 200, "contact": 150, "phone": 120, "gst": 140, "dl": 140, "actions": 100}
        else:
            cols = ("id", "name", "contact", "phone", "email", "actions")
            col_widths = {"id": 60, "name": 200, "contact": 150, "phone": 120, "email": 180, "actions": 100}
        
        self.tree = CTKTreeview(self.card, columns=cols, column_widths=col_widths, height=20, action_callback=self.on_action)
        self.tree.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # Pagination Footer
        self.footer = ctk.CTkFrame(self.card, fg_color="transparent", height=50)
        self.footer.pack(fill="x", padx=20, pady=10)
        
        self.prev_btn = ctk.CTkButton(self.footer, text="Previous", width=80, height=30, command=self.prev_page)
        self.prev_btn.pack(side="left")
        
        self.page_lbl = ctk.CTkLabel(self.footer, text="Page 1 of 1", font=ctk.CTkFont(size=12, weight="bold"))
        self.page_lbl.pack(side="left", padx=20)
        
        self.next_btn = ctk.CTkButton(self.footer, text="Next", width=80, height=30, command=self.next_page)
        self.next_btn.pack(side="left")

    def load_data(self, page=None):
        if page: self.current_page = page
        offset = (self.current_page - 1) * self.items_per_page
        
        search = f"%{self.search_ent.get()}%"
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == SubBusinessType.WHOLESALE.value
        
        # Count total
        count_row = fetch_one("SELECT COUNT(*) as total FROM suppliers WHERE name LIKE ? OR contact_person LIKE ?", (search, search))
        total_items = count_row["total"] if count_row else 0
        total_pages = max(1, (total_items + self.items_per_page - 1) // self.items_per_page)
        
        if self.current_page > total_pages: self.current_page = total_pages
        
        self.tree._data = []
        if is_wholesale:
            rows = fetch_all("""
                SELECT id, name, contact_person, phone, gst_number, dl_number 
                FROM suppliers 
                WHERE name LIKE ? OR contact_person LIKE ? OR gst_number LIKE ?
                ORDER BY id DESC LIMIT ? OFFSET ?
            """, (search, search, search, self.items_per_page, offset))
        else:
            rows = fetch_all("""
                SELECT id, name, contact_person, phone, email 
                FROM suppliers 
                WHERE name LIKE ? OR contact_person LIKE ?
                ORDER BY id DESC LIMIT ? OFFSET ?
            """, (search, search, self.items_per_page, offset))
        
        for r in rows:
            actions = [("✏️", "edit"), ("🗑️", "delete")]
            if is_wholesale:
                self.tree.insert("", "end", values=(r["id"], r["name"], r["contact_person"] or "-", r["phone"] or "-", r.get("gst_number") or "-", r.get("dl_number") or "-", actions))
            else:
                self.tree.insert("", "end", values=(r["id"], r["name"], r["contact_person"] or "-", r["phone"] or "-", r["email"] or "-", actions))
        
        self.tree.refresh_view()
        self.page_lbl.configure(text=f"Page {self.current_page} of {total_pages}")
        
        self.prev_btn.configure(state="normal" if self.current_page > 1 else "disabled")
        self.next_btn.configure(state="normal" if self.current_page < total_pages else "disabled")

    def prev_page(self): self.load_data(self.current_page - 1)
    def next_page(self): self.load_data(self.current_page + 1)

    def on_action(self, key, row):
        if key == "edit": self.edit_supplier(row[0])
        elif key == "delete": self.delete_supplier(row[0], row[1])

    def add_supplier(self): self._open_form()
    def edit_supplier(self, sid): self._open_form(sid)

    def delete_supplier(self, sid, name):
        if CTkMessagebox(master=self.root, title="Confirm", message=f"Delete {self.supplier_label.lower()} '{name}'?", option_1="No", option_2="Yes").get() == "Yes":
            execute_query("DELETE FROM suppliers WHERE id = ?", (sid,))
            show_auto_closing_messagebox(title="Success", message=f"{self.supplier_label} deleted successfully.", master=self.root)
            self.load_data()

    def _open_form(self, sid=None):
        title = f"Edit {self.supplier_label}" if sid else f"Add {self.supplier_label}"
        dialog = ctk.CTkToplevel(self.root); dialog.title(title); center_toplevel_window(dialog, 500, 600); self.root.after(100, dialog.grab_set)
        
        data = fetch_one("SELECT * FROM suppliers WHERE id = ?", (sid,)) if sid else {}
        
        cont = ctk.CTkFrame(dialog, fg_color="transparent")
        cont.pack(fill="both", expand=True, padx=30, pady=30)
        
        fields = [("Name", "name"), ("Contact Person", "contact_person"), ("Phone", "phone"), ("Email", "email"), ("GST Number (Optional)", "gst_number"), ("DL No (Optional)", "dl_number"), ("Address", "address")]
        ents = {}
        for i, (lbl, key) in enumerate(fields):
            ctk.CTkLabel(cont, text=lbl, font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=(2, 1))
            ent = ctk.CTkEntry(cont, height=32); ent.pack(fill="x", pady=(0, 5))
            if key in data and data[key]: ent.insert(0, data[key])
            ents[key] = ent

        def save():
            v = {k: e.get().strip() for k, e in ents.items()}
            if not v["name"]: return CTkMessagebox(master=dialog, title="Error", message="Name is required.")
            try:
                if sid: 
                    execute_query("UPDATE suppliers SET name=?, contact_person=?, phone=?, email=?, gst_number=?, dl_number=?, address=? WHERE id=?", 
                                 (v["name"], v["contact_person"], v["phone"], v["email"], v.get("gst_number", ""), v.get("dl_number", ""), v["address"], sid))
                    msg = f"{self.supplier_label} updated successfully."
                else: 
                    execute_query("INSERT INTO suppliers (name, contact_person, phone, email, gst_number, dl_number, address) VALUES (?,?,?,?,?,?,?)", 
                                 (v["name"], v["contact_person"], v["phone"], v["email"], v.get("gst_number", ""), v.get("dl_number", ""), v["address"]))
                    msg = f"{self.supplier_label} added successfully."
                
                dialog.destroy()
                self.load_data()
                show_auto_closing_messagebox(title="Success", message=msg, master=self.root)
            except Exception as e: CTkMessagebox(master=dialog, title="Error", message=str(e))

        ctk.CTkButton(cont, text=f"Save {self.supplier_label}", fg_color=self.accent_color, height=40, command=save).pack(fill="x", pady=(15, 0))

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window
from custom_widgets import CTKTreeview # Import CTKTreeview

class SuppliersWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Suppliers")
        center_toplevel_window(self.root, 750, 480)

        top = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        top.pack(fill=ctk.BOTH, expand=True)

        toolbar = ctk.CTkFrame(top, fg_color="transparent")
        toolbar.pack(fill=ctk.X)
        ctk.CTkButton(toolbar, text="Add", command=self.add).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(toolbar, text="Edit", command=self.edit).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(toolbar, text="Delete", command=self.delete).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(toolbar, text="Refresh", command=self.load).pack(side=ctk.LEFT, padx=4)

        column_widths = {
            "id": 60,
            "name": 180,
            "contact": 160,
            "phone": 120,
            "email": 180
        }
        self.tree = CTKTreeview(top, columns=["id","name","contact","phone","email"], show="headings", height=18, column_widths=column_widths)
        self.tree.pack(fill=ctk.BOTH, expand=True)
        self.load()

    def load(self):
        self.tree._data = [] 
        self.tree.refresh_view() # Clear and redraw

        rows = fetch_all("SELECT id, name, contact_person as contact, phone, email FROM suppliers ORDER BY created_at DESC")
        for r in rows:
            self.tree.insert("", ctk.END, values=(r["id"], r["name"], r.get("contact",""), r.get("phone",""), r.get("email","")))
        self.tree.refresh_view() # Refresh after inserting all rows

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel: return None
        # CTKTreeview selection returns index, item returns values directly
        return int(self.tree.item(sel[0], "values")[0])

    def add(self): self._form()
    def edit(self):
        sid = self._selected_id()
        if sid is None: return CTkMessagebox(title="Suppliers", message="Select a row.")
        self._form(sid)

    def delete(self):
        sid = self._selected_id()
        if sid is None: return CTkMessagebox(title="Suppliers", message="Select a row.")
        msg_box = CTkMessagebox(title="Confirm", message="Delete supplier?", option_1="No", option_2="Yes")
        if msg_box.get() == "Yes":
            execute_query("DELETE FROM suppliers WHERE id = ?", (sid,))
        self.load()

    def _form(self, sid=None):
        data = {"name":"","contact_person":"","address":"","email":"","phone":""}
        if sid:
            row = fetch_all("SELECT * FROM suppliers WHERE id = ?", (sid,))
            if row: data.update(row[0])

        win = ctk.CTkToplevel(self.root)
        win.title("Supplier")
        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill=ctk.BOTH, expand=True)
        entries = {}
        for i,(lbl,key) in enumerate([("Name","name"),("Contact Person","contact_person"),("Phone","phone"),("Email","email"),("Address","address")]):
            ctk.CTkLabel(frm, text=lbl).grid(row=i, column=0, sticky="w", pady=3)
            ent = ctk.CTkEntry(frm); ent.grid(row=i, column=1, sticky="ew", pady=3, padx=6)
            ent.insert(0, data.get(key,"") or ""); entries[key]=ent
        frm.columnconfigure(1, weight=1)

        def save():
            vals = {k: entries[k].get().strip() for k in entries}
            if not vals["name"]:
                return CTkMessagebox(title="Validation", message="Name required", icon="cancel")
            if sid:
                execute_query("""
                    UPDATE suppliers SET name=?, contact_person=?, phone=?, email=?, address=? WHERE id=?
                """, (vals["name"], vals["contact_person"], vals["phone"], vals["email"], vals["address"], sid))
            else:
                execute_query("""
                    INSERT INTO suppliers (name, contact_person, phone, email, address)
                    VALUES (?, ?, ?, ?, ?)
                """, (vals["name"], vals["contact_person"], vals["phone"], vals["email"], vals["address"]))
            win.destroy(); self.load()

        btns = ctk.CTkFrame(frm, fg_color="transparent"); btns.grid(row=10, column=0, columnspan=2, sticky="e", pady=8)
        ctk.CTkButton(btns, text="Save", command=save).pack(side=ctk.RIGHT, padx=4)
        ctk.CTkButton(btns, text="Cancel", command=win.destroy).pack(side=ctk.RIGHT)
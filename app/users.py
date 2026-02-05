import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window
from custom_widgets import CTKTreeview # Import CTKTreeview

class UsersWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Users")
        center_toplevel_window(self.root, 640, 440)

        t = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent"); t.pack(fill=ctk.BOTH, expand=True)
        bar = ctk.CTkFrame(t, fg_color="transparent"); bar.pack(fill=ctk.X)
        ctk.CTkButton(bar, text="Add", command=self.add).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(bar, text="Edit", command=self.edit).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(bar, text="Delete", command=self.delete).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(bar, text="Refresh", command=self.load).pack(side=ctk.LEFT, padx=4)

        # Replaced ttk.Treeview with CTKTreeview
        column_widths = {
            "id": 60,
            "username": 120,
            "role": 100,
            "business_type": 120,
            "sub_business_type": 120,
            "created_at": 180
        }
        self.tree = CTKTreeview(t, columns=("id","username","role","business_type","sub_business_type","created_at"), show="headings", height=16, column_widths=column_widths)
        self.tree.pack(fill=ctk.BOTH, expand=True)
        self.load()

    def load(self):
        # Clear existing data in CTKTreeview
        self.tree._data = [] 
        self.tree.refresh_view() # Clear and redraw

        rows = fetch_all("SELECT id, username, role, business_type, sub_business_type, created_at FROM users ORDER BY created_at DESC")
        for r in rows:
            self.tree.insert("", ctk.END, values=(r["id"], r["username"], r["role"], r["business_type"], r["sub_business_type"], r["created_at"]))
        self.tree.refresh_view() # Refresh after inserting all rows

    def _sel(self):
        sel = self.tree.selection()
        if not sel: return None
        # CTKTreeview selection returns index, item returns values directly
        return int(self.tree.item(sel[0], "values")[0])

    def add(self): self._form()
    def edit(self):
        uid = self._sel()
        if uid is None: return CTkMessagebox(title="Users", message="Select a row.")
        self._form(uid)
    def delete(self):
        uid = self._sel()
        if uid is None: return CTkMessagebox(title="Users", message="Select a row.")
        # Replaced messagebox.askyesno with CTkMessagebox
        msg_box = CTkMessagebox(title="Confirm", message="Delete user?", option_1="No", option_2="Yes")
        if msg_box.get() == "Yes":
            execute_query("DELETE FROM users WHERE id = ?", (uid,))
            self.load()

    def _form(self, uid=None):
        data = {"username":"","password":"","role":"pharmacist"}
        if uid:
            row = fetch_all("SELECT * FROM users WHERE id = ?", (uid,))
            if row: data.update(row[0]); data["password"] = ""

        win = ctk.CTkToplevel(self.root)
        win.title("User")
        frm = ctk.CTkFrame(win, fg_color="transparent"); frm.pack(fill=ctk.BOTH, expand=True)
        ctk.CTkLabel(frm, text="Username").grid(row=0, column=0, sticky="w"); u=ctk.StringVar(value=data["username"]); ctk.CTkEntry(frm, textvariable=u).grid(row=0, column=1, sticky="ew", padx=6)
        ctk.CTkLabel(frm, text="Password").grid(row=1, column=0, sticky="w"); p=ctk.StringVar(value=data["password"]); ctk.CTkEntry(frm, show="*", textvariable=p).grid(row=1, column=1, sticky="ew", padx=6)
        ctk.CTkLabel(frm, text="Role").grid(row=2, column=0, sticky="w"); r=ctk.StringVar(value=data["role"]); ctk.CTkComboBox(frm, textvariable=r, state="readonly", values=["admin","pharmacist","cashier"]).grid(row=2, column=1, sticky="ew", padx=6)
        frm.columnconfigure(1, weight=1)

        def save():
            # Replaced messagebox.showerror with CTkMessagebox
            if not u.get().strip(): return CTkMessagebox(title="Validation", message="Username required.", icon="cancel")
            if uid:
                # Update password only if given
                if p.get().strip():
                    execute_query("UPDATE users SET username=?, password=?, role=? WHERE id=?", (u.get().strip(), p.get().strip(), r.get(), uid))
                else:
                    execute_query("UPDATE users SET username=?, role=? WHERE id=?", (u.get().strip(), r.get(), uid))
            else:
                execute_query("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (u.get().strip(), p.get().strip(), r.get()))
            win.destroy(); self.load()

        btns = ctk.CTkFrame(frm, fg_color="transparent"); btns.grid(row=10, column=0, columnspan=2, sticky="e", pady=8)
        ctk.CTkButton(btns, text="Save", command=save).pack(side=ctk.RIGHT, padx=4)
        ctk.CTkButton(btns, text="Cancel", command=win.destroy).pack(side=ctk.RIGHT)
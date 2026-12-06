import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window, fetch_one, show_auto_closing_messagebox, hash_password
from app.custome_widget.tree_view import CTKTreeview


class UsersWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Users")
        center_toplevel_window(self.root, 640, 440)

        self.current_page = 1
        self.items_per_page = 10
        self.total_items = 0
        self.total_pages = 0

        t = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        t.pack(fill=ctk.BOTH, expand=True)
        bar = ctk.CTkFrame(t, fg_color="transparent")
        bar.pack(fill=ctk.X)
        ctk.CTkButton(bar, text="Add", command=self.add).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(bar, text="Edit", command=self.edit).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(bar, text="Delete", command=self.delete).pack(
            side=ctk.LEFT, padx=4
        )
        ctk.CTkButton(bar, text="Refresh", command=lambda: self.load(1)).pack(
            side=ctk.LEFT, padx=4
        )

        # Replaced ttk.Treeview with CTKTreeview
        column_widths = {
            "id": 60,
            "email": 150,
            "role": 100,
            "business_type": 120,
            "sub_business_type": 120,
            "created_at": 180,
        }
        self.tree = CTKTreeview(
            t,
            columns=(
                "id",
                "email",
                "role",
                "business_type",
                "sub_business_type",
                "created_at",
            ),
            show="headings",
            height=16,
            column_widths=column_widths,
        )
        self.tree.pack(fill=ctk.BOTH, expand=True)

        # Pagination controls
        pagination_frame = ctk.CTkFrame(t, fg_color="transparent")
        pagination_frame.pack(fill=ctk.X, pady=5)

        ctk.CTkButton(
            pagination_frame, text="Previous", command=self.go_to_previous_page
        ).pack(side=ctk.LEFT, padx=5)
        self.page_label = ctk.CTkLabel(pagination_frame, text="Page 1 of 1")
        self.page_label.pack(side=ctk.LEFT, padx=5)
        ctk.CTkButton(pagination_frame, text="Next", command=self.go_to_next_page).pack(
            side=ctk.LEFT, padx=5
        )

        self.load(1)

    def load(self, page_number=None):
        if page_number:
            self.current_page = max(1, page_number)

        offset = (self.current_page - 1) * self.items_per_page
        limit = self.items_per_page
        
        bus_type = getattr(self.app, "current_business_type", "Retail Shop")
        sub_bus_type = getattr(self.app, "current_sub_business_type", "Retail")

        # SQL to only show one admin and all other roles for the current business
        filter_sql = """
            WHERE business_type = ? AND sub_business_type = ?
            AND (role != 'admin' OR id = (
                SELECT id FROM users 
                WHERE business_type = ? AND sub_business_type = ? AND role = 'admin' 
                ORDER BY id ASC LIMIT 1
            ))
        """
        params = (bus_type, sub_bus_type, bus_type, sub_bus_type)

        # Fetch total count
        total_count_row = fetch_one(f"SELECT COUNT(*) AS total FROM users {filter_sql}", params)
        self.total_items = total_count_row["total"] if total_count_row else 0
        self.total_pages = (
            self.total_items + self.items_per_page - 1
        ) // self.items_per_page
        self.total_pages = max(1, self.total_pages)

        if self.current_page > self.total_pages:
            self.current_page = self.total_pages
            offset = (self.current_page - 1) * self.items_per_page

        self.tree._data = []
        self.tree.refresh_view()

        rows = fetch_all(
            f"SELECT id, username, role, business_type, sub_business_type, created_at FROM users {filter_sql} ORDER BY created_at DESC",
            params=params,
            limit=limit,
            offset=offset,
        )
        for r in rows:
            self.tree.insert(
                "",
                ctk.END,
                values=(
                    r["id"],
                    r["username"],
                    r["role"],
                    r["business_type"],
                    r["sub_business_type"],
                    r["created_at"],
                ),
            )
        self.tree.refresh_view()

        self.page_label.configure(
            text=f"Page {self.current_page} of {self.total_pages}"
        )

    def go_to_previous_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.load()

    def go_to_next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.load()

    def _sel(self):
        sel = self.tree.selection()
        if not sel:
            return None
        # CTKTreeview selection returns index, item returns values directly
        return int(self.tree.item(sel[0], "values")[0])

    def add(self):
        self._form()

    def edit(self):
        uid = self._sel()
        if uid is None:
            return CTkMessagebox(title="Users", message="Select a row.")
        self._form(uid)

    def delete(self):
        uid = self._sel()
        if uid is None:
            return CTkMessagebox(title="Users", message="Select a row.")
        # Replaced messagebox.askyesno with CTkMessagebox
        msg_box = CTkMessagebox(
            title="Confirm", message="Delete user?", option_1="No", option_2="Yes"
        )
        if msg_box.get() == "Yes":
            execute_query("DELETE FROM users WHERE id = ?", (uid,))
            show_auto_closing_messagebox(title="Success", message="User deleted successfully.", master=self.root)
            self.load()

    def _form(self, uid=None):
        data = {"username": "", "password": "", "role": "pharmacist"}
        if uid:
            row = fetch_all("SELECT * FROM users WHERE id = ?", (uid,))
            if row:
                data.update(row[0])
                data["password"] = ""

        win = ctk.CTkToplevel(self.root)
        win.title("User")
        center_toplevel_window(win, 450, 350) # Center and bring dialog to front
        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill=ctk.BOTH, expand=True, padx=20, pady=20) # Add padding to the frame

        # Email ID
        ctk.CTkLabel(frm, text="Email ID", font=("Arial", 14)).grid(row=0, column=0, sticky="w", pady=8, padx=5)
        u = ctk.StringVar(value=data["username"])
        ctk.CTkEntry(frm, textvariable=u, width=250, height=30, font=("Arial", 14), placeholder_text="email@example.com").grid(row=0, column=1, sticky="ew", padx=12, pady=8)
        
        # Password
        ctk.CTkLabel(frm, text="Password", font=("Arial", 14)).grid(row=1, column=0, sticky="w", pady=8, padx=5)
        p = ctk.StringVar(value=data["password"])
        ctk.CTkEntry(frm, show="*", textvariable=p, width=250, height=30, font=("Arial", 14)).grid(row=1, column=1, sticky="ew", padx=12, pady=8)
        
        # Role
        ctk.CTkLabel(frm, text="Role", font=("Arial", 14)).grid(row=2, column=0, sticky="w", pady=8, padx=5)
        # Use CTkComboBox without textvariable, set value directly
        role_values = ["admin","pharmacist","cashier"]
        role_cb = ctk.CTkComboBox(
            frm,
            state="readonly",
            values=role_values,
            width=250,
            height=30,
            font=("Arial", 14)
        )
        role_cb.grid(row=2, column=1, sticky="ew", padx=12, pady=8)
        if data["role"] in role_values:
            role_cb.set(data["role"])
        else:
            role_cb.set(role_values[0]) # Set default if role not found

        frm.columnconfigure(1, weight=1)

        def save():
            # Get values directly from widgets
            username = u.get().strip()
            password = p.get().strip()
            role = role_cb.get() # Get value from CTkComboBox directly

            if not username:
                return CTkMessagebox(
                    title="Validation", message="Email ID required.", icon="cancel"
                )
            
            # Email validation
            import re
            email_pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
            if not re.match(email_pattern, username):
                return CTkMessagebox(
                    title="Validation", message="Please enter a valid email address.", icon="cancel"
                )
            if uid:
                # Update password only if given
                if password:
                    execute_query(
                        "UPDATE users SET username=?, password=?, role=? WHERE id=?",
                        (username, hash_password(password), role, uid),
                    )
                else:
                    execute_query(
                        "UPDATE users SET username=?, role=? WHERE id=?",
                        (username, role, uid),
                    )
                msg = "User updated successfully."
            else:
                if not password:
                    return CTkMessagebox(
                        title="Validation", message="Password is required for new users.", icon="cancel"
                    )
                bus_type = getattr(self.app, "current_business_type", "Retail Shop")
                sub_bus_type = getattr(self.app, "current_sub_business_type", "Retail")
                execute_query(
                    "INSERT INTO users (username, password, role, business_type, sub_business_type) VALUES (?, ?, ?, ?, ?)",
                    (username, hash_password(password), role, bus_type, sub_bus_type),
                )
                msg = "User added successfully."
            
            win.destroy()
            self.load()
            show_auto_closing_messagebox(title="Success", message=msg, master=self.root)

        btns = ctk.CTkFrame(frm, fg_color="transparent")
        btns.grid(row=10, column=0, columnspan=2, sticky="e", pady=15)
        ctk.CTkButton(btns, text="Save", command=save, font=("Arial", 14), height=35).pack(side=ctk.RIGHT, padx=8)
        ctk.CTkButton(btns, text="Cancel", command=win.destroy, font=("Arial", 14), height=35).pack(side=ctk.RIGHT)

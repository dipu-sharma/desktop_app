import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window, fetch_one
from app.custome_widget.tree_view import CTKTreeview


class SuppliersWindow:
    def __init__(self, root, app):
        self.app = app
        self.root = root
        self.root.title("Suppliers")
        center_toplevel_window(self.root, 750, 480)

        self.current_page = 1
        self.items_per_page = 10
        self.total_items = 0
        self.total_pages = 0

        top = ctk.CTkFrame(root, corner_radius=0, fg_color="transparent")
        top.pack(fill=ctk.BOTH, expand=True)

        toolbar = ctk.CTkFrame(top, fg_color="transparent")
        toolbar.pack(fill=ctk.X)
        ctk.CTkButton(toolbar, text="Add", command=self.add).pack(side=ctk.LEFT, padx=4)
        ctk.CTkButton(toolbar, text="Edit", command=self.edit).pack(
            side=ctk.LEFT, padx=4
        )
        ctk.CTkButton(toolbar, text="Delete", command=self.delete).pack(
            side=ctk.LEFT, padx=4
        )
        ctk.CTkButton(toolbar, text="Refresh", command=lambda: self.load(1)).pack(
            side=ctk.LEFT, padx=4
        )  # Pass current page

        column_widths = {
            "id": 60,
            "name": 180,
            "contact": 160,
            "phone": 120,
            "email": 180,
        }
        self.tree = CTKTreeview(
            top,
            columns=["id", "name", "contact", "phone", "email"],
            show="headings",
            height=18,
            column_widths=column_widths,
        )
        self.tree.pack(fill=ctk.BOTH, expand=True)

        # Pagination controls
        pagination_frame = ctk.CTkFrame(top, fg_color="transparent")
        pagination_frame.pack(fill=ctk.X, pady=5)

        ctk.CTkButton(
            pagination_frame, text="Previous", command=self.go_to_previous_page
        ).pack(side=ctk.LEFT, padx=5)
        self.page_label = ctk.CTkLabel(pagination_frame, text="Page 1 of 1")
        self.page_label.pack(side=ctk.LEFT, padx=5)
        ctk.CTkButton(pagination_frame, text="Next", command=self.go_to_next_page).pack(
            side=ctk.LEFT, padx=5
        )

        self.load(1)  # Load initial data

    def load(self, page_number=None):
        if page_number:
            self.current_page = max(1, page_number)

        offset = (self.current_page - 1) * self.items_per_page
        limit = self.items_per_page

        # Fetch total count
        total_count_row = fetch_one("SELECT COUNT(*) AS total FROM suppliers")
        self.total_items = total_count_row["total"] if total_count_row else 0
        self.total_pages = (
            self.total_items + self.items_per_page - 1
        ) // self.items_per_page
        self.total_pages = max(1, self.total_pages)  # Ensure at least 1 page

        # Adjust current page if it exceeds total pages after data changes (e.g., deletion)
        if self.current_page > self.total_pages:
            self.current_page = self.total_pages
            offset = (self.current_page - 1) * self.items_per_page

        self.tree._data = []
        self.tree.refresh_view()  # Clear and redraw

        rows = fetch_all(
            "SELECT id, name, contact_person as contact, phone, email FROM suppliers ORDER BY created_at DESC",
            limit=limit,
            offset=offset,
        )
        for r in rows:
            self.tree.insert(
                "",
                ctk.END,
                values=(
                    r["id"],
                    r["name"],
                    r.get("contact", ""),
                    r.get("phone", ""),
                    r.get("email", ""),
                ),
            )
        self.tree.refresh_view()  # Refresh after inserting all rows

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

    def _selected_id(self):
        sel = self.tree.selection()
        if not sel:
            return None
        # CTKTreeview selection returns index, item returns values directly
        return int(self.tree.item(sel[0], "values")[0])

    def add(self):
        self._form()

    def edit(self):
        sid = self._selected_id()
        if sid is None:
            return CTkMessagebox(title="Suppliers", message="Select a row.")
        self._form(sid)

    def delete(self):
        sid = self._selected_id()
        if sid is None:
            return CTkMessagebox(title="Suppliers", message="Select a row.")
        msg_box = CTkMessagebox(
            title="Confirm", message="Delete supplier?", option_1="No", option_2="Yes"
        )
        if msg_box.get() == "Yes":
            execute_query("DELETE FROM suppliers WHERE id = ?", (sid,))
        self.load()  # Reload current page after deletion

    def _form(self, sid=None):
        data = {
            "name": "",
            "contact_person": "",
            "address": "",
            "email": "",
            "phone": "",
        }
        if sid:
            row = fetch_all("SELECT * FROM suppliers WHERE id = ?", (sid,))
            if row:
                data.update(row[0])

        win = ctk.CTkToplevel(self.root)
        win.title("Supplier")
        win.geometry("500x450")
        win.grid_rowconfigure(0, weight=1)  # frm takes expandable space
        win.grid_rowconfigure(1, weight=0)  # btns takes minimal space
        win.grid_columnconfigure(0, weight=1)

        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.grid(row=0, column=0, sticky="nsew", padx=20, pady=20) # Changed from pack to grid, added padding
        
        entries = {}
        for i, (lbl, key) in enumerate(
            [
                ("Name", "name"),
                ("Contact Person", "contact_person"),
                ("Phone", "phone"),
                ("Email", "email"),
                ("Address", "address"),
            ]
        ):
            ctk.CTkLabel(frm, text=lbl, font=("Arial", 14)).grid(row=i, column=0, sticky="w", pady=8, padx=5) # Increased font, pady, padx
            ent = ctk.CTkEntry(frm, width=300, height=30, font=("Arial", 14)) # Increased width, height, font
            ent.grid(row=i, column=1, sticky="ew", pady=8, padx=12) # Increased pady, padx
            ent.insert(0, data.get(key, "") or "")
            entries[key] = ent
        frm.columnconfigure(1, weight=1)

        def save():
            vals = {k: entries[k].get().strip() for k in entries}
            if not vals["name"]:
                return CTkMessagebox(
                    title="Validation", message="Name required", icon="cancel"
                )
            if sid:
                execute_query(
                    """
                    UPDATE suppliers SET name=?, contact_person=?, phone=?, email=?, address=? WHERE id=?
                """,
                    (
                        vals["name"],
                        vals["contact_person"],
                        vals["phone"],
                        vals["email"],
                        vals["address"],
                        sid,
                    ),
                )
            else:
                execute_query(
                    """
                    INSERT INTO suppliers (name, contact_person, phone, email, address)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (
                        vals["name"],
                        vals["contact_person"],
                        vals["phone"],
                        vals["email"],
                        vals["address"],
                    ),
                )
            win.destroy()
            self.load()  # Reload current page after saving

        btns = ctk.CTkFrame(win, fg_color="transparent") # Changed parent from frm to win
        btns.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20)) # Changed from grid to win, adjusted pady
        ctk.CTkButton(btns, text="Save", command=save, font=("Arial", 14), height=35).pack(side=ctk.RIGHT, padx=8) # Increased font, padx, height
        ctk.CTkButton(btns, text="Cancel", command=win.destroy, font=("Arial", 14), height=35).pack(side=ctk.RIGHT) # Increased font, height

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window, show_auto_closing_messagebox
from app.custome_widget.tree_view import CTKTreeview


class UnitWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Unit Management")
        center_toplevel_window(self.master, 700, 400)

        self.setup_ui()
        self.load_units()

    def setup_ui(self):
        # Header Frame
        header_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(header_frame, text="Unit Management", font=("Arial", 16, "bold")).pack(side="left")
        ctk.CTkButton(header_frame, text="Back to Settings", command=self.master.destroy).pack(side="right")

        # CRUD Buttons Frame
        crud_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        crud_frame.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkButton(crud_frame, text="Add Unit", command=self.add_unit).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Edit Unit", command=self.edit_unit).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Delete Unit", command=self.delete_unit).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Refresh", command=self.load_units).pack(side="right", padx=5)

        # Unit Treeview (Table)
        column_widths = {"ID": 50, "Name": 600}
        self.tree = CTKTreeview(self.master, columns=["ID", "Name"], show="headings", column_widths=column_widths)
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def load_units(self):
        self.tree._data = [] 
        self.tree.refresh_view()

        all_units = fetch_all("SELECT id, name FROM units ORDER BY name ASC")
        
        for unit in all_units:
            self.tree.insert("", "end", values=(unit["id"], unit["name"]))

        self.tree.refresh_view()

    def add_unit(self):
        self._form_dialog("Add Unit")

    def edit_unit(self):
        selected_indices = self.tree.selection()
        if not selected_indices:
            CTkMessagebox(title="Error", message="No unit selected for editing.", icon="warning")
            return
        
        selected_index = selected_indices[0]
        values = self.tree.item(selected_index, "values")
        unit_id = values[0]
        unit_name = values[1]
        self._form_dialog("Edit Unit", unit_id, unit_name)

    def delete_unit(self):
        selected_indices = self.tree.selection()
        if not selected_indices:
            CTkMessagebox(title="Error", message="No unit selected for deletion.", icon="warning")
            return
        
        selected_index = selected_indices[0]
        values = self.tree.item(selected_index, "values")
        unit_id = values[0]
        unit_name = values[1]

        msg_box = CTkMessagebox(
            title="Confirm Delete",
            message=f"Are you sure you want to delete unit '{unit_name}' (ID: {unit_id})? This cannot be undone.",
            option_1="No",
            option_2="Yes",
            icon="question"
        )
        if msg_box.get() == "Yes":
            try:
                execute_query("DELETE FROM units WHERE id = ?", (unit_id,))
                show_auto_closing_messagebox(title="Success", message=f"Unit '{unit_name}' deleted successfully.", master=self.master)
                self.load_units()
            except Exception as e:
                CTkMessagebox(title="Error", message=f"Failed to delete unit: {e}", icon="cancel")

    def _form_dialog(self, title, unit_id=None, current_name=""):
        dialog = ctk.CTkToplevel(self.master)
        dialog.title(title)
        center_toplevel_window(dialog, 400, 150)
        dialog.grab_set()

        form_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        form_frame.pack(padx=20, pady=20, fill="both", expand=True)
        form_frame.columnconfigure(1, weight=1)

        row_idx = 0
        ctk.CTkLabel(form_frame, text="Unit Name:").grid(row=row_idx, column=0, sticky="w", padx=5, pady=5)
        name_entry = ctk.CTkEntry(form_frame, width=200)
        name_entry.grid(row=row_idx, column=1, sticky="ew", padx=5, pady=5)
        name_entry.insert(0, current_name)

        def save_action():
            new_name = name_entry.get().strip()
            if not new_name:
                CTkMessagebox(title="Validation", message="Unit name cannot be empty.", icon="warning")
                return

            try:
                if unit_id:
                    execute_query("UPDATE units SET name = ? WHERE id = ?", (new_name, unit_id))
                    dialog.destroy()
                    show_auto_closing_messagebox(title="Success", message=f"Unit updated to '{new_name}'.", master=self.master)
                else:
                    execute_query("INSERT INTO units (name) VALUES (?)", (new_name,))
                    dialog.destroy()
                    show_auto_closing_messagebox(title="Success", message=f"Unit '{new_name}' added.", master=self.master)
                
                self.load_units()
            except Exception as e:
                CTkMessagebox(title="Error", message=f"Database error: {e}", icon="cancel")

        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=10)
        ctk.CTkButton(button_frame, text="Save", command=save_action).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Cancel", command=dialog.destroy).pack(side="left", padx=5)

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window, show_auto_closing_messagebox
from app.custome_widget.tree_view import CTKTreeview


class TaxWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Tax Management")
        center_toplevel_window(self.master, 700, 400)

        self.setup_ui()
        self.load_taxes()

    def setup_ui(self):
        # Header Frame
        header_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(header_frame, text="Tax Management", font=("Arial", 16, "bold")).pack(side="left")
        ctk.CTkButton(header_frame, text="Back to Settings", command=self.master.destroy).pack(side="right")

        # CRUD Buttons Frame
        crud_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        crud_frame.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkButton(crud_frame, text="Add Tax", command=self.add_tax).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Edit Tax", command=self.edit_tax).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Delete Tax", command=self.delete_tax).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Refresh", command=self.load_taxes).pack(side="right", padx=5)

        # Tax Treeview (Table)
        column_widths = {"ID": 50, "Name": 250, "Rate": 100, "Description": 250}
        self.tree = CTKTreeview(self.master, columns=["ID", "Name", "Rate", "Description"], show="headings", column_widths=column_widths)
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def load_taxes(self):
        self.tree._data = [] 
        self.tree.refresh_view()

        all_taxes = fetch_all("SELECT id, name, rate, description FROM taxes ORDER BY name ASC")
        
        for tax in all_taxes:
            self.tree.insert("", "end", values=(tax["id"], tax["name"], tax["rate"], tax["description"]))

        self.tree.refresh_view()

    def add_tax(self):
        self._form_dialog("Add Tax")

    def edit_tax(self):
        selected_indices = self.tree.selection()
        if not selected_indices:
            CTkMessagebox(title="Error", message="No tax selected for editing.", icon="warning")
            return
        
        selected_index = selected_indices[0]
        values = self.tree.item(selected_index, "values")
        tax_id = values[0]
        tax_name = values[1]
        tax_rate = values[2]
        tax_description = values[3]
        self._form_dialog("Edit Tax", tax_id, tax_name, tax_rate, tax_description)

    def delete_tax(self):
        selected_indices = self.tree.selection()
        if not selected_indices:
            CTkMessagebox(title="Error", message="No tax selected for deletion.", icon="warning")
            return
        
        selected_index = selected_indices[0]
        values = self.tree.item(selected_index, "values")
        tax_id = values[0]
        tax_name = values[1]

        msg_box = CTkMessagebox(
            title="Confirm Delete",
            message=f"Are you sure you want to delete tax '{tax_name}' (ID: {tax_id})? This cannot be undone.",
            option_1="No",
            option_2="Yes",
            icon="question"
        )
        if msg_box.get() == "Yes":
            try:
                execute_query("DELETE FROM taxes WHERE id = ?", (tax_id,))
                show_auto_closing_messagebox(title="Success", message=f"Tax '{tax_name}' deleted successfully.", master=self.master)
                self.load_taxes()
            except Exception as e:
                CTkMessagebox(title="Error", message=f"Failed to delete tax: {e}", icon="cancel")

    def _form_dialog(self, title, tax_id=None, current_name="", current_rate=0.0, current_description=""):
        dialog = ctk.CTkToplevel(self.master)
        dialog.title(title)
        center_toplevel_window(dialog, 400, 300)
        dialog.grab_set()

        form_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        form_frame.pack(padx=20, pady=20, fill="both", expand=True)
        form_frame.columnconfigure(1, weight=1)

        row_idx = 0
        ctk.CTkLabel(form_frame, text="Tax Name:").grid(row=row_idx, column=0, sticky="w", padx=5, pady=5)
        name_entry = ctk.CTkEntry(form_frame, width=200)
        name_entry.grid(row=row_idx, column=1, sticky="ew", padx=5, pady=5)
        name_entry.insert(0, current_name)

        row_idx += 1
        ctk.CTkLabel(form_frame, text="Rate:").grid(row=row_idx, column=0, sticky="w", padx=5, pady=5)
        rate_entry = ctk.CTkEntry(form_frame, width=200)
        rate_entry.grid(row=row_idx, column=1, sticky="ew", padx=5, pady=5)
        rate_entry.insert(0, str(current_rate))

        row_idx += 1
        ctk.CTkLabel(form_frame, text="Description:").grid(row=row_idx, column=0, sticky="w", padx=5, pady=5)
        description_entry = ctk.CTkEntry(form_frame, width=200)
        description_entry.grid(row=row_idx, column=1, sticky="ew", padx=5, pady=5)
        description_entry.insert(0, current_description)

        def save_action():
            new_name = name_entry.get().strip()
            new_rate_str = rate_entry.get().strip()
            new_description = description_entry.get().strip()
            
            if not new_name:
                CTkMessagebox(title="Validation", message="Tax name cannot be empty.", icon="warning")
                return

            try:
                new_rate = float(new_rate_str)
            except ValueError:
                CTkMessagebox(title="Validation", message="Rate must be a valid number.", icon="warning")
                return

            try:
                if tax_id:
                    execute_query("UPDATE taxes SET name = ?, rate = ?, description = ? WHERE id = ?", (new_name, new_rate, new_description, tax_id))
                    dialog.destroy()
                    show_auto_closing_messagebox(title="Success", message=f"Tax updated to '{new_name}'.", master=self.master)
                else:
                    execute_query("INSERT INTO taxes (name, rate, description) VALUES (?, ?, ?)", (new_name, new_rate, new_description))
                    dialog.destroy()
                    show_auto_closing_messagebox(title="Success", message=f"Tax '{new_name}' added.", master=self.master)
                
                self.load_taxes()
            except Exception as e:
                CTkMessagebox(title="Error", message=f"Database error: {e}", icon="cancel")

        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=10)
        ctk.CTkButton(button_frame, text="Save", command=save_action).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Cancel", command=dialog.destroy).pack(side="left", padx=5)

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, execute_query, center_toplevel_window, show_auto_closing_messagebox
from app.custome_widget.tree_view import CTKTreeview # New Import


class CategoryWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Category Management")
        center_toplevel_window(self.master, 700, 400)

        self.setup_ui()
        self.load_categories()

    def setup_ui(self):
        # Header Frame
        header_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(header_frame, text="Category Management", font=("Arial", 16, "bold")).pack(side="left")
        ctk.CTkButton(header_frame, text="Back to Settings", command=self.master.destroy).pack(side="right")

        # CRUD Buttons Frame
        crud_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        crud_frame.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkButton(crud_frame, text="Add Category", command=self.add_category).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Edit Category", command=self.edit_category).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Delete Category", command=self.delete_category).pack(side="left", padx=5)
        ctk.CTkButton(crud_frame, text="Refresh", command=self.load_categories).pack(side="right", padx=5)

        # Category Treeview (Table)
        column_widths = {"ID": 50, "Name": 550, "Parent ID": 50}
        self.tree = CTKTreeview(self.master, columns=["ID", "Name", "Parent ID"], show="headings", column_widths=column_widths)
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # self.tree.bind("<Double-1>", lambda event: self.edit_category()) # Double click to edit can be added later if needed

    def load_categories(self):
        self.tree._data = [] # Clear internal data
        self.tree.refresh_view() # Clear and redraw

        # Fetch all categories including parent_id
        all_categories = fetch_all("SELECT id, name, parent_id FROM categories ORDER BY name ASC")
        
        # Build a dictionary for quick lookup and parent-child relationships
        category_map = {cat["id"]: {"name": cat["name"], "parent_id": cat["parent_id"], "children": []} for cat in all_categories}

        # Organize into a hierarchy
        top_level_categories = []
        for cat_id, cat_data in category_map.items():
            if cat_data["parent_id"] is None:
                top_level_categories.append(cat_id)
            else:
                parent = category_map.get(cat_data["parent_id"])
                if parent:
                    parent["children"].append(cat_id)
                else: # Handle cases where parent_id might be invalid or refer to a non-existent category
                    top_level_categories.append(cat_id)

        # Recursive function to add categories to the treeview with indentation
        def add_to_treeview(cat_id, indent_level):
            cat_data = category_map[cat_id]
            full_name = "  " * indent_level + cat_data["name"]
            # Store parent_id for editing purposes (it's the 3rd value)
            self.tree.insert("", "end", values=(cat_id, full_name, cat_data["parent_id"]))
            
            for child_id in cat_data["children"]:
                add_to_treeview(child_id, indent_level + 1)

        # Add top-level categories and their children to the treeview
        for cat_id in top_level_categories:
            add_to_treeview(cat_id, 0)

        self.tree.refresh_view() # Refresh after inserting all rows

    def add_category(self):
        self._form_dialog("Add Category")

    def edit_category(self):
        selected_indices = self.tree.selection()
        if not selected_indices:
            CTkMessagebox(title="Error", message="No category selected for editing.", icon="warning")
            return
        
        selected_index = selected_indices[0]
        values = self.tree.item(selected_index, "values")
        cat_id = values[0]
        cat_name = values[1]
        parent_id = values[2] if len(values) > 2 else None # Assuming parent_id is the 3rd column now
        self._form_dialog("Edit Category", cat_id, cat_name, parent_id)

    def delete_category(self):
        selected_indices = self.tree.selection()
        if not selected_indices:
            CTkMessagebox(title="Error", message="No category selected for deletion.", icon="warning")
            return
        
        selected_index = selected_indices[0]
        values = self.tree.item(selected_index, "values")
        cat_id = values[0]
        cat_name = values[1]

        msg_box = CTkMessagebox(
            title="Confirm Delete",
            message=f"Are you sure you want to delete category '{cat_name}' (ID: {cat_id})? This cannot be undone.",
            option_1="No",
            option_2="Yes",
            icon="question"
        )
        if msg_box.get() == "Yes":
            try:
                execute_query("DELETE FROM categories WHERE id = ?", (cat_id,))
                show_auto_closing_messagebox(title="Success", message=f"Category '{cat_name}' deleted successfully.", master=self.master)
                self.load_categories()
            except Exception as e:
                CTkMessagebox(title="Error", message=f"Failed to delete category: {e}", icon="cancel")

    def _form_dialog(self, title, cat_id=None, current_name="", current_parent_id=None):
        dialog = ctk.CTkToplevel(self.master)
        dialog.title(title)
        center_toplevel_window(dialog, 400, 250) # Increased size for parent selection
        dialog.grab_set() # Make dialog modal

        form_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        form_frame.pack(padx=20, pady=20, fill="both", expand=True)
        form_frame.columnconfigure(1, weight=1) # Allow entry fields to expand

        row_idx = 0
        ctk.CTkLabel(form_frame, text="Category Name:").grid(row=row_idx, column=0, sticky="w", padx=5, pady=5)
        name_entry = ctk.CTkEntry(form_frame, width=200)
        name_entry.grid(row=row_idx, column=1, sticky="ew", padx=5, pady=5)
        name_entry.insert(0, current_name)

        row_idx += 1
        ctk.CTkLabel(form_frame, text="Parent Category:").grid(row=row_idx, column=0, sticky="w", padx=5, pady=5)
        
        # Get all categories for parent selection
        all_categories = fetch_all("SELECT id, name FROM categories ORDER BY name ASC")
        # Add "No Parent" option
        parent_options = ["(No Parent)"] + [cat["name"] for cat in all_categories if cat["id"] != cat_id] # Exclude self for parent
        parent_category_map = {cat["name"]: cat["id"] for cat in all_categories}

        parent_var = ctk.StringVar(value="(No Parent)")
        if current_parent_id:
            for cat in all_categories:
                if cat["id"] == current_parent_id:
                    parent_var.set(cat["name"])
                    break
        
        parent_optionmenu = ctk.CTkOptionMenu(form_frame, values=parent_options, variable=parent_var, width=200)
        parent_optionmenu.grid(row=row_idx, column=1, sticky="ew", padx=5, pady=5)


        def save_action():
            new_name = name_entry.get().strip()
            if not new_name:
                CTkMessagebox(title="Validation", message="Category name cannot be empty.", icon="warning")
                return

            selected_parent_name = parent_var.get()
            new_parent_id = parent_category_map.get(selected_parent_name, None) # Get ID, None for "No Parent"

            try:
                if cat_id: # Edit existing
                    # Prevent a category from being its own parent
                    if new_parent_id == cat_id:
                        CTkMessagebox(title="Validation", message="A category cannot be its own parent.", icon="warning")
                        return
                    # Also prevent circular dependencies (e.g. A->B, B->A). This is more complex to check efficiently.
                    # For now, we'll assume the user won't create obvious circular dependencies.

                    execute_query("UPDATE categories SET name = ?, parent_id = ? WHERE id = ?", (new_name, new_parent_id, cat_id))
                    dialog.destroy()
                    show_auto_closing_messagebox(title="Success", message=f"Category updated to '{new_name}'.", master=self.master)
                else: # Add new
                    execute_query("INSERT INTO categories (name, parent_id) VALUES (?, ?)", (new_name, new_parent_id))
                    dialog.destroy()
                    show_auto_closing_messagebox(title="Success", message=f"Category '{new_name}' added.", master=self.master)
                
                self.load_categories()
            except Exception as e:
                CTkMessagebox(title="Error", message=f"Database error: {e}", icon="cancel")

        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=10)
        ctk.CTkButton(button_frame, text="Save", command=save_action).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Cancel", command=dialog.destroy).pack(side="left", padx=5)

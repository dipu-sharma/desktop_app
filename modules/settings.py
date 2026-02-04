import customtkinter as ctk
from tkinter import messagebox
from utils import fetch_all, execute_query


class SettingsWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("DS_APP - Settings")
        self.master.geometry("700x500")
        self.master.protocol("WM_DELETE_WINDOW", self.master.destroy)

        self.master.grid_rowconfigure(0, weight=1)
        self.master.grid_columnconfigure(0, weight=1)

        self.current_user_role = getattr(self.app, 'current_user_role', 'guest') # Default to guest

        self.setup_ui()

    def setup_ui(self):
        self.tabview = ctk.CTkTabview(self.master)
        self.tabview.pack(padx=20, pady=20, fill="both", expand=True)

        self.tabview.add("General Settings")
        self.tabview.add("Admin Settings")

        self.general_frame = self.tabview.tab("General Settings")
        self.admin_frame = self.tabview.tab("Admin Settings")

        # General Settings (Placeholder)
        ctk.CTkLabel(self.general_frame, text="General settings go here.").pack(pady=20)

        # Admin Settings
        if self.current_user_role == 'admin':
            self._setup_admin_settings()
        else:
            ctk.CTkLabel(self.admin_frame, text="You do not have administrative privileges to access these settings.").pack(pady=20)
            self.tabview.hide("Admin Settings") # Hide the tab if not admin

    def _setup_admin_settings(self):
        self.admin_tabview = ctk.CTkTabview(self.admin_frame)
        self.admin_tabview.pack(padx=10, pady=10, fill="both", expand=True)

        self.admin_tabview.add("User Business Type")
        self.user_business_type_frame = self.admin_tabview.tab("User Business Type")

        self.user_business_type_frame.grid_columnconfigure(1, weight=1)

        # User selection
        ctk.CTkLabel(self.user_business_type_frame, text="Select User:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.user_combobox = ctk.CTkComboBox(self.user_business_type_frame, values=self._fetch_users())
        self.user_combobox.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.user_combobox.set("Select a user")

        # Business type selection
        ctk.CTkLabel(self.user_business_type_frame, text="Select Business Type:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.business_type_combobox = ctk.CTkComboBox(self.user_business_type_frame, values=self._fetch_business_types())
        self.business_type_combobox.grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        self.business_type_combobox.set("Select business type")

        # Update button
        update_button = ctk.CTkButton(self.user_business_type_frame, text="Update User Business Type", command=self._update_user_business_type)
        update_button.grid(row=2, column=0, columnspan=2, padx=10, pady=20, sticky="ew")

    def _fetch_users(self):
        users = fetch_all("SELECT username FROM users ORDER BY username ASC")
        return [user['username'] for user in users]

    def _fetch_business_types(self):
        business_types = fetch_all("SELECT name FROM business_types ORDER BY name ASC")
        return [bt['name'] for bt in business_types]

    def _update_user_business_type(self):
        selected_username = self.user_combobox.get()
        selected_business_type = self.business_type_combobox.get()

        if selected_username == "Select a user" or selected_business_type == "Select business type":
            messagebox.showwarning("Input Error", "Please select both a user and a business type.")
            return

        try:
            execute_query("UPDATE users SET business_type = ? WHERE username = ?", (selected_business_type, selected_username))
            messagebox.showinfo("Success", f"Business type for {selected_username} updated to {selected_business_type}.")
            # If the current logged-in user's business type was changed, update it in the app instance
            if selected_username == self.app.current_username:
                self.app.current_business_type = selected_business_type
                # Refresh main window if it's open to reflect the change
                if hasattr(self.app, 'main_window_instance') and self.app.main_window_instance:
                    self.app.main_window_instance.update_business_type_display()

        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to update business type: {e}")
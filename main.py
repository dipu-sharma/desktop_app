import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from custom_widgets import ModernDialog
from ui_theme import Theme
from tkinter import filedialog
import shutil
from datetime import datetime
import sqlite3
import sqlcipher3.dbapi2 as sqlite3_cipher
from db_config import init_db, get_connection, get_backup_password

# Importing app
from app.login import LoginWindow
from app.main import MainWindow
from app.products import ProductsWindow
from app.sales import SalesWindow
from app.inventory import InventoryWindow
from app.reports import ReportsWindow
from app.settings import SettingsWindow
from app.customers import CustomersWindow
from app.suppliers import SuppliersWindow
from app.purchases import PurchasesWindow
from app.prescriptions import PrescriptionsWindow
from app.payments import PaymentsWindow
from app.users import UsersWindow
from app.register import RegisterWindow


# Import trial management utilities and subscription window
from utils import set_install_date_if_not_exists, is_trial_expired, get_remaining_trial_days
from subscription_window import SubscriptionWindow
from security_manager import check_license_file, LicenseStatus, get_system_id # New import


class DS_APP:
    def __init__(self):
        ctk.set_appearance_mode("System")  # Modes: "System" (default), "Dark", "Light"
        ctk.set_default_color_theme("blue")  # Themes: "blue" (default), "dark-blue", "green"

        init_db()
        set_install_date_if_not_exists() # Record installation date

        self.root = ctk.CTk()
        self.root.withdraw()  # hide until login
        self.root.protocol("WM_DELETE_WINDOW", self._on_root_close)

        self.current_business_type = None
        self.current_sub_business_type = None
        self.current_user_role = None
        self.current_username = None
        
        self.system_id = get_system_id() # Get system ID
        self.license_status = check_license_file() # Get detailed license status
        self.is_licensed = self.license_status.is_valid # Check for valid license file
        self.is_trial_expired_status = is_trial_expired() # Store trial status
        self.remaining_trial_days_count = get_remaining_trial_days()

        # Show subscription window first based on trial status
        self._show_subscription_on_startup()

    def set_close_protocol(self, window):
        """Attach close behavior to any Toplevel window: destroy itself"""
        window.protocol("WM_DELETE_WINDOW", window.destroy)

    # ---------------- Trial Management ---------------- #
    def _show_subscription_on_startup(self):
        if self.is_licensed: # If licensed, bypass trial logic
            self.show_login_window()
            return

        if self.is_trial_expired_status:
            # If trial is expired, show window and prevent main app from starting
            sub_win = SubscriptionWindow(self.root, self.remaining_trial_days_count, self.license_status)
            sub_win.grab_set()
            self.root.wait_window(sub_win)
            if self.root.winfo_exists():
                self.root.quit()
                self.root.destroy()
            return
        elif self.remaining_trial_days_count <= 3 and self.remaining_trial_days_count > 0:
            # Pass full license_status to SubscriptionWindow
            sub_win = SubscriptionWindow(self.root, self.remaining_trial_days_count, self.license_status)
            sub_win.grab_set()
            self.root.wait_window(sub_win)
            if not self.root.winfo_exists():
                return

        self.show_login_window() # Proceed to login after trial check

    # ---------------- Windows ---------------- #

    def _present_window(self, window, maximize=False):
        """Ensure a CTkToplevel window becomes visible, foregrounded, and focused after CTk initialization."""
        def _show():
            if window.winfo_exists():
                window.deiconify()
                if maximize:
                    try:
                        window.state('zoomed')
                    except Exception:
                        try:
                            window.attributes('-zoomed', True)
                        except Exception:
                            pass
                window.lift()
                window.attributes("-topmost", True)
                window.focus_force()
                window.after(250, lambda: window.winfo_exists() and window.attributes("-topmost", False))
        window.after(100, _show)

    def _bind_quit_shortcut(self, window, callback):
        """Bind 'q' and 'Q' across the window hierarchy, ignoring text input widgets."""
        def _on_q(event):
            try:
                if event.widget.winfo_class() in ("Entry", "TEntry", "Text", "Spinbox"):
                    return
                if event.widget.winfo_toplevel() is not window:
                    return
            except Exception:
                return
            callback()
            return "break"

        window.bind_all("<q>", _on_q, add="+")
        window.bind_all("<Q>", _on_q, add="+")

    def show_login_window(self):
        login_win = ctk.CTkToplevel(self.root)
        self.set_close_protocol(login_win)
        login_inst = LoginWindow(login_win, self)
        self._bind_quit_shortcut(login_win, login_inst.on_close)
        self._present_window(login_win)

    def logout(self):
        """Confirm and handle logout"""
        dialog = ModernDialog(
            self.root, 
            title="Logout Confirmation", 
            message="Are you sure you want to logout? Your current session will be ended.", 
            icon="logout", 
            options=["No", "Yes"],
            theme_color=Theme.DANGER
        )
        if dialog.get_result() == "Yes":
            # Clear user session data
            self.current_business_type = None
            self.current_sub_business_type = None
            self.current_user_role = None
            self.current_username = None
            
            # Close main window
            if hasattr(self, 'main_window_instance'):
                # We need to destroy the Toplevel window which is self.main_window_instance.master
                try:
                    self.main_window_instance.master.destroy()
                except:
                    pass
                del self.main_window_instance
            
            # Show login window
            self.show_login_window()

    def show_main_window(self, business_type):
        self.current_business_type = business_type # Set the app's business type
        main_win = ctk.CTkToplevel(self.root)
        main_win.protocol("WM_DELETE_WINDOW", self._on_root_close)  # Make closing this window trigger app exit
        # Pass the trial status AND license status to the MainWindow
        self.main_window_instance = MainWindow(main_win, self, self.is_trial_expired_status, self.is_licensed, self.license_status) # Modified
        self._bind_quit_shortcut(main_win, self._on_root_close)
        self._present_window(main_win, maximize=True)

    def show_products_window(self, master=None):
        if master is None:
            products_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(products_win)
            ProductsWindow(products_win, self)
        else:
            ProductsWindow(master, self)

    def show_sales_window(self, master=None, bill_type="GST_INVOICE"):
        if master is None:
            sales_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(sales_win)
            SalesWindow(sales_win, self, bill_type=bill_type)
        else:
            SalesWindow(master, self, bill_type=bill_type)

    def show_inventory_window(self, master=None):
        if master is None:
            inventory_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(inventory_win)
            InventoryWindow(inventory_win, self)
        else:
            InventoryWindow(master, self)

    def show_reports_window(self, master=None):
        if master is None:
            reports_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(reports_win)
            ReportsWindow(reports_win, self)
        else:
            ReportsWindow(master, self)

    def show_expenses_window(self, master=None):
        from app.expenses import ExpensesWindow
        if master is None:
            expenses_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(expenses_win)
            ExpensesWindow(expenses_win, self)
        else:
            ExpensesWindow(master, self)

    def show_ledger_returns_window(self, master=None):
        from app.ledger_returns import LedgerReturnsWindow
        if master is None:
            lr_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(lr_win)
            LedgerReturnsWindow(lr_win, self)
        else:
            LedgerReturnsWindow(master, self)

    def show_settings_window(self, master=None):
        if master is None:
            settings_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(settings_win)
            SettingsWindow(settings_win, self)
        else:
            SettingsWindow(master, self)

    def show_customers_window(self, master=None):
        if master is None:
            customers_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(customers_win)
            CustomersWindow(customers_win, self)
        else:
            CustomersWindow(master, self)

    def show_suppliers_window(self, master=None):
        if master is None:
            suppliers_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(suppliers_win)
            SuppliersWindow(suppliers_win, self)
        else:
            SuppliersWindow(master, self)

    def show_purchases_window(self, master=None, bill_type="GST_INVOICE"):
        if master is None:
            purchases_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(purchases_win)
            PurchasesWindow(purchases_win, self, bill_type=bill_type)
        else:
            PurchasesWindow(master, self, bill_type=bill_type)

    def show_prescriptions_window(self, master=None):
        if master is None:
            prescriptions_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(prescriptions_win)
            PrescriptionsWindow(prescriptions_win, self)
        else:
            PrescriptionsWindow(master, self)

    def show_payments_window(self, master=None):
        if master is None:
            payments_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(payments_win)
            PaymentsWindow(payments_win, self)
        else:
            PaymentsWindow(master, self)

    def show_users_window(self, master=None):
        if master is None:
            users_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(users_win)
            UsersWindow(users_win, self)
        else:
            UsersWindow(master, self)

    def show_register_window(self, master=None):
        if master is None:
            register_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(register_win)
            RegisterWindow(register_win, self)
        else:
            RegisterWindow(master, self)

    def show_categories_window(self, master=None):
        if master is None:
            categories_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(categories_win)
            from app.categories import CategoryWindow # Import here to avoid circular dependency
            CategoryWindow(categories_win, self)
        else:
            from app.categories import CategoryWindow
            CategoryWindow(master, self)

    def show_taxes_window(self, master=None):
        if master is None:
            taxes_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(taxes_win)
            from app.taxes import TaxWindow # Import here to avoid circular dependency
            TaxWindow(taxes_win, self)
        else:
            from app.taxes import TaxWindow
            TaxWindow(master, self)

    def show_units_window(self, master=None):
        if master is None:
            units_win = ctk.CTkToplevel(self.root)
            self.set_close_protocol(units_win)
            from app.units import UnitWindow # Import here to avoid circular dependency
            UnitWindow(units_win, self)
        else:
            from app.units import UnitWindow
            UnitWindow(master, self)

    # ---------------- Backup ---------------- #

    def _backup_data(self, dest_path):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            final_backup_path = f"{dest_path}/ds_app_backup_{timestamp}.db"
            temp_encrypted_db_path = f"{dest_path}/temp_encrypted_{timestamp}.db" # Temporary file for encrypted db

            # Get the backup password
            backup_password = get_backup_password()

            # Connect to the source database (encrypted via db_config)
            src_conn = get_connection()
            src_cursor = src_conn.cursor()

            # Ensure the directory exists before creating the file
            import os
            os.makedirs(dest_path, exist_ok=True)

            # Connect to the temporary encrypted destination database
            dest_conn = sqlite3_cipher.connect(temp_encrypted_db_path)
            safe_password = backup_password.replace("'", "''")
            dest_conn.execute(f"PRAGMA key = '{safe_password}';")
            dest_conn.execute("PRAGMA cipher_page_size = 4096;")
            dest_conn.execute("PRAGMA kdf_iter = 64000;")

            # 1. Get schema and data from source and apply to destination
            schema_dump = "".join(src_conn.iterdump())
            dest_conn.executescript(schema_dump) # Execute all schema and data statements on encrypted DB
            
            dest_conn.commit() # Commit all changes to the encrypted database

            # Close connections
            dest_conn.close()
            src_conn.close()

            # Rename the temporary file to the final backup name
            shutil.move(temp_encrypted_db_path, final_backup_path)

            CTkMessagebox(title="Backup", message=f"Database backed up successfully and encrypted to {final_backup_path}")
            return True
        except Exception as e:
            CTkMessagebox(title="Backup Error", message=f"Failed to backup database: {e}", icon="cancel")
            return False

    # ---------------- Close ---------------- #

    def _on_root_close(self):
        """Destroy the entire application cleanly with confirmation and optional backup"""
        dialog = ModernDialog(
            self.root,
            title="Exit Application",
            message="Are you sure you want to close DS_APP Management System?",
            icon="warning",
            options=["Cancel", "Exit"],
            theme_color=Theme.TEXT_MAIN
        )
        
        choice = dialog.get_result()
        
        if choice == "Exit":
            backup_dialog = ModernDialog(
                self.root,
                title="Backup Data",
                message="Would you like to backup your database before exiting?",
                icon="question",
                options=["No", "Yes"],
                theme_color=Theme.SUCCESS
            )
            
            backup_choice = backup_dialog.get_result()

            if backup_choice == "Yes":
                backup_dir = filedialog.askdirectory(parent=self.root, title="Select Backup Location")
                if backup_dir:
                    if self._backup_data(backup_dir):
                        self.root.quit()
                        self.root.destroy()
                else:
                    dialog = ModernDialog(
                        self.root,
                        title="Backup Cancelled",
                        message="Data backup cancelled. Exiting application.",
                        icon="info",
                        options=["OK"]
                    )
                    dialog.get_result()
                    self.root.quit()
                    self.root.destroy()
            elif backup_choice == "No":
                self.root.quit()
                self.root.destroy()
            # If backup_choice is None (window closed without clicking), do nothing and don't exit.

    def run(self):
        try:
            if self.root.winfo_exists():
                self.root.mainloop()
        except Exception:
            pass


if __name__ == "__main__":
    app = DS_APP()
    app.run()
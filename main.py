import tkinter as tk
from tkinter import messagebox, filedialog
import shutil
from datetime import datetime
import sqlite3
import sqlcipher3.dbapi2 as sqlite3_cipher
from db_config import init_db, DB_FILE, get_backup_password
from utils import center_toplevel_window # Moved from inside show_main_window
# Importing modules
from modules.login import LoginWindow
from modules.main import MainWindow
from modules.products import ProductsWindow
from modules.sales import SalesWindow
from modules.inventory import InventoryWindow
from modules.reports import ReportsWindow
from modules.settings import SettingsWindow
from modules.customers import CustomersWindow
from modules.suppliers import SuppliersWindow
from modules.purchases import PurchasesWindow
from modules.prescriptions import PrescriptionsWindow
from modules.payments import PaymentsWindow
from modules.users import UsersWindow
from modules.register import RegisterWindow


class DS_APP:
    def __init__(self):
        init_db()

        self.root = tk.Tk()
        self.root.withdraw()  # hide until login
        self.root.protocol("WM_DELETE_WINDOW", self._on_root_close)
        self.show_login_window()

    def set_close_protocol(self, window):
        """Attach close behavior to any Toplevel window: destroy itself"""
        window.protocol("WM_DELETE_WINDOW", window.destroy)

    # ---------------- Windows ---------------- #

    def show_login_window(self):
        login_win = tk.Toplevel(self.root)
        self.set_close_protocol(login_win)
        LoginWindow(login_win, self)

    def show_main_window(self, business_type):
        self.current_business_type = business_type # Set the app's business type
        main_win = tk.Toplevel(self.root)
        main_win.protocol("WM_DELETE_WINDOW", self._on_root_close)  # Make closing this window trigger app exit
        # Center the main window
        # MainWindow expects its geometry to be set by itself, so we just set initial position here.
        # MainWindow has geometry("1100x700")

        center_toplevel_window(main_win, 1100, 700) # Assuming default size of MainWindow
        MainWindow(main_win, self)

    def show_products_window(self):
        products_win = tk.Toplevel(self.root)
        self.set_close_protocol(products_win)
        ProductsWindow(products_win, self)

    def show_sales_window(self):
        sales_win = tk.Toplevel(self.root)
        self.set_close_protocol(sales_win)
        SalesWindow(sales_win, self)

    def show_inventory_window(self):
        inventory_win = tk.Toplevel(self.root)
        self.set_close_protocol(inventory_win)
        InventoryWindow(inventory_win, self)

    def show_reports_window(self):
        reports_win = tk.Toplevel(self.root)
        self.set_close_protocol(reports_win)
        ReportsWindow(reports_win, self)

    def show_settings_window(self):
        settings_win = tk.Toplevel(self.root)
        self.set_close_protocol(settings_win)
        center_toplevel_window(settings_win, 800, 500)

    def show_customers_window(self):
        customers_win = tk.Toplevel(self.root)
        self.set_close_protocol(customers_win)
        center_toplevel_window(customers_win, 900, 520)

    def show_suppliers_window(self):
        suppliers_win = tk.Toplevel(self.root)
        self.set_close_protocol(suppliers_win)
        center_toplevel_window(suppliers_win, 750, 480)

    def show_purchases_window(self):
        purchases_win = tk.Toplevel(self.root)
        self.set_close_protocol(purchases_win)
        center_toplevel_window(purchases_win, 920, 560)

    def show_prescriptions_window(self):
        prescriptions_win = tk.Toplevel(self.root)
        self.set_close_protocol(prescriptions_win)
        center_toplevel_window(prescriptions_win, 900, 540)

    def show_payments_window(self):
        payments_win = tk.Toplevel(self.root)
        self.set_close_protocol(payments_win)
        center_toplevel_window(payments_win, 720, 420)

    def show_users_window(self):
        users_win = tk.Toplevel(self.root)
        self.set_close_protocol(users_win)
        center_toplevel_window(users_win, 640, 440)

    def show_register_window(self):
        register_win = tk.Toplevel(self.root)
        self.set_close_protocol(register_win)
        RegisterWindow(register_win, self)

    # ---------------- Backup ---------------- #

    def _backup_data(self, dest_path):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            final_backup_path = f"{dest_path}/medicines_backup_{timestamp}.db"
            temp_encrypted_db_path = f"{dest_path}/temp_encrypted_{timestamp}.db" # Temporary file for encrypted db

            # Get the backup password
            backup_password = get_backup_password()

            # Connect to the unencrypted source database
            src_conn = sqlite3.connect(DB_FILE)
            src_cursor = src_conn.cursor()

            # Ensure the directory exists before creating the file
            import os
            os.makedirs(os.path.dirname(dest_path), exist_ok=True) # Use dest_path directly

            # Connect to the temporary encrypted destination database
            dest_conn = sqlite3_cipher.connect(temp_encrypted_db_path)
            dest_conn.execute(f"PRAGMA key = '{backup_password}';")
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

            messagebox.showinfo("Backup", f"Database backed up successfully and encrypted to {final_backup_path}")
            return True
        except Exception as e:
            messagebox.showerror("Backup Error", f"Failed to backup database: {e}")
            return False

    # ---------------- Close ---------------- #

    def _on_root_close(self):
        """Destroy the entire application cleanly with confirmation and optional backup"""
        if messagebox.askokcancel("Exit", "Are you sure you want to exit the application?"):
            if messagebox.askyesno("Backup Data", "Do you want to backup your data before exiting?"):
                backup_dir = filedialog.askdirectory(parent=self.root, title="Select Backup Location")
                if backup_dir:
                    if self._backup_data(backup_dir):
                        self.root.quit()
                        self.root.destroy()
                else:
                    messagebox.showinfo("Backup Cancelled", "Data backup cancelled. Exiting application.")
                    self.root.quit()
                    self.root.destroy()
            else:
                self.root.quit()
                self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = DS_APP()
    app.run()

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from db_config import get_connection
from utils import fetch_all, execute_query, center_toplevel_window  # New import


class RegisterWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Register New User")
        center_toplevel_window(self.master, 500, 550)  # Use utility function
        self.master.resizable(False, False)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.setup_ui()

    def setup_ui(self):
        frame = ctk.CTkFrame(self.master, corner_radius=15, width=400, height=500)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        frame.grid_rowconfigure((0, 1, 2, 3, 4, 5, 6, 7, 8), weight=0)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(frame, text="Register", font=("Helvetica", 24, "bold")).grid(
            row=0, column=0, pady=(20, 10)
        )

        # Username
        ctk.CTkLabel(frame, text="Username").grid(row=1, column=0, padx=40, sticky="w")
        self.username_entry = ctk.CTkEntry(
            frame, placeholder_text="Enter username", width=300
        )
        self.username_entry.grid(row=2, column=0, padx=40, pady=(0, 10))

        # Password
        ctk.CTkLabel(frame, text="Password").grid(row=3, column=0, padx=40, sticky="w")
        self.password_entry = ctk.CTkEntry(
            frame, placeholder_text="Enter password", show="•", width=300
        )
        self.password_entry.grid(row=4, column=0, padx=40, pady=(0, 10))

        # Confirm Password
        ctk.CTkLabel(frame, text="Confirm Password").grid(
            row=5, column=0, padx=40, sticky="w"
        )
        self.confirm_password_entry = ctk.CTkEntry(
            frame, placeholder_text="Confirm password", show="•", width=300
        )
        self.confirm_password_entry.grid(row=6, column=0, padx=40, pady=(0, 10))

        # Role
        ctk.CTkLabel(frame, text="Role").grid(row=7, column=0, padx=40, sticky="w")
        self.role_options = ["admin", "pharmacist", "cashier"]
        self.role_var = ctk.StringVar(value=self.role_options[0])
        self.role_menu = ctk.CTkOptionMenu(
            frame, values=self.role_options, variable=self.role_var
        )
        self.role_menu.grid(row=8, column=0, padx=40, pady=(0, 10), sticky="ew")

        # Business Type
        ctk.CTkLabel(frame, text="Business Type").grid(
            row=9, column=0, padx=40, sticky="w"
        )
        self.business_type_options = self._get_business_type_options()
        self.business_type_var = ctk.StringVar(
            value=self.business_type_options[0] if self.business_type_options else ""
        )
        self.business_type_menu = ctk.CTkOptionMenu(
            frame, values=self.business_type_options, variable=self.business_type_var
        )
        self.business_type_menu.grid(
            row=10, column=0, padx=40, pady=(0, 10), sticky="ew"
        )

        # Sub Business Type
        ctk.CTkLabel(frame, text="Sub Business Type").grid(
            row=11, column=0, padx=40, sticky="w"
        )
        self.sub_business_type_options = [
            "Retail",
            "Wholesale",
            "Distributor",
            "Manufacturer",
        ]  # Hardcoded as per schema CHECK constraint
        self.sub_business_type_var = ctk.StringVar(
            value=self.sub_business_type_options[0]
        )
        self.sub_business_type_menu = ctk.CTkOptionMenu(
            frame,
            values=self.sub_business_type_options,
            variable=self.sub_business_type_var,
        )
        self.sub_business_type_menu.grid(
            row=12, column=0, padx=40, pady=(0, 20), sticky="ew"
        )

        # Register button
        ctk.CTkButton(
            frame, text="Register", command=self.register_user, width=300
        ).grid(row=13, column=0, padx=40, pady=(0, 10))

        # Back to Login
        ctk.CTkButton(
            frame, text="Back to Login", command=self.master.destroy, fg_color="gray"
        ).grid(row=14, column=0, padx=40, pady=(0, 20))

    def _get_business_type_options(self):
        businesses = fetch_all("SELECT name FROM business_types ORDER BY name ASC")
        return [b["name"] for b in businesses] if businesses else []

    def register_user(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        confirm_password = self.confirm_password_entry.get().strip()
        role = self.role_var.get()
        business_type = self.business_type_var.get()
        sub_business_type = self.sub_business_type_var.get()

        if not username or not password or not confirm_password:
            CTkMessagebox(
                title="Registration Error",
                message="All fields are required.",
                icon="cancel",
            )
            return

        if password != confirm_password:
            CTkMessagebox(
                title="Registration Error",
                message="Passwords do not match.",
                icon="cancel",
            )
            return

        if not business_type:
            CTkMessagebox(
                title="Registration Error",
                message="Business Type is required.",
                icon="cancel",
            )
            return

        if not sub_business_type:
            CTkMessagebox(
                title="Registration Error",
                message="Sub Business Type is required.",
                icon="cancel",
            )
            return

        conn = get_connection()
        cur = conn.cursor()

        try:
            # Check if username already exists
            cur.execute("SELECT id FROM users WHERE username = ?", (username,))
            if cur.fetchone():
                CTkMessagebox(
                    title="Registration Error",
                    message="Username already exists.",
                    icon="cancel",
                )
                return

            execute_query(
                "INSERT INTO users (username, password, role, business_type, sub_business_type) VALUES (?, ?, ?, ?, ?)",
                (username, password, role, business_type, sub_business_type),
            )
            CTkMessagebox(title="Success", message="User registered successfully!")
            self.master.destroy()  # Close registration window
            self.app.show_login_window()  # Show login window again
        except Exception as e:
            CTkMessagebox(
                title="Database Error",
                message=f"Failed to register user: {e}",
                icon="cancel",
            )
        finally:
            conn.close()

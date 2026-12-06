import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from db_config import get_connection
from utils import fetch_all, fetch_one, execute_query, center_toplevel_window, show_auto_closing_messagebox, hash_password
from app.enums import BusinessType, SubBusinessType, UserRole
from ui_theme import Theme
import re

class RegisterWindow:

    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Register New User")
        center_toplevel_window(self.master, 480, 680)  # Use utility function
        self.master.resizable(False, False)
        self.master.protocol("WM_DELETE_WINDOW", self.back_to_login)
        self.master.configure(fg_color=Theme.BG_MAIN)

        Theme.apply_style(self.master)

        self.setup_ui()

    def setup_ui(self):
        frame = ctk.CTkFrame(self.master, fg_color=Theme.BG_CARD, corner_radius=15, border_width=1, border_color=Theme.BORDER)
        frame.pack(fill="both", expand=True, padx=30, pady=25)

        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(frame, text="Register", font=Theme.get_font(size=24, weight="bold"), text_color=Theme.ACCENT).grid(
            row=0, column=0, pady=(20, 10)
        )

        # Email (as Username)
        ctk.CTkLabel(frame, text="Email Address").grid(row=1, column=0, padx=40, sticky="w")
        self.username_entry = ctk.CTkEntry(
            frame, placeholder_text="Enter your email ID", width=300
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
        has_admin = bool(fetch_one("SELECT id FROM users WHERE role = 'admin' LIMIT 1"))
        self.role_options = [r.value for r in UserRole if not (has_admin and r == UserRole.ADMIN)]
        default_role = self.role_options[0] if self.role_options else UserRole.CASHIER.value
        self.role_var = ctk.StringVar(value=default_role)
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
            value=BusinessType.PHARMA.value if BusinessType.PHARMA.value in self.business_type_options else (self.business_type_options[0] if self.business_type_options else "")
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
        self.sub_business_type_options = [SubBusinessType.RETAIL.value, SubBusinessType.WHOLESALE.value]
        self.sub_business_type_var = ctk.StringVar(value=SubBusinessType.RETAIL.value)
        self.sub_business_type_menu = ctk.CTkOptionMenu(
            frame,
            values=self.sub_business_type_options,
            variable=self.sub_business_type_var,
            command=self._on_sub_type_change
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
            frame, text="Back to Login", command=self.back_to_login, fg_color="gray"
        ).grid(row=14, column=0, padx=40, pady=(0, 20))

    def back_to_login(self):
        self.master.destroy()
        self.app.show_login_window()

    def _on_sub_type_change(self, value):
        if value == SubBusinessType.WHOLESALE.value:
            self.business_type_var.set(BusinessType.PHARMA.value)
            self.business_type_menu.configure(state="disabled")
        else:
            self.business_type_menu.configure(state="normal")
            if self.business_type_var.get() == BusinessType.PHARMA.value:
                pass # keep it
            else:
                self.business_type_var.set(self.business_type_options[0] if self.business_type_options else "")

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

        # Email validation
        email_pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
        if not re.match(email_pattern, username):
            CTkMessagebox(
                title="Registration Error",
                message="Please enter a valid email address.",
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

        if sub_business_type == SubBusinessType.WHOLESALE.value and business_type != BusinessType.PHARMA.value:
            CTkMessagebox(
                title="Registration Error",
                message=f"Wholesale is only available for {BusinessType.PHARMA.value} business type.",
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

            if role == UserRole.ADMIN.value:
                cur.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
                if cur.fetchone():
                    CTkMessagebox(
                        title="Registration Error",
                        message="An administrator account already exists. Please contact an admin to create admin accounts.",
                        icon="cancel",
                    )
                    return

            execute_query(
                "INSERT INTO users (username, password, role, business_type, sub_business_type) VALUES (?, ?, ?, ?, ?)",
                (username, hash_password(password), role, business_type, sub_business_type),
            )
            self.master.destroy()  # Close registration window
            self.app.show_login_window()  # Show login window again
            show_auto_closing_messagebox(master=None, title="Success", message="User registered successfully!")
        except Exception as e:
            CTkMessagebox(
                title="Database Error",
                message=f"Failed to register user: {e}",
                icon="cancel",
            )
        finally:
            conn.close()

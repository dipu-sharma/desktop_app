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
        self.master.title("DS_APP - Create Account")
        center_toplevel_window(self.master, 880, 620)  # Use utility function
        self.master.resizable(False, False)
        self.master.protocol("WM_DELETE_WINDOW", self.back_to_login)
        self.master.configure(fg_color=Theme.BG_MAIN)

        Theme.apply_style(self.master)

        self.setup_ui()

    def setup_ui(self):
        outer = ctk.CTkFrame(
            self.master,
            fg_color=Theme.BG_CARD,
            corner_radius=20,
            border_width=1,
            border_color=Theme.BORDER,
        )
        outer.pack(fill="both", expand=True, padx=24, pady=24)
        outer.grid_columnconfigure(0, weight=0)
        outer.grid_columnconfigure(1, weight=1)
        outer.grid_rowconfigure(0, weight=1)

        # Left Branded Panel
        left = ctk.CTkFrame(outer, fg_color=Theme.SIDEBAR_BG, corner_radius=16, width=320)
        left.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        left.pack_propagate(False)

        left_inner = ctk.CTkFrame(left, fg_color="transparent")
        left_inner.pack(fill="both", expand=True, padx=26, pady=26)

        ctk.CTkLabel(
            left_inner,
            text="WORKSPACE SETUP",
            fg_color="#1e293b",
            text_color="#60a5fa",
            corner_radius=6,
            padx=10,
            pady=3,
            font=Theme.get_font(size=10, weight="bold"),
        ).pack(anchor="w", pady=(0, 12))

        ctk.CTkLabel(
            left_inner,
            text="Create Account",
            font=Theme.get_font(size=28, weight="bold"),
            text_color="white",
        ).pack(anchor="w")

        ctk.CTkLabel(
            left_inner,
            text="Launch your store or wholesale desk in seconds.",
            font=Theme.get_font(size=12),
            text_color="#94a3b8",
            wraplength=260,
            justify="left",
        ).pack(anchor="w", pady=(4, 22))

        modes = [
            ("🏪", "Retail Mode", "Pharma, Grocery, Bakery & Retail Shops"),
            ("🚛", "Wholesale Mode", "Buyer/Seller Ledgers, FEFO & Schemes"),
            ("🛡️", "Role Control", "Admin, Pharmacist & Cashier profiles"),
        ]
        for icon, title, desc in modes:
            box = ctk.CTkFrame(left_inner, fg_color="#1e293b", corner_radius=10)
            box.pack(fill="x", pady=6)
            ctk.CTkLabel(box, text=f"{icon}  {title}", text_color="white", font=Theme.get_font(size=12, weight="bold"), anchor="w").pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(box, text=desc, text_color="#94a3b8", font=Theme.get_font(size=11), anchor="w").pack(fill="x", padx=12, pady=(1, 8))

        ctk.CTkLabel(
            left_inner,
            text="● AES-256 / SQLCipher Secured",
            text_color=Theme.SUCCESS,
            font=Theme.get_font(size=11, weight="bold"),
        ).pack(side="bottom", anchor="w", pady=(10, 0))

        # Right Form Panel
        right = ctk.CTkFrame(outer, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=32, pady=24)

        ctk.CTkLabel(right, text="Get started", font=Theme.get_font(size=22, weight="bold"), text_color=Theme.TEXT_MAIN).pack(anchor="w")
        ctk.CTkLabel(right, text="Fill in your account and business details below.", font=Theme.get_font(size=12), text_color=Theme.TEXT_MUTED).pack(anchor="w", pady=(0, 16))

        # Email (as Username)
        ctk.CTkLabel(right, text="Email Address", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MAIN).pack(anchor="w", pady=(0, 4))
        self.username_entry = ctk.CTkEntry(
            right, placeholder_text="name@company.com", height=38, corner_radius=10,
            border_width=1, border_color=Theme.BORDER, fg_color=Theme.INPUT_BG
        )
        self.username_entry.pack(fill="x", pady=(0, 12))

        # Password + Confirm Password (2 columns)
        pw_row = ctk.CTkFrame(right, fg_color="transparent")
        pw_row.pack(fill="x", pady=(0, 12))
        pw_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(pw_row, text="Password", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MAIN).grid(row=0, column=0, sticky="w", pady=(0, 4))
        ctk.CTkLabel(pw_row, text="Confirm Password", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MAIN).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 4))
        self.password_entry = ctk.CTkEntry(
            pw_row, placeholder_text="••••••••", show="•", height=38, corner_radius=10,
            border_width=1, border_color=Theme.BORDER, fg_color=Theme.INPUT_BG
        )
        self.password_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        self.confirm_password_entry = ctk.CTkEntry(
            pw_row, placeholder_text="••••••••", show="•", height=38, corner_radius=10,
            border_width=1, border_color=Theme.BORDER, fg_color=Theme.INPUT_BG
        )
        self.confirm_password_entry.grid(row=1, column=1, sticky="ew", padx=(6, 0))

        # Role + Sub Business Type (2 columns)
        meta_row = ctk.CTkFrame(right, fg_color="transparent")
        meta_row.pack(fill="x", pady=(0, 12))
        meta_row.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(meta_row, text="Role", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MAIN).grid(row=0, column=0, sticky="w", pady=(0, 4))
        ctk.CTkLabel(meta_row, text="Sub Business Type", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MAIN).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 4))

        has_admin = bool(fetch_one("SELECT id FROM users WHERE role = 'admin' LIMIT 1"))
        self.role_options = [r.value for r in UserRole if not (has_admin and r == UserRole.ADMIN)]
        default_role = self.role_options[0] if self.role_options else UserRole.CASHIER.value
        self.role_var = ctk.StringVar(value=default_role)
        self.role_menu = ctk.CTkOptionMenu(meta_row, values=self.role_options, variable=self.role_var, height=38, corner_radius=10)
        self.role_menu.grid(row=1, column=0, sticky="ew", padx=(0, 6))

        self.sub_business_type_options = [SubBusinessType.RETAIL.value, SubBusinessType.WHOLESALE.value]
        self.sub_business_type_var = ctk.StringVar(value=SubBusinessType.RETAIL.value)
        self.sub_business_type_menu = ctk.CTkOptionMenu(
            meta_row,
            values=self.sub_business_type_options,
            variable=self.sub_business_type_var,
            command=self._on_sub_type_change,
            height=38,
            corner_radius=10,
        )
        self.sub_business_type_menu.grid(row=1, column=1, sticky="ew", padx=(6, 0))

        # Business Type
        ctk.CTkLabel(right, text="Business Type", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MAIN).pack(anchor="w", pady=(0, 4))
        self.business_type_options = self._get_business_type_options()
        self.business_type_var = ctk.StringVar(
            value=BusinessType.PHARMA.value if BusinessType.PHARMA.value in self.business_type_options else (self.business_type_options[0] if self.business_type_options else "")
        )
        self.business_type_menu = ctk.CTkOptionMenu(
            right, values=self.business_type_options, variable=self.business_type_var, height=38, corner_radius=10
        )
        self.business_type_menu.pack(fill="x", pady=(0, 22))

        # Register button
        ctk.CTkButton(
            right,
            text="Create Account  →",
            command=self.register_user,
            height=42,
            corner_radius=10,
            fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER,
            font=Theme.get_font(size=14, weight="bold"),
        ).pack(fill="x", pady=(0, 10))

        # Back to Login
        ctk.CTkButton(
            right,
            text="← Back to Login",
            command=self.back_to_login,
            height=38,
            corner_radius=10,
            fg_color=Theme.INPUT_BG,
            text_color=Theme.TEXT_MAIN,
            hover_color=Theme.BORDER,
            border_width=1,
            border_color=Theme.BORDER,
            font=Theme.get_font(size=13, weight="bold"),
        ).pack(fill="x")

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

import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from db_config import get_connection
from utils import center_toplevel_window, verify_password, is_password_hashed, hash_password  # New import


from ui_theme import Theme

class LoginWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("DS_APP - Secure Login")
        center_toplevel_window(self.master, 840, 560)
        self.master.resizable(False, False)
        self.master.protocol("WM_DELETE_WINDOW", self.on_close)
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
        left = ctk.CTkFrame(outer, fg_color=Theme.SIDEBAR_BG, corner_radius=16, width=330)
        left.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        left.pack_propagate(False)

        left_inner = ctk.CTkFrame(left, fg_color="transparent")
        left_inner.pack(fill="both", expand=True, padx=28, pady=28)

        ctk.CTkLabel(
            left_inner,
            text="MARG-CLASS ERP SUITE",
            fg_color="#1e293b",
            text_color="#60a5fa",
            corner_radius=6,
            padx=10,
            pady=3,
            font=Theme.get_font(size=10, weight="bold"),
        ).pack(anchor="w", pady=(0, 12))

        ctk.CTkLabel(
            left_inner,
            text="DS_APP",
            font=Theme.get_font(size=34, weight="bold"),
            text_color="white",
        ).pack(anchor="w")

        ctk.CTkLabel(
            left_inner,
            text="Smart Billing  •  GST  •  Inventory",
            font=Theme.get_font(size=13),
            text_color="#94a3b8",
        ).pack(anchor="w", pady=(2, 24))

        highlights = [
            ("⚡", "Fast GST & Estimate Billing", "HSN, Batch, FEFO & Free-Qty Schemes"),
            ("📊", "GSTR-1, 2, 3B & P&L", "Auto CGST/SGST & Inter-state IGST"),
            ("🔒", "Encrypted Offline Vault", "Local SQLCipher database protection"),
        ]
        for icon, title, desc in highlights:
            item = ctk.CTkFrame(left_inner, fg_color="#1e293b", corner_radius=10)
            item.pack(fill="x", pady=6)
            ctk.CTkLabel(item, text=f"{icon}  {title}", text_color="white", font=Theme.get_font(size=12, weight="bold"), anchor="w").pack(fill="x", padx=12, pady=(8, 0))
            ctk.CTkLabel(item, text=desc, text_color="#94a3b8", font=Theme.get_font(size=11), anchor="w").pack(fill="x", padx=12, pady=(1, 8))

        ctk.CTkLabel(
            left_inner,
            text="● Ready for Indian Retail & Wholesale",
            text_color=Theme.SUCCESS,
            font=Theme.get_font(size=11, weight="bold"),
        ).pack(side="bottom", anchor="w", pady=(10, 0))

        # Right Form Panel
        right = ctk.CTkFrame(outer, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=36, pady=28)

        ctk.CTkLabel(
            right,
            text="Welcome back",
            font=Theme.get_font(size=24, weight="bold"),
            text_color=Theme.TEXT_MAIN,
        ).pack(anchor="w", pady=(12, 2))
        ctk.CTkLabel(
            right,
            text="Sign in to access your workspace.",
            font=Theme.get_font(size=13),
            text_color=Theme.TEXT_MUTED,
        ).pack(anchor="w", pady=(0, 22))

        # Username
        ctk.CTkLabel(
            right, 
            text="Email Address", 
            font=Theme.get_font(size=12, weight="bold"),
            text_color=Theme.TEXT_MAIN
        ).pack(anchor="w", pady=(0, 5))
        
        self.username_entry = ctk.CTkEntry(
            right, 
            placeholder_text="name@company.com", 
            height=42,
            corner_radius=10,
            border_width=1,
            border_color=Theme.BORDER,
            fg_color=Theme.INPUT_BG
        )
        self.username_entry.pack(fill="x", pady=(0, 14))
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus_set())

        # Password
        ctk.CTkLabel(
            right, 
            text="Password", 
            font=Theme.get_font(size=12, weight="bold"),
            text_color=Theme.TEXT_MAIN
        ).pack(anchor="w", pady=(0, 5))
        
        self.password_entry = ctk.CTkEntry(
            right, 
            placeholder_text="••••••••", 
            show="•", 
            height=42,
            corner_radius=10,
            border_width=1,
            border_color=Theme.BORDER,
            fg_color=Theme.INPUT_BG
        )
        self.password_entry.pack(fill="x", pady=(0, 10))
        self.password_entry.bind("<Return>", lambda e: self.login())

        # Options Row (Show Pass & Forgot)
        options_frame = ctk.CTkFrame(right, fg_color="transparent")
        options_frame.pack(fill="x", pady=(0, 20))

        self.show_pass = ctk.CTkCheckBox(
            options_frame, 
            text="Show Password", 
            command=self.toggle_password,
            font=Theme.get_font(size=12),
            checkbox_width=18,
            checkbox_height=18,
            border_width=2
        )
        self.show_pass.pack(side="left")

        forgot = ctk.CTkLabel(
            options_frame,
            text="Forgot Password?",
            text_color=Theme.ACCENT,
            cursor="hand2",
            font=Theme.get_font(size=12, weight="bold"),
        )
        forgot.pack(side="right")
        forgot.bind("<Button-1>", lambda e: CTkMessagebox(title="Assistance", message="Please contact your system administrator to reset your password."))

        # Login button
        self.login_btn = ctk.CTkButton(
            right,
            text="Sign In  →",
            command=self.login,
            fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER,
            font=Theme.get_font(size=14, weight="bold"),
            height=44,
            corner_radius=10
        )
        self.login_btn.pack(fill="x", pady=(0, 22))

        ctk.CTkFrame(right, height=1, fg_color=Theme.BORDER).pack(fill="x", pady=(0, 14))

        # Footer
        foot_row = ctk.CTkFrame(right, fg_color="transparent")
        foot_row.pack()
        ctk.CTkLabel(
            foot_row,
            text="Don't have an account?",
            font=Theme.get_font(size=12),
            text_color=Theme.TEXT_MUTED
        ).pack(side="left", padx=(0, 6))
        
        register_lbl = ctk.CTkLabel(
            foot_row,
            text="Create New Account",
            font=Theme.get_font(size=12, weight="bold"),
            text_color=Theme.ACCENT,
            cursor="hand2"
        )
        register_lbl.pack(side="left")
        register_lbl.bind("<Button-1>", lambda e: self.open_register())

    def open_register(self):
        self.master.destroy()
        self.app.show_register_window()

    def toggle_password(self):
        if self.show_pass.get() == 1:
            self.password_entry.configure(show="")
        else:
            self.password_entry.configure(show="•")

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, password, business_type, sub_business_type, role FROM users WHERE username = ?",
            (username,),
        )
        user_data = cur.fetchone()

        if user_data and verify_password(password, user_data["password"]):
            if not is_password_hashed(user_data["password"]):
                cur.execute(
                    "UPDATE users SET password = ? WHERE id = ?",
                    (hash_password(password), user_data["id"]),
                )
                conn.commit()
            conn.close()
            self.app.current_business_type = user_data["business_type"]
            self.app.current_sub_business_type = user_data["sub_business_type"]
            self.app.current_user_role = user_data["role"]
            self.app.current_username = username  # Store the current username
            self.master.destroy()
            self.app.show_main_window(self.app.current_business_type)
        else:
            conn.close()
            # Login failed
            msg_box = CTkMessagebox(
                title="Login Failed",
                message="Invalid username or password. Do you want to register a new user?",
                icon="cancel",  # CTkMessagebox uses "cancel" for error icon
                option_1="No",
                option_2="Yes",
            )
            if msg_box.get() == "Yes":
                self.master.destroy()  # Close login window
                self.app.show_register_window()  # Open registration window
            else:
                pass  # User chose not to register, stay on login page

    def on_close(self):
        self.app.root.quit()
        self.app.root.destroy()

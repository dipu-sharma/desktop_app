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
        center_toplevel_window(self.master, 460, 690)
        self.master.resizable(False, False)
        self.master.protocol("WM_DELETE_WINDOW", self.on_close)
        self.master.configure(fg_color=Theme.BG_MAIN)

        Theme.apply_style(self.master)
        self.setup_ui()

    def setup_ui(self):
        # Background decoration (optional but adds a modern touch)
        # We can use a simple frame as a "card"
        card = ctk.CTkFrame(
            self.master, 
            fg_color=Theme.BG_CARD, 
            corner_radius=20, 
            border_width=1, 
            border_color=Theme.BORDER
        )
        card.pack(fill="both", expand=True, padx=24, pady=24)

        # Rounded Branded Hero Banner inside the card
        hero = ctk.CTkFrame(card, fg_color=Theme.SIDEBAR_BG, corner_radius=14)
        hero.pack(fill="x", padx=14, pady=(14, 0))

        hero_inner = ctk.CTkFrame(hero, fg_color="transparent")
        hero_inner.pack(fill="x", padx=22, pady=18)

        ctk.CTkLabel(
            hero_inner,
            text="SECURE DESKTOP SUITE",
            fg_color="#1e293b",
            text_color="#60a5fa",
            corner_radius=6,
            padx=8,
            pady=2,
            font=Theme.get_font(size=10, weight="bold"),
        ).pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            hero_inner,
            text="DS_APP",
            font=Theme.get_font(size=28, weight="bold"),
            text_color="white",
        ).pack(anchor="w")

        ctk.CTkLabel(
            hero_inner,
            text="Smart Inventory • Billing • Analytics",
            font=Theme.get_font(size=12),
            text_color="#94a3b8",
        ).pack(anchor="w", pady=(2, 0))

        # Form Section
        form_frame = ctk.CTkFrame(card, fg_color="transparent")
        form_frame.pack(fill="x", padx=30, pady=(18, 0))

        ctk.CTkLabel(
            form_frame,
            text="Welcome back",
            font=Theme.get_font(size=18, weight="bold"),
            text_color=Theme.TEXT_MAIN,
        ).pack(anchor="w")
        ctk.CTkLabel(
            form_frame,
            text="Sign in to access your workspace.",
            font=Theme.get_font(size=12),
            text_color=Theme.TEXT_MUTED,
        ).pack(anchor="w", pady=(0, 10))

        # Username
        ctk.CTkLabel(
            form_frame, 
            text="Email Address", 
            font=Theme.get_font(weight="bold"),
            text_color=Theme.TEXT_MAIN
        ).pack(anchor="w", pady=(10, 5))
        
        self.username_entry = ctk.CTkEntry(
            form_frame, 
            placeholder_text="name@company.com", 
            height=45,
            corner_radius=10,
            border_width=1,
            border_color=Theme.BORDER,
            fg_color="#f8fafc"
        )
        self.username_entry.pack(fill="x", pady=(0, 15))
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus_set())

        # Password
        ctk.CTkLabel(
            form_frame, 
            text="Password", 
            font=Theme.get_font(weight="bold"),
            text_color=Theme.TEXT_MAIN
        ).pack(anchor="w", pady=(5, 5))
        
        self.password_entry = ctk.CTkEntry(
            form_frame, 
            placeholder_text="••••••••", 
            show="•", 
            height=45,
            corner_radius=10,
            border_width=1,
            border_color=Theme.BORDER,
            fg_color="#f8fafc"
        )
        self.password_entry.pack(fill="x", pady=(0, 10))
        self.password_entry.bind("<Return>", lambda e: self.login())

        # Options Row (Show Pass & Forgot)
        options_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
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
            form_frame,
            text="Sign In",
            command=self.login,
            fg_color=Theme.ACCENT,
            hover_color="#2563eb",
            font=Theme.get_font(size=14, weight="bold"),
            height=45,
            corner_radius=10
        )
        self.login_btn.pack(fill="x", pady=(10, 20))

        # Footer
        ctk.CTkLabel(
            card,
            text="Don't have an account?",
            font=Theme.get_font(size=12),
            text_color=Theme.TEXT_MUTED
        ).pack(pady=(10, 0))
        
        register_lbl = ctk.CTkLabel(
            card,
            text="Create New Account",
            font=Theme.get_font(size=12, weight="bold"),
            text_color=Theme.ACCENT,
            cursor="hand2"
        )
        register_lbl.pack()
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

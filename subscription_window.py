import customtkinter as ctk
from utils import center_toplevel_window
from security_manager import LicenseStatus


from ui_theme import Theme

class SubscriptionWindow(ctk.CTkToplevel):
    def __init__(self, master, remaining_days=0, license_status: LicenseStatus = None):
        super().__init__(master)
        self.master = master
        self.title("Subscription Status")
        center_toplevel_window(self, 450, 400)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.configure(fg_color=Theme.BG_MAIN)

        self.remaining_days = remaining_days
        self.license_status = license_status

        self.bind("<q>", lambda _e: self.on_closing())
        self.bind("<Q>", lambda _e: self.on_closing())

        self.setup_ui()

    def setup_ui(self):
        card = ctk.CTkFrame(self, fg_color=Theme.BG_CARD, corner_radius=20, border_width=1, border_color=Theme.BORDER)
        card.pack(pady=30, padx=30, fill="both", expand=True)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(pady=20, padx=25, fill="both", expand=True)

        has_license_error = (
            self.license_status is not None
            and not self.license_status.is_valid
            and self.license_status.message != "License file not found."
        )

        if has_license_error:
            icon_text = "⚠️"
            title_text = "License Issue"
            color = Theme.DANGER
            message_text = self.license_status.message
            btn_text = "Close Application"
        elif self.remaining_days > 0:
            icon_text = "⏳"
            title_text = "Trial Active"
            color = Theme.WARNING
            message_text = f"You have {self.remaining_days} days remaining in your trial.\nUpgrade now for full features."
            btn_text = "Continue Trial"
        else:
            icon_text = "🚫"
            title_text = "Trial Expired"
            color = Theme.DANGER
            message_text = "Your trial period has ended.\nPlease subscribe to continue using the application."
            btn_text = "Close Application"

        ctk.CTkLabel(content, text=icon_text, font=Theme.get_font(size=48)).pack(pady=(10, 10))
        
        ctk.CTkLabel(
            content,
            text=title_text,
            font=Theme.get_font(size=24, weight="bold"),
            text_color=color
        ).pack(pady=(0, 15))

        ctk.CTkLabel(
            content,
            text=message_text,
            font=Theme.get_font(size=14),
            wraplength=320,
            justify="center",
            text_color=Theme.TEXT_MAIN
        ).pack(pady=(0, 30))
        
        ctk.CTkButton(
            content, 
            text=btn_text, 
            height=45,
            corner_radius=10,
            fg_color=Theme.ACCENT if btn_text == "Continue Trial" else Theme.DANGER,
            font=Theme.get_font(weight="bold"),
            command=self.destroy
        ).pack(fill="x", side="bottom")


    def on_closing(self):
        self.destroy()

import customtkinter as ctk
from utils import center_toplevel_window
from security_manager import LicenseStatus


class SubscriptionWindow(ctk.CTkToplevel):
    def __init__(self, master, remaining_days=0, license_status: LicenseStatus = None): # Added license_status
        super().__init__(master)
        self.master = master
        self.title("Subscription Required")
        center_toplevel_window(self, 400, 300)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_closing) # Handle close button

        self.remaining_days = remaining_days
        self.license_status = license_status # Store license status

        self.setup_ui()

    def setup_ui(self):
        message_frame = ctk.CTkFrame(self, fg_color="transparent")
        message_frame.pack(pady=20, padx=20, fill="both", expand=True)

        if self.license_status and not self.license_status.is_valid:
            # Display license validation errors if an invalid license file was found
            title_text = "License Error!"
            message_text = self.license_status.message
            if self.license_status.data:
                message_text += f"\nFirm: {self.license_status.data.get('firm_details', {}).get('name', 'N/A')}"
                if 'subscription_details' in self.license_status.data:
                    sub_details = self.license_status.data['subscription_details']
                    message_text += f"\nSubscription: {sub_details.get('type', 'N/A')}"
                    message_text += f"\nExpiry: {sub_details.get('expiry_date', 'N/A')}"
            
            ctk.CTkLabel(
                message_frame,
                text=title_text,
                font=ctk.CTkFont(size=20, weight="bold")
            ).pack(pady=(0, 10))

            ctk.CTkLabel(
                message_frame,
                text=message_text,
                font=ctk.CTkFont(size=14),
                wraplength=350, # Wrap text
                justify="center"
            ).pack(pady=(0, 20))
            
            ctk.CTkButton(self, text="Close Application", command=self.master.destroy).pack(pady=(0, 10))

        elif self.remaining_days > 0:
            title_text = "Trial Version"
            message_text = (
                f"You have {self.remaining_days} days remaining in your trial period.\n"
                "Please consider subscribing to continue using the application."
            )
            ctk.CTkLabel(
                message_frame,
                text=title_text,
                font=ctk.CTkFont(size=20, weight="bold")
            ).pack(pady=(0, 10))

            ctk.CTkLabel(
                message_frame,
                text=message_text,
                font=ctk.CTkFont(size=14),
                wraplength=350, # Wrap text
                justify="center"
            ).pack(pady=(0, 20))
            ctk.CTkButton(self, text="Continue Trial", command=self.destroy).pack(pady=(0, 10))

        else: # Trial expired and no valid license
            title_text = "Trial Expired!"
            message_text = (
                "Your 7-day trial period has ended.\n"
                "Please subscribe to continue using the application.\n"
                "All billing-related functions are now disabled."
            )
            ctk.CTkLabel(
                message_frame,
                text=title_text,
                font=ctk.CTkFont(size=20, weight="bold")
            ).pack(pady=(0, 10))

            ctk.CTkLabel(
                message_frame,
                text=message_text,
                font=ctk.CTkFont(size=14),
                wraplength=350, # Wrap text
                justify="center"
            ).pack(pady=(0, 20))
            ctk.CTkButton(self, text="Close Application", command=self.master.destroy).pack(pady=(0, 10))

    def on_closing(self):
        # If trial expired or license invalid, force close the app
        if (self.remaining_days <= 0) or (self.license_status and not self.license_status.is_valid):
            self.master.destroy()
        else:
            self.destroy() # Allow closing for non-expired trial or if license is valid (shouldn't happen here)

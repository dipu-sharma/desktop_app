import customtkinter as ctk
from utils import center_toplevel_window


class SettingsWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Settings")
        center_toplevel_window(self.master, 600, 400)
        self.master.protocol("WM_DELETE_WINDOW", self.master.destroy)
        self.setup_ui()

    def setup_ui(self):
        # Basic placeholder UI
        label = ctk.CTkLabel(self.master, text="Settings window (content removed)")
        label.pack(pady=20)
        ctk.CTkButton(self.master, text="Category Management", command=self.app.show_categories_window).pack(pady=10)
        back_btn = ctk.CTkButton(self.master, text="Back to Main", command=self.master.destroy)
        back_btn.pack(pady=10)
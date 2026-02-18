import customtkinter as ctk
from utils import center_toplevel_window

class SubFrameProxy:
    """Proxy to handle window methods when a module is embedded in a sub-frame."""
    def __init__(self, frame):
        self.frame = frame
    def __getattr__(self, name):
        return getattr(self.frame, name)
    def title(self, *args): pass
    def geometry(self, *args): pass
    def minsize(self, *args): pass
    def attributes(self, *args): pass
    def destroy(self):
        for widget in self.frame.winfo_children():
            widget.destroy()
    def protocol(self, *args): pass

class SettingsWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        
        # Colors for sub-navigation
        self.nav_bg = "#ffffff"
        self.active_color = "#3b82f6"
        self.text_color = "#1e293b"
        self.text_muted = "#64748b"

        self.setup_ui()

    def setup_ui(self):
        # Top Sub-Navigation Bar
        self.nav_frame = ctk.CTkFrame(self.master, height=50, fg_color=self.nav_bg, corner_radius=0, border_width=1, border_color="#e2e8f0")
        self.nav_frame.pack(fill="x", side="top")
        self.nav_frame.pack_propagate(False)

        self.nav_buttons = {}
        sub_menus = [
            ("🏷️ Categories", self.show_categories),
            ("👤 Users", self.show_users),
            ("📑 Taxes", self.show_taxes),
            ("📏 Units", self.show_units),
        ]

        for text, cmd in sub_menus:
            btn = ctk.CTkButton(
                self.nav_frame,
                text=text,
                command=cmd,
                fg_color="transparent",
                text_color=self.text_muted,
                hover_color="#f1f5f9",
                width=120,
                height=48,
                corner_radius=0,
                font=ctk.CTkFont(size=13, weight="normal") # Fixed weight
            )
            btn.pack(side="left", padx=2)
            self.nav_buttons[text] = btn

        # Content Area for sub-menus
        self.sub_content_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        self.sub_content_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Show Categories by default
        self.show_categories()

    def _clear_content(self, active_btn_text):
        for widget in self.sub_content_frame.winfo_children():
            widget.destroy()
        
        for text, btn in self.nav_buttons.items():
            if text == active_btn_text:
                btn.configure(text_color=self.active_color, fg_color="#eff6ff")
            else:
                btn.configure(text_color=self.text_muted, fg_color="transparent")

    def show_categories(self):
        self._clear_content("🏷️ Categories")
        from app.categories import CategoryWindow
        proxy = SubFrameProxy(self.sub_content_frame)
        CategoryWindow(proxy, self.app)

    def show_users(self):
        self._clear_content("👤 Users")
        from app.users import UsersWindow
        proxy = SubFrameProxy(self.sub_content_frame)
        UsersWindow(proxy, self.app)

    def show_taxes(self):
        self._clear_content("📑 Taxes")
        from app.taxes import TaxWindow
        proxy = SubFrameProxy(self.sub_content_frame)
        TaxWindow(proxy, self.app)

    def show_units(self):
        self._clear_content("📏 Units")
        from app.units import UnitWindow
        proxy = SubFrameProxy(self.sub_content_frame)
        UnitWindow(proxy, self.app)

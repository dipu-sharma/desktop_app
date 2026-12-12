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
            ("🏢 Firm Profile", self.show_firm_profile),
            ("📋 Sidebar Menu", self.show_sidebar_menu),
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

    def show_firm_profile(self):
        self._clear_content("🏢 Firm Profile")
        from utils import get_firm_profile, save_firm_profile, show_auto_closing_messagebox
        profile = get_firm_profile()

        card = ctk.CTkFrame(self.sub_content_frame, fg_color="#ffffff", corner_radius=12, border_width=1, border_color="#e2e8f0")
        card.pack(fill="both", expand=True, padx=20, pady=15)

        ctk.CTkLabel(card, text="🏢 Firm / Business Profile (Printed on GST Invoices)", font=ctk.CTkFont(size=17, weight="bold"), text_color="#0f172a").pack(anchor="w", padx=25, pady=(20, 4))
        ctk.CTkLabel(card, text="First 2 digits of GSTIN determine your State Code for CGST/SGST vs. IGST.", font=ctk.CTkFont(size=12), text_color="#64748b").pack(anchor="w", padx=25, pady=(0, 15))

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=25)
        form.grid_columnconfigure((0, 1), weight=1)

        fields = [
            ("firm_name", "Firm / Shop Name", 0, 0),
            ("gstin", "GSTIN (e.g. 27AABCU9603R1ZM)", 0, 1),
            ("dl_number", "Drug License (DL No)", 1, 0),
            ("phone", "Phone Number", 1, 1),
            ("state", "State", 2, 0),
            ("address", "Full Address", 2, 1),
        ]
        entries = {}
        for key, lbl, r, c in fields:
            box = ctk.CTkFrame(form, fg_color="transparent")
            box.grid(row=r, column=c, sticky="ew", padx=(0 if c == 0 else 12, 0), pady=8)
            ctk.CTkLabel(box, text=lbl, font=ctk.CTkFont(size=12, weight="bold"), text_color="#475569").pack(anchor="w")
            ent = ctk.CTkEntry(box, height=36)
            ent.insert(0, profile.get(key, ""))
            ent.pack(fill="x", pady=(4, 0))
            entries[key] = ent

        def save():
            save_firm_profile({k: e.get().strip() for k, e in entries.items()})
            show_auto_closing_messagebox(master=self.master, title="Saved", message="Firm profile updated.")

        ctk.CTkButton(card, text="💾 Save Firm Profile", height=42, width=200, fg_color="#3b82f6", font=ctk.CTkFont(weight="bold"), command=save).pack(anchor="w", padx=25, pady=22)

    def show_sidebar_menu(self):
        self._clear_content("📋 Sidebar Menu")
        from utils import (
            get_sidebar_menu_labels,
            save_sidebar_menu_labels,
            reset_sidebar_menu_labels,
            show_auto_closing_messagebox,
        )

        is_wholesale = getattr(self.app, "current_sub_business_type", "") == "Wholesale"
        labels = get_sidebar_menu_labels(is_wholesale)

        card = ctk.CTkScrollableFrame(self.sub_content_frame, fg_color="#ffffff", corner_radius=12, border_width=1, border_color="#e2e8f0")
        card.pack(fill="both", expand=True, padx=20, pady=15)

        ctk.CTkLabel(card, text="📋 Customize Sidebar Menu Text", font=ctk.CTkFont(size=17, weight="bold"), text_color="#0f172a").pack(anchor="w", padx=25, pady=(20, 4))
        ctk.CTkLabel(card, text="Rename any sidebar navigation item below. Changes apply immediately to the left sidebar.", font=ctk.CTkFont(size=12), text_color="#64748b").pack(anchor="w", padx=25, pady=(0, 15))

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=25)
        form.grid_columnconfigure((0, 1), weight=1)

        field_specs = [
            ("dashboard", "Dashboard"),
            ("products", "Products"),
            ("sales", "Wholesale Billing / Sales"),
            ("inventory", "Inventory"),
            ("reports", "Reports"),
            ("expenses", "Expenses"),
            ("ledger_returns", "Ledger & Returns"),
            ("customers", "Customers / Buyers"),
            ("suppliers", "Suppliers / Sellers"),
            ("purchases", "Purchases"),
            ("payments", "Payments"),
            ("settings", "Settings"),
        ]

        entries = {}
        for idx, (key, hint) in enumerate(field_specs):
            r, c = divmod(idx, 2)
            box = ctk.CTkFrame(form, fg_color="transparent")
            box.grid(row=r, column=c, sticky="ew", padx=(0 if c == 0 else 12, 0), pady=6)
            ctk.CTkLabel(box, text=hint, font=ctk.CTkFont(size=12, weight="bold"), text_color="#475569").pack(anchor="w")
            ent = ctk.CTkEntry(box, height=34)
            ent.insert(0, labels.get(key, ""))
            ent.pack(fill="x", pady=(3, 0))
            entries[key] = ent

        def _refresh_live_sidebar():
            main_win = getattr(self.app, "main_window_instance", None)
            if main_win is not None and hasattr(main_win, "refresh_sidebar_labels"):
                main_win.refresh_sidebar_labels()

        def save():
            save_sidebar_menu_labels({k: e.get().strip() for k, e in entries.items()})
            _refresh_live_sidebar()
            show_auto_closing_messagebox(master=self.master, title="Saved", message="Sidebar menu labels updated.")

        def reset_defaults():
            reset_sidebar_menu_labels()
            fresh = get_sidebar_menu_labels(is_wholesale)
            for k, ent in entries.items():
                ent.delete(0, "end")
                ent.insert(0, fresh.get(k, ""))
            _refresh_live_sidebar()
            show_auto_closing_messagebox(master=self.master, title="Reset", message="Sidebar menu labels restored to defaults.")

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(anchor="w", padx=25, pady=20)
        ctk.CTkButton(btn_row, text="💾 Save Sidebar Menu", height=40, width=190, fg_color="#3b82f6", font=ctk.CTkFont(weight="bold"), command=save).pack(side="left", padx=(0, 10))
        ctk.CTkButton(btn_row, text="↺ Reset to Defaults", height=40, width=170, fg_color="#e2e8f0", text_color="#1e293b", hover_color="#cbd5e1", font=ctk.CTkFont(weight="bold"), command=reset_defaults).pack(side="left")

import customtkinter as ctk
import time
from security_manager import LicenseStatus
from ui_theme import Theme
from utils import (
    get_dashboard_stats,
    get_recent_transactions,
    format_currency,
    get_dashboard_shortcuts,
    add_dashboard_shortcut,
    update_dashboard_shortcut,
    delete_dashboard_shortcut,
    center_toplevel_window,
    get_sidebar_menu_labels,
)

class FrameProxy:
    """A proxy for a frame that mimics some Toplevel window methods to avoid errors in modules."""
    def __init__(self, frame, on_back):
        self.frame = frame
        self.on_back = on_back

    def __getattr__(self, name):
        return getattr(self.frame, name)

    def title(self, *args): pass
    def geometry(self, *args): pass
    def minsize(self, *args): pass
    def attributes(self, *args): pass
    def destroy(self): self.on_back()
    def protocol(self, *args): pass

class MainWindow:
    def __init__(self, master, app, is_trial_expired=False, is_licensed=False, license_status: LicenseStatus = None):
        self.master = master
        self.app = app
        self.is_trial_expired = is_trial_expired
        self.is_licensed = is_licensed
        self.license_status = license_status

        # Theme
        Theme.apply_style(self.master)

        # Configure window
        self.master.title("DS_APP Management System")
        self.master.geometry("1280x800")
        self.master.configure(fg_color=Theme.BG_MAIN)

        self.setup_ui()

    def _create_nav_button(self, text, command):
        return ctk.CTkButton(
            self.sidebar_frame,
            text=text,
            command=command,
            anchor="w",
            fg_color="transparent",
            text_color="#94a3b8",
            hover_color=Theme.SIDEBAR_HOVER,
            height=34,
            corner_radius=8,
            font=Theme.get_font(size=12, weight="bold")
        )

    def setup_ui(self):
        # Configure grid for the master window
        self.master.grid_columnconfigure(0, weight=0) # Sidebar
        self.master.grid_columnconfigure(1, weight=1) # Main area
        self.master.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar_frame = ctk.CTkFrame(self.master, width=220, corner_radius=0, fg_color=Theme.SIDEBAR_BG)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(30, weight=1) # Spacer at the end

        # Brand Header
        brand_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        brand_frame.grid(row=0, column=0, padx=16, pady=(18, 14), sticky="ew")
        ctk.CTkLabel(
            brand_frame,
            text="DS_APP",
            text_color="white",
            font=Theme.get_font(size=22, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_frame,
            text="Management Suite",
            text_color="#94a3b8",
            font=Theme.get_font(size=11)
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_frame,
            text="● Encrypted & Ready",
            text_color=Theme.SUCCESS,
            font=Theme.get_font(size=10, weight="bold")
        ).pack(anchor="w", pady=(4, 0))
        ctk.CTkFrame(self.sidebar_frame, height=1, fg_color="#1e293b").grid(row=0, column=0, sticky="ews", padx=16)

        # Sidebar Buttons (dynamic labels from Settings)
        self.nav_buttons = {}
        self._active_menu_key = "dashboard"
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        labels = get_sidebar_menu_labels(is_wholesale)

        ctk.CTkLabel(self.sidebar_frame, text="MAIN MENU", text_color="#64748b", font=Theme.get_font(size=10, weight="bold")).grid(row=1, column=0, padx=18, pady=(8, 4), sticky="w")

        sales_title = "Wholesale Billing" if is_wholesale else "Sales"
        main_menus = [
            ("dashboard", labels["dashboard"], self.show_dashboard),
            ("products", labels["products"], lambda: self.load_module(self.app.show_products_window, "Products", menu_key="products")),
            ("sales", labels["sales"], lambda: self.load_module(self.app.show_sales_window, sales_title, menu_key="sales")),
            ("inventory", labels["inventory"], lambda: self.load_module(self.app.show_inventory_window, "Inventory", menu_key="inventory")),
            ("reports", labels["reports"], lambda: self.load_module(self.app.show_reports_window, "Reports", menu_key="reports")),
            ("expenses", labels["expenses"], lambda: self.load_module(self.app.show_expenses_window, "Expenses", menu_key="expenses")),
            ("ledger_returns", labels["ledger_returns"], lambda: self.load_module(self.app.show_ledger_returns_window, "Ledger & Returns", menu_key="ledger_returns")),
        ]

        if not is_wholesale:
            main_menus.append(("customers", labels["customers"], lambda: self.load_module(self.app.show_customers_window, "Customers", menu_key="customers")))
            main_menus.append(("suppliers", labels["suppliers"], lambda: self.load_module(self.app.show_suppliers_window, "Suppliers", menu_key="suppliers")))

        main_menus.append(("purchases", labels["purchases"], lambda: self.load_module(self.app.show_purchases_window, "Purchases", menu_key="purchases")))

        curr_row = 2
        for key, text, command in main_menus:
            btn = self._create_nav_button(text, command)
            btn.grid(row=curr_row, column=0, padx=12, pady=1, sticky="ew")
            self.nav_buttons[key] = btn
            curr_row += 1

        if is_wholesale:
            ctk.CTkLabel(self.sidebar_frame, text="LEDGERS", text_color="#64748b", font=Theme.get_font(size=10, weight="bold")).grid(row=curr_row, column=0, padx=18, pady=(12, 4), sticky="w")
            curr_row += 1
            ledger_menus = [
                ("customers", labels["customers"], lambda: self.load_module(self.app.show_customers_window, "Buyer Ledgers", menu_key="customers")),
                ("suppliers", labels["suppliers"], lambda: self.load_module(self.app.show_suppliers_window, "Seller Ledgers", menu_key="suppliers")),
            ]
            for key, text, command in ledger_menus:
                btn = self._create_nav_button(text, command)
                btn.grid(row=curr_row, column=0, padx=12, pady=1, sticky="ew")
                self.nav_buttons[key] = btn
                curr_row += 1

        ctk.CTkLabel(self.sidebar_frame, text="SYSTEM", text_color="#64748b", font=Theme.get_font(size=10, weight="bold")).grid(row=curr_row, column=0, padx=18, pady=(14, 4), sticky="w")
        curr_row += 1
        config_menus = [
            ("payments", labels["payments"], lambda: self.load_module(self.app.show_payments_window, "Payments", menu_key="payments")),
            ("settings", labels["settings"], lambda: self.load_module(self.app.show_settings_window, "Settings", menu_key="settings")),
        ]
        for key, text, command in config_menus:
            btn = self._create_nav_button(text, command)
            btn.grid(row=curr_row, column=0, padx=12, pady=1, sticky="ew")
            self.nav_buttons[key] = btn
            curr_row += 1

        # Signed-in user card + Logout button at the bottom
        user_name_full = getattr(self.app, 'current_username', 'User') or 'User'
        user_short = user_name_full.split('@')[0].capitalize()
        user_role = (getattr(self.app, 'current_user_role', '') or 'user').title()
        user_card = ctk.CTkFrame(self.sidebar_frame, fg_color="#1e293b", corner_radius=10)
        user_card.grid(row=30, column=0, padx=15, pady=(10, 8), sticky="sew")
        ctk.CTkLabel(user_card, text=f"👤 {user_short}", text_color="white", font=Theme.get_font(size=13, weight="bold")).pack(anchor="w", padx=12, pady=(10, 0))
        ctk.CTkLabel(user_card, text=f"{user_role} • {getattr(self.app, 'current_sub_business_type', 'Retail')}", text_color="#94a3b8", font=Theme.get_font(size=11)).pack(anchor="w", padx=12, pady=(0, 10))

        self.logout_btn = ctk.CTkButton(
            self.sidebar_frame,
            text="🚪 Logout",
            command=self.app.logout,
            anchor="w",
            fg_color="transparent",
            text_color="#f87171",
            hover_color=Theme.SIDEBAR_HOVER,
            height=34,
            corner_radius=8,
            font=Theme.get_font(size=12, weight="bold")
        )
        self.logout_btn.grid(row=31, column=0, padx=12, pady=(0, 14), sticky="ew")

        # Main Area
        self.main_area = ctk.CTkFrame(self.master, corner_radius=0, fg_color=Theme.BG_MAIN)
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(2, weight=1)

        # MS Office-Style Top Menu & Ribbon Bar (Clean Light SaaS Header)
        self.ribbon_container = ctk.CTkFrame(self.main_area, corner_radius=0, fg_color=Theme.BG_HEADER, border_width=1, border_color=Theme.BORDER)
        self.ribbon_container.grid(row=0, column=0, sticky="ew")

        # Row 1: Office Menu Tabs + Right Status Info
        tab_strip = ctk.CTkFrame(self.ribbon_container, height=40, corner_radius=0, fg_color="#ffffff")
        tab_strip.pack(fill="x")
        tab_strip.pack_propagate(False)

        self.ribbon_tab_btns = {}
        self.active_ribbon_tab = "Billing"
        for tab_name in ["File", "Billing", "Inventory", "Parties", "Reports & GST", "Tools"]:
            btn = ctk.CTkButton(
                tab_strip,
                text=tab_name,
                width=92,
                height=28,
                corner_radius=8,
                fg_color="transparent",
                text_color=Theme.TEXT_MUTED,
                hover_color="#f1f5f9",
                font=Theme.get_font(size=12, weight="bold"),
                command=lambda t=tab_name: self._switch_ribbon_tab(t),
            )
            btn.pack(side="left", padx=(10 if tab_name == "File" else 3, 2), pady=6)
            self.ribbon_tab_btns[tab_name] = btn

        self.header_right = ctk.CTkFrame(tab_strip, fg_color="transparent")
        self.header_right.pack(side="right", padx=16)
        self.time_label = ctk.CTkLabel(self.header_right, text="", text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=11))
        self.time_label.pack(side="right", padx=(12, 0))
        self.update_time()

        role_text = (getattr(self.app, 'current_user_role', '') or 'user').title()
        self.business_type_label = ctk.CTkLabel(
            self.header_right,
            text=f"🏢 {self.app.current_business_type} • {role_text}",
            fg_color=Theme.ACCENT_LIGHT,
            text_color=Theme.SIDEBAR_ACTIVE,
            corner_radius=8,
            padx=10,
            pady=3,
            font=Theme.get_font(size=11, weight="bold"),
        )
        self.business_type_label.pack(side="right")

        ctk.CTkFrame(self.ribbon_container, height=1, fg_color=Theme.BORDER).pack(fill="x")

        # Row 2: Ribbon Action Strip + Active Page Title
        self.ribbon_strip = ctk.CTkFrame(self.ribbon_container, height=42, corner_radius=0, fg_color="#f8fafc")
        self.ribbon_strip.pack(fill="x")
        self.ribbon_strip.pack_propagate(False)

        self.ribbon_actions_frame = ctk.CTkFrame(self.ribbon_strip, fg_color="transparent")
        self.ribbon_actions_frame.pack(side="left", fill="y", padx=12)

        self.page_title = ctk.CTkLabel(self.ribbon_strip, text="Dashboard", text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=14, weight="bold"))
        self.page_title.pack(side="right", padx=20)

        self._switch_ribbon_tab("Billing")

        self.content_container = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.content_container.grid(row=2, column=0, sticky="nsew", padx=16, pady=(12, 8))
        self.content_frame = ctk.CTkFrame(self.content_container, corner_radius=14, fg_color=Theme.BG_CARD, border_width=1, border_color=Theme.BORDER)
        self.content_frame.pack(fill="both", expand=True)

        # Clean Bottom Shortcut Bar
        shortcut_bar = ctk.CTkFrame(self.main_area, height=28, corner_radius=0, fg_color="#ffffff", border_width=1, border_color=Theme.BORDER)
        shortcut_bar.grid(row=3, column=0, sticky="ew")
        ctk.CTkLabel(
            shortcut_bar,
            text="F2: New Sale   •   F3: Products   •   F4: Inventory   •   F5: Ledger & Returns   •   F8: GSTR / Reports   •   Q: Exit",
            text_color=Theme.TEXT_MUTED,
            font=Theme.get_font(size=11),
        ).pack(pady=4)

        self.master.bind_all("<F2>", lambda _e: self.load_module(self.app.show_sales_window, "Sales"), add="+")
        self.master.bind_all("<F3>", lambda _e: self.load_module(self.app.show_products_window, "Products"), add="+")
        self.master.bind_all("<F4>", lambda _e: self.load_module(self.app.show_inventory_window, "Inventory"), add="+")
        self.master.bind_all("<F5>", lambda _e: self.load_module(self.app.show_ledger_returns_window, "Ledger & Returns"), add="+")
        self.master.bind_all("<F8>", lambda _e: self.load_module(self.app.show_reports_window, "Reports"), add="+")
        self._bind_dynamic_shortcuts()

        self.show_dashboard()

    def _get_page_targets(self):
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        sales_title = "Wholesale Billing" if is_wholesale else "Sales"
        return {
            "Sales": (self.app.show_sales_window, sales_title),
            "Estimate Bill": (lambda master=None: self.app.show_sales_window(master=master, bill_type="ESTIMATE"), "Estimate Bill"),
            "Products": (self.app.show_products_window, "Products"),
            "Inventory": (self.app.show_inventory_window, "Inventory"),
            "Purchases": (self.app.show_purchases_window, "Purchases"),
            "Estimate Purchase": (lambda master=None: self.app.show_purchases_window(master=master, bill_type="ESTIMATE"), "Estimate Purchase"),
            "Customers": (self.app.show_customers_window, "Buyer Ledgers" if is_wholesale else "Customers"),
            "Suppliers": (self.app.show_suppliers_window, "Seller Ledgers" if is_wholesale else "Suppliers"),
            "Payments": (self.app.show_payments_window, "Payments"),
            "Reports": (self.app.show_reports_window, "Reports"),
            "Expenses": (self.app.show_expenses_window, "Expenses"),
            "Ledger & Returns": (self.app.show_ledger_returns_window, "Ledger & Returns"),
            "Settings": (self.app.show_settings_window, "Settings"),
        }

    def _open_shortcut_target(self, target_name):
        targets = self._get_page_targets()
        if target_name in targets:
            fn, title = targets[target_name]
            self.load_module(fn, title)

    def _bind_dynamic_shortcuts(self):
        for sc in get_dashboard_shortcuts():
            key = (sc.get("key") or "").strip()
            target = sc.get("target")
            if key and target and key not in ("F2", "F3", "F4", "F5", "F8"):
                try:
                    self.master.bind_all(f"<{key}>", lambda _e, t=target: self._open_shortcut_target(t), add="+")
                except Exception:
                    pass

    def update_time(self):
        try:
            if not self.master.winfo_exists() or not self.time_label.winfo_exists():
                return
            self.time_label.configure(text=time.strftime("%A, %b %d • %I:%M %p"))
            self._time_after_id = self.master.after(10000, self.update_time)
        except Exception:
            pass

    def _switch_ribbon_tab(self, tab_name):
        self.active_ribbon_tab = tab_name
        for name, btn in self.ribbon_tab_btns.items():
            if name == tab_name:
                btn.configure(fg_color=Theme.ACCENT_LIGHT, text_color=Theme.SIDEBAR_ACTIVE)
            else:
                btn.configure(fg_color="transparent", text_color=Theme.TEXT_MUTED)

        for w in self.ribbon_actions_frame.winfo_children():
            w.destroy()

        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        sale_lbl = "💰 Wholesale Bill (F2)" if is_wholesale else "💰 New Sale (F2)"
        ribbon_map = {
            "File": [
                ("🏠 Dashboard", self.show_dashboard),
                ("🚪 Logout", self.app.logout),
                ("❌ Exit (Q)", self.app._on_root_close),
            ],
            "Billing": [
                (sale_lbl, lambda: self._open_shortcut_target("Sales")),
                ("💳 Payments", lambda: self._open_shortcut_target("Payments")),
                ("📒 Returns (CN/DN)", lambda: self._open_shortcut_target("Ledger & Returns")),
            ],
            "Inventory": [
                ("📦 Products (F3)", lambda: self._open_shortcut_target("Products")),
                ("📋 Stock & Alerts (F4)", lambda: self._open_shortcut_target("Inventory")),
                ("🛒 Purchases", lambda: self._open_shortcut_target("Purchases")),
                ("🧾 Expenses", lambda: self._open_shortcut_target("Expenses")),
            ],
            "Parties": [
                ("👥 Buyers / Customers" if is_wholesale else "👥 Customers", lambda: self._open_shortcut_target("Customers")),
                ("🏢 Sellers / Suppliers" if is_wholesale else "🏢 Suppliers", lambda: self._open_shortcut_target("Suppliers")),
                ("📒 Ledger & Aging (F5)", lambda: self._open_shortcut_target("Ledger & Returns")),
            ],
            "Reports & GST": [
                ("📊 Sales & P&L", lambda: self._open_shortcut_target("Reports")),
                ("🧾 GSTR-1 / 2 / 3B (F8)", lambda: self._open_shortcut_target("Reports")),
            ],
            "Tools": [
                ("⚙️ Settings & Firm Profile", lambda: self._open_shortcut_target("Settings")),
                ("⚡ Add Shortcut", self.open_add_shortcut_dialog),
            ],
        }

        for txt, cmd in ribbon_map.get(tab_name, []):
            ctk.CTkButton(
                self.ribbon_actions_frame,
                text=txt,
                command=cmd,
                height=30,
                corner_radius=6,
                fg_color="white",
                text_color=Theme.TEXT_MAIN,
                hover_color=Theme.ACCENT_LIGHT,
                border_width=1,
                border_color=Theme.BORDER,
                font=Theme.get_font(size=12, weight="bold"),
            ).pack(side="left", padx=4, pady=6)

    def refresh_sidebar_labels(self):
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        labels = get_sidebar_menu_labels(is_wholesale)
        for key, btn in self.nav_buttons.items():
            if key in labels:
                btn.configure(text=labels[key])

    def load_module(self, show_func, title, menu_key=None):
        self._nav_token = getattr(self, "_nav_token", 0) + 1
        token = self._nav_token
        title_to_key = {
            "Products": "products",
            "Sales": "sales",
            "Wholesale Billing": "sales",
            "Inventory": "inventory",
            "Reports": "reports",
            "Expenses": "expenses",
            "Ledger & Returns": "ledger_returns",
            "Customers": "customers",
            "Buyer Ledgers": "customers",
            "Suppliers": "suppliers",
            "Seller Ledgers": "suppliers",
            "Purchases": "purchases",
            "Payments": "payments",
            "Settings": "settings",
        }
        active_key = menu_key or title_to_key.get(title)
        self._active_menu_key = active_key
        self.page_title.configure(text=title)
        for key, btn in self.nav_buttons.items():
            if key == active_key: btn.configure(fg_color=Theme.SIDEBAR_ACTIVE, text_color="white")
            else: btn.configure(fg_color="transparent", text_color="#94a3b8")
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        self.master.update()

        def _render():
            if token != getattr(self, "_nav_token", 0) or not self.content_frame.winfo_exists():
                return
            proxy = FrameProxy(self.content_frame, self.show_dashboard)
            show_func(master=proxy)

        self.master.after(1, _render)

    def show_dashboard(self):
        self._nav_token = getattr(self, "_nav_token", 0) + 1
        self._active_menu_key = "dashboard"
        self.page_title.configure(text="Dashboard overview")
        for key, btn in self.nav_buttons.items():
            if key == "dashboard": btn.configure(fg_color=Theme.SIDEBAR_ACTIVE, text_color="white")
            else: btn.configure(fg_color="transparent", text_color="#94a3b8")

        for widget in self.content_frame.winfo_children(): widget.destroy()
        self.master.update()

        db_stats = get_dashboard_stats()
        recent_txs = get_recent_transactions(5)

        dash_scroll = ctk.CTkScrollableFrame(self.content_frame, fg_color=Theme.BG_MAIN, corner_radius=12)
        dash_scroll.pack(fill="both", expand=True, padx=12, pady=12)

        user_name = (getattr(self.app, 'current_username', 'User') or 'User').split('@')[0].capitalize()
        hour = int(time.strftime("%H"))
        greeting = "Good morning" if hour < 12 else ("Good afternoon" if hour < 17 else "Good evening")
        biz_type = getattr(self.app, 'current_business_type', 'Business')
        sub_type = getattr(self.app, 'current_sub_business_type', 'Retail')
        is_wholesale = sub_type == 'Wholesale'
        sales_txt = "💰 Wholesale Billing" if is_wholesale else "💰 New Sale"

        hero_card = ctk.CTkFrame(dash_scroll, fg_color=Theme.SIDEBAR_BG, corner_radius=12)
        hero_card.pack(fill="x", padx=6, pady=(4, 10))
        hero_left = ctk.CTkFrame(hero_card, fg_color="transparent")
        hero_left.pack(side="left", fill="both", expand=True, padx=20, pady=14)
        ctk.CTkLabel(hero_left, text=f"{greeting}, {user_name}!", text_color="white", font=Theme.get_font(size=19, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(
            hero_left,
            text=f"Live snapshot for {biz_type} ({sub_type})  •  {time.strftime('%B %d, %Y')}",
            text_color="#94a3b8",
            font=Theme.get_font(size=11),
        ).pack(anchor="w", pady=(2, 0))
        ctk.CTkButton(
            hero_card,
            text=f"🚀 {sales_txt.replace('💰 ', '')}",
            fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER,
            height=34,
            corner_radius=8,
            font=Theme.get_font(size=12, weight="bold"),
            command=lambda: self.load_module(self.app.show_sales_window, sales_txt),
        ).pack(side="right", padx=20)

        stats_grid = ctk.CTkFrame(dash_scroll, fg_color="transparent")
        stats_grid.pack(fill="x", pady=2)
        stats_config = [
            ("Total Products", f"{db_stats['total_products']:,}", Theme.ACCENT, Theme.ACCENT_LIGHT, "📦", "Catalog items tracked"),
            ("Low Stock Items", f"{db_stats['low_stock']:,}", Theme.DANGER, Theme.DANGER_LIGHT, "⚠️", "Needs restocking soon"),
            ("Today's Revenue", format_currency(db_stats['today_revenue']), Theme.SUCCESS, Theme.SUCCESS_LIGHT, "💰", "Collected today"),
            ("Pending Bills", f"{db_stats['pending_bills']:,}", Theme.WARNING, Theme.WARNING_LIGHT, "🕒", "Awaiting settlement"),
        ]
        for i, (title, value, color, badge_bg, icon, subtitle) in enumerate(stats_config):
            stats_grid.grid_columnconfigure(i, weight=1, uniform="kpi")
            card = ctk.CTkFrame(stats_grid, fg_color="white", corner_radius=12, border_width=1, border_color=Theme.BORDER)
            card.grid(row=0, column=i, padx=6, sticky="nsew")

            top_row = ctk.CTkFrame(card, fg_color="transparent")
            top_row.pack(fill="x", padx=14, pady=(10, 4))
            ctk.CTkLabel(top_row, text=title, text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=11, weight="bold")).pack(side="left")
            ctk.CTkLabel(top_row, text=icon, fg_color=badge_bg, corner_radius=6, width=26, height=26, font=Theme.get_font(size=13)).pack(side="right")

            ctk.CTkLabel(card, text=value, text_color=color, font=Theme.get_font(size=19, weight="bold"), anchor="w").pack(fill="x", padx=14)
            ctk.CTkLabel(card, text=subtitle, text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=10), anchor="w").pack(fill="x", padx=14, pady=(2, 10))

        bottom_grid = ctk.CTkFrame(dash_scroll, fg_color="transparent")
        bottom_grid.pack(fill="both", expand=True, pady=(16, 8))
        bottom_grid.grid_columnconfigure(0, weight=3)
        bottom_grid.grid_columnconfigure(1, weight=2)

        activity_card = ctk.CTkFrame(bottom_grid, fg_color="white", corner_radius=14, border_width=1, border_color=Theme.BORDER)
        activity_card.grid(row=0, column=0, padx=8, sticky="nsew")

        act_header = ctk.CTkFrame(activity_card, fg_color="transparent")
        act_header.pack(fill="x", padx=22, pady=(20, 12))
        ctk.CTkLabel(act_header, text="Recent Transactions", text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=16, weight="bold")).pack(side="left")
        ctk.CTkButton(
            act_header,
            text="View Reports →",
            width=110,
            height=28,
            corner_radius=8,
            fg_color="transparent",
            text_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_LIGHT,
            font=Theme.get_font(size=12, weight="bold"),
            command=lambda: self.load_module(self.app.show_reports_window, "Reports"),
        ).pack(side="right")
        
        if not recent_txs:
            ctk.CTkLabel(activity_card, text="No transactions recorded yet.", text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=13)).pack(pady=30)
        else:
            status_styles = {
                "paid": (Theme.SUCCESS_LIGHT, Theme.SUCCESS_HOVER),
                "partially_paid": (Theme.WARNING_LIGHT, "#b45309"),
                "unpaid": (Theme.DANGER_LIGHT, Theme.DANGER_HOVER),
            }
            for tx in recent_txs:
                row = ctk.CTkFrame(activity_card, fg_color="transparent")
                row.pack(fill="x", padx=22, pady=8)
                row.grid_columnconfigure(0, minsize=55)
                row.grid_columnconfigure(1, weight=1)
                row.grid_columnconfigure(2, minsize=120)
                row.grid_columnconfigure(3, minsize=95)
                row.grid_columnconfigure(4, minsize=90)

                ctk.CTkLabel(row, text=f"#{tx['id']}", text_color=Theme.ACCENT, font=Theme.get_font(size=13, weight="bold"), anchor="w").grid(row=0, column=0, sticky="w")
                ctk.CTkLabel(row, text=tx['name'], text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=13), anchor="w").grid(row=0, column=1, sticky="w", padx=(4, 8))
                ctk.CTkLabel(row, text=str(tx['bill_date'])[:16], text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=11), anchor="e").grid(row=0, column=2, sticky="e", padx=6)
                ctk.CTkLabel(row, text=format_currency(tx['total_amount']), text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=13, weight="bold"), anchor="e").grid(row=0, column=3, sticky="e", padx=6)
                st = (tx.get('payment_status') or 'unpaid').lower()
                st_bg, st_fg = status_styles.get(st, (Theme.INPUT_BG, Theme.TEXT_MUTED))
                ctk.CTkLabel(row, text=st.replace("_", " ").upper(), fg_color=st_bg, text_color=st_fg, corner_radius=6, padx=8, pady=2, font=Theme.get_font(size=10, weight="bold")).grid(row=0, column=4, sticky="e", padx=(6, 0))
                ctk.CTkFrame(activity_card, height=1, fg_color="#f1f5f9").pack(fill="x", padx=22)

        actions_card = ctk.CTkFrame(bottom_grid, fg_color="white", corner_radius=14, border_width=1, border_color=Theme.BORDER)
        actions_card.grid(row=0, column=1, padx=8, sticky="nsew")

        sc_header = ctk.CTkFrame(actions_card, fg_color="transparent")
        sc_header.pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(sc_header, text="⚡ Quick Shortcuts", text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=14, weight="bold")).pack(side="left")
        ctk.CTkButton(
            sc_header,
            text="+ Add Shortcut",
            width=92,
            height=26,
            corner_radius=6,
            fg_color=Theme.ACCENT_LIGHT,
            text_color=Theme.ACCENT_HOVER,
            hover_color="#dbeafe",
            font=Theme.get_font(size=11, weight="bold"),
            command=self.open_add_shortcut_dialog,
        ).pack(side="right")

        shortcuts = get_dashboard_shortcuts()
        if not shortcuts:
            ctk.CTkLabel(actions_card, text="No shortcuts yet. Click '+ Add Shortcut' to create one.", text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=11)).pack(pady=18, padx=16)
        else:
            for sc in shortcuts:
                sc_row = ctk.CTkFrame(actions_card, fg_color=Theme.INPUT_BG, corner_radius=8, border_width=1, border_color=Theme.BORDER, height=38)
                sc_row.pack(fill="x", padx=16, pady=3)
                sc_row.pack_propagate(False)

                accent_col = sc.get("color") or Theme.ACCENT
                ctk.CTkFrame(sc_row, fg_color=accent_col, width=3, corner_radius=2).pack(side="left", fill="y", padx=(4, 0), pady=5)

                btn = ctk.CTkButton(
                    sc_row,
                    text=f"{sc.get('icon', '⚡')}  {sc.get('label', sc.get('target'))}",
                    command=lambda t=sc.get("target"): self._open_shortcut_target(t),
                    fg_color="transparent",
                    text_color=Theme.TEXT_MAIN,
                    hover_color=Theme.ACCENT_LIGHT,
                    height=30,
                    anchor="w",
                    corner_radius=6,
                    font=Theme.get_font(size=12, weight="bold"),
                )
                btn.pack(side="left", fill="x", expand=True, padx=(4, 2), pady=1)

                ctk.CTkButton(
                    sc_row,
                    text="✕",
                    width=22,
                    height=22,
                    corner_radius=5,
                    fg_color="transparent",
                    text_color=Theme.TEXT_MUTED,
                    hover_color=Theme.DANGER_LIGHT,
                    font=Theme.get_font(size=10, weight="bold"),
                    command=lambda sid=sc["id"]: self._remove_shortcut(sid),
                ).pack(side="right", padx=(2, 5))

                ctk.CTkButton(
                    sc_row,
                    text="✏️",
                    width=22,
                    height=22,
                    corner_radius=5,
                    fg_color="transparent",
                    text_color=Theme.TEXT_MUTED,
                    hover_color=Theme.ACCENT_LIGHT,
                    font=Theme.get_font(size=10),
                    command=lambda s=sc: self.open_add_shortcut_dialog(edit_shortcut=s),
                ).pack(side="right", padx=1)

                if sc.get("key"):
                    ctk.CTkLabel(
                        sc_row,
                        text=sc["key"],
                        fg_color="#e2e8f0",
                        text_color="#475569",
                        corner_radius=4,
                        padx=5,
                        pady=1,
                        font=Theme.get_font(size=9, weight="bold"),
                    ).pack(side="right", padx=2)

        ctk.CTkFrame(actions_card, fg_color="transparent", height=8).pack()

    def _remove_shortcut(self, shortcut_id):
        delete_dashboard_shortcut(shortcut_id)
        self.show_dashboard()

    def open_add_shortcut_dialog(self, edit_shortcut=None):
        dialog = ctk.CTkToplevel(self.master)
        dialog.title("Edit Dashboard Shortcut" if edit_shortcut else "Add Dashboard Shortcut")
        center_toplevel_window(dialog, 420, 470)
        self.master.after(100, dialog.grab_set)
        dialog.configure(fg_color=Theme.BG_MAIN)

        card = ctk.CTkFrame(dialog, fg_color=Theme.BG_CARD, corner_radius=14, border_width=1, border_color=Theme.BORDER)
        card.pack(fill="both", expand=True, padx=20, pady=20)

        hdr_txt = "✏️ Edit Shortcut Button" if edit_shortcut else "⚡ New Shortcut Button"
        ctk.CTkLabel(card, text=hdr_txt, font=Theme.get_font(size=18, weight="bold"), text_color=Theme.TEXT_MAIN).pack(anchor="w", padx=22, pady=(20, 12))

        ctk.CTkLabel(card, text="Button Label", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).pack(anchor="w", padx=22)
        label_ent = ctk.CTkEntry(card, placeholder_text="e.g. Stock Check", height=36)
        label_ent.pack(fill="x", padx=22, pady=(4, 10))
        if edit_shortcut:
            label_ent.insert(0, edit_shortcut.get("label", ""))

        targets = list(self._get_page_targets().keys())
        ctk.CTkLabel(card, text="Target Page", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).pack(anchor="w", padx=22)
        default_target = edit_shortcut.get("target") if edit_shortcut and edit_shortcut.get("target") in targets else targets[0]
        target_var = ctk.StringVar(value=default_target)
        ctk.CTkOptionMenu(card, values=targets, variable=target_var, height=36).pack(fill="x", padx=22, pady=(4, 10))

        row2 = ctk.CTkFrame(card, fg_color="transparent")
        row2.pack(fill="x", padx=22, pady=(0, 10))
        row2.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(row2, text="Icon", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).grid(row=0, column=0, sticky="w")
        icon_opts = ["⚡", "💰", "📦", "📋", "🛒", "📊", "🧾", "📒", "👥", "🏢", "💳", "⚙️", "📝"]
        default_icon = edit_shortcut.get("icon") if edit_shortcut and edit_shortcut.get("icon") in icon_opts else "⚡"
        icon_var = ctk.StringVar(value=default_icon)
        ctk.CTkOptionMenu(row2, values=icon_opts, variable=icon_var, height=34).grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(4, 0))

        ctk.CTkLabel(row2, text="Hotkey (Optional)", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).grid(row=0, column=1, sticky="w")
        key_opts = ["None", "F6", "F7", "F9", "F10", "F11", "F12"]
        cur_key = edit_shortcut.get("key") if edit_shortcut else ""
        key_var = ctk.StringVar(value=cur_key if cur_key in key_opts else "None")
        ctk.CTkOptionMenu(row2, values=key_opts, variable=key_var, height=34).grid(row=1, column=1, sticky="ew", pady=(4, 0))

        ctk.CTkLabel(card, text="Accent Color", font=Theme.get_font(size=12, weight="bold"), text_color=Theme.TEXT_MUTED).pack(anchor="w", padx=22)
        color_map = {"Blue": "#3b82f6", "Emerald": "#10b981", "Amber": "#f59e0b", "Purple": "#8b5cf6", "Red": "#ef4444"}
        rev_color = {v: k for k, v in color_map.items()}
        default_color = rev_color.get(edit_shortcut.get("color"), "Blue") if edit_shortcut else "Blue"
        color_var = ctk.StringVar(value=default_color)
        ctk.CTkOptionMenu(card, values=list(color_map.keys()), variable=color_var, height=36).pack(fill="x", padx=22, pady=(4, 18))

        def save():
            lbl = label_ent.get().strip() or target_var.get()
            key_val = "" if key_var.get() == "None" else key_var.get()
            if edit_shortcut:
                update_dashboard_shortcut(edit_shortcut["id"], lbl, target_var.get(), icon_var.get(), key_val, color_map[color_var.get()])
            else:
                add_dashboard_shortcut(lbl, target_var.get(), icon_var.get(), key_val, color_map[color_var.get()])
            self._bind_dynamic_shortcuts()
            dialog.destroy()
            self.show_dashboard()

        btn_label = "💾 Save Changes" if edit_shortcut else "✅ Create Shortcut"
        ctk.CTkButton(card, text=btn_label, height=42, fg_color=Theme.ACCENT, hover_color=Theme.ACCENT_HOVER, font=Theme.get_font(weight="bold"), command=save).pack(fill="x", padx=22, pady=(0, 20))

    def update_business_type_display(self):
        self.business_type_label.configure(text=f"🏢 {self.app.current_business_type}")

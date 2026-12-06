import customtkinter as ctk
import time
from security_manager import LicenseStatus
from ui_theme import Theme
from utils import get_dashboard_stats, get_recent_transactions, format_currency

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
            height=48,
            corner_radius=10,
            font=Theme.get_font(size=14, weight="bold")
        )

    def setup_ui(self):
        # Configure grid for the master window
        self.master.grid_columnconfigure(0, weight=0) # Sidebar
        self.master.grid_columnconfigure(1, weight=1) # Main area
        self.master.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar_frame = ctk.CTkFrame(self.master, width=260, corner_radius=0, fg_color=Theme.SIDEBAR_BG)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(30, weight=1) # Spacer at the end

        # Brand Header
        brand_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        brand_frame.grid(row=0, column=0, padx=20, pady=(28, 22), sticky="ew")
        ctk.CTkLabel(
            brand_frame,
            text="DS_APP",
            text_color="white",
            font=Theme.get_font(size=24, weight="bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_frame,
            text="Management Suite",
            text_color="#94a3b8",
            font=Theme.get_font(size=12)
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_frame,
            text="● Encrypted & Ready",
            text_color=Theme.SUCCESS,
            font=Theme.get_font(size=11, weight="bold")
        ).pack(anchor="w", pady=(6, 0))
        ctk.CTkFrame(self.sidebar_frame, height=1, fg_color="#1e293b").grid(row=0, column=0, sticky="ews", padx=20)

        # Sidebar Buttons
        self.nav_buttons = {}
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        
        ctk.CTkLabel(self.sidebar_frame, text="MAIN MENU", text_color="#64748b", font=Theme.get_font(size=11, weight="bold")).grid(row=1, column=0, padx=25, pady=(10, 10), sticky="w")
        
        main_menus = [
            ("🏠 Dashboard", self.show_dashboard),
            ("📦 Products", lambda: self.load_module(self.app.show_products_window, "Products")),
        ]

        if is_wholesale:
            main_menus.append(("💰 Wholesale Billing", lambda: self.load_module(self.app.show_sales_window, "Wholesale Billing")))
        else:
            main_menus.append(("💰 Sales", lambda: self.load_module(self.app.show_sales_window, "Sales")))

        main_menus.extend([
            ("📋 Inventory", lambda: self.load_module(self.app.show_inventory_window, "Inventory")),
            ("📊 Reports", lambda: self.load_module(self.app.show_reports_window, "Reports")),
            ("🧾 Expenses", lambda: self.load_module(self.app.show_expenses_window, "Expenses")),
        ])

        if not is_wholesale:
            main_menus.append(("👥 Customers", lambda: self.load_module(self.app.show_customers_window, "Customers")))
            main_menus.append(("🏢 Suppliers", lambda: self.load_module(self.app.show_suppliers_window, "Suppliers")))
        
        main_menus.append(("🛒 Purchases", lambda: self.load_module(self.app.show_purchases_window, "Purchases")))

        curr_row = 2
        for text, command in main_menus:
            btn = self._create_nav_button(text, command)
            btn.grid(row=curr_row, column=0, padx=15, pady=2, sticky="ew")
            self.nav_buttons[text] = btn
            curr_row += 1

        if is_wholesale:
            ctk.CTkLabel(self.sidebar_frame, text="LEDGERS", text_color="#64748b", font=Theme.get_font(size=11, weight="bold")).grid(row=curr_row, column=0, padx=25, pady=(20, 10), sticky="w")
            curr_row += 1
            ledger_menus = [
                ("🤝 Buyer (Customers)", lambda: self.load_module(self.app.show_customers_window, "Buyer Ledgers")),
                ("🚛 Seller (Suppliers)", lambda: self.load_module(self.app.show_suppliers_window, "Seller Ledgers")),
            ]
            for text, command in ledger_menus:
                btn = self._create_nav_button(text, command)
                btn.grid(row=curr_row, column=0, padx=15, pady=2, sticky="ew")
                self.nav_buttons[text] = btn
                curr_row += 1

        ctk.CTkLabel(self.sidebar_frame, text="SYSTEM", text_color="#64748b", font=Theme.get_font(size=11, weight="bold")).grid(row=curr_row, column=0, padx=25, pady=(30, 10), sticky="w")
        curr_row += 1
        config_menus = [
            ("💳 Payments", lambda: self.load_module(self.app.show_payments_window, "Payments")),
            ("⚙️ Settings", lambda: self.load_module(self.app.show_settings_window, "Settings")),
        ]
        for text, command in config_menus:
            btn = self._create_nav_button(text, command)
            btn.grid(row=curr_row, column=0, padx=15, pady=2, sticky="ew")
            self.nav_buttons[text] = btn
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
            text_color="#ef4444",
            hover_color=Theme.SIDEBAR_HOVER,
            height=48,
            corner_radius=10,
            font=Theme.get_font(size=14, weight="bold")
        )
        self.logout_btn.grid(row=31, column=0, padx=15, pady=(0, 20), sticky="ew")

        # Main Area
        self.main_area = ctk.CTkFrame(self.master, corner_radius=0, fg_color=Theme.BG_MAIN)
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        # Header
        self.header_frame = ctk.CTkFrame(self.main_area, height=80, corner_radius=0, fg_color=Theme.BG_HEADER, border_width=1, border_color=Theme.BORDER)
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        self.header_frame.grid_propagate(False)
        self.page_title = ctk.CTkLabel(self.header_frame, text="Dashboard", text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=20, weight="bold"))
        self.page_title.pack(side="left", padx=40)

        self.header_right = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.header_right.pack(side="right", padx=30)
        self.time_label = ctk.CTkLabel(self.header_right, text="", text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=13))
        self.time_label.pack(side="right", padx=(20, 0))
        self.update_time()

        role_text = (getattr(self.app, 'current_user_role', '') or 'user').title()
        user_badge = ctk.CTkFrame(self.header_right, fg_color=Theme.ACCENT_LIGHT, corner_radius=8)
        user_badge.pack(side="right", padx=(10, 0))
        self.business_type_label = ctk.CTkLabel(
            user_badge,
            text=f"🏢 {self.app.current_business_type}  •  {role_text}",
            text_color=Theme.ACCENT_HOVER,
            font=Theme.get_font(size=13, weight="bold")
        )
        self.business_type_label.pack(padx=12, pady=6)

        self.content_container = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.content_container.grid(row=1, column=0, sticky="nsew", padx=40, pady=40)
        self.content_frame = ctk.CTkFrame(self.content_container, corner_radius=15, fg_color=Theme.BG_CARD, border_width=1, border_color=Theme.BORDER)
        self.content_frame.pack(fill="both", expand=True)

        self.show_dashboard()

    def update_time(self):
        self.time_label.configure(text=time.strftime("%A, %b %d • %I:%M %p"))
        self.master.after(10000, self.update_time)

    def load_module(self, show_func, title):
        self.page_title.configure(text=title)
        for widget in self.content_frame.winfo_children(): widget.destroy()
        for btn_text, btn in self.nav_buttons.items():
            if title in btn_text: btn.configure(fg_color=Theme.SIDEBAR_ACTIVE, text_color="white")
            else: btn.configure(fg_color="transparent", text_color="#94a3b8")
        self.master.update_idletasks()
        proxy = FrameProxy(self.content_frame, self.show_dashboard)
        show_func(master=proxy)

    def show_dashboard(self):
        self.page_title.configure(text="Dashboard overview")
        for btn_text, btn in self.nav_buttons.items():
            if "Dashboard" in btn_text: btn.configure(fg_color=Theme.SIDEBAR_ACTIVE, text_color="white")
            else: btn.configure(fg_color="transparent", text_color="#94a3b8")

        for widget in self.content_frame.winfo_children(): widget.destroy()
        self.master.update_idletasks()

        db_stats = get_dashboard_stats()
        recent_txs = get_recent_transactions(5)

        dash_scroll = ctk.CTkScrollableFrame(self.content_frame, fg_color="transparent")
        dash_scroll.pack(fill="both", expand=True, padx=25, pady=25)

        user_name = (getattr(self.app, 'current_username', 'User') or 'User').split('@')[0].capitalize()
        hour = int(time.strftime("%H"))
        greeting = "Good morning" if hour < 12 else ("Good afternoon" if hour < 17 else "Good evening")
        biz_type = getattr(self.app, 'current_business_type', 'Business')
        sub_type = getattr(self.app, 'current_sub_business_type', 'Retail')
        is_wholesale = sub_type == 'Wholesale'
        sales_txt = "💰 Wholesale Billing" if is_wholesale else "💰 New Sale"

        hero_card = ctk.CTkFrame(dash_scroll, fg_color=Theme.SIDEBAR_BG, corner_radius=16)
        hero_card.pack(fill="x", padx=10, pady=(4, 22))
        hero_left = ctk.CTkFrame(hero_card, fg_color="transparent")
        hero_left.pack(side="left", fill="both", expand=True, padx=28, pady=24)
        ctk.CTkLabel(hero_left, text=f"{greeting}, {user_name}!", text_color="white", font=Theme.get_font(size=24, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(
            hero_left,
            text=f"Live snapshot for {biz_type} ({sub_type})  •  {time.strftime('%B %d, %Y')}",
            text_color="#94a3b8",
            font=Theme.get_font(size=13),
        ).pack(anchor="w", pady=(4, 0))
        ctk.CTkButton(
            hero_card,
            text=f"🚀 {sales_txt.replace('💰 ', '')}",
            fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER,
            height=42,
            corner_radius=10,
            font=Theme.get_font(size=13, weight="bold"),
            command=lambda: self.load_module(self.app.show_sales_window, sales_txt),
        ).pack(side="right", padx=28)

        stats_grid = ctk.CTkFrame(dash_scroll, fg_color="transparent")
        stats_grid.pack(fill="x", pady=6)
        stats_config = [
            ("Total Products", f"{db_stats['total_products']:,}", Theme.ACCENT, "📦", "Catalog items tracked"),
            ("Low Stock Items", f"{db_stats['low_stock']:,}", Theme.DANGER, "⚠️", "Needs restocking soon"),
            ("Today's Revenue", format_currency(db_stats['today_revenue']), Theme.SUCCESS, "💰", "Collected today"),
            ("Pending Bills", f"{db_stats['pending_bills']:,}", Theme.WARNING, "🕒", "Awaiting settlement"),
        ]
        for i, (title, value, color, icon, subtitle) in enumerate(stats_config):
            stats_grid.grid_columnconfigure(i, weight=1)
            card = ctk.CTkFrame(stats_grid, fg_color="white", corner_radius=14, border_width=1, border_color=Theme.BORDER)
            card.grid(row=0, column=i, padx=10, sticky="nsew")
            ctk.CTkFrame(card, fg_color=color, height=4, corner_radius=2).pack(fill="x", padx=18, pady=(0, 8))
            ctk.CTkLabel(card, text=icon, font=Theme.get_font(size=28)).pack(pady=(12, 6))
            ctk.CTkLabel(card, text=value, text_color=color, font=Theme.get_font(size=26, weight="bold")).pack()
            ctk.CTkLabel(card, text=title, text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=13, weight="bold")).pack(pady=(4, 0))
            ctk.CTkLabel(card, text=subtitle, text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=11)).pack(pady=(2, 18))

        bottom_grid = ctk.CTkFrame(dash_scroll, fg_color="transparent")
        bottom_grid.pack(fill="both", expand=True, pady=30)
        bottom_grid.grid_columnconfigure(0, weight=2); bottom_grid.grid_columnconfigure(1, weight=1)

        activity_card = ctk.CTkFrame(bottom_grid, fg_color="white", corner_radius=14, border_width=1, border_color=Theme.BORDER)
        activity_card.grid(row=0, column=0, padx=10, sticky="nsew")
        ctk.CTkLabel(activity_card, text="Recent Transactions", text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=18, weight="bold")).pack(anchor="w", padx=30, pady=(25, 16))
        
        if not recent_txs:
            ctk.CTkLabel(activity_card, text="No transactions recorded yet.", text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=14)).pack(pady=20)
        else:
            status_styles = {
                "paid": (Theme.SUCCESS_LIGHT, Theme.SUCCESS_HOVER),
                "partially_paid": (Theme.WARNING_LIGHT, "#b45309"),
                "unpaid": (Theme.DANGER_LIGHT, Theme.DANGER_HOVER),
            }
            for tx in recent_txs:
                row = ctk.CTkFrame(activity_card, fg_color="transparent"); row.pack(fill="x", padx=30, pady=10)
                ctk.CTkLabel(row, text=f"#{tx['id']}", text_color=Theme.ACCENT, font=Theme.get_font(size=14, weight="bold")).pack(side="left")
                ctk.CTkLabel(row, text=tx['name'], text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=14)).pack(side="left", padx=20)
                st = (tx.get('payment_status') or 'unpaid').lower()
                st_bg, st_fg = status_styles.get(st, (Theme.INPUT_BG, Theme.TEXT_MUTED))
                ctk.CTkLabel(row, text=st.replace("_", " ").upper(), fg_color=st_bg, text_color=st_fg, corner_radius=6, padx=8, pady=2, font=Theme.get_font(size=11, weight="bold")).pack(side="right", padx=(10, 0))
                ctk.CTkLabel(row, text=tx['bill_date'], text_color=Theme.TEXT_MUTED, font=Theme.get_font(size=12)).pack(side="right", padx=12)
                ctk.CTkLabel(row, text=format_currency(tx['total_amount']), text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=14, weight="bold")).pack(side="right", padx=12)
                ctk.CTkFrame(activity_card, height=1, fg_color="#f1f5f9").pack(fill="x", padx=30)

        actions_card = ctk.CTkFrame(bottom_grid, fg_color="white", corner_radius=14, border_width=1, border_color=Theme.BORDER)
        actions_card.grid(row=0, column=1, padx=10, sticky="nsew")
        ctk.CTkLabel(actions_card, text="Quick Actions", text_color=Theme.TEXT_MAIN, font=Theme.get_font(size=18, weight="bold")).pack(anchor="w", padx=30, pady=(25, 16))
        
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        sales_txt = "💰 Wholesale Billing" if is_wholesale else "💰 New Sale"
        action_btns = [
            (sales_txt, lambda: self.load_module(self.app.show_sales_window, sales_txt)),
            ("📦 Add Product", lambda: self.load_module(self.app.show_products_window, "Products")),
            ("📊 Daily Report", lambda: self.load_module(self.app.show_reports_window, "Reports")),
            ("⚙️ Settings", lambda: self.load_module(self.app.show_settings_window, "Settings")),
        ]
        for txt, cmd in action_btns:
            ctk.CTkButton(actions_card, text=txt, command=cmd, fg_color=Theme.INPUT_BG, text_color=Theme.TEXT_MAIN, hover_color=Theme.ACCENT_LIGHT, height=48, anchor="w", corner_radius=10, border_width=1, border_color=Theme.BORDER, font=Theme.get_font(size=14, weight="bold")).pack(fill="x", padx=30, pady=6)

    def update_business_type_display(self):
        self.business_type_label.configure(text=f"🏢 {self.app.current_business_type}")

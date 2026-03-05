import customtkinter as ctk
import time
from security_manager import LicenseStatus


class FrameProxy:
    """A proxy for a frame that mimics some Toplevel window methods to avoid errors in modules."""
    def __init__(self, frame, on_back):
        self.frame = frame
        self.on_back = on_back

    def __getattr__(self, name):
        # Delegate everything to the actual frame
        return getattr(self.frame, name)

    def title(self, *args):
        pass  # Ignore window title changes

    def geometry(self, *args):
        pass  # Ignore geometry changes

    def minsize(self, *args):
        pass  # Ignore minsize changes

    def attributes(self, *args):
        pass  # Ignore attribute changes

    def destroy(self):
        # Instead of destroying the frame, we go back to dashboard
        self.on_back()

    def protocol(self, *args):
        pass  # Ignore protocol changes


class MainWindow:
    def __init__(self, master, app, is_trial_expired=False, is_licensed=False, license_status: LicenseStatus = None):
        self.master = master
        self.app = app
        self.is_trial_expired = is_trial_expired
        self.is_licensed = is_licensed
        self.license_status = license_status

        # Modern Color Palette (Tailwind-inspired)
        self.sidebar_color = "#0f172a"  # Slate 900
        self.sidebar_hover = "#1e293b"  # Slate 800
        self.sidebar_active = "#334155" # Slate 700
        self.bg_color = "#f1f5f9"       # Slate 100
        self.header_bg = "#ffffff"
        self.card_bg = "#ffffff"
        self.text_main = "#1e293b"      # Slate 800
        self.text_muted = "#64748b"     # Slate 500
        self.accent_color = "#3b82f6"   # Blue 500

        # Theme
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        # Configure window
        self.master.title("DS_APP Management System")
        self.master.geometry("1280x800")
        self.master.configure(fg_color=self.bg_color)

        self.setup_ui()

    def _create_nav_button(self, text, command):
        return ctk.CTkButton(
            self.sidebar_frame, 
            text=text, 
            command=command,
            anchor="w",
            fg_color="transparent",
            text_color="#94a3b8",
            hover_color=self.sidebar_hover,
            height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="normal")
        )

    def setup_ui(self):
        # Configure grid for the master window
        self.master.grid_columnconfigure(0, weight=0) # Sidebar
        self.master.grid_columnconfigure(1, weight=1) # Main area
        self.master.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar_frame = ctk.CTkFrame(self.master, width=240, corner_radius=0, fg_color=self.sidebar_color)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(30, weight=1) # Spacer at the end

        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="DS_APP ADMIN", 
            text_color="white", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 40))

        # Sidebar Buttons
        self.nav_buttons = {}
        
        # Determine dynamic labels based on sub business type
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        
        # 1. Main Navigation Section
        ctk.CTkLabel(self.sidebar_frame, text="MAIN NAVIGATION", text_color="#64748b", font=ctk.CTkFont(size=10, weight="bold")).grid(row=1, column=0, padx=20, pady=(10, 5), sticky="w")
        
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
        ])

        if not is_wholesale:
            main_menus.append(("👥 Customers", lambda: self.load_module(self.app.show_customers_window, "Customers")))
            main_menus.append(("🏢 Suppliers", lambda: self.load_module(self.app.show_suppliers_window, "Suppliers")))
        
        main_menus.append(("🛒 Purchases", lambda: self.load_module(self.app.show_purchases_window, "Purchases")))

        if self.app.current_business_type in ["Retail Shop", "Pharma"] and not is_wholesale:
            main_menus.append(("📜 Prescriptions", lambda: self.load_module(self.app.show_prescriptions_window, "Prescriptions")))

        curr_row = 2
        for text, command in main_menus:
            btn = self._create_nav_button(text, command)
            btn.grid(row=curr_row, column=0, padx=12, pady=2, sticky="ew")
            self.nav_buttons[text] = btn
            curr_row += 1

        # Ledger Section for Wholesale (Distributor mode)
        if is_wholesale:
            ctk.CTkLabel(self.sidebar_frame, text="LEDGER (DISTRIBUTOR)", text_color="#64748b", font=ctk.CTkFont(size=10, weight="bold")).grid(row=curr_row, column=0, padx=20, pady=(20, 5), sticky="w")
            curr_row += 1
            
            ledger_menus = [
                ("🤝 Buyer", lambda: self.load_module(self.app.show_customers_window, "🤝 Buyer")),
                ("🚛 Seller", lambda: self.load_module(self.app.show_suppliers_window, "🚛 Seller")),
            ]
            for text, command in ledger_menus:
                btn = self._create_nav_button(text, command)
                btn.grid(row=curr_row, column=0, padx=12, pady=2, sticky="ew")
                self.nav_buttons[text] = btn
                curr_row += 1

        # 2. Configuration & System Section
        ctk.CTkLabel(self.sidebar_frame, text="CONFIGURATION", text_color="#64748b", font=ctk.CTkFont(size=10, weight="bold")).grid(row=curr_row, column=0, padx=20, pady=(20, 5), sticky="w")
        curr_row += 1

        config_menus = [
            ("💳 Payments", lambda: self.load_module(self.app.show_payments_window, "Payments")),
            ("⚙️ Settings", lambda: self.load_module(self.app.show_settings_window, "Settings")),
        ]

        for text, command in config_menus:
            btn = self._create_nav_button(text, command)
            btn.grid(row=curr_row, column=0, padx=12, pady=2, sticky="ew")
            self.nav_buttons[text] = btn
            curr_row += 1

        # Main Area
        self.main_area = ctk.CTkFrame(self.master, corner_radius=0, fg_color=self.bg_color)
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        # Modern Header
        self.header_frame = ctk.CTkFrame(self.main_area, height=70, corner_radius=0, fg_color=self.header_bg, border_width=1, border_color="#e2e8f0")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        self.header_frame.grid_propagate(False)
        
        self.page_title = ctk.CTkLabel(
            self.header_frame, 
            text="Dashboard", 
            text_color=self.text_main,
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.page_title.pack(side="left", padx=30)

        # Right side header info
        self.header_right = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.header_right.pack(side="right", padx=30)

        self.time_label = ctk.CTkLabel(self.header_right, text="", text_color=self.text_muted, font=ctk.CTkFont(size=13))
        self.time_label.pack(side="right", padx=(20, 0))
        self.update_time()

        self.business_type_label = ctk.CTkLabel(
            self.header_right,
            text=f"🏢 {self.app.current_business_type}",
            text_color=self.accent_color,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.business_type_label.pack(side="right")

        # Content Frame
        self.content_container = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.content_container.grid(row=1, column=0, sticky="nsew", padx=30, pady=30)
        
        self.content_frame = ctk.CTkFrame(self.content_container, corner_radius=12, fg_color=self.card_bg, border_width=1, border_color="#e2e8f0")
        self.content_frame.pack(fill="both", expand=True)

        self.show_dashboard()

    def update_time(self):
        current_time = time.strftime("%A, %b %d • %H:%M:%S %p")
        self.time_label.configure(text=current_time)
        self.master.after(1000, self.update_time)

    def load_module(self, show_func, title):
        self.page_title.configure(text=title)
        for widget in self.content_frame.winfo_children():
            widget.destroy()
        
        # Highlight active button
        for btn_text, btn in self.nav_buttons.items():
            if title in btn_text:
                btn.configure(fg_color=self.sidebar_active, text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color="#94a3b8")

        proxy = FrameProxy(self.content_frame, self.show_dashboard)
        show_func(master=proxy)

    def show_dashboard(self):
        self.page_title.configure(text="Dashboard overview")
        for btn_text, btn in self.nav_buttons.items():
            if "Dashboard" in btn_text:
                btn.configure(fg_color=self.sidebar_active, text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color="#94a3b8")

        for widget in self.content_frame.winfo_children():
            widget.destroy()

        dash_scroll = ctk.CTkScrollableFrame(self.content_frame, fg_color="transparent")
        dash_scroll.pack(fill="both", expand=True, padx=20, pady=20)

        user_email = getattr(self.app, 'current_username', 'User')
        welcome_text = f"Good Day, {user_email}! System is ready."
        ctk.CTkLabel(
            dash_scroll,
            text=welcome_text,
            text_color=self.text_main,
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w", pady=(10, 30), padx=10)

        # Stats Grid
        stats_grid = ctk.CTkFrame(dash_scroll, fg_color="transparent")
        stats_grid.pack(fill="x", pady=10)
        
        stats = [
            ("Total Products", "1,248", "#3b82f6", "📦"),
            ("Low Stock", "12", "#ef4444", "⚠️"),
            ("Today's Revenue", "₹42,500", "#10b981", "💰"),
            ("Pending Orders", "8", "#f59e0b", "🕒"),
        ]
        
        for i, (title, value, color, icon) in enumerate(stats):
            stats_grid.grid_columnconfigure(i, weight=1)
            card = ctk.CTkFrame(stats_grid, fg_color="white", corner_radius=12, border_width=1, border_color="#f1f5f9")
            card.grid(row=0, column=i, padx=10, sticky="nsew")
            
            ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=24)).pack(pady=(20, 5))
            ctk.CTkLabel(card, text=value, text_color=color, font=ctk.CTkFont(size=24, weight="bold")).pack()
            ctk.CTkLabel(card, text=title, text_color=self.text_muted, font=ctk.CTkFont(size=13)).pack(pady=(0, 20))

        # Two Column Layout for Activity and Quick Actions
        bottom_grid = ctk.CTkFrame(dash_scroll, fg_color="transparent")
        bottom_grid.pack(fill="both", expand=True, pady=30)
        bottom_grid.grid_columnconfigure(0, weight=2)
        bottom_grid.grid_columnconfigure(1, weight=1)

        # Recent Activity Card
        activity_card = ctk.CTkFrame(bottom_grid, fg_color="white", corner_radius=12, border_width=1, border_color="#f1f5f9")
        activity_card.grid(row=0, column=0, padx=10, sticky="nsew")
        
        ctk.CTkLabel(activity_card, text="Recent Transactions", text_color=self.text_main, font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=25, pady=(20, 15))
        
        activities = [
            ("INV-00124", "Sale to Walk-in Customer", "₹1,240", "10:15 AM"),
            ("STK-0092", "Restocked Paracetamol", "N/A", "09:45 AM"),
            ("INV-00123", "Sale to John Smith", "₹5,400", "09:12 AM"),
            ("USR-001", "Admin Login", "-", "08:00 AM"),
        ]
        
        for code, desc, amt, time_val in activities:
            row = ctk.CTkFrame(activity_card, fg_color="transparent")
            row.pack(fill="x", padx=25, pady=8)
            ctk.CTkLabel(row, text=code, text_color=self.accent_color, font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
            ctk.CTkLabel(row, text=desc, text_color=self.text_main, font=ctk.CTkFont(size=13)).pack(side="left", padx=15)
            ctk.CTkLabel(row, text=time_val, text_color=self.text_muted, font=ctk.CTkFont(size=12)).pack(side="right")
            if amt != "-":
                ctk.CTkLabel(row, text=amt, text_color=self.text_main, font=ctk.CTkFont(size=13, weight="bold")).pack(side="right", padx=20)
            
            ctk.CTkFrame(activity_card, height=1, fg_color="#f1f5f9").pack(fill="x", padx=25)

        # Quick Actions Card
        actions_card = ctk.CTkFrame(bottom_grid, fg_color="white", corner_radius=12, border_width=1, border_color="#f1f5f9")
        actions_card.grid(row=0, column=1, padx=10, sticky="nsew")
        
        ctk.CTkLabel(actions_card, text="Quick Actions", text_color=self.text_main, font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=25, pady=(20, 15))
        
        is_wholesale = getattr(self.app, 'current_sub_business_type', '') == 'Wholesale'
        sales_txt = "💰 Wholesale Billing" if is_wholesale else "💰 New Sale"

        action_btns = [
            (sales_txt, lambda: self.load_module(self.app.show_sales_window, sales_txt)),
            ("📦 Add Product", lambda: self.load_module(self.app.show_products_window, "Products")),
            ("📊 Daily Report", lambda: self.load_module(self.app.show_reports_window, "Reports")),
            ("⚙️ Settings", lambda: self.load_module(self.app.show_settings_window, "Settings")),
        ]

        
        for txt, cmd in action_btns:
            ctk.CTkButton(
                actions_card, 
                text=txt, 
                command=cmd,
                fg_color="#f8fafc",
                text_color=self.text_main,
                hover_color="#f1f5f9",
                height=45,
                anchor="w",
                corner_radius=8,
                border_width=1,
                border_color="#e2e8f0"
            ).pack(fill="x", padx=25, pady=5)

    def update_business_type_display(self):
        self.business_type_label.configure(text=f"🏢 {self.app.current_business_type}")

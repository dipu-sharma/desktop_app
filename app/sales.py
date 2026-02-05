import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from customtkinter import CTkFont
from datetime import datetime, timedelta
from utils import fetch_all, center_toplevel_window
from custom_widgets import CTKTreeview # Import CTKTreeview


class SalesWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Sales Management")
        center_toplevel_window(self.master, 900, 600)
        self.master.configure(fg_color='#f5f5f5')
        
        self.setup_ui()
    
    def setup_ui(self):
        # Header
        header_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        header_frame.pack(fill='x', padx=20, pady=10)
        
        ctk.CTkLabel(header_frame, text="Sales Management", 
                 font=CTkFont(family="Helvetica", size=16, weight="bold")).pack(side='left')
        
        # Back button
        back_btn = ctk.CTkButton(header_frame, text="Back to Main", command=self.master.destroy)
        back_btn.pack(side='right')

        # Custom Tab System
        self.tab_frames = {}
        self.tab_buttons = {}
        self.current_tab = None

        tab_button_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        tab_button_frame.pack(fill='x', padx=20, pady=(0, 10))

        # New Sale Tab Button
        new_sale_button = ctk.CTkButton(tab_button_frame, text="New Sale",
                                        command=lambda: self.show_tab("new_sale_tab"))
        new_sale_button.pack(side='left', padx=(0, 5))
        self.tab_buttons["new_sale_tab"] = new_sale_button

        # Sales History Tab Button
        sales_history_button = ctk.CTkButton(tab_button_frame, text="Sales History",
                                             command=lambda: self.show_tab("sales_history_tab"))
        sales_history_button.pack(side='left', padx=(0, 5))
        self.tab_buttons["sales_history_tab"] = sales_history_button

        # Tab Content Frames
        self.new_sale_tab_frame = ctk.CTkFrame(self.master)
        self.sales_history_tab_frame = ctk.CTkFrame(self.master)

        self.tab_frames["new_sale_tab"] = self.new_sale_tab_frame
        self.tab_frames["sales_history_tab"] = self.sales_history_tab_frame
        
        self.tab_setup_flags = {
            "new_sale_tab": False,
            "sales_history_tab": False
        }

        # Show initial tab
        self.show_tab("new_sale_tab")

    def show_tab(self, tab_name):
        if self.current_tab:
            self.tab_frames[self.current_tab].pack_forget()
            self.tab_buttons[self.current_tab].configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"])

        self.current_tab = tab_name
        self.tab_frames[self.current_tab].pack(fill='both', expand=True, padx=20, pady=(0, 10))
        self.tab_buttons[self.current_tab].configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"])

        if not self.tab_setup_flags[tab_name]:
            if tab_name == "new_sale_tab":
                self.setup_new_sale_tab(self.new_sale_tab_frame)
            elif tab_name == "sales_history_tab":
                self.setup_sales_history_tab(self.sales_history_tab_frame)
            self.tab_setup_flags[tab_name] = True

    def setup_new_sale_tab(self, parent):
        # Form frame
        form_frame = ctk.CTkFrame(parent)
        form_frame.pack(fill='x', padx=20, pady=10)
        
        # Customer info
        ctk.CTkLabel(form_frame, text="Customer Information", font=CTkFont(weight='bold')).grid(
            row=0, column=0, columnspan=2, pady=10, sticky='w')
        
        ctk.CTkLabel(form_frame, text="Name:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        customer_name = ctk.CTkEntry(form_frame, width=30)
        customer_name.grid(row=1, column=1, padx=5, pady=5, sticky='w')
        
        ctk.CTkLabel(form_frame, text="Phone:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        customer_phone = ctk.CTkEntry(form_frame, width=20)
        customer_phone.grid(row=2, column=1, padx=5, pady=5, sticky='w')
        
        # Product selection
        ctk.CTkLabel(form_frame, text="Select Product", font=CTkFont(weight='bold')).grid(
            row=3, column=0, columnspan=2, pady=(20, 10), sticky='w')
        
        ctk.CTkLabel(form_frame, text="Product:").grid(row=4, column=0, padx=5, pady=5, sticky='e')
        product_combo = ctk.CTkComboBox(form_frame, width=27)
        product_combo.grid(row=4, column=1, padx=5, pady=5, sticky='w')

        products = fetch_all("SELECT id, name, product_price FROM products ORDER BY name")
        self.product_data = {f"{p['id']} - {p['name']}": p for p in products}
        product_names = list(self.product_data.keys())

        product_combo.configure(values=product_names)
        product_combo.bind("<<ComboboxSelected>>", lambda event: self._update_price(product_combo, price_entry))

        
        ctk.CTkLabel(form_frame, text="Quantity:").grid(row=5, column=0, padx=5, pady=5, sticky='e')
        quantity_spin = ctk.CTkEntry(form_frame, width=10)
        quantity_spin.grid(row=5, column=1, padx=5, pady=5, sticky='w')
        quantity_spin.insert(0, "1")
        
        ctk.CTkLabel(form_frame, text="Price:").grid(row=6, column=0, padx=5, pady=5, sticky='e')
        price_entry = ctk.CTkEntry(form_frame, width=15, state='readonly')
        price_entry.grid(row=6, column=1, padx=5, pady=5, sticky='w')
        price_entry.insert(0, "$0.00")
        
        # Add to cart button
        add_btn = ctk.CTkButton(form_frame, text="Add to Cart")
        add_btn.grid(row=7, column=1, padx=5, pady=10, sticky='w')
        
        # Cart frame
        cart_frame = ctk.CTkFrame(parent)
        cart_frame.pack(fill='both', expand=True, padx=20, pady=10)
        ctk.CTkLabel(cart_frame, text="Shopping Cart", font=CTkFont(weight='bold')).pack(anchor="w", padx=10, pady=5)
        
        # Cart treeview
        columns = ('product', 'quantity', 'price', 'total')
        cart_column_widths = {
            'product': 200,
            'quantity': 100,
            'price': 100,
            'total': 100
        }
        self.cart_tree = CTKTreeview(cart_frame, columns=columns, show='headings', height=6, column_widths=cart_column_widths)
        
        self.cart_tree.pack(fill='both', expand=True)
        
        # Total frame
        total_frame = ctk.CTkFrame(cart_frame, fg_color="transparent")
        total_frame.pack(fill='x', pady=10)
        
        ctk.CTkLabel(total_frame, text="Grand Total:", font=CTkFont(weight='bold')).pack(side='left')
        total_label = ctk.CTkLabel(total_frame, text="$0.00", font=CTkFont(weight='bold'))
        total_label.pack(side='left', padx=5)
        
        # Checkout button
        checkout_btn = ctk.CTkButton(cart_frame, text="Process Payment")
        checkout_btn.pack(pady=10)
    
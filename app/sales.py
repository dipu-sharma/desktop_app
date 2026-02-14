import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from customtkinter import CTkFont
from datetime import datetime, timedelta
from utils import fetch_all, center_toplevel_window
from app.custome_widget.tree_view import CTKTreeview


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


    def _update_price(self, product_combo, price_entry):
        selected_product_text = product_combo.get()
        if selected_product_text in self.product_data:
            product = self.product_data[selected_product_text]
            price_entry.configure(state='normal')
            price_entry.delete(0, ctk.END)
            price_entry.insert(0, f"₹{product['product_price']:.2f}")
            price_entry.configure(state='readonly')
        else:
            price_entry.configure(state='normal')
            price_entry.delete(0, ctk.END)
            price_entry.insert(0, "$0.00")
            price_entry.configure(state='readonly')

    def setup_new_sale_tab(self, parent):
        # Main container for the new sale tab with a grid layout
        main_grid_frame = ctk.CTkFrame(parent, fg_color="transparent")
        main_grid_frame.pack(fill='both', expand=True, padx=20, pady=10)
        main_grid_frame.grid_columnconfigure(0, weight=1) # Customer Info column
        main_grid_frame.grid_columnconfigure(1, weight=2) # Product Selection/Cart column

        # --- Left Column: Customer Information / Retailer Information ---
        customer_info_frame = ctk.CTkFrame(main_grid_frame)
        customer_info_frame.grid(row=0, column=0, sticky='nsew', padx=(0, 10))
        customer_info_frame.grid_columnconfigure(1, weight=1) # Allow entry fields to expand

        # Determine labels based on business type
        business_type = getattr(self.app, 'current_business_type', 'Retail Shop')
        if business_type == 'Wholesale':
            customer_label_text = "Retail Owner Information"
            name_label_text = "Retailer Name:"
            phone_label_text = "Retailer Phone:"
        else:
            customer_label_text = "Customer Information"
            name_label_text = "Name:"
            phone_label_text = "Phone:"

        ctk.CTkLabel(customer_info_frame, text=customer_label_text, 
                 font=CTkFont(weight='bold')).grid(row=0, column=0, columnspan=2, pady=10, sticky='w')
        
        ctk.CTkLabel(customer_info_frame, text=name_label_text).grid(row=1, column=0, padx=5, pady=5, sticky='e')
        customer_name = ctk.CTkEntry(customer_info_frame, width=30)
        customer_name.grid(row=1, column=1, padx=5, pady=5, sticky='ew') # Changed width to allow expansion
        
        ctk.CTkLabel(customer_info_frame, text="Phone:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        customer_phone = ctk.CTkEntry(customer_info_frame, width=20)
        customer_phone.grid(row=2, column=1, padx=5, pady=5, sticky='ew') # Changed width to allow expansion

        # --- Right Column: Product Selection and Shopping Cart ---
        sales_details_frame = ctk.CTkFrame(main_grid_frame, fg_color="transparent")
        sales_details_frame.grid(row=0, column=1, sticky='nsew', padx=(10, 0))
        sales_details_frame.grid_rowconfigure(1, weight=1) # Cart frame should expand
        sales_details_frame.grid_columnconfigure(0, weight=1) # Allow product selection frame to expand

        # Product selection frame
        product_selection_frame = ctk.CTkFrame(sales_details_frame)
        product_selection_frame.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        product_selection_frame.grid_columnconfigure(1, weight=1) # Allow product combo to expand

        ctk.CTkLabel(product_selection_frame, text="Select Product", font=CTkFont(weight='bold')).grid(
            row=0, column=0, columnspan=2, pady=(0, 10), sticky='w')
        
        ctk.CTkLabel(product_selection_frame, text="Product:").grid(row=1, column=0, padx=5, pady=5, sticky='e')
        product_combo = ctk.CTkComboBox(product_selection_frame) # Removed width, allowing expansion
        product_combo.grid(row=1, column=1, padx=5, pady=5, sticky='ew')

        products = fetch_all("SELECT id, name, product_price FROM products ORDER BY name")
        self.product_data = {f"{p['id']} - {p['name']}": p for p in products}
        product_names = list(self.product_data.keys())

        product_combo.configure(values=product_names)
        product_combo.bind("<<ComboboxSelected>>", lambda event: self._update_price(product_combo, price_entry))

        ctk.CTkLabel(product_selection_frame, text="Quantity:").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        quantity_spin = ctk.CTkEntry(product_selection_frame) # Removed width, allowing expansion
        quantity_spin.grid(row=2, column=1, padx=5, pady=5, sticky='ew')
        quantity_spin.insert(0, "1")
        
        ctk.CTkLabel(product_selection_frame, text="Price:").grid(row=3, column=0, padx=5, pady=5, sticky='e')
        price_entry = ctk.CTkEntry(product_selection_frame, state='readonly') # Removed width, allowing expansion
        price_entry.grid(row=3, column=1, padx=5, pady=5, sticky='ew')
        price_entry.insert(0, "$0.00")
        
        # Add to cart button
        add_btn = ctk.CTkButton(product_selection_frame, text="Add to Cart")
        add_btn.grid(row=4, column=1, padx=5, pady=10, sticky='w')
        
        # Cart frame
        cart_frame = ctk.CTkFrame(sales_details_frame)
        cart_frame.grid(row=1, column=0, sticky='nsew') # Use grid to place cart frame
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

    def setup_sales_history_tab(self, parent):
        # Placeholder for sales history tab setup
        ctk.CTkLabel(parent, text="Sales History Content Goes Here", font=("Arial", 16)).pack(pady=20)


    
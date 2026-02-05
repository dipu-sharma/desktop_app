import customtkinter as ctk
from customtkinter import CTkFont
from datetime import datetime, timedelta
from utils import center_toplevel_window


class ReportsWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Reports & Analytics")
        center_toplevel_window(self.master, 900, 600)
        self.master.configure(fg_color='#f5f5f5')
        
        self.setup_ui()
    
    def setup_ui(self):
        # Header
        header_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        header_frame.pack(fill='x', padx=20, pady=10)
        
        ctk.CTkLabel(header_frame, text="Reports & Analytics", 
                 font=CTkFont(family="Helvetica", size=16, weight="bold")).pack(side='left')
        
        # Back button
        back_btn = ctk.CTkButton(header_frame, text="Back to Main", command=self.master.destroy)
        back_btn.pack(side='right')
        
        # Report selection frame
        report_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        report_frame.pack(fill='x', padx=20, pady=10)
        
        ctk.CTkLabel(report_frame, text="Select Report:").pack(side='left')
        
        report_combo = ctk.CTkComboBox(report_frame, width=20)
        report_combo.pack(side='left', padx=5)
        report_combo.configure(values=(
            'Sales Report', 
            'Inventory Report', 
            'Expiry Report', 
            'Customer Sales', 
            'Top Selling Items'
        ))
        report_combo.set('Sales Report')
        
        ctk.CTkLabel(report_frame, text="Date Range:").pack(side='left', padx=(20, 5))
        
        start_date = ctk.CTkEntry(report_frame, width=12)
        start_date.pack(side='left', padx=5)
        start_date.insert(0, "2024-01-01")
        
        ctk.CTkLabel(report_frame, text="to").pack(side='left', padx=5)
        
        end_date = ctk.CTkEntry(report_frame, width=12)
        end_date.pack(side='left', padx=5)
        end_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        generate_btn = ctk.CTkButton(report_frame, text="Generate Report")
        generate_btn.pack(side='left', padx=10)
        
        export_btn = ctk.CTkButton(report_frame, text="Export to PDF")
        export_btn.pack(side='right')
        
        # Report display area - Replaced scrolledtext.ScrolledText with ctk.CTkTextbox
        report_display = ctk.CTkTextbox(self.master, width=80, height=20)
        report_display.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Sample report content
        report_content = """
                                SALES REPORT
                                ============
        
        Period: 2024-01-01 to 2024-03-15
        
        Summary:
        - Total Sales: $12,580.00
        - Number of Transactions: 248
        - Average Transaction Value: $50.73
        - Most Sold Item: Paracetamol (320 units)
        
        Daily Sales Breakdown:
        Date          Sales     Transactions
        2024-03-15    $1,240.00   24
        2024-03-14    $1,180.50   22
        2024-03-13    $1,050.75   20
        2024-03-12    $980.25     19
        
        Category Performance:
        Category          Sales      % of Total
        Pain Relief       $4,520.00   35.9%
        Antibiotics       $3,150.00   25.0%
        Supplements       $1,880.00   14.9%
        Digestive         $1,250.00   9.9%
        Allergy           $980.00     7.8%
        Diabetes          $800.00     6.4%
        
        Top Selling Items:
        Item            Units Sold   Revenue
        Paracetamol     320          $1,920.00
        Amoxicillin     215          $2,687.50
        Vitamin C       180          $1,575.00
        Ibuprofen       175          $1,093.75
        Omeprazole      120          $1,836.00
        """
        
        report_display.insert('0.0', report_content) # Changed '1.0' to '0.0' for CTkTextbox
        report_display.configure(state='disabled')  # Use .configure for CTkTextbox
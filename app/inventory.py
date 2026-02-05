import customtkinter as ctk
# from tkinter import ttk, simpledialog, filedialog # Removed ttk, simpledialog
import tkinter.filedialog # Keep filedialog for export_inventory
from CTkMessagebox import CTkMessagebox
from customtkinter import CTkFont, CTkInputDialog # Import CTkInputDialog
import csv

from utils import center_toplevel_window
from custom_widgets import CTKTreeview # Import CTKTreeview


class InventoryWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        self.master.title("Inventory Management")
        center_toplevel_window(self.master, 950, 600)
        self.master.configure(fg_color='#f5f5f5')

        self.inventory = [
            ('M001', 'Paracetamol', 'Pain Relief', 120, 20, '✅ In Stock'),
            ('M002', 'Amoxicillin', 'Antibiotic', 45, 30, '✅ In Stock'),
            ('M003', 'Vitamin C', 'Supplements', 12, 15, '⚠️ Low Stock'),
            ('M004', 'Ibuprofen', 'Pain Relief', 80, 20, '✅ In Stock'),
            ('M005', 'Omeprazole', 'Digestive', 60, 25, '✅ In Stock'),
            ('M006', 'Aspirin', 'Pain Relief', 200, 30, '✅ In Stock'),
            ('M007', 'Loratadine', 'Allergy', 30, 20, '✅ In Stock'),
            ('M008', 'Metformin', 'Diabetes', 25, 30, '⚠️ Low Stock'),
            ('M009', 'Atorvastatin', 'Cholesterol', 18, 15, '⚠️ Low Stock'),
        ]

        self.setup_ui()

    def setup_ui(self):
        # --- Header ---
        header_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        header_frame.pack(fill='x', padx=20, pady=10)

        ctk.CTkLabel(
            header_frame,
            text="💊 Inventory Management",
            font=CTkFont(family="Helvetica", size=18, weight="bold"),
        ).pack(side='left')

        ctk.CTkButton(header_frame, text="Back to Main", command=self.master.destroy).pack(side='right')

        # --- Treeview ---
        tree_frame = ctk.CTkFrame(self.master)
        tree_frame.pack(fill='both', expand=True, padx=20, pady=10)

        columns = ('id', 'name', 'category', 'stock', 'min_stock', 'status')
        # Replaced ttk.Treeview with CTKTreeview
        self.tree = CTKTreeview(tree_frame, columns=columns, show='headings', height=15)
        self.tree.pack(fill='both', expand=True)

        self.refresh_tree()

        # --- Action Buttons ---
        action_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        action_frame.pack(fill='x', padx=20, pady=10)

        ctk.CTkButton(action_frame, text="➕ Add New Item", command=self.add_item).pack(side='left', padx=5)
        ctk.CTkButton(action_frame, text="✏️ Update Stock", command=self.update_stock).pack(side='left', padx=5)
        ctk.CTkButton(action_frame, text="📤 Export Inventory", command=self.export_inventory).pack(side='right', padx=5)

    def refresh_tree(self):
        """Refresh TreeView with current inventory"""
        self.tree._data = [] # Clear internal data
        
        for item in self.inventory:
            self.tree.insert('', 'end', values=item)

        self.tree.refresh_view() # Refresh after inserting all rows
        # CTKTreeview does not support tags like ttk.Treeview for background/foreground coloring
        # For custom coloring, you would need to modify the CTKTreeview class or apply directly to CTkLabels

    def add_item(self):
        """Add new inventory item"""
        id_dialog = CTkInputDialog(text="Enter Item ID:", title="Add Item")
        id_ = id_dialog.get_input()
        if not id_: return

        name_dialog = CTkInputDialog(text="Enter Medicine Name:", title="Add Item")
        name = name_dialog.get_input()
        if not name: return

        category_dialog = CTkInputDialog(text="Enter Category:", title="Add Item")
        category = category_dialog.get_input()
        if not category: return

        stock_dialog = CTkInputDialog(text="Enter Stock Quantity:", title="Add Item")
        stock_str = stock_dialog.get_input()
        if not stock_str: return
        try:
            stock = int(stock_str)
        except ValueError:
            CTkMessagebox(title="Error", message="Invalid stock quantity", icon="cancel")
            return

        min_stock_dialog = CTkInputDialog(text="Enter Minimum Stock:", title="Add Item")
        min_stock_str = min_stock_dialog.get_input()
        if not min_stock_str: return
        try:
            min_stock = int(min_stock_str)
        except ValueError:
            CTkMessagebox(title="Error", message="Invalid minimum stock quantity", icon="cancel")
            return

        status = "⚠️ Low Stock" if stock < min_stock else "✅ In Stock"
        self.inventory.append((id_, name, category, stock, min_stock, status))
        self.refresh_tree()
        CTkMessagebox(title="Item Added", message=f"Item {name} added to inventory.")

    def update_stock(self):
        """Update stock for selected item"""
        selected_indices = self.tree.selection()
        if not selected_indices:
            CTkMessagebox(title="Update Stock", message="Please select an item first.", icon="warning")
            return

        # CTKTreeview selection returns index
        selected_row_index = selected_indices[0]
        item_values = self.tree.item(selected_row_index, 'values') # Get current values

        initial_stock = item_values[3] # Stock is at index 3
        new_stock_dialog = CTkInputDialog(text=f"Enter new stock for {item_values[1]}:", 
                                          title="Update Stock", initial_value=str(initial_stock))
        new_stock_str = new_stock_dialog.get_input()

        if new_stock_str is not None:
            try:
                new_stock = int(new_stock_str)
                min_stock = int(item_values[4]) # Min stock is at index 4
                status = "⚠️ Low Stock" if new_stock < min_stock else "✅ In Stock"

                # Update inventory list (assuming item_values[0] is the unique ID)
                for i, item in enumerate(self.inventory):
                    if item[0] == item_values[0]: # Match by ID
                        self.inventory[i] = (item[0], item[1], item[2], new_stock, min_stock, status)
                        break
                self.refresh_tree()
                CTkMessagebox(title="Stock Updated", message=f"Stock for {item_values[1]} updated to {new_stock}.")
            except ValueError:
                CTkMessagebox(title="Error", message="Invalid stock value entered.", icon="cancel")

    def export_inventory(self):
        """Export inventory data to CSV"""
        file_path = tkinter.filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Files","*.csv")])
        if file_path:
            with open(file_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["ID", "Name", "Category", "Stock", "Min Stock", "Status"])
                for row in self.inventory:
                    writer.writerow(row)
            CTkMessagebox(title="Export Successful", message=f"Inventory exported to {file_path}")


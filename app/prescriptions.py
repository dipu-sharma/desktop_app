import customtkinter as ctk
from CTkMessagebox import CTkMessagebox
from utils import fetch_all, fetch_one, execute_query, center_toplevel_window
from app.custome_widget.tree_view import CTKTreeview
import traceback

class PrescriptionsWindow:
    def __init__(self, master, app):
        self.master = master
        self.app = app
        
        # Styling
        self.accent_color = "#3b82f6"
        self.text_main = "#1e293b"
        self.text_muted = "#64748b"
        self.card_bg = "#ffffff"
        self.border_color = "#e2e8f0"

        self.setup_ui()
        self.load_refs()

    def setup_ui(self):
        # Header with Tabs
        header = ctk.CTkFrame(self.master, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(20, 10))
        
        ctk.CTkLabel(header, text="📜 Prescription Management", font=ctk.CTkFont(size=20, weight="bold"), text_color=self.text_main).pack(side="left")

        tab_nav = ctk.CTkFrame(self.master, fg_color="transparent")
        tab_nav.pack(fill="x", padx=25, pady=5)
        
        self.tab_btns = {}
        for tab in ["New Prescription", "History"]:
            btn = ctk.CTkButton(
                tab_nav, text=tab, width=150, height=38, corner_radius=10,
                fg_color="transparent", text_color=self.text_muted, hover_color="#f1f5f9",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda t=tab: self.switch_tab(t)
            )
            btn.pack(side="left", padx=(0, 8))
            self.tab_btns[tab] = btn

        self.content_frame = ctk.CTkFrame(self.master, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)
        self.switch_tab("New Prescription")

    def switch_tab(self, tab_name):
        for widget in self.content_frame.winfo_children(): widget.destroy()
        for name, btn in self.tab_btns.items():
            if name == tab_name: btn.configure(fg_color=self.card_bg, text_color=self.accent_color, border_width=1, border_color=self.border_color)
            else: btn.configure(fg_color="transparent", text_color=self.text_muted, border_width=0)
        
        if tab_name == "New Prescription": self.setup_new_rx()
        else: self.setup_history()

    def setup_new_rx(self):
        # Top card for customer/doctor info
        info_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        info_card.pack(fill="x", padx=25, pady=10)
        
        grid = ctk.CTkFrame(info_card, fg_color="transparent")
        grid.pack(padx=20, pady=20, fill="x")
        grid.grid_columnconfigure((1, 3), weight=1)

        # Row 1: Customer & Doctor
        ctk.CTkLabel(grid, text="Customer:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.customer_var = ctk.StringVar(value="Select Customer")
        self.customer_menu = ctk.CTkOptionMenu(grid, variable=self.customer_var, width=200); self.customer_menu.grid(row=0, column=1, sticky="ew", padx=10)

        ctk.CTkLabel(grid, text="Doctor:", font=ctk.CTkFont(weight="bold")).grid(row=0, column=2, sticky="w", padx=(20, 10))
        self.doctor_var = ctk.StringVar(value="Select Doctor")
        self.doctor_menu = ctk.CTkOptionMenu(grid, variable=self.doctor_var, width=200); self.doctor_menu.grid(row=0, column=3, sticky="ew", padx=10)

        # Row 2: Notes
        ctk.CTkLabel(grid, text="Notes:", font=ctk.CTkFont(weight="bold")).grid(row=1, column=0, sticky="nw", padx=(0, 10), pady=(15, 0))
        self.notes_ent = ctk.CTkEntry(grid, placeholder_text="Clinical notes, advice...", height=35); self.notes_ent.grid(row=1, column=1, columnspan=3, sticky="ew", padx=10, pady=(15, 0))

        # Items Table Card
        table_card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        table_card.pack(fill="both", expand=True, padx=25, pady=10)

        t_head = ctk.CTkFrame(table_card, fg_color="transparent"); t_head.pack(fill="x", padx=20, pady=15)
        ctk.CTkLabel(t_head, text="Prescribed Medications", font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        ctk.CTkButton(t_head, text="➕ Add Med", width=100, fg_color=self.accent_color, command=self.add_item_dialog).pack(side="right")
        ctk.CTkButton(t_head, text="🗑️", width=40, fg_color="#fff1f2", text_color="#e11d48", command=self.remove_item).pack(side="right", padx=5)

        self.rx_tree = CTKTreeview(table_card, columns=("product", "dosage", "duration", "mid"), column_widths={"product": 300, "dosage": 150, "duration": 150, "mid": 0}, height=12)
        self.rx_tree.set_visible_columns(["product", "dosage", "duration"])
        self.rx_tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Bottom Action
        ctk.CTkButton(self.content_frame, text="✅ Save & Print Prescription", height=45, corner_radius=10, fg_color="#10b981", command=self.save_rx).pack(pady=20)

    def load_refs(self):
        customers = fetch_all("SELECT id, name FROM customers ORDER BY name")
        doctors = fetch_all("SELECT id, name FROM doctors ORDER BY name")
        self.products = fetch_all("SELECT id, name FROM products ORDER BY name")
        
        c_vals = [f"{c['id']} - {c['name']}" for c in customers]
        d_vals = [f"{d['id']} - {d['name']}" for d in doctors]
        
        if hasattr(self, 'customer_menu'):
            if c_vals: self.customer_menu.configure(values=c_vals)
            if d_vals: self.doctor_menu.configure(values=d_vals)

    def add_item_dialog(self):
        dialog = ctk.CTkToplevel(self.master); dialog.title("Add Rx Item"); center_toplevel_window(dialog, 450, 400); self.master.after(100, dialog.grab_set)
        cont = ctk.CTkFrame(dialog, fg_color="transparent"); cont.pack(fill="both", expand=True, padx=30, pady=30)

        ctk.CTkLabel(cont, text="Product:").pack(anchor="w")
        p_var = ctk.StringVar(value="Select Product")
        p_menu = ctk.CTkOptionMenu(cont, variable=p_var, values=[f"{m['id']} - {m['name']}" for m in self.products], width=350); p_menu.pack(pady=(0, 15))

        ctk.CTkLabel(cont, text="Dosage (e.g. 1-0-1):").pack(anchor="w")
        dose_ent = ctk.CTkEntry(cont, height=35); dose_ent.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(cont, text="Duration (e.g. 5 Days):").pack(anchor="w")
        dur_ent = ctk.CTkEntry(cont, height=35); dur_ent.pack(fill="x", pady=(0, 25))

        def add():
            if p_var.get() == "Select Product": return
            mid = p_var.get().split(" - ")[0]; name = p_var.get().split(" - ")[1]
            self.rx_tree.insert("", "end", values=(name, dose_ent.get(), dur_ent.get(), mid))
            self.rx_tree.refresh_view(); dialog.destroy()

        ctk.CTkButton(cont, text="Add to Rx", fg_color=self.accent_color, command=add).pack(fill="x")

    def remove_item(self):
        sel = self.rx_tree.selection()
        if sel: self.rx_tree.delete(sel[0])

    def save_rx(self):
        if self.customer_var.get() == "Select Customer": return CTkMessagebox(master=self.master, title="Wait", message="Select a customer.")
        if not self.rx_tree._data: return CTkMessagebox(master=self.master, title="Wait", message="Rx is empty.")
        
        try:
            cid = int(self.customer_var.get().split(" - ")[0])
            did = int(self.doctor_var.get().split(" - ")[0]) if self.doctor_var.get() != "Select Doctor" else None
            rx_id = execute_query("INSERT INTO prescriptions (customer_id, doctor_id, notes) VALUES (?, ?, ?)", (cid, did, self.notes_ent.get()))
            
            rows = [(rx_id, r[3], r[1], r[2]) for r in self.rx_tree._data]
            execute_query("INSERT INTO prescription_items (prescription_id, product_id, dosage, duration) VALUES (?, ?, ?, ?)", params=rows, many=True)
            
            CTkMessagebox(master=self.master, title="Success", message=f"Prescription #{rx_id} saved.")
            self.switch_tab("New Prescription")
        except Exception as e: traceback.print_exc(); CTkMessagebox(master=self.master, title="Error", message=str(e))

    def setup_history(self):
        card = ctk.CTkFrame(self.content_frame, fg_color=self.card_bg, corner_radius=12, border_width=1, border_color=self.border_color)
        card.pack(fill="both", expand=True, padx=25, pady=20)
        
        cols = ("id", "date", "customer", "doctor", "actions")
        tree = CTKTreeview(card, columns=cols, column_widths={"id": 60, "date": 150, "customer": 200, "doctor": 150, "actions": 80}, action_callback=self.on_history_action)
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        rows = fetch_all("""
            SELECT p.id, p.date, c.name as cname, d.name as dname 
            FROM prescriptions p 
            JOIN customers c ON p.customer_id = c.id 
            LEFT JOIN doctors d ON p.doctor_id = d.id 
            ORDER BY p.id DESC LIMIT 100
        """)
        for r in rows: tree.insert("", "end", values=(r['id'], r['date'], r['cname'], r['dname'] or "-", [("👁️", "view")]))
        tree.refresh_view()

    def on_history_action(self, key, row):
        if key == "view": self.view_rx(row[0])

    def view_rx(self, rx_id):
        dialog = ctk.CTkToplevel(self.master); dialog.title(f"Rx #{rx_id}"); center_toplevel_window(dialog, 500, 600)
        # Placeholder for detailed view
        ctk.CTkLabel(dialog, text=f"Prescription Detail View #{rx_id}", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=20)

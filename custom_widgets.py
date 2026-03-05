import customtkinter as ctk
import sqlite3

class CTKTreeview(ctk.CTkFrame):
    def __init__(self, master, columns, show="headings", column_widths=None, action_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.columns = columns
        self.show = show
        self._data = []
        self._widgets = []
        self._selected_row_index = -1
        self.column_widths = column_widths if column_widths is not None else {}
        self.action_callback = action_callback
        self.visible_columns = list(columns)

        # Main container for scrollable content
        self.scrollable_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scrollable_frame.pack(fill="both", expand=True)

        self._create_header()

    def set_visible_columns(self, visible_columns):
        self.visible_columns = visible_columns
        self.refresh_view()

    def _create_header(self):
        # Header is part of the scrollable frame for simplicity in this implementation,
        # but usually should be sticky. To make it sticky, we'd need a separate frame.
        # Let's use a separate frame for the header outside the scrollable area.
        if hasattr(self, 'header_frame'):
            self.header_frame.destroy()
            
        self.header_frame = ctk.CTkFrame(self, fg_color="#f8fafc", height=40, corner_radius=0)
        self.header_frame.pack(fill="x", side="top", before=self.scrollable_frame)
        
        for i, col_name in enumerate(self.visible_columns):
            width = self.column_widths.get(col_name, 100)
            lbl_text = col_name.replace("_", " ").title()
            
            # Weight 1 for the last column if it's "actions" or "name" to fill space
            weight = 1 if col_name in ["name", "actions", "customer", "product"] else 0
            self.header_frame.grid_columnconfigure(i, weight=weight, minsize=width)
            
            lbl = ctk.CTkLabel(
                self.header_frame, 
                text=lbl_text, 
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#64748b",
                anchor="w"
            )
            lbl.grid(row=0, column=i, padx=15, pady=10, sticky="w")

    def insert(self, parent, index, values):
        self._data.append(values)

    def _draw_row(self, row_index, values):
        row_frame = ctk.CTkFrame(self.scrollable_frame, fg_color="transparent", height=45, corner_radius=0)
        row_frame.pack(fill="x", pady=0)
        
        # Mapping values to visible columns
        val_map = dict(zip(self.columns, values))
        
        for i, col_name in enumerate(self.visible_columns):
            width = self.column_widths.get(col_name, 100)
            weight = 1 if col_name in ["name", "actions", "customer", "product"] else 0
            row_frame.grid_columnconfigure(i, weight=weight, minsize=width)
            
            val = val_map.get(col_name, "")
            
            if col_name == "actions":
                actions_container = ctk.CTkFrame(row_frame, fg_color="transparent")
                actions_container.grid(row=0, column=i, padx=5, pady=5, sticky="e")
                
                # 'val' is expected to be a list of (icon/text, key)
                if isinstance(val, list):
                    for icon, key in val:
                        btn = ctk.CTkButton(
                            actions_container, 
                            text=icon, 
                            width=30, 
                            height=30, 
                            fg_color="transparent",
                            text_color="#3b82f6" if key == "edit" or key == "view" else "#ef4444",
                            hover_color="#f1f5f9",
                            font=ctk.CTkFont(size=16),
                            command=lambda k=key, r=values: self.action_callback(k, r) if self.action_callback else None
                        )
                        btn.pack(side="left", padx=2)
            else:
                lbl = ctk.CTkLabel(
                    row_frame, 
                    text=str(val), 
                    font=ctk.CTkFont(size=13),
                    text_color="#1e293b",
                    anchor="w"
                )
                lbl.grid(row=0, column=i, padx=15, pady=10, sticky="w")
        
        # Add a subtle separator
        sep = ctk.CTkFrame(self.scrollable_frame, height=1, fg_color="#f1f5f9")
        sep.pack(fill="x", padx=10)
        
        # Row selection / highlighting
        row_frame.bind("<Enter>", lambda e: row_frame.configure(fg_color="#f8fafc"))
        row_frame.bind("<Leave>", lambda e: row_frame.configure(fg_color="transparent" if self._selected_row_index != row_index else "#f1f5f9"))
        row_frame.bind("<Button-1>", lambda e: self._on_row_select(row_index, row_frame))
        
        self._widgets.append((row_frame, values))

    def refresh_view(self):
        # Clear existing
        for widget, _ in self._widgets:
            widget.destroy()
        for child in self.scrollable_frame.winfo_children():
            child.destroy()
            
        self._widgets.clear()
        self._create_header()
        
        for i, values in enumerate(self._data):
            self._draw_row(i, values)

    def _on_row_select(self, row_index, frame):
        # Unhighlight previous
        if self._selected_row_index != -1 and self._selected_row_index < len(self._widgets):
            self._widgets[self._selected_row_index][0].configure(fg_color="transparent")
            
        self._selected_row_index = row_index
        frame.configure(fg_color="#f1f5f9")

    def selection(self):
        if self._selected_row_index != -1:
            return [self._selected_row_index]
        return []

    def delete(self, index):
        if 0 <= index < len(self._data):
            del self._data[index]
            self.refresh_view()

    def item(self, index, option):
        if option == "values" and 0 <= index < len(self._data):
            return self._data[index]
        return None

class ModernDialog(ctk.CTkToplevel):
    def __init__(self, master, title, message, icon="info", options=["Cancel", "Confirm"], theme_color=None):
        super().__init__(master)
        from ui_theme import Theme
        self.theme = Theme
        self.title("")
        self.theme_color = theme_color if theme_color else self.theme.ACCENT
        
        # Window Setup
        self.attributes("-topmost", True)
        self.resizable(False, False)
        self.configure(fg_color=self.theme.BG_MAIN)
        
        # Center Window
        width, height = 400, 220
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.result = None
        self.setup_ui(title, message, icon, options)
        
        # Ensure window is viewable before grabbing
        self.wait_visibility()
        self.grab_set()
        self.lift()
        self.focus_force()

    def setup_ui(self, title, message, icon, options):
        # Header
        self.header = ctk.CTkFrame(self, fg_color=self.theme_color, height=5, corner_radius=0)
        self.header.pack(fill="x", side="top")

        # Content Container
        self.content = ctk.CTkFrame(self, fg_color=self.theme.BG_CARD, corner_radius=15, border_width=1, border_color=self.theme.BORDER)
        self.content.pack(fill="both", expand=True, padx=15, pady=15)

        # Icon and Text
        info_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        info_frame.pack(fill="both", expand=True, padx=20, pady=(20, 10))

        # Modern Icons (using emojis for simplicity, but themed)
        icon_map = {
            "info": ("ℹ️", self.theme.ACCENT),
            "question": ("❓", self.theme.ACCENT),
            "warning": ("⚠️", self.theme.WARNING),
            "error": ("❌", self.theme.DANGER),
            "success": ("✅", self.theme.SUCCESS),
            "logout": ("🚪", self.theme.DANGER)
        }
        icon_char, icon_color = icon_map.get(icon, ("ℹ️", self.theme.ACCENT))

        self.icon_label = ctk.CTkLabel(info_frame, text=icon_char, font=self.theme.get_font(size=32), text_color=icon_color)
        self.icon_label.pack(side="left", padx=(0, 20))

        text_container = ctk.CTkFrame(info_frame, fg_color="transparent")
        text_container.pack(side="left", fill="both", expand=True)

        self.title_label = ctk.CTkLabel(text_container, text=title, font=self.theme.get_font(size=18, weight="bold"), text_color=self.theme.TEXT_MAIN, anchor="w")
        self.title_label.pack(fill="x")

        self.msg_label = ctk.CTkLabel(text_container, text=message, font=self.theme.get_font(size=14), text_color=self.theme.TEXT_MUTED, anchor="w", wraplength=250, justify="left")
        self.msg_label.pack(fill="x", pady=(2, 0))

        # Buttons
        self.btn_frame = ctk.CTkFrame(self.content, fg_color="transparent")
        self.btn_frame.pack(fill="x", side="bottom", padx=20, pady=(0, 20))

        for i, opt in enumerate(options):
            is_primary = (i == len(options) - 1)
            btn_fg = self.theme_color if is_primary else "transparent"
            btn_hover = "#1d4ed8" if is_primary else "#f1f5f9"
            text_color = "white" if is_primary else self.theme.TEXT_MAIN
            border_width = 0 if is_primary else 1

            btn = ctk.CTkButton(
                self.btn_frame, 
                text=opt, 
                command=lambda o=opt: self.set_result(o),
                fg_color=btn_fg,
                hover_color=btn_hover,
                text_color=text_color,
                border_width=border_width,
                border_color=self.theme.BORDER,
                height=35,
                corner_radius=8,
                font=self.theme.get_font(size=13, weight="bold")
            )
            btn.pack(side="right", padx=(10 if i > 0 else 0))

    def set_result(self, res):
        self.result = res
        self.destroy()

    def get_result(self):
        self.master.wait_window(self)
        return self.result
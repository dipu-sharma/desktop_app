import customtkinter as ctk
from PIL import Image
import os
from ui_theme import Theme

class CTKTreeview(ctk.CTkFrame):
    def __init__(self, master, columns, show="headings", column_widths=None, action_callback=None, **kwargs):
        if "fg_color" not in kwargs:
            kwargs["fg_color"] = "transparent"
        super().__init__(master, **kwargs)
        self.all_columns = list(columns)
        self.visible_columns = list(columns)
        self.action_callback = action_callback 
        self.show = show
        self._data = [] 
        self._widgets = [] 
        self._heading_widgets = [] 
        self._selected_row_index = -1
        self.column_widths = column_widths if column_widths is not None else {}

        # Enhanced action styles using Theme
        self.action_styles = {
            "view": {"color": Theme.ACCENT, "bg": "#eff6ff", "hover": "#dbeafe", "border": "#bfdbfe"},
            "edit": {"color": "#d97706", "bg": "#fffbeb", "hover": "#fef3c7", "border": "#fde68a"},
            "delete": {"color": Theme.DANGER, "bg": "#fef2f2", "hover": "#fee2e2", "border": "#fecaca"},
            "print": {"color": "#0f766e", "bg": "#f0fdfa", "hover": "#ccfbf1", "border": "#99f6e4"},
            "default": {"color": Theme.TEXT_MUTED, "bg": "#f8fafc", "hover": Theme.BG_MAIN, "border": Theme.BORDER}
        }
        
        self._load_icons()

        # Header Frame (Fixed at top)
        self.header_frame = ctk.CTkFrame(self, fg_color="#f1f5f9", height=42, corner_radius=8, border_width=1, border_color=Theme.BORDER)
        self.header_frame.pack(fill="x", side="top", padx=(0, 14), pady=(0, 4))
        
        # Scrollable area for data
        self.scrollable_frame = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        self.scrollable_frame.pack(fill="both", expand=True)

        self.refresh_view()

    def _load_icons(self):
        self.icons = {}
        for key, style in self.action_styles.items():
            icon_img = Theme.make_icon_image(key, color=style["color"], size=16)
            if icon_img is not None:
                self.icons[key] = icon_img

    def setup_grid(self, container):
        total_cols = max(len(self.all_columns), len(self.visible_columns)) + 2
        for i in range(total_cols):
            container.grid_columnconfigure(i, weight=0, minsize=0)

        expand_candidates = {"name", "product", "customer", "supplier", "description", "notes"}
        has_expand = any(c in expand_candidates for c in self.visible_columns)
        for i, col_name in enumerate(self.visible_columns):
            width = self.column_widths.get(col_name, 100)
            if col_name in expand_candidates:
                weight = 1
            elif not has_expand and i == 0:
                weight = 1
            else:
                weight = 0
            container.grid_columnconfigure(i, weight=weight, minsize=width)

    def set_visible_columns(self, visible_cols):
        self.visible_columns = [c for c in self.all_columns if c in visible_cols]
        self.refresh_view()

    def _create_headings(self):
        self.setup_grid(self.header_frame)
        for i, col_text in enumerate(self.visible_columns):
            is_actions = col_text == "actions"
            lbl = ctk.CTkLabel(
                self.header_frame,
                text=col_text.replace("_", " ").upper(),
                font=Theme.get_font(size=11, weight="bold"),
                text_color=Theme.TEXT_MUTED,
                anchor="e" if is_actions else "w",
            )
            lbl.grid(row=0, column=i, sticky="e" if is_actions else "w", padx=14, pady=10)
            self._heading_widgets.append(lbl)

    def insert(self, parent, index, values):
        self._data.append(list(values))

    def _draw_row(self, row_index, full_values):
        base_bg = "#ffffff" if row_index % 2 == 0 else "#f8fafc"
        row_frame = ctk.CTkFrame(self.scrollable_frame, fg_color=base_bg, corner_radius=6, height=44)
        row_frame.pack(fill="x", pady=1)
        self.setup_grid(row_frame)

        row_widgets = []
        val_map = dict(zip(self.all_columns, full_values))

        for i, col_name in enumerate(self.visible_columns):
            val = val_map.get(col_name, "")
            
            if col_name == "actions" and isinstance(val, list):
                actions_container = ctk.CTkFrame(row_frame, fg_color="transparent")
                actions_container.grid(row=0, column=i, sticky="e", padx=14, pady=5)
                
                for action_icon, action_key in val:
                    style = self.action_styles.get(action_key, self.action_styles["default"])
                    icon_img = self.icons.get(action_key)
                    
                    btn = ctk.CTkButton(
                        actions_container, 
                        text="" if icon_img else action_icon,
                        image=icon_img,
                        width=30, 
                        height=30,
                        corner_radius=8,
                        border_width=1,
                        border_color=style.get("border", Theme.BORDER),
                        fg_color=style["bg"], 
                        text_color=style["color"], 
                        hover_color=style["hover"],
                        font=Theme.get_font(size=14),
                        command=lambda k=action_key, d=full_values: self.action_callback(k, d) if self.action_callback else None
                    )
                    btn.pack(side="left", padx=3)
                row_widgets.append(actions_container)
            else:
                label = ctk.CTkLabel(
                    row_frame, 
                    text=str(val), 
                    font=Theme.get_font(size=13),
                    text_color=Theme.TEXT_MAIN,
                    anchor="w"
                )
                label.grid(row=0, column=i, sticky="w", padx=14, pady=10)
                label.bind("<Button-1>", lambda event=None, r=row_index, f=row_frame: self._on_row_select(r, f))
                label.bind("<Enter>", lambda e=None, f=row_frame, r=row_index: f.configure(fg_color="#f1f5f9") if self._selected_row_index != r else None)
                label.bind("<Leave>", lambda e=None, f=row_frame, r=row_index, bg=base_bg: f.configure(fg_color=bg) if self._selected_row_index != r else None)
                row_widgets.append(label)
        
        row_frame.bind("<Button-1>", lambda event=None, r=row_index, f=row_frame: self._on_row_select(r, f))
        row_frame.bind("<Enter>", lambda e=None, f=row_frame, r=row_index: f.configure(fg_color="#f1f5f9") if self._selected_row_index != r else None)
        row_frame.bind("<Leave>", lambda e=None, f=row_frame, r=row_index, bg=base_bg: f.configure(fg_color=bg) if self._selected_row_index != r else None)
        
        self._widgets.append((row_frame, row_widgets))
        
    def refresh_view(self):
        for frame, _ in self._widgets:
            frame.destroy()
        for child in self.scrollable_frame.winfo_children():
            child.destroy()
        self._widgets.clear()

        cols_key = tuple(self.visible_columns)
        if getattr(self, "_last_cols_key", None) != cols_key:
            for w in self._heading_widgets:
                w.destroy()
            self._heading_widgets.clear()
            self._create_headings()
            self._last_cols_key = cols_key

        for i, values in enumerate(self._data):
            self._draw_row(i, values)
        self._selected_row_index = -1

    def _on_row_select(self, row_index, frame):
        if self._selected_row_index != -1 and self._selected_row_index < len(self._widgets):
            prev_bg = "#ffffff" if self._selected_row_index % 2 == 0 else "#f8fafc"
            self._widgets[self._selected_row_index][0].configure(fg_color=prev_bg)
            
        self._selected_row_index = row_index
        frame.configure(fg_color=Theme.ROW_SELECTED)

    def _clear_selection(self, event=None):
        # Optional: clear selection if clicking outside
        pass

    def selection(self):
        return [self._selected_row_index] if self._selected_row_index != -1 else []

    def delete(self, index):
        if 0 <= index < len(self._data):
            del self._data[index]
            self.refresh_view()

    def item(self, item_id, option):
        if option == "values" and 0 <= item_id < len(self._data):
            return self._data[item_id]
        return None

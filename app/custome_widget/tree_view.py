import customtkinter as ctk
from PIL import Image
import os

class CTKTreeview(ctk.CTkScrollableFrame):
    def __init__(self, master, columns, show="headings", column_widths=None, action_callback=None, **kwargs):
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

        # Default action colors
        self.action_styles = {
            "view": {"color": "#3b82f6", "bg": "#eff6ff", "hover": "#dbeafe", "icon_path": "icons/view_icon.png"},
            "edit": {"color": "#f59e0b", "bg": "#fffbeb", "hover": "#fef3c7", "icon_path": "icons/edit_icon.png"},
            "delete": {"color": "#ef4444", "bg": "#fef2f2", "hover": "#fee2e2"},
            "default": {"color": "#64748b", "bg": "#f8fafc", "hover": "#f1f5f9"}
        }
        
        self._load_icons()

        self.setup_grid()
        self.refresh_view()
        self.bind_all("<Button-1>", self._clear_selection, add="+")

    def _load_icons(self):
        self.icons = {}
        for key, style in self.action_styles.items():
            path = style.get("icon_path")
            if path and os.path.exists(path):
                try:
                    img = Image.open(path)
                    self.icons[key] = ctk.CTkImage(light_image=img, dark_image=img, size=(16, 16))
                except:
                    pass

    def setup_grid(self):
        for i in range(len(self.all_columns) + 1):
            self.grid_columnconfigure(i, weight=0, minsize=0)
            
        for i, col_name in enumerate(self.visible_columns):
            width = self.column_widths.get(col_name)
            if width:
                self.grid_columnconfigure(i, weight=0, minsize=width)
            else:
                self.grid_columnconfigure(i, weight=1)

    def set_visible_columns(self, visible_cols):
        self.visible_columns = [c for c in self.all_columns if c in visible_cols]
        self.refresh_view()

    def _create_headings(self):
        for i, col_text in enumerate(self.visible_columns):
            heading_label = ctk.CTkLabel(
                self, 
                text=col_text.replace("_", " ").upper(), 
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#64748b"
            )
            width = self.column_widths.get(col_text)
            if width: heading_label.configure(width=width)
            heading_label.grid(row=0, column=i, sticky="ew", padx=5, pady=(10, 5))
            self._heading_widgets.append(heading_label)
            
            separator = ctk.CTkFrame(self, height=1, fg_color="#e2e8f0")
            separator.grid(row=1, column=i, sticky="ew")
            self._heading_widgets.append(separator)

    def insert(self, parent, index, values):
        self._data.append(list(values))

    def _draw_row(self, row_index, full_values):
        row_widgets = []
        bg_color = self._get_row_color(row_index)

        for col_name in self.visible_columns:
            try:
                full_index = self.all_columns.index(col_name)
                col_display_idx = self.visible_columns.index(col_name)
                
                if full_index < len(full_values):
                    val = full_values[full_index]
                    
                    if col_name == "actions" and isinstance(val, list):
                        actions_frame = ctk.CTkFrame(self, fg_color=bg_color, corner_radius=0)
                        actions_frame.grid(row=row_index + 2, column=col_display_idx, sticky="nsew", padx=1, pady=1)
                        
                        for action_icon, action_key in val:
                            style = self.action_styles.get(action_key, self.action_styles["default"])
                            icon_img = self.icons.get(action_key)
                            
                            btn_text = "" if icon_img else action_icon
                            
                            btn = ctk.CTkButton(
                                actions_frame, 
                                text=btn_text,
                                image=icon_img,
                                width=32, 
                                height=32,
                                corner_radius=6,
                                fg_color=style["bg"], 
                                text_color=style["color"], 
                                hover_color=style["hover"],
                                font=ctk.CTkFont(size=16),
                                command=lambda k=action_key, d=full_values: self.action_callback(k, d)
                            )
                            btn.pack(side="left", padx=4, pady=4)
                        row_widgets.append(actions_frame)
                        continue

                    label = ctk.CTkLabel(
                        self, 
                        text=str(val), 
                        wraplength=200, 
                        fg_color=bg_color, 
                        corner_radius=0,
                        font=ctk.CTkFont(size=13),
                        text_color="#1e293b"
                    )
                    width = self.column_widths.get(col_name)
                    if width: label.configure(width=width)
                    label.grid(row=row_index + 2, column=col_display_idx, sticky="nsew", padx=1, pady=1)
                    label.bind("<Button-1>", lambda event, r=row_index: self._on_row_select(r))
                    row_widgets.append(label)
            except: pass
        
        self._widgets.append(row_widgets)
        
    def refresh_view(self):
        for row_widgets in self._widgets:
            for w in row_widgets:
                try: w.destroy()
                except: pass
        self._widgets.clear()
        for w in self._heading_widgets:
            try: w.destroy()
            except: pass
        self._heading_widgets.clear()
        
        self.setup_grid()
        self._create_headings()
        for i, values in enumerate(self._data):
            self._draw_row(i, values)
        self._selected_row_index = -1

    def _on_row_select(self, row_index):
        if self._selected_row_index != -1: self._unhighlight_row(self._selected_row_index)
        self._selected_row_index = row_index
        self._highlight_row(self._selected_row_index)

    def _unhighlight_row(self, row_index):
        if 0 <= row_index < len(self._widgets):
            bg_color = self._get_row_color(row_index)
            for widget in self._widgets[row_index]:
                try: widget.configure(fg_color=bg_color)
                except: pass

    def _highlight_row(self, row_index):
        if 0 <= row_index < len(self._widgets):
            for widget in self._widgets[row_index]:
                try: widget.configure(fg_color="#f1f5f9")
                except: pass

    def _clear_selection(self, event=None):
        if self._selected_row_index != -1:
            try:
                if hasattr(event, "widget") and "label" not in str(event.widget).lower():
                    self._unhighlight_row(self._selected_row_index)
                    self._selected_row_index = -1
            except: pass

    def _get_row_color(self, row_index):
        return "#ffffff" if row_index % 2 == 0 else "#fbfcfd"

    def selection(self):
        return [self._selected_row_index] if self._selected_row_index != -1 else []

    def item(self, item_id, option):
        if option == "values" and 0 <= item_id < len(self._data):
            return self._data[item_id]
        return None

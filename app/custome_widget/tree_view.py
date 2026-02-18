import customtkinter as ctk

class CTKTreeview(ctk.CTkScrollableFrame):
    def __init__(self, master, columns, show="headings", column_widths=None, **kwargs):
        super().__init__(master, **kwargs)
        self.all_columns = list(columns)
        self.visible_columns = list(columns)
        self.show = show
        self._data = [] 
        self._widgets = [] 
        self._heading_widgets = [] 
        self._selected_row_index = -1
        self.column_widths = column_widths if column_widths is not None else {}

        self.setup_grid()
        self.refresh_view()
        self.bind_all("<Button-1>", self._clear_selection, add="+")

    def setup_grid(self):
        # Reset weights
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
            heading_label = ctk.CTkLabel(self, text=col_text.replace("_", " ").capitalize(), font=ctk.CTkFont(weight="bold"))
            width = self.column_widths.get(col_text)
            if width:
                heading_label.configure(width=width)
            heading_label.grid(row=0, column=i, sticky="ew", padx=5, pady=5)
            self._heading_widgets.append(heading_label)
            
            separator = ctk.CTkFrame(self, height=1, fg_color="gray")
            separator.grid(row=1, column=i, sticky="ew")
            self._heading_widgets.append(separator)

    def insert(self, parent, index, values):
        # values should be a list/tuple matching self.all_columns
        self._data.append(list(values))

    def _draw_row(self, row_index, full_values):
        row_widgets = []
        bg_color = self._get_row_color(row_index)

        visible_values = []
        for col_name in self.visible_columns:
            try:
                # Find index of column in all_columns
                full_index = self.all_columns.index(col_name)
                # Safeguard against short full_values lists
                if full_index < len(full_values):
                    visible_values.append(full_values[full_index])
                else:
                    visible_values.append("")
            except (ValueError, IndexError):
                visible_values.append("")

        for col_index, value in enumerate(visible_values):
            label = ctk.CTkLabel(self, text=str(value), wraplength=150, fg_color=bg_color, corner_radius=0)
            col_name = self.visible_columns[col_index]
            width = self.column_widths.get(col_name)
            if width:
                label.configure(width=width)
            
            label.grid(row=row_index + 2, column=col_index, sticky="nsew", padx=1, pady=1)
            label.bind("<Button-1>", lambda event, r=row_index: self._on_row_select(r))
            row_widgets.append(label)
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
        if self._selected_row_index != -1:
            self._unhighlight_row(self._selected_row_index)
        self._selected_row_index = row_index
        self._highlight_row(self._selected_row_index)

    def _unhighlight_row(self, row_index):
        if 0 <= row_index < len(self._widgets):
            bg_color = self._get_row_color(row_index)
            for widget in self._widgets[row_index]:
                widget.configure(fg_color=bg_color)

    def _highlight_row(self, row_index):
        if 0 <= row_index < len(self._widgets):
            for widget in self._widgets[row_index]:
                widget.configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"])

    def _clear_selection(self, event=None):
        if self._selected_row_index != -1:
            try:
                if hasattr(event, "widget") and "label" not in str(event.widget).lower():
                    self._unhighlight_row(self._selected_row_index)
                    self._selected_row_index = -1
            except: pass

    def _get_row_color(self, row_index):
        return "#ffffff" if row_index % 2 == 0 else "#f9fafb"

    def selection(self):
        return [self._selected_row_index] if self._selected_row_index != -1 else []

    def item(self, item_id, option):
        if option == "values" and 0 <= item_id < len(self._data):
            return self._data[item_id]
        return None

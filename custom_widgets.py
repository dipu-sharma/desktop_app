import customtkinter as ctk
import sqlite3 # Required for sqlite3.Error, which might be raised by fetch_all

class CTKTreeview(ctk.CTkScrollableFrame):
    def __init__(self, master, columns, show="headings", column_widths=None, **kwargs):
        super().__init__(master, **kwargs)
        self.columns = columns
        self.show = show
        self._data = []
        self._widgets = []
        self._selected_row_index = -1
        self.column_widths = column_widths if column_widths is not None else {}

        # Configure grid for columns based on provided widths
        for i, col_name in enumerate(self.columns):
            width = self.column_widths.get(col_name)
            if width:
                self.grid_columnconfigure(i, weight=0, minsize=width)
            else:
                self.grid_columnconfigure(i, weight=1) # Let it expand if no specific width

        self._create_headings()
        self.bind_all("<Button-1>", self._clear_selection, add="+")

    def _create_headings(self):
        for i, col_text in enumerate(self.columns):
            heading_label = ctk.CTkLabel(self, text=col_text.capitalize(), font=ctk.CTkFont(weight="bold"))
            width = self.column_widths.get(self.columns[i])
            if width:
                heading_label.configure(width=width)
            heading_label.grid(row=0, column=i, sticky="ew", padx=5, pady=5)
            
            # Add a separator below headings
            separator = ctk.CTkFrame(self, height=1, fg_color="gray")
            separator.grid(row=1, column=i, sticky="ew")

    def insert(self, parent, index, values):
        # 'parent' and 'index' are ignored for simplicity, always append
        self._data.append(values)
        self._draw_row(len(self._data) - 1, values)

    def _draw_row(self, row_index, values):
        row_widgets = []
        bg_color = self._get_row_color(row_index)

        for col_index, value in enumerate(values):
            label = ctk.CTkLabel(self, text=str(value), wraplength=150, fg_color=bg_color, corner_radius=0)
            
            width = self.column_widths.get(self.columns[col_index])
            if width:
                label.configure(width=width)
            
            label.grid(row=row_index + 2, column=col_index, sticky="nsew", padx=1, pady=1) # +2 for headings and separator
            label.bind("<Button-1>", lambda event, r=row_index: self._on_row_select(r))
            row_widgets.append(label)
        self._widgets.append(row_widgets)
        
    def get_children(self):
        return range(len(self._data))

    def delete(self, item_id):
        # item_id is the row index in this simplified implementation
        if 0 <= item_id < len(self._data):
            # Remove from data
            del self._data[item_id]
            # Destroy widgets for the row
            for widget in self._widgets[item_id]:
                widget.destroy()
            del self._widgets[item_id]
            # Redraw all rows to update indices and colors
            self.after(10, self.refresh_view) # Delay refresh to prevent issues during deletion

    def refresh_view(self):
        # Clear existing widgets except headings
        for row_widgets in self._widgets:
            for widget in row_widgets:
                widget.destroy()
        self._widgets.clear()
        
        # Redraw all data
        for i, values in enumerate(self._data):
            self._draw_row(i, values)
        self._selected_row_index = -1 # Clear selection after refresh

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
                widget.configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"]) # Use a highlight color

    def _clear_selection(self, event=None):
        # Check if the click was outside of any row
        if event and not self.winfo_containing(event.x_root, event.y_root) == self:
            return
            
        if self._selected_row_index != -1:
            self._unhighlight_row(self._selected_row_index)
            self._selected_row_index = -1

    def _get_row_color(self, row_index):
        # Alternating row colors for better readability
        return ctk.ThemeManager.theme["CTkFrame"]["fg_color"] if row_index % 2 == 0 else ctk.ThemeManager.theme["CTkSegmentedButton"]["fg_color"] # Example colors

    def selection(self):
        if self._selected_row_index != -1:
            return [self._selected_row_index]
        return []

    def item(self, item_id, option):
        if option == "values" and 0 <= item_id < len(self._data):
            return self._data[item_id]
        return None
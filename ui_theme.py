import os
import customtkinter as ctk

class Theme:
    # Modern Color Palette (Tailwind-inspired)
    SIDEBAR_BG = "#0f172a"      # Slate 900
    SIDEBAR_HOVER = "#1e293b"   # Slate 800
    SIDEBAR_ACTIVE = "#2563eb"  # Blue 600
    
    BG_MAIN = "#f1f5f9"         # Slate 100
    BG_CARD = "#ffffff"         # White
    BG_HEADER = "#ffffff"       # White
    INPUT_BG = "#f8fafc"        # Slate 50
    
    TEXT_MAIN = "#0f172a"       # Slate 900
    TEXT_MUTED = "#64748b"      # Slate 500
    TEXT_WHITE = "#ffffff"
    
    ACCENT = "#3b82f6"          # Blue 500
    ACCENT_HOVER = "#2563eb"    # Blue 600
    ACCENT_LIGHT = "#eff6ff"    # Blue 50
    SUCCESS = "#10b981"         # Emerald 500
    SUCCESS_HOVER = "#059669"   # Emerald 600
    SUCCESS_LIGHT = "#ecfdf5"   # Emerald 50
    DANGER = "#ef4444"          # Red 500
    DANGER_HOVER = "#dc2626"    # Red 600
    DANGER_LIGHT = "#fef2f2"    # Red 50
    WARNING = "#f59e0b"         # Amber 500
    WARNING_LIGHT = "#fffbeb"   # Amber 50
    
    BORDER = "#e2e8f0"          # Slate 200
    ROW_HOVER = "#f8fafc"
    ROW_SELECTED = "#eff6ff"

    @staticmethod
    def apply_style(root):
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        
    @staticmethod
    def get_font(size=13, weight="normal"):
        font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        return ctk.CTkFont(family=font_family, size=size, weight=weight)

def set_theme(root):
    Theme.apply_style(root)

import customtkinter as ctk

class Theme:
    # Modern Color Palette (Tailwind-inspired)
    SIDEBAR_BG = "#0f172a"      # Slate 900
    SIDEBAR_HOVER = "#1e293b"   # Slate 800
    SIDEBAR_ACTIVE = "#334155"  # Slate 700
    
    BG_MAIN = "#f1f5f9"         # Slate 100
    BG_CARD = "#ffffff"         # White
    BG_HEADER = "#ffffff"       # White
    
    TEXT_MAIN = "#1e293b"       # Slate 800
    TEXT_MUTED = "#64748b"      # Slate 500
    TEXT_WHITE = "#ffffff"
    
    ACCENT = "#3b82f6"          # Blue 500
    SUCCESS = "#10b981"         # Emerald 500
    DANGER = "#ef4444"          # Red 500
    WARNING = "#f59e0b"         # Amber 500
    
    BORDER = "#e2e8f0"          # Slate 200

    @staticmethod
    def apply_style(root):
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        
    @staticmethod
    def get_font(size=13, weight="normal"):
        return ctk.CTkFont(family="Inter, Helvetica, Arial", size=size, weight=weight)

def set_theme(root):
    Theme.apply_style(root)

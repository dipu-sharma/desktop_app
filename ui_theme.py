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
        base_dir = os.path.dirname(os.path.abspath(__file__))
        theme_path = os.path.join(base_dir, "ui_theme.json")
        if os.path.exists(theme_path):
            ctk.set_default_color_theme(theme_path)
        else:
            ctk.set_default_color_theme("blue")
        
    @staticmethod
    def get_font(size=13, weight="normal"):
        font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        return ctk.CTkFont(family=font_family, size=size, weight=weight)

    @classmethod
    def checkbox_kwargs(cls, **overrides):
        """Return consistent, modern rounded checkbox styling kwargs."""
        base = {
            "checkbox_width": 20,
            "checkbox_height": 20,
            "corner_radius": 6,
            "border_width": 2,
            "border_color": "#cbd5e1",
            "fg_color": cls.ACCENT,
            "hover_color": cls.ACCENT_HOVER,
            "checkmark_color": "#ffffff",
            "text_color": cls.TEXT_MAIN,
            "font": cls.get_font(size=12, weight="bold"),
        }
        base.update(overrides)
        return base

    @classmethod
    def styled_checkbox(cls, master, text="", **overrides):
        """Create a CTkCheckBox with modern, attractive default styling."""
        return ctk.CTkCheckBox(master, text=text, **cls.checkbox_kwargs(**overrides))

    @staticmethod
    def make_icon_image(kind: str, color: str = "#0f172a", size: int = 16):
        """Render a crisp anti-aliased vector-style CTkImage icon using Pillow."""
        try:
            from PIL import Image, ImageDraw
        except Exception:
            return None

        scale = 4
        s = size * scale
        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        w = max(2, int(round(1.8 * scale)))

        if kind == "view":
            # Eye outline + pupil
            d.arc([s * 0.10, s * 0.24, s * 0.90, s * 0.76], 0, 360, fill=color, width=w)
            d.ellipse([s * 0.37, s * 0.37, s * 0.63, s * 0.63], fill=color)
        elif kind == "edit":
            # Pencil diagonal
            d.line([(s * 0.22, s * 0.78), (s * 0.74, s * 0.26)], fill=color, width=w + scale)
            d.polygon([(s * 0.16, s * 0.84), (s * 0.20, s * 0.66), (s * 0.34, s * 0.80)], fill=color)
            d.line([(s * 0.68, s * 0.20), (s * 0.80, s * 0.32)], fill=color, width=w)
        elif kind == "delete":
            # Trash bin
            d.line([(s * 0.18, s * 0.28), (s * 0.82, s * 0.28)], fill=color, width=w)
            d.rounded_rectangle([s * 0.38, s * 0.15, s * 0.62, s * 0.28], radius=2 * scale, outline=color, width=w)
            d.rounded_rectangle([s * 0.26, s * 0.28, s * 0.74, s * 0.84], radius=3 * scale, outline=color, width=w)
            d.line([(s * 0.42, s * 0.42), (s * 0.42, s * 0.72)], fill=color, width=w)
            d.line([(s * 0.58, s * 0.42), (s * 0.58, s * 0.72)], fill=color, width=w)
        elif kind == "print":
            d.rectangle([s * 0.28, s * 0.16, s * 0.72, s * 0.36], outline=color, width=w)
            d.rounded_rectangle([s * 0.14, s * 0.34, s * 0.86, s * 0.68], radius=3 * scale, outline=color, width=w)
            d.rectangle([s * 0.28, s * 0.56, s * 0.72, s * 0.84], fill="#ffffff", outline=color, width=w)
        else:
            return None

        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
        img = img.resize((size, size), resample)
        return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))

def set_theme(root):
    Theme.apply_style(root)

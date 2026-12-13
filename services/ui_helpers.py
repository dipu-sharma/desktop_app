import os
import sys
import tkinter as tk
from CTkMessagebox import CTkMessagebox


def format_currency(v: float) -> str:
    try:
        return f"₹{float(v):,.2f}"
    except Exception:
        return str(v)


def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def center_toplevel_window(window, width, height):
    """Center a Tkinter Toplevel window on the screen and ensure it stays above its parent."""
    if not isinstance(window, (tk.Tk, tk.Toplevel)):
        return
    window.update_idletasks()
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()
    x = int((screen_w / 2) - (width / 2))
    y = int((screen_h / 2) - (height / 2))
    window.geometry(f"{width}x{height}+{x}+{y}")

    def _bring_to_front():
        if not window.winfo_exists():
            return
        try:
            if window.master is not None:
                parent = window.master.winfo_toplevel()
                if parent is not window and parent.winfo_exists() and parent.state() != "withdrawn":
                    window.transient(parent)
        except Exception:
            pass
        window.deiconify()
        window.lift()
        window.attributes("-topmost", True)
        window.focus_force()
        window.after(200, lambda: window.winfo_exists() and window.attributes("-topmost", False))

    window.after(10, _bring_to_front)


def _resolve_top_master(master):
    if master is None:
        return None
    try:
        candidate = master.winfo_toplevel()
        if candidate.winfo_exists() and candidate.state() != "withdrawn":
            return candidate
    except Exception:
        pass
    return None


def show_centered_messagebox(title, message, icon="info", master=None, option_1="OK", **kwargs):
    """Display a CTkMessagebox centered on its parent window (or screen) and above MainWindow."""
    top_master = _resolve_top_master(master)
    msg = CTkMessagebox(master=top_master, title=title, message=message, icon=icon, option_1=option_1, **kwargs)
    try:
        msg.update_idletasks()
        w = max(msg.winfo_width(), msg.winfo_reqwidth(), 380)
        h = max(msg.winfo_height(), msg.winfo_reqheight(), 180)
        if top_master is not None:
            x = top_master.winfo_rootx() + (top_master.winfo_width() - w) // 2
            y = top_master.winfo_rooty() + (top_master.winfo_height() - h) // 2
        else:
            x = (msg.winfo_screenwidth() - w) // 2
            y = (msg.winfo_screenheight() - h) // 2
        msg.geometry(f"+{max(0, x)}+{max(0, y)}")
        msg.lift()
        msg.attributes("-topmost", True)
        msg.focus_force()
    except Exception:
        pass
    return msg


def show_auto_closing_messagebox(title, message, timeout=2000, master=None):
    """Display a CTkMessagebox centered on screen/parent, above MainWindow, and auto-close after timeout ms."""
    msg = show_centered_messagebox(title=title, message=message, icon="check", master=master, option_1="OK")
    msg.after(timeout, lambda: msg.winfo_exists() and msg.destroy())

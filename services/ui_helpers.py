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


def show_auto_closing_messagebox(title, message, timeout=2000, master=None):
    """Display a CTkMessagebox that automatically closes after timeout ms."""
    msg = CTkMessagebox(master=master, title=title, message=message, icon="check", option_1="OK")
    if master:
        master.after(timeout, msg.destroy)
    else:
        msg.after(timeout, msg.destroy)

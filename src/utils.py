import os
import random
import tkinter as tk
import ctypes

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False

def try_load_image(path):
    """Loads an image for the app list icons."""
    if not path: return None
    path = path.strip().strip('"').split(",")[0]
    if not os.path.exists(path): return None
    try:
        return tk.PhotoImage(file=path)
    except:
        return None

def run_vibration_party(widget):
    """Handles the window jitter animation."""
    orig_x = widget.winfo_x()
    orig_y = widget.winfo_y()
    
    def vibrate(frames_left):
        if frames_left <= 0:
            widget.geometry(f"+{orig_x}+{orig_y}")
            return
        dx = random.randint(-15, 15)
        dy = random.randint(-15, 15)
        widget.geometry(f"+{orig_x + dx}+{orig_y + dy}")
        widget.after(20, lambda: vibrate(frames_left - 1))
    
    vibrate(60)
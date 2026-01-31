import sys
import os
import ctypes  # required for admin prompt

# Fix imports for both Python run and PyInstaller exe
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
    sys.path.insert(0, os.path.join(BASE_DIR, "src"))

else:
    # Normal Python run
    PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    sys.path.insert(0, PROJECT_ROOT)

# Import GUI and utility
try:
    from src.gui_components import BlockerGUI
    from src.utils import is_admin
    from src import constants
except ImportError as e:
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Import Error", f"Failed to import modules:\n{e}")
    sys.exit(1)


def run_as_admin():
    """Restart the script with admin privileges"""
    if sys.version_info >= (3, 5):
        params = f'"{__file__}"'
        # Run with admin rights
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
    sys.exit()  # Exit non-admin instance


if __name__ == "__main__":
    if not is_admin():
        run_as_admin()  # Prompt UAC for admin
    else:
        # Already admin, run the GUI
        # Hide console window on Windows
        if os.name == 'nt':
            ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
        app = BlockerGUI()
        app.mainloop()

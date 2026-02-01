import sys
import os
import ctypes

# =============================================================================
# ENVIRONMENT & PATH CONFIGURATION
# =============================================================================

# Determine the base directory for resource discovery
if getattr(sys, "frozen", False):
    # Running as a compiled PyInstaller EXE
    BASE_DIR = sys._MEIPASS
else:
    # Running as a standard Python script
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Inject the base directory into sys.path to resolve internal 'src' imports
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# =============================================================================
# PROJECT IMPORTS
# =============================================================================

try:
    from src.gui_components import BlockerGUI
    from src.utils import is_admin
    from src import constants
except ImportError as e:
    # Handle missing project files or incorrect folder structure
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Import Error", f"Critical: Project structure mismatch.\n{e}")
    sys.exit(1)

# =============================================================================
# SYSTEM OPERATIONS
# =============================================================================

def run_as_admin():
    """
    Restarts the current process with elevated Windows Administrator privileges.
    Required for modifying Windows Firewall rules.
    """
    if getattr(sys, 'frozen', False):
        params = ""
        executable = sys.executable
    else:
        params = f'"{os.path.abspath(__file__)}"'
        executable = sys.executable

    # Trigger the Windows UAC prompt
    ctypes.windll.shell32.ShellExecuteW(None, "runas", executable, params, None, 1)
    sys.exit()

# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    # Check for Admin rights before launching the GUI
    if not is_admin():
        run_as_admin()
    else:
        # Hide the background console window for a seamless GUI experience
        if os.name == 'nt':
            ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
        
        # Initialize and start the application
        app = BlockerGUI()
        app.mainloop()
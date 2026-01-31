import os
import sys
import threading
import time
import random
import webbrowser
import ctypes
import tkinter as tk
from tkinter import filedialog, messagebox, font as tkfont
import customtkinter as ctk
from src.firewall_logic import scan_folder, block_exes, unblock_exes, load_data, save_data, delete_entry
from src import constants

# ---------------------------
# Config & Global Variables
# ---------------------------
GITHUB_URL = "https://github.com/shaswatacharya/SafeWall_GUI_Internet_Blocker"
FONT_FILENAME = "Clash.otf"

# ---------------------------
# PyInstaller-friendly paths
# ---------------------------
# This block ensures the app finds assets whether running as a script or a compiled .exe
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

APP_ICON_PATH = os.path.join(BASE_DIR, "assets", "icon.ico")
FALLBACK_ICON_PATH = os.path.join(BASE_DIR, "assets", "default_icon.png")
FONT_PATH = os.path.join(BASE_DIR, "fonts", FONT_FILENAME)

# ---------------------------
# Theme Configuration
# ---------------------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ---------------------------
# Helper Functions
# ---------------------------

def truncate_path(path, max_len=40):
    """Shortens long file paths for display in the UI."""
    if len(path) <= max_len:
        return path
    return "..." + path[-max_len:]

def try_load_font(font_path):
    if not os.path.exists(font_path):
        return "Segoe UI"
    try:
        # Register font with Windows GDI
        FR_PRIVATE = 0x10
        ctypes.windll.gdi32.AddFontResourceExW(font_path, FR_PRIVATE, 0)
        # Return the filename as the family name (standard for Clash.otf)
        return os.path.splitext(os.path.basename(font_path))[0]
    except Exception:
        return "Segoe UI"
        
CUSTOM_FONT_FAMILY = try_load_font(FONT_PATH)

def get_installed_apps():
    """Scans Windows Registry to find installed software and their paths."""
    import winreg
    apps = []
    keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    seen = set()
    for hive, key_path in keys:
        try:
            with winreg.OpenKey(hive, key_path) as root:
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(root, i)
                    except OSError:
                        break
                    i += 1
                    try:
                        with winreg.OpenKey(root, subkey_name) as sub:
                            try:
                                name = winreg.QueryValueEx(sub, "DisplayName")[0]
                            except Exception:
                                continue
                            if not name or name in seen:
                                continue
                            seen.add(name)
                            try:
                                loc = winreg.QueryValueEx(sub, "InstallLocation")[0]
                                if not loc.strip(): loc = None
                            except: loc = None
                            try:
                                icon = winreg.QueryValueEx(sub, "DisplayIcon")[0]
                                if isinstance(icon, str): icon = icon.strip()
                                else: icon = None
                            except: icon = None
                            if not loc and not icon:
                                continue
                            apps.append({
                                "name": name,
                                "install_location": loc,
                                "display_icon": icon
                            })
                    except: continue
        except: continue
    apps.sort(key=lambda x: x["name"].lower())
    return apps

def try_load_image(path, size=(32, 32)):
    """Loads an image for the app list icons, handling formatting and missing files."""
    if not path: return None
    path = path.strip().strip('"')
    if "," in path and not path.lower().endswith((".png", ".gif", ".ico")):
        path = path.split(",")[0]
    if not os.path.exists(path): return None
    try:
        return tk.PhotoImage(file=path)
    except:
        return None


# ---------------------------
# MAIN GUI CLASS
# ---------------------------
class BlockerGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        # Window setup
        self.title("Safe Wall - Net_Blocker")
        self.geometry("800x630")
        self.resizable(False, False)
        
        # Load app icon safely
        if os.path.exists(APP_ICON_PATH):
            try:
                self.iconbitmap(APP_ICON_PATH)
            except Exception as e:
                print(f"Failed to load icon: {e}")

        # Data initialization
        self.software_data = load_data()
        self.refresh_lock = threading.Lock()
        self.scan_results = {}
        self._last_scanned = None
        self.processing_path = None
        self.dry_run_var = ctk.BooleanVar(value=False)
        self.installed_apps = None
        self.app_icon_cache = {}

        # Sssshhhhh... its a secret ;)
        self.egg_clicks = 0
        self.party_mode_active = False
        self.egg_timer = None # reset countdown .. 

        # Build UI and load initial status
        self._create_widgets()
        self.refresh_status()

        # Footer copyright label
        footer_label = ctk.CTkLabel(
            self,
            text="© 2026 Shaswat",
            font=ctk.CTkFont(family=CUSTOM_FONT_FAMILY, size=11, weight="normal"),
            text_color="#555555",
            fg_color=None
        )
        footer_label.place(relx=0.5, rely=1.0, anchor="s", y=-5)


    # --- EASTER EGG LOGIC FUNCTIONS (Nested inside __init__) ---
        def reset_egg():
            if not self.party_mode_active:
                self.egg_clicks = 0
                self.egg_timer = None
                footer_label.configure(text="© 2026 Shaswat", text_color="#555555")

        def stop_party():
            self.party_mode_active = False
            self.egg_clicks = 0
            self.egg_timer = None
            footer_label.configure(text="© 2026 Shaswat", text_color="#555555")

        def start_vibration_party():
            orig_x = self.winfo_x()
            orig_y = self.winfo_y()
            
            def vibrate(frames_left):
                if frames_left <= 0:
                    self.geometry(f"+{orig_x}+{orig_y}")
                    self.after(3000, stop_party)
                    return

                dx = random.randint(-15, 15)
                dy = random.randint(-15, 15)
                self.geometry(f"+{orig_x + dx}+{orig_y + dy}")
                self.after(20, lambda: vibrate(frames_left - 1))

            vibrate(60)

        def trigger_egg(event):
            if self.party_mode_active: 
                return 
            
            if self.egg_timer:
                self.after_cancel(self.egg_timer)
                self.egg_timer = None
            
            self.egg_clicks += 1
            
            if self.egg_clicks < 10:
                colors = ["#fbbf24", "#fbbf24", "#f59e0b", "#f59e0b", "#ea580c", "#ea580c", "#dc2626", "#dc2626", "#ff4444"]
                current_color = colors[self.egg_clicks - 1]
                footer_label.configure(text=f"COMBO X{self.egg_clicks} 🔥", text_color=current_color)
                self.egg_timer = self.after(2000, reset_egg)
            else:
                self.party_mode_active = True
                footer_label.configure(text="HURRAY!! 🎉", text_color="#00ff00")
                start_vibration_party()

        # --- BINDINGS ---
        footer_label.bind("<Button-1>", trigger_egg)
        self.add_tooltip(footer_label, "Tap to See Magic ;)")

    # --- UI Animations ---
    def smooth_progress(self, target_fraction, duration=0.18):
        """Animates the progress bar smoothly rather than jumping instantly."""
        try: current = self.progress.get()
        except: current = 0.0
        steps = max(int(duration * 50), 1)
        delta = (target_fraction - current) / steps
        delay = int((duration / steps) * 1000)

        def step(i=0, cur=current):
            if i >= steps:
                self.progress.set(target_fraction)
                return
            cur += delta
            self.progress.set(cur)
            self.after(delay, lambda: step(i + 1, cur))
        step()

    # --- Widget Construction ---
    def _create_widgets(self):
        # Header Frame
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", pady=(12, 6), padx=12)
        header_frame.columnconfigure(0, weight=1)
        header_frame.columnconfigure(1, weight=0)
        header_frame.columnconfigure(2, weight=0)

        self.title_label = ctk.CTkLabel(header_frame, text="Software Internet Blocker",
                                        font=(CUSTOM_FONT_FAMILY, 24))
        self.title_label.grid(row=0, column=0, sticky="ew")

        # Help Button (?)
        help_btn = ctk.CTkButton(header_frame, text="?", width=32, height=32,
                                 corner_radius=16,
                                 font=(CUSTOM_FONT_FAMILY, 16, "bold"),
                                 fg_color="#2d2d2d", hover_color="#505050",
                                 command=lambda: webbrowser.open(GITHUB_URL))
        help_btn.grid(row=0, column=2, padx=(0, 4))

        self.add_tooltip(help_btn, "Open Documentation & GitHub Repository")

        def on_enter(e): help_btn.configure(fg_color="#404040")
        def on_leave(e): help_btn.configure(fg_color="#2d2d2d")
        help_btn.bind("<Enter>", on_enter)
        help_btn.bind("<Leave>", on_leave)

        # Main Control frame (Buttons and Dry Run)
        control_frame = ctk.CTkFrame(self)
        control_frame.pack(fill="x", pady=8, padx=20)

        left_group = ctk.CTkFrame(control_frame, fg_color="transparent")
        left_group.pack(side="left", anchor="w")

        self.select_folder_btn = ctk.CTkButton(left_group, text="Select Folder",
                                               fg_color="#1f6aa5", hover_color="#3679d6",
                                               font=(CUSTOM_FONT_FAMILY, 13),
                                               command=self._on_select_folder)
        self.select_folder_btn.pack(side="left", padx=(0, 0), pady=6)
        
        # Tooltip for Folder Selection
        self.add_tooltip(self.select_folder_btn, "Open a folder picker to find executable files.")

        self.select_arrow_btn = ctk.CTkButton(left_group, text="▾", width=32, height=32,
                                              fg_color="#1f6aa5", hover_color="#3679d6",
                                              font=(CUSTOM_FONT_FAMILY, 13, "bold"),
                                              command=self._on_arrow_clicked)
        self.select_arrow_btn.pack(side="left", padx=(2, 8), pady=6)

        # Tooltip for Installed Apps Arrow
        self.add_tooltip(self.select_arrow_btn, "Choose from a list of apps already installed on your PC.")
        
        

        # Action: Block button
        self.block_btn = ctk.CTkButton(left_group, text="Block Selected",
                                       fg_color="#b22222", hover_color="#a22222",
                                       font=(CUSTOM_FONT_FAMILY, 13),
                                       command=self._on_block_button)
        self.block_btn.pack(side="left", padx=(6, 0), pady=6)
        self.block_btn.configure(state="disabled")
        self.add_tooltip(self.block_btn, "Blocks all detected files. Only active after a scan.")

        self.dry_check = ctk.CTkCheckBox(control_frame, text="Dry Run Mode",
                                         variable=self.dry_run_var,
                                         font=(CUSTOM_FONT_FAMILY, 14))
        self.dry_check.pack(side="right", padx=6, pady=6)

        # Status and Progress area
        self.status_label = ctk.CTkLabel(self, text="", font=(CUSTOM_FONT_FAMILY, 14))
        self.status_label.pack(pady=(6, 4))

        self.progress = ctk.CTkProgressBar(self, width=650, height=22)
        self.progress.set(0)
        self.progress.pack(pady=(0, 8))

        self.block_msg = ctk.CTkLabel(self, text="", font=(CUSTOM_FONT_FAMILY, 16, "bold"))
        self.block_msg.pack(pady=(0, 10))

        # --- Recents Section Header ---
        recents_frame = ctk.CTkFrame(self, fg_color="transparent")
        recents_frame.pack(fill="x", padx=20, pady=(10, 0))

        recents_label = ctk.CTkLabel(
            recents_frame,
            text="Recents:",
            font=(CUSTOM_FONT_FAMILY, 16, "bold")
        )
        recents_label.pack(side="left")

        # Container for Clear All and Refresh buttons
        self.refresh_container = ctk.CTkFrame(recents_frame, fg_color="transparent")
        self.refresh_container.pack(side="right", padx=4, pady=0)

        # 1. Clear All Button
        self.clear_all_btn = ctk.CTkButton(
            self.refresh_container,
            text="Clear All",
            width=70,
            height=24,
            corner_radius=10,
            font=(CUSTOM_FONT_FAMILY, 11, "bold"),
            fg_color="transparent",
            text_color="#ff4444",
            hover_color="#331111",
            command=self._on_clear_all_clicked
        )
        self.clear_all_btn.pack(side="left", padx=5)
        self.add_tooltip(self.clear_all_btn, "Danger: This will unblock everything and clear your history.")

        # 2. Optimized Refresh Button
        # 2. Bold, Solid Refresh Button
        self.refresh_btn = ctk.CTkButton(
            self.refresh_container,
            text="RE-SYNC",            # Using text + icon for a "pro" look
            width=85,
            height=28,
            corner_radius=6,          # Sharper corners for a technical feel
            font=(CUSTOM_FONT_FAMILY, 11, "bold"),
            fg_color="#1f2937",       # Dark slate background
            text_color="#60a5fa",     # Electric blue text
            hover_color="#374151",    # Slightly lighter on hover
            border_width=1,
            border_color="#3b82f6",   # Subtle blue border
            command=self._animate_refresh
        )
        self.add_tooltip(self.refresh_btn, "Syncs firewall rules with your current file list.")
        # Enhanced Hover bindings
        def on_refresh_enter(e): 
            # Make it a brighter/glowing blue on hover
            self.refresh_btn.configure(text_color="#93c5fd") 
            
        def on_refresh_leave(e): 
            # Return to the ORIGINAL electric blue (NOT dim gray)
            self.refresh_btn.configure(text_color="#60a5fa") 
            
        self.refresh_btn.bind("<Enter>", on_refresh_enter)
        self.refresh_btn.bind("<Leave>", on_refresh_leave)

        # Scrollable list
        self.list_frame = ctk.CTkScrollableFrame(self, width=760, height=340) # Slightly reduced height for search bar
        self.list_frame.pack(padx=20, pady=(0, 10))

    # --- Event Handlers ---
    def on_o_button_click(self):
        """Placeholder for custom functionality."""
        messagebox.showinfo("Info", "This is the new 'O' button action!")

    def _on_select_folder(self):
        """Opens directory picker and starts folder scan thread."""
        folder = filedialog.askdirectory()
        if not folder: return
        self.block_btn.configure(state="disabled")
        self.progress.set(0)
        self.block_msg.configure(text="")
        self.processing_path = folder
        self.status_label.configure(text="Scanning folder...")
        threading.Thread(target=self._scan_folder_worker, args=(folder,), daemon=True).start()

    def _scan_folder_worker(self, folder):
        """Background thread for scanning. Now checks if already blocked."""
        try:
            exe_list = scan_folder(folder)
            
            # Check if this folder is already in our blocked list
            is_already_blocked = folder in self.software_data and \
                                 self.software_data[folder].get("status") in ("Blocked", "Dry Run")

            if not exe_list:
                self.after(0, lambda: (self.status_label.configure(text="No executables found."),
                                       self.block_btn.configure(state="disabled")))
                return

            self.scan_results[folder] = exe_list
            self._last_scanned = folder

            def finalize_ui():
                if is_already_blocked:
                    self.status_label.configure(text="Note: This folder is already blocked.")
                    self.block_btn.configure(state="disabled") # Keep it disabled!
                else:
                    self.status_label.configure(text=f"Scan complete: {len(exe_list)} executables found.")
                    self.block_btn.configure(state="normal")

            self.after(0, finalize_ui)

        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Scan Error", str(e)))

    def add_tooltip(self, widget, text):
        """v2.0 Professional: Attaches unique timers to each widget to prevent ghosting."""
        widget.tooltip_window = None
        widget.tooltip_job = None 

        def show_tip():
            if widget.tooltip_window: return
            
            # Create the tooltip window
            tw = tk.Toplevel(self)
            widget.tooltip_window = tw
            tw.overrideredirect(True)
            tw.attributes("-topmost", True)

            # NEW: Start with 0% opacity (completely invisible)
            tw.attributes("-alpha", 0.0)
            tw.configure(bg="#121212")

            x = widget.winfo_rootx() + (widget.winfo_width() // 2) - 50
            y = widget.winfo_rooty() + widget.winfo_height() + 10
            widget.tooltip_window.geometry(f"+{x}+{y}")

            tk.Label(tw, text=text, bg="#121212", fg="#E0E0E0",
             padx=12, pady=7, font=(CUSTOM_FONT_FAMILY, 10),
             highlightbackground="#3b82f6", highlightthickness=1).pack()


            # Start the fade-in loop
            fade_in(tw)

        def fade_in(window, alpha=0.0):
            """Gently increases the alpha attribute of the window."""
            if window and window.winfo_exists():
                alpha += 0.1  # Increase transparency in steps
                window.attributes("-alpha", alpha)
                if alpha < 1.0:
                    # Repeat after 15-20ms for a 60fps feel
                    self.after(20, lambda: fade_in(window, alpha))

        def on_enter(event):
            widget.tooltip_job = self.after(800, show_tip)

        def on_leave(event):
            if widget.tooltip_job:
                self.after_cancel(widget.tooltip_job)
                widget.tooltip_job = None
            if widget.tooltip_window:
                # Destroy it immediately to stop the fade-in loop
                widget.tooltip_window.destroy()
                widget.tooltip_window = None

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)


    # --- App Selection Popup ---
    def _on_arrow_clicked(self):
        """Standard, stable popup window without the complex hiding logic."""
        popup = ctk.CTkToplevel(self)
        popup.title("Select Installed App")
        
        # Simple, standard geometry
        popup.geometry("500x550")
        popup.resizable(False, False)
        
        # Standard focus handling - no withdraw/deiconify to prevent hangs
        popup.lift()
        popup.focus_force()
        # We use transient so it stays on top of the main window
        popup.transient(self)

        if os.path.exists(APP_ICON_PATH):
            popup.iconbitmap(APP_ICON_PATH)

        # 1. Search Bar Area
        search_frame = ctk.CTkFrame(popup, fg_color="transparent")
        search_frame.pack(fill="x", padx=20, pady=15)

        self.popup_search_var = ctk.StringVar()

        search_entry = ctk.CTkEntry(
            search_frame,
            textvariable=self.popup_search_var,
            placeholder_text="Search apps...",
            height=35,
            corner_radius=10,
            font=(CUSTOM_FONT_FAMILY, 13)
        )
        search_entry.pack(fill="x", expand=True)
        search_entry.focus_set()

        # 2. Scrollable List
        sf = ctk.CTkScrollableFrame(popup, width=460, height=420)
        sf.pack(padx=10, pady=(0, 10), fill="both", expand=True)
        
        # Link search to the frame
        self.popup_search_var.trace_add("write", lambda *args: self.perform_search_popup(sf))

        if self.installed_apps is None:
            self.installed_apps = get_installed_apps()

        fallback_img = None
        if os.path.exists(FALLBACK_ICON_PATH):
            try: fallback_img = tk.PhotoImage(file=FALLBACK_ICON_PATH)
            except: pass

        # 3. Populate app rows
        for app in self.installed_apps:
            name = app.get("name") or "Unknown"
            loc = app.get("install_location")
            icon = app.get("display_icon")

            # Quick validation
            candidate = loc
            if not candidate and icon:
                c = icon.split(",")[0].strip('"')
                if os.path.exists(c): candidate = os.path.dirname(c)
            if not candidate: continue

            row = ctk.CTkFrame(sf, fg_color="transparent")
            row.pack(fill="x", pady=2)

            # Icon
            ic = try_load_image(icon)
            if not ic and fallback_img: ic = fallback_img
            
            if ic:
                lbl_icon = tk.Label(row, image=ic, bg="#2b2b2b")
                lbl_icon.image = ic
                lbl_icon.pack(side="left", padx=8)

            # Name Label
            lbl_name = ctk.CTkLabel(row, text=name, anchor="w", font=(CUSTOM_FONT_FAMILY, 12))
            lbl_name.pack(side="left", fill="x", expand=True)

            # Select Button
            sel_btn = ctk.CTkButton(
                row, text="Select", width=70, height=26,
                font=(CUSTOM_FONT_FAMILY, 11, "bold"),
                command=lambda a=app, p=popup: self._handle_popup_selection(a, p)
            )
            sel_btn.pack(side="right", padx=10)

    def _handle_popup_selection(self, app, popup_window):
        """Safely closes the popup and processes the selection."""
        popup_window.destroy()
        self._on_installed_selected(app)

    def perform_search_popup(self, scrollable_frame):
        """Instant filter logic."""
        query = self.popup_search_var.get().lower().strip()
        
        for child in scrollable_frame.winfo_children():
            try:
                # Find labels in the row frame
                labels = [c for c in child.winfo_children() if isinstance(c, ctk.CTkLabel)]
                if labels:
                    app_name = labels[0].cget("text").lower()
                    if query in app_name:
                        child.pack(fill="x", pady=2)
                    else:
                        child.pack_forget()
            except:
                continue

    # --- Blocking / Unblocking Logic ---
    def _on_block_button(self):
        """Initializes the blocking sequence for the current folder."""
        folder = getattr(self, "_last_scanned", None)
        if not folder or folder not in self.scan_results:
            messagebox.showwarning("Nothing to block", "Please select and scan a folder first.")
            return
        exe_list = self.scan_results[folder]
        current_status = self.software_data.get(folder, {}).get("status", "")
        if current_status in ("Blocked", "Dry Run"):
            messagebox.showinfo("Already Blocked", "This folder is already blocked.")
            return

        # Visual feedback for block button
        def fade_btn(alpha=0.3):
            if alpha > 1: return
            self.block_btn.configure(fg_color=self._fade_color("#b22222", alpha))
            self.after(50, lambda: fade_btn(alpha + 0.1))
        fade_btn()

        self.block_btn.configure(state="disabled", text="Blocking...")
        self.processing_path = folder
        self.block_msg.configure(text="Blocking ...", text_color="#880000")
        threading.Thread(target=self._block_worker, args=(folder, exe_list), daemon=True).start()

    def _fade_color(self, hex_color, alpha):
        """Utility to calculate faded hex colors for animations."""
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r = int(r * alpha + 43*(1-alpha))
        g = int(g * alpha + 43*(1-alpha))
        b = int(b * alpha + 43*(1-alpha))
        return f'#{r:02x}{g:02x}{b:02x}'

    def _block_worker(self, folder, exe_list):
        """Background thread that blocks exes and resets the scan memory."""
        try:
            total = len(exe_list)
            for i, exe in enumerate(exe_list):
                self.after(0, lambda f=exe: self.status_label.configure(
                    text=f"Processing for {os.path.basename(f)}..."
                ))
                block_exes([exe], dry_run=self.dry_run_var.get())
                frac = (i + 1) / total
                self.after(0, lambda f=frac: self.smooth_progress(f))
            
            main_exe = exe_list[0]
            self.software_data[folder] = {
                "main": main_exe, "exes": exe_list,
                "status": "Blocked" if not self.dry_run_var.get() else "Dry Run"
            }
            save_data(self.software_data)

            # --- THE RESET LOGIC ---
            self._last_scanned = None  # Wipes the memory so pop-up doesn't appear
            # -----------------------

            self.after(0, lambda: (
                self.status_label.configure(text=f"Blocking completed for {folder}"),
                self.block_btn.configure(state="disabled", text="Block Selected"), # Lock the button
                self.block_msg.configure(text="Blocked Successfully!", text_color="#ff0000")
            ))
            self.after(0, self.refresh_status)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Block Error", str(e)))
            self.after(0, lambda: self.block_btn.configure(state="normal", text="Block Selected"))

    def process_toggle(self, folder):
        """Toggles the status (Block/Unblock) for a folder in the Recent list."""
        threading.Thread(target=self._process_toggle_worker, args=(folder,), daemon=True).start()

    def _process_toggle_worker(self, folder):
        """Background thread for unblocking or re-blocking existing entries."""
        info = self.software_data.get(folder)
        if not info: return
        exe_list = info.get("exes", [])
        total = len(exe_list)
        old_status = info.get("status")
        self.processing_path = folder

        is_blocked = old_status in ("Blocked", "Dry Run")
        self.after(0, lambda: self.block_msg.configure(
            text="Unblocking ..." if is_blocked else "Blocking ...",
            text_color="#008800" if is_blocked else "#880000"
        ))

        try:
            for i, exe in enumerate(exe_list):
                self.after(0, lambda f=exe: self.status_label.configure(
                    text=f"Processing for {os.path.basename(f)}..."
                ))
                if is_blocked:
                    unblock_exes([exe], dry_run=self.dry_run_var.get())
                else:
                    block_exes([exe], dry_run=self.dry_run_var.get())
                self.after(0, lambda f=(i+1)/total: self.smooth_progress(f))
            
            info["status"] = "Unblocked" if is_blocked else "Blocked"
            save_data(self.software_data)
            self.after(0, lambda: (
                self.status_label.configure(text=f"Unblocking completed for {folder}" if is_blocked else f"Blocking completed for {folder}"),
                self.block_msg.configure(text="Unblocked Successfully!" if is_blocked else "Blocked Successfully!",
                                         text_color="#00ff00" if is_blocked else "#ff0000")
            ))
            self.after(0, self.refresh_status)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Toggle Error", str(e)))

    def refresh_status(self):
        """Reloads the block list and cleans the UI area completely."""
        with self.refresh_lock:
            self.software_data = load_data()
            count = len(self.software_data)

            # 1. Handle Refresh and Clear All Visibility
            if count == 0:
                self.refresh_container.pack_forget()
            else:
                # Show the container if there is at least 1 item
                self.refresh_container.pack(side="right", padx=4, pady=0)
                
                # IMPORTANT: Unpack both to reset the 'packing order'
                self.refresh_btn.pack_forget()
                self.clear_all_btn.pack_forget()

                if count >= 2:
                    # 1. Pack Clear All to the right first (it takes the far-right spot)
                    self.clear_all_btn.pack(side="right", padx=(5, 0))
                    # 2. Pack RE-SYNC to the right (it sits to the LEFT of Clear All)
                    self.refresh_btn.pack(side="right", padx=5)
                else:
                    # If only one app, RE-SYNC takes the far-right spot
                    self.refresh_btn.pack(side="right", padx=5)

            # 2. THE TOTAL ERASE
            for child in self.list_frame.winfo_children()[:]:
                child.destroy()
            
            self.update_idletasks()

            # 3. REBUILD (Clean slate)
            for folder, info in self.software_data.items():
                frm = ctk.CTkFrame(self.list_frame)
                frm.pack(fill="x", pady=6, padx=6)

                folder_display = os.path.basename(folder)
                left = ctk.CTkLabel(frm, text=f"{folder_display}", anchor="w",
                                    font=(CUSTOM_FONT_FAMILY, 12))
                left.pack(side="left", fill="x", expand=True, padx=(8, 4))

                status = info.get("status", "Unknown")
                color = "#00ff00" if status == "Unblocked" else "#ff4444"
                
                circle = tk.Canvas(frm, width=16, height=16, bg="#2a2a2a", highlightthickness=0)
                circle.create_oval(2, 2, 14, 14, fill=color, outline=color)
                circle.pack(side="left", padx=(1, 2))

                stat_lbl = ctk.CTkLabel(frm, text=status, width=100, font=(CUSTOM_FONT_FAMILY, 12))
                stat_lbl.pack(side="left", padx=(2, 6))

                # Trash Button
                trash_btn = ctk.CTkButton(
                    frm, text="🗑", width=30, height=30,
                    fg_color="transparent", text_color="#ff4444",
                    hover_color="#331111", font=(CUSTOM_FONT_FAMILY, 16),
                    command=lambda f=folder: self._on_delete_clicked(f)
                )
                trash_btn.pack(side="right", padx=(4, 8))

                # Action Button
                btn_text = "Unblock" if status in ("Blocked", "Dry Run") else "Block"
                action_btn = ctk.CTkButton(
                    frm, text=btn_text, width=100,
                    fg_color="#1f6aa5", hover_color="#3679d6",
                    font=(CUSTOM_FONT_FAMILY, 13),
                    command=lambda f=folder: self.process_toggle(f)
                )
                action_btn.pack(side="right", padx=(0, 4))



    def _on_installed_selected(self, app_entry):
        """Logic for when an app is chosen from the Registry list."""
        folder = app_entry.get("install_location")
        icon = app_entry.get("display_icon")

        if not folder and icon:
            candidate = icon.split(",")[0].strip('"')
            if os.path.exists(candidate):
                folder = os.path.dirname(candidate)

        if not folder or not os.path.exists(folder):
            messagebox.showwarning(
                "No Install Location",
                f"Cannot determine install location for '{app_entry.get('name', 'Unknown')}'."
            )
            return

        self.block_btn.configure(state="disabled")
        self.progress.set(0)
        self.block_msg.configure(text="")
        self._last_scanned = folder
        self.status_label.configure(text=f"Scanning {truncate_path(folder)} ...")
        threading.Thread(target=self._scan_folder_worker, args=(folder,), daemon=True).start()


    def _on_delete_clicked(self, folder):
        """
        Deep Clean: First unblocks (clearing firewall) then removes from JSON.
        Matches the threaded style of Block/Unblock to prevent UI freezing.
        """
        folder_name = os.path.basename(folder)
        msg = f"Permanently remove '{folder_name}'?\n\nThis will wipe all Firewall rules and history."
        
        if not messagebox.askyesno("Confirm Deep Delete", msg):
            return

        # 1. Immediate UI Feedback
        self.block_msg.configure(text="Removing ...", text_color="#885500") # Amber/Orange processing
        self.status_label.configure(text=f"Cleaning traces of {folder_name}...")
        self.progress.set(0.1)

        def run_removal():
            try:
                # 2. Get info and Unblock from Firewall first
                info = self.software_data.get(folder, {})
                exe_list = info.get("exes", [])
                
                if exe_list:
                    unblock_exes(exe_list)
                
                self.after(0, lambda: self.progress.set(0.6))

                # 3. Remove from JSON files
                if delete_entry(folder):
                    # --- RESET SCAN STATE ---
                    # Ensures if this was the 'active' app, it's wiped from memory
                    if self._last_scanned == folder:
                        self._last_scanned = None
                        self.scan_results.pop(folder, None)
                        # Disable button so user can't click 'Block' on a deleted folder
                        self.after(0, lambda: self.block_btn.configure(state="disabled"))
                    # ------------------------

                    # 4. Final Success UI
                    self.after(0, lambda: (
                        self.progress.set(1.0),
                        self.block_msg.configure(
                            text="Removed Successfully!", 
                            text_color="#FFB366"
                        ),
                       self.status_label.configure(text=f"Wiped rules & history for {folder_name}.")
                    ))
                    
                    self.after(1500, self.refresh_status)
                else:
                    self.after(0, lambda: self.block_msg.configure(text="File Error", text_color="#ff4444"))

            except Exception as e:
                print(f"Removal Error: {e}")
                self.after(0, lambda: self.block_msg.configure(text="Error", text_color="#ff4444"))

        threading.Thread(target=run_removal, daemon=True).start()

    def _on_clear_all_clicked(self):
        """Unblocks everything and wipes the history."""
        if not self.software_data:
            return

        msg = "Unblock ALL apps and clear history?\n\nThis cannot be undone."
        if not messagebox.askyesno("Confirm Mass Action", msg):
            return

        self.block_msg.configure(text="Clearing All...", text_color="#ff4444")
        
        def run_mass_clear():
            try:
                total = len(self.software_data)
                for i, (folder, info) in enumerate(list(self.software_data.items())):
                    exe_list = info.get("exes", [])
                    if exe_list:
                        unblock_exes(exe_list)
                    self.after(0, lambda idx=i: self.progress.set((idx + 1) / total))
                
                # Wipe data
                self.software_data = {}
                save_data(self.software_data)

                # --- GLOBAL RESET OF SCAN MEMORY ---
                self._last_scanned = None
                self.scan_results = {}
                # -----------------------------------

                self.after(0, lambda: (
                    self.block_btn.configure(state="disabled"), # Disable top block button
                    self.block_msg.configure(text="All Cleared!", text_color="#00ff00"),
                    self.status_label.configure(text="Firewall cleaned and history wiped."),
                    self.refresh_status()
                ))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Clear All Error", str(e)))

        threading.Thread(target=run_mass_clear, daemon=True).start()


    def _animate_refresh(self):
        """Mechanical feedback for the bold refresh button."""
        # Visual 'Processing' state
        self.refresh_btn.configure(
            state="disabled", 
            text="SYNCING...", 
            fg_color="#111827", 
            text_color="#34d399"  # Switch to Green while successful
        )
        
        # Run the actual data reload
        self.refresh_status()
        
        # Snap back to original bold style after a delay
        self.after(600, lambda: self.refresh_btn.configure(
            state="normal", 
            text="RE-SYNC", 
            fg_color="#1f2937", 
            text_color="#60a5fa"
        ))
    
# ---------------------------
# MAIN ENTRY POINT
# ---------------------------
if __name__ == "__main__":
    app = BlockerGUI()
    app.mainloop()
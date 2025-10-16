import os
import sys
import threading
import time
import webbrowser
import ctypes
import tkinter as tk
from tkinter import filedialog, messagebox, font as tkfont
import customtkinter as ctk
from src.firewall_logic import scan_folder, block_exes, unblock_exes, load_data, save_data
from src import constants

# ---------------------------
# Config
# ---------------------------
GITHUB_URL = "https://github.com/shaswatacharya/Safe-Wall_GUI_Internet_Blocker"
FONT_FILENAME = "Clash.otf"

# ---------------------------
# PyInstaller-friendly paths
# ---------------------------
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

APP_ICON_PATH = os.path.join(BASE_DIR, "assets", "icon.ico")
FALLBACK_ICON_PATH = os.path.join(BASE_DIR, "assets", "default_icon.png")
FONT_PATH = os.path.join(BASE_DIR, "fonts", FONT_FILENAME)

# ---------------------------
# Theme
# ---------------------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ---------------------------
# Helpers
# ---------------------------
def truncate_path(path, max_len=40):
    if len(path) <= max_len:
        return path
    return "..." + path[-max_len:]

def try_load_font(font_path):
    if not os.path.exists(font_path):
        return "Segoe UI"
    try:
        FR_PRIVATE = 0x10
        ctypes.windll.gdi32.AddFontResourceExW(font_path, FR_PRIVATE, 0)
    except Exception:
        return "Segoe UI"
    guessed = os.path.splitext(os.path.basename(font_path))[0]
    try:
        tmp = tk.Tk(); tmp.withdraw()
        tkfont.Font(family=guessed, size=12)
        tmp.destroy()
        return guessed
    except Exception:
        try: tmp.destroy()
        except: pass
        return "Segoe UI"

CUSTOM_FONT_FAMILY = try_load_font(FONT_PATH)

def get_installed_apps():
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
# GUI CLASS
# ---------------------------
class BlockerGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Safe Wall - Net_Blocker")
        self.geometry("800x630")
        self.resizable(False, False)
        # Load app icon safely
        if os.path.exists(APP_ICON_PATH):
            try:
                self.iconbitmap(APP_ICON_PATH)
            except Exception as e:
                print(f"Failed to load icon: {e}")

        self.software_data = load_data()
        self.scan_results = {}
        self._last_scanned = None
        self.processing_path = None
        self.dry_run_var = ctk.BooleanVar(value=False)

        self.installed_apps = None
        self.app_icon_cache = {}

        self._create_widgets()
        self.refresh_status()

        # Footer
        footer_label = ctk.CTkLabel(
            self,
            text="© 2025 Shaswat",
            font=ctk.CTkFont(family=CUSTOM_FONT_FAMILY, size=11, weight="normal"),
            text_color="#CCCCCC",
            fg_color=None,
            corner_radius=0
        )
        footer_label.place(relx=0.5, rely=1.0, anchor="s", y=0)

    # smooth animation
    def smooth_progress(self, target_fraction, duration=0.18):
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

    def _create_widgets(self):
        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", pady=(12, 6), padx=12)
        header_frame.columnconfigure(0, weight=1)
        header_frame.columnconfigure(1, weight=0)
        header_frame.columnconfigure(2, weight=0)

        self.title_label = ctk.CTkLabel(header_frame, text="Software Internet Blocker",
                                        font=(CUSTOM_FONT_FAMILY, 24))
        self.title_label.grid(row=0, column=0, sticky="ew")

        help_btn = ctk.CTkButton(header_frame, text="?", width=32, height=32,
                                 corner_radius=16,
                                 font=(CUSTOM_FONT_FAMILY, 16, "bold"),
                                 fg_color="#2d2d2d", hover_color="#505050",
                                 command=lambda: webbrowser.open(GITHUB_URL))
        help_btn.grid(row=0, column=2, padx=(0, 4))

        def on_enter(e): help_btn.configure(fg_color="#404040")
        def on_leave(e): help_btn.configure(fg_color="#2d2d2d")
        help_btn.bind("<Enter>", on_enter)
        help_btn.bind("<Leave>", on_leave)

        # Control frame
        control_frame = ctk.CTkFrame(self)
        control_frame.pack(fill="x", pady=8, padx=20)

        left_group = ctk.CTkFrame(control_frame, fg_color="transparent")
        left_group.pack(side="left", anchor="w")

        self.select_folder_btn = ctk.CTkButton(left_group, text="Select Folder",
                                               fg_color="#1f6aa5", hover_color="#3679d6",
                                               font=(CUSTOM_FONT_FAMILY, 13),
                                               command=self._on_select_folder)
        self.select_folder_btn.pack(side="left", padx=(0, 0), pady=6)

        self.select_arrow_btn = ctk.CTkButton(left_group, text="▾", width=32, height=32,
                                              fg_color="#1f6aa5", hover_color="#3679d6",
                                              font=(CUSTOM_FONT_FAMILY, 13, "bold"),
                                              command=self._on_arrow_clicked)
        self.select_arrow_btn.pack(side="left", padx=(2, 8), pady=6)

        # Block button
        self.block_btn = ctk.CTkButton(left_group, text="Block Selected",
                                       fg_color="#b22222", hover_color="#a22222",
                                       font=(CUSTOM_FONT_FAMILY, 13),
                                       command=self._on_block_button)
        self.block_btn.pack(side="left", padx=(6, 0), pady=6)
        self.block_btn.configure(state="disabled")

        self.dry_check = ctk.CTkCheckBox(control_frame, text="Dry Run Mode",
                                         variable=self.dry_run_var,
                                         font=(CUSTOM_FONT_FAMILY, 14))
        self.dry_check.pack(side="right", padx=6, pady=6)

        # Status
        self.status_label = ctk.CTkLabel(self, text="", font=(CUSTOM_FONT_FAMILY, 14))
        self.status_label.pack(pady=(6, 4))

        self.progress = ctk.CTkProgressBar(self, width=650, height=22)
        self.progress.set(0)
        self.progress.pack(pady=(0, 8))

        self.block_msg = ctk.CTkLabel(self, text="", font=(CUSTOM_FONT_FAMILY, 16, "bold"))
        self.block_msg.pack(pady=(0, 10))

        recents_label = ctk.CTkLabel(self, text="Recents:", font=(CUSTOM_FONT_FAMILY, 16, "bold"))
        recents_label.pack(anchor="w", padx=20)

        self.list_frame = ctk.CTkScrollableFrame(self, width=760, height=330)
        self.list_frame.pack(padx=20, pady=10)

    # --- folder scan ---
    def _on_select_folder(self):
        folder = filedialog.askdirectory()
        if not folder: return
        self.block_btn.configure(state="disabled")
        self.progress.set(0)
        self.block_msg.configure(text="")
        self.processing_path = folder
        self.status_label.configure(text="Scanning folder...")
        threading.Thread(target=self._scan_folder_worker, args=(folder,), daemon=True).start()

    def _scan_folder_worker(self, folder):
        try:
            exe_list = scan_folder(folder)
            if not exe_list:
                self.after(0, lambda: (self.status_label.configure(text="No executables found."),
                                       self.block_btn.configure(state="disabled")))
                return
            self.scan_results[folder] = exe_list
            self._last_scanned = folder
            self.after(0, lambda: (
                self.status_label.configure(text=f"Scan complete: {len(exe_list)} executables found."),
                self.block_btn.configure(state="normal")
            ))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Scan Error", str(e)))

    def add_tooltip(self, widget, text):
        tooltip_window = None

        def on_enter(e):
            nonlocal tooltip_window
            if tooltip_window:
                tooltip_window.destroy()
            tooltip_window = tk.Toplevel(widget)
            tooltip_window.overrideredirect(True)
            tooltip_window.attributes("-topmost", True)
            tooltip_window.configure(bg="#333333")  # dark background for tooltip
            x = e.x_root + 10
            y = e.y_root + 10
            tooltip_window.geometry(f"+{x}+{y}")
            label = tk.Label(tooltip_window, text=text, bg="#333333", fg="white",
                         font=(CUSTOM_FONT_FAMILY, 10))
            label.pack()

        def on_leave(e):
            nonlocal tooltip_window
            if tooltip_window:
                tooltip_window.destroy()
                tooltip_window = None

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)


    # ---------------------------
    # Arrow menu
    # ---------------------------
    def _on_arrow_clicked(self):
        # Fixed: popup and scrollable frame properly created
        popup = ctk.CTkToplevel(self)
        popup.title("Select Installed App")
        popup.geometry("+%d+%d" % (self.winfo_x() + 100, self.winfo_y() + 100))
        popup.resizable(False, False)
        popup.transient(self)
        popup.grab_set()           # captures all input to this popup
        popup.focus_force()        # forces popup to be active window

        if os.path.exists(APP_ICON_PATH):
            popup.iconbitmap(APP_ICON_PATH)



        # Scrollable frame for apps
        sf = ctk.CTkScrollableFrame(popup, width=460, height=380)
        sf.pack(padx=10, pady=(10, 50), fill="both", expand=True)

        if self.installed_apps is None:
            self.installed_apps = get_installed_apps()

        fallback_img = None
        if os.path.exists(FALLBACK_ICON_PATH):
            try: fallback_img = tk.PhotoImage(file=FALLBACK_ICON_PATH)
            except: pass

        def _on_select_app(app, popup_win):
            popup_win.destroy()
            self._on_installed_selected(app)

        for app in self.installed_apps:
            name = app.get("name") or "Unknown"
            loc = app.get("install_location")
            icon = app.get("display_icon")

            candidate = loc
            if not candidate and icon:
                c = icon.split(",")[0].strip('"')
                if os.path.exists(c): candidate = os.path.dirname(c)
            if not candidate:
                continue

            row = ctk.CTkFrame(sf)
            row.pack(fill="x", pady=3)

            ic = try_load_image(icon)
            if not ic and fallback_img:
                ic = fallback_img
            if ic:
                lbl_icon = tk.Label(row, image=ic, bg="#2a2a2a")
                lbl_icon.image = ic
                lbl_icon.pack(side="left", padx=6)

            lbl_name = ctk.CTkLabel(row, text=name, anchor="w", font=(CUSTOM_FONT_FAMILY, 12))
            lbl_name.pack(side="left", fill="x", expand=True)
            lbl_name.bind("<Configure>", lambda e, l=lbl_name: l.configure(
                text=(l.cget("text")[:30] + "…") if len(l.cget("text")) > 30 else l.cget("text")
            ))

            sel_btn = ctk.CTkButton(
                row,
                text="Select",
                width=80,
                font=(CUSTOM_FONT_FAMILY, 12),
                command=lambda a=app, p=popup: _on_select_app(a, p)
            )
            sel_btn.pack(side="right", padx=6)


                  # --- Search bar for popup (bottom center) ---
            # --- Search bar for popup (bottom center) ---
            self.search_var = ctk.StringVar()

            search_frame = ctk.CTkFrame(popup, fg_color="transparent")
            search_frame.place(relx=0.5, rely=1.0, anchor="s", y=-10)

            search_entry = ctk.CTkEntry(
                search_frame,
                textvariable=self.search_var,
                placeholder_text="Search installed apps...",
                width=300,
                height=28,
                corner_radius=14,
                font=(CUSTOM_FONT_FAMILY, 12)
            )
            search_entry.pack(side="left", padx=(0, 6))

            search_btn = ctk.CTkButton(
                search_frame,
                text="Search",
                width=80,
                height=28,
                font=(CUSTOM_FONT_FAMILY, 12),
                command=lambda: self.perform_search_popup(sf)
            )
            search_btn.pack(side="left")

            # --- Force popup to be active ---
            popup.lift()
            popup.focus_force()
            popup.grab_set()



            # Bind Enter key to trigger search
            search_entry.bind("<Return>", lambda e: self.perform_search_popup(sf))

                        # --- Force popup to be active ---
            popup.update_idletasks()  # ensures all widgets are rendered
            popup.lift()              # bring popup above other windows
            popup.focus_force()       # make it active window
            popup.grab_set()          # prevent interacting with main window

    

        # --- Search function ---
    def perform_search_popup(self, scrollable_frame):
            query = self.search_var.get().lower()
            for child in scrollable_frame.winfo_children():
                lbl_name = child.winfo_children()[1]  # index 1 = app name label
                app_name = lbl_name.cget("text").lower()
                if query in app_name:
                    child.pack(fill="x", pady=3)
                else:
                    child.pack_forget()

    

    # --- block/unblock logic ---
    def _on_block_button(self):
        folder = getattr(self, "_last_scanned", None)
        if not folder or folder not in self.scan_results:
            messagebox.showwarning("Nothing to block", "Please select and scan a folder first.")
            return
        exe_list = self.scan_results[folder]
        current_status = self.software_data.get(folder, {}).get("status", "")
        if current_status in ("Blocked", "Dry Run"):
            messagebox.showinfo("Already Blocked", "This folder is already blocked.")
            return

        # Fade-in effect for block button
        def fade_btn(alpha=0.3):
            if alpha > 1: return
            self.block_btn.configure(fg_color=self._fade_color("#b22222", alpha))
            self.after(50, lambda: fade_btn(alpha + 0.1))
        fade_btn()

        self.block_btn.configure(state="disabled", text="Blocking...")
        self.processing_path = folder
        self.block_msg.configure(text="Blocking ...", text_color="#880000")  # dull red
        threading.Thread(target=self._block_worker, args=(folder, exe_list), daemon=True).start()

    def _fade_color(self, hex_color, alpha):
        # Simple fade for red button
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r = int(r * alpha + 43*(1-alpha))  # fade to bg
        g = int(g * alpha + 43*(1-alpha))
        b = int(b * alpha + 43*(1-alpha))
        return f'#{r:02x}{g:02x}{b:02x}'

    def _block_worker(self, folder, exe_list):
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
            self.after(0, lambda: (
                self.status_label.configure(text=f"Blocking completed for {folder}"),
                self.block_btn.configure(state="normal", text="Block Selected"),
                self.block_msg.configure(text="Blocked Successfully!", text_color="#ff0000")  # bright red
            ))
            self.after(0, self.refresh_status)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Block Error", str(e)))
            self.after(0, lambda: self.block_btn.configure(state="normal", text="Block Selected"))

    def process_toggle(self, folder):
        threading.Thread(target=self._process_toggle_worker, args=(folder,), daemon=True).start()

    def _process_toggle_worker(self, folder):
        info = self.software_data.get(folder)
        if not info: return
        exe_list = info.get("exes", [])
        total = len(exe_list)
        old_status = info.get("status")
        self.processing_path = folder

        is_blocked = old_status in ("Blocked", "Dry Run")
        self.after(0, lambda: self.block_msg.configure(
            text="Unblocking ..." if is_blocked else "Blocking ...",
            text_color="#008800" if is_blocked else "#880000"  # dull green for unblocking, dull red for blocking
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
        for w in self.list_frame.winfo_children():
            w.destroy()

        for folder, info in self.software_data.items():
            frm = ctk.CTkFrame(self.list_frame)
            frm.pack(fill="x", pady=6, padx=6)

            left = ctk.CTkLabel(frm, text=f"{folder}", anchor="w",
                                font=(CUSTOM_FONT_FAMILY, 12))
            left.pack(side="left", fill="x", expand=True, padx=(8, 4))

            status = info.get("status", "Unknown")

            # Status dot bigger and closer
            color = "#00ff00" if status == "Unblocked" else "#ff4444"
            circle = tk.Canvas(frm, width=16, height=16, bg="#2a2a2a", highlightthickness=0)
            circle.create_oval(2, 2, 14, 14, fill=color, outline=color)
            circle.pack(side="left", padx=(1, 2))

            stat_lbl = ctk.CTkLabel(frm, text=status, width=100, font=(CUSTOM_FONT_FAMILY, 12))
            stat_lbl.pack(side="left", padx=(2, 6))

            btn_text = "Unblock" if status in ("Blocked", "Dry Run") else "Block"
            action_btn = ctk.CTkButton(frm, text=btn_text, width=100,
                                      fg_color="#1f6aa5", hover_color="#3679d6",
                                      font=(CUSTOM_FONT_FAMILY, 13),
                                      command=lambda f=folder: self.process_toggle(f))
            action_btn.pack(side="right", padx=(0, 4))
        
            # Add this inside BlockerGUI class
            # -----------------------------
        # Installed Selection Scan (fixed)
        # -----------------------------
    def _on_installed_selected(self, app_entry):
        """
        Called when an installed app is selected from the arrow popup.
        Determines a valid folder path from either install_location or display_icon.
        Starts scanning that folder.
        """
        folder = app_entry.get("install_location")
        icon = app_entry.get("display_icon")

        # If install_location is missing, try to derive from display_icon
        if not folder and icon:
            candidate = icon.split(",")[0].strip('"')
            if os.path.exists(candidate):
                folder = os.path.dirname(candidate)

        # No valid folder found
        if not folder or not os.path.exists(folder):
            messagebox.showwarning(
                "No Install Location",
                f"Cannot determine install location for '{app_entry.get('name', 'Unknown')}'."
            )
            return

        # Reset UI
        self.block_btn.configure(state="disabled")
        self.progress.set(0)
        self.block_msg.configure(text="")
        self._last_scanned = folder  # Set last scanned folder BEFORE scanning
        self.status_label.configure(text=f"Scanning {truncate_path(folder)} ...")

        # Start scanning in a separate thread
        threading.Thread(target=self._scan_folder_worker, args=(folder,), daemon=True).start()



# ---------------------------
# RUN
# ---------------------------
if __name__ == "__main__":
    app = BlockerGUI()
    app.mainloop()

import json
import subprocess
import hashlib
import winreg
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from src.constants import REPO_DATA_FILE, USER_DATA_FILE, RULE_PREFIX

# =============================================================================
# SYSTEM UTILITIES
# =============================================================================

def run_ps(cmd):
    """
    Executes a PowerShell command silently in the background.
    The creationflags ensure no terminal window pops up during execution.
    """
    return subprocess.run(
        ['powershell', '-NoProfile', '-Command', cmd],
        capture_output=True, 
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW
    )

def rule_names(exe_path):
    """
    Generates unique firewall rule names based on the file path hash.
    Ensures that different apps with the same name don't conflict.
    """
    digest = hashlib.sha1(exe_path.lower().encode()).hexdigest()[:8]
    base = Path(exe_path).name
    return f"{RULE_PREFIX}_{base}_{digest}_Out", f"{RULE_PREFIX}_{base}_{digest}_In"

# =============================================================================
# FIREWALL OPERATIONS
# =============================================================================

def block_exes(exe_list, dry_run=False):
    """
    Creates Windows Firewall 'Block' rules for Inbound and Outbound traffic.
    Uses ThreadPoolExecutor to process large directories significantly faster.
    """
    def block_single(exe):
        out_name_raw, in_name_raw = rule_names(exe)
        
        # Format variables for PowerShell compatibility (escapes single quotes)
        out_name = out_name_raw.replace("'", "''")
        in_name = in_name_raw.replace("'", "''")
        exe_ps = exe.replace("'", "''")
        
        # Rules are only created if they do not already exist
        cmds = [
            f"if (-not (Get-NetFirewallRule -DisplayName '{out_name}' -ErrorAction SilentlyContinue)) {{ "
            f"New-NetFirewallRule -DisplayName '{out_name}' -Direction Outbound -Action Block -Program '{exe_ps}' -Profile Any }}",
            f"if (-not (Get-NetFirewallRule -DisplayName '{in_name}' -ErrorAction SilentlyContinue)) {{ "
            f"New-NetFirewallRule -DisplayName '{in_name}' -Direction Inbound -Action Block -Program '{exe_ps}' -Profile Any }}"
        ]
        
        if dry_run:
            print(f"[DRY-RUN] Would block {exe}")
        else:
            for c in cmds:
                run_ps(c)

    with ThreadPoolExecutor(max_workers=8) as executor:
        executor.map(block_single, exe_list)

def unblock_exes(exe_list, dry_run=False):
    """
    Removes existing Windows Firewall rules to restore internet access.
    """
    def unblock_single(exe):
        out_name, in_name = rule_names(exe)
        cmds = [
            f"Remove-NetFirewallRule -DisplayName '{out_name}' -ErrorAction SilentlyContinue",
            f"Remove-NetFirewallRule -DisplayName '{in_name}' -ErrorAction SilentlyContinue"
        ]
        
        if dry_run:
            print(f"[DRY-RUN] Would unblock {exe}")
        else:
            for c in cmds:
                run_ps(c)

    with ThreadPoolExecutor(max_workers=8) as executor:
        executor.map(unblock_single, exe_list)

# =============================================================================
# FILE SYSTEM & REGISTRY OPERATIONS
# =============================================================================

def scan_folder(folder):
    """Recursively searches a directory for all .exe files."""
    folder = Path(folder)
    return [str(p) for p in folder.rglob('*.exe')]

def get_installed_apps():
    """
    Scans Windows Registry hives (HKLM and HKCU) to find 
    installed software names and installation paths.
    """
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
                            
                            # Attempt to retrieve installation folder and icon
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

# =============================================================================
# DATA PERSISTENCE (JSON STORAGE)
# =============================================================================

def load_data():
    """
    Loads blocked software metadata, prioritizing the User AppData 
    folder over the repository defaults.
    """
    data = {}

    if REPO_DATA_FILE.exists():
        try:
            with open(REPO_DATA_FILE, "r") as f:
                data.update(json.load(f))
        except Exception as e:
            print(f"[WARN] Failed to read repo JSON: {e}")

    if USER_DATA_FILE.exists():
        try:
            with open(USER_DATA_FILE, "r") as f:
                data.update(json.load(f))
        except Exception as e:
            print(f"[WARN] Failed to read AppData JSON: {e}")

    return data

def save_data(data):
    """Saves the current blocked list to both Local Repo and AppData for redundancy."""
    REPO_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    USER_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(REPO_DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"[ERROR] Failed to save repo JSON: {e}")

    try:
        with open(USER_DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"[ERROR] Failed to save AppData JSON: {e}")

def delete_entry(folder_path):
    """Removes a specific software folder entry from the stored data."""
    data = load_data()
    if folder_path in data:
        del data[folder_path]
        save_data(data)
        return True
    return False
import json
import subprocess
import hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from constants import REPO_DATA_FILE, USER_DATA_FILE, RULE_PREFIX

# =============================================================================
# SYSTEM UTILITIES
# =============================================================================

def run_ps(cmd):
    """
    Executes a PowerShell command silently in the background.
    
    Args:
        cmd (str): The PowerShell command string to execute.
    Returns:
        CompletedProcess: The result of the subprocess run.
    """
    return subprocess.run(
        ['powershell', '-NoProfile', '-Command', cmd],
        capture_output=True, 
        text=True,
        # CREATE_NO_WINDOW prevents terminal pop-ups during firewall updates
        creationflags=subprocess.CREATE_NO_WINDOW
    )

def rule_names(exe_path):
    """
    Generates consistent and unique firewall rule names for a given file.
    Uses SHA1 hashing to ensure names are unique even if filenames are identical.
    
    Args:
        exe_path (str): Full path to the executable.
    Returns:
        tuple: (OutboundRuleName, InboundRuleName)
    """
    digest = hashlib.sha1(exe_path.lower().encode()).hexdigest()[:8]
    base = Path(exe_path).name
    return f"{RULE_PREFIX}_{base}_{digest}_Out", f"{RULE_PREFIX}_{base}_{digest}_In"

# =============================================================================
# FIREWALL OPERATIONS
# =============================================================================

def block_exes(exe_list, dry_run=False):
    """
    Creates Windows Firewall 'Block' rules for both Inbound and Outbound traffic.
    Uses multi-threading to speed up processing for large folders.
    """
    def block_single(exe):
        out_name, in_name = rule_names(exe)
        # Escape single quotes for PowerShell compatibility
        exe_ps = exe.replace("'", "''")
        
        # Build PowerShell commands: check if rule exists, if not, create it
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

    # Use 8 concurrent workers to handle rule creation in parallel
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

    # Use 8 concurrent workers to handle rule removal in parallel
    with ThreadPoolExecutor(max_workers=8) as executor:
        executor.map(unblock_single, exe_list)

# =============================================================================
# FILE SYSTEM OPERATIONS
# =============================================================================

def scan_folder(folder):
    """
    Recursively searches a directory for all .exe files.
    
    Args:
        folder (str): The root path to begin scanning.
    Returns:
        list: A list of absolute paths (strings) to executables.
    """
    folder = Path(folder)
    return [str(p) for p in folder.rglob('*.exe')]

# =============================================================================
# DATA PERSISTENCE (JSON STORAGE)
# =============================================================================

def load_data():
    """
    Synchronizes data from the local repository and the system AppData folder.
    User-specific AppData takes precedence over project-level defaults.
    """
    data = {}

    # 1. Load project-level JSON first (Default/Template data)
    if REPO_DATA_FILE.exists():
        try:
            with open(REPO_DATA_FILE, "r") as f:
                data.update(json.load(f))
        except Exception as e:
            print(f"[WARN] Failed to read repo JSON: {e}")

    # 2. Load AppData JSON (User's specific blocked software)
    if USER_DATA_FILE.exists():
        try:
            with open(USER_DATA_FILE, "r") as f:
                data.update(json.load(f))
        except Exception as e:
            print(f"[WARN] Failed to read AppData JSON: {e}")

    return data

def save_data(data):
    """
    Saves the current blocked list to both the local repo and AppData.
    Ensures redundancy so settings aren't lost if the app is updated.
    """
    # Create directories if they don't exist
    REPO_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    USER_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Write to local repository file
    try:
        with open(REPO_DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"[ERROR] Failed to save repo JSON: {e}")

    # Write to Windows AppData (Primary user storage)
    try:
        with open(USER_DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"[ERROR] Failed to save AppData JSON: {e}")

def delete_entry(folder_path):
    """Simple, direct deletion."""
    data = load_data()
    if folder_path in data:
        del data[folder_path]
        save_data(data)
        return True
    return False
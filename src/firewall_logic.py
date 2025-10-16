import subprocess, hashlib, json
from pathlib import Path
from constants import RULE_PREFIX, DATA_FILE
from concurrent.futures import ThreadPoolExecutor

# -------------------------------
# Updated run_ps to hide window
# -------------------------------
def run_ps(cmd):
    return subprocess.run(
        ['powershell', '-NoProfile', '-Command', cmd],
        capture_output=True,
        text=True,
        creationflags=subprocess.CREATE_NO_WINDOW  # <- hides the PowerShell window
    )

def rule_names(exe_path):
    digest = hashlib.sha1(exe_path.lower().encode()).hexdigest()[:8]
    base = Path(exe_path).name
    return f"{RULE_PREFIX}_{base}_{digest}_Out", f"{RULE_PREFIX}_{base}_{digest}_In"

def block_exes(exe_list, dry_run=False):
    def block_single(exe):
        out_name, in_name = rule_names(exe)
        exe_ps = exe.replace("'", "''")
        cmds = [
            f"if (-not (Get-NetFirewallRule -DisplayName '{out_name}' -ErrorAction SilentlyContinue)) {{ New-NetFirewallRule -DisplayName '{out_name}' -Direction Outbound -Action Block -Program '{exe_ps}' -Profile Any }}",
            f"if (-not (Get-NetFirewallRule -DisplayName '{in_name}' -ErrorAction SilentlyContinue)) {{ New-NetFirewallRule -DisplayName '{in_name}' -Direction Inbound -Action Block -Program '{exe_ps}' -Profile Any }}"
        ]
        if dry_run:
            print(f"[DRY-RUN] Would block {exe}")
        else:
            for c in cmds: run_ps(c)

    with ThreadPoolExecutor(max_workers=8) as executor:
        executor.map(block_single, exe_list)

def unblock_exes(exe_list, dry_run=False):
    def unblock_single(exe):
        out_name, in_name = rule_names(exe)
        cmds = [
            f"Remove-NetFirewallRule -DisplayName '{out_name}' -ErrorAction SilentlyContinue",
            f"Remove-NetFirewallRule -DisplayName '{in_name}' -ErrorAction SilentlyContinue"
        ]
        if dry_run:
            print(f"[DRY-RUN] Would unblock {exe}")
        else:
            for c in cmds: run_ps(c)

    with ThreadPoolExecutor(max_workers=8) as executor:
        executor.map(unblock_single, exe_list)

def scan_folder(folder):
    folder = Path(folder)
    return [str(p) for p in folder.rglob('*.exe')]

def load_data():
    Path(DATA_FILE).parent.mkdir(parents=True, exist_ok=True)
    if Path(DATA_FILE).exists():
        with open(DATA_FILE,'r') as f:
            return json.load(f)
    return {}

def save_data(data):
    Path(DATA_FILE).parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE,'w') as f:
        json.dump(data, f, indent=2)

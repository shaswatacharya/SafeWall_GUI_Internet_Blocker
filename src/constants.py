import os
from pathlib import Path

# =================================================================
# FIREWALL SETTINGS
# =================================================================

# Prefix used for naming all Windows Firewall rules created by this app
RULE_PREFIX = "PYBLOCK"

# =================================================================
# PROJECT PATHS & DIRECTORIES
# =================================================================

# Locate the root directory of the project relative to this file
PROJECT_ROOT = Path(__file__).parent.parent

# =================================================================
# DATA PERSISTENCE (JSON STORAGE)
# =================================================================

# 1. Repository-level Storage: Used for development and default settings
REPO_DATA_FILE = PROJECT_ROOT / "data" / "blocked_software.json"

# Ensure the 'data' folder exists in the project root
REPO_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

# 2. User-level Storage: Primary location for the Compiled (.exe) version
# This ensures settings persist even after app updates or folder moves
USER_DATA_DIR = Path(os.getenv("APPDATA")) / "SafeWall_GUI_Internet_Blocker"

# Ensure the SafeWall directory exists in the Windows AppData folder
USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

# Path to the specific JSON file holding user's blocked software list
USER_DATA_FILE = USER_DATA_DIR / "blocked_software.json"
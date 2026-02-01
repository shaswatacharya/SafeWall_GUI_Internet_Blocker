import os
import sys
from pathlib import Path

# =============================================================================
# FIREWALL CONFIGURATION
# =============================================================================

# Unique identifier prefix for Windows Firewall rules managed by this application
RULE_PREFIX = "PYBLOCK"

# =============================================================================
# DIRECTORY & PATH RESOLUTION
# =============================================================================

# Determine the project root directory dynamically
# Supports both standard Python execution and compiled PyInstaller environments
if getattr(sys, 'frozen', False):
    # If running as an EXE, use the temporary extraction directory
    PROJECT_ROOT = Path(sys._MEIPASS)
else:
    # If running as a script, move up two levels from src/ to reach the root
    PROJECT_ROOT = Path(__file__).resolve().parent.parent

# =============================================================================
# DATA PERSISTENCE (JSON STORAGE)
# =============================================================================

# 1. Local Repository Storage
# Used primarily for development logging and default template settings
REPO_DATA_FILE = PROJECT_ROOT / "data" / "blocked_software.json"

# Create the data directory if it doesn't exist
# Error handled silently as repo folders may be read-only in 'Frozen' EXE mode
try:
    REPO_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
except Exception:
    pass 

# 2. Windows User AppData Storage
# The primary storage location for the compiled application to ensure 
# settings persist across updates, moves, or re-installs.
USER_DATA_DIR = Path(os.getenv("APPDATA")) / "SafeWall_GUI_Internet_Blocker"

# Ensure the application-specific directory exists in the system AppData folder
USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

# Final path for the persistent JSON database
USER_DATA_FILE = USER_DATA_DIR / "blocked_software.json"
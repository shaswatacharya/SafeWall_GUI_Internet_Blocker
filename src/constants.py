import os

RULE_PREFIX = 'PYBLOCK'

# Get absolute path to project root
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# JSON file path in root-level data folder
DATA_FILE = os.path.join(PROJECT_ROOT, "data", "blocked_software.json")

# ⚙️ SafeWall Developer Guide (v1.5)

This document provides a detailed walkthrough for setting up, running, and building **SafeWall** from source.

---

## 🛠️ Prerequisites

Before you begin, ensure your environment meets these requirements:
* **OS**: Windows 10 or 11 (Required for `NetSecurity` PowerShell module).
* **Python**: 3.10 or higher.
* **Privileges**: Terminal/IDE must be launched as **Administrator** to modify firewall rules.

---

## 🚀 Environment Setup

We recommend using a virtual environment to keep your global Python installation clean.

### 1. Clone & Initialize
```bash
# Clone the repository
git clone https://github.com/shaswatacharya/SafeWall_GUI_Internet_Blocker.git

cd SafeWall_GUI_Internet_Blocker

# Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

## 🏗️ Development Workflow

SafeWall v1.5 is modular. Do not run sub-modules individually; always use the entry point.

- Running from Source

```bash
python src/firewall.py
```

## Automation Scripts

We have included PowerShell scripts to handle repetitive tasks:

```bash
.\create.ps1 #Automated Build: Compiles the project into a standalone .exe using the .spec configuration.
.\clean.ps1 #Workspace Cleanup: Wipes dist/, build/, and __pycache__ to prevent build conflicts.
```

## 📦 Building the Executable

You no longer need to type long pyinstaller strings. The create.ps1 script is pre-configured to bundle assets, fonts, and the custom "Clash" typography.

- Open PowerShell as Administrator.
- Run: `.\create.ps1`.
- Your production-ready binary will be generated in the `\dist` folder.

>[!IMPORTANT]
> If you modify the folder structure, update the datas section in SafeWall_GUI_Internet_Blocker.spec to ensure assets are bundled correctly.




Check the [main README](README.md) for features, screenshots, and folder structure.

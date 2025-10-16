# 🧱 SafeWall – Smart Windows Firewall Controller

**SafeWall** is a **modern, GUI-based Windows Firewall management tool** built using Python and Tkinter.  
It allows you to **block or unblock applications from accessing the internet** with a single click, all from a clean and intuitive interface.

---

## 📦 Features

- ✅ One-click **Block/Unblock** for EXE files  
- 🔍 Automatic detection of currently active rules  
- 🎨 Clean, minimal, and user-friendly interface with Custom font
- ⚙️ Built using **Python (Tkinter)**  
- 🚀 Packaged as a standalone **.exe** using PyInstaller
- 🟢 Integrated search and filtering for installed apps  

---

## 📁 Folder Structure

```
SafeWall_GUI_Internet_Blocker/
│
├── assets/                # Icons, images, fonts, screenshots
│   ├── screenshots/
│   │   ├── ui_preview.png
│   │   ├── blocking.png
│   │   ├── blocked.png
│   │   ├── unblocking.png
│   │   └── unblocked.png
│   │
│   ├── default_icon.png #Icon for Selected Installed Apps
│   └── icon.ico  #App icon
│
├── data/
│   └── blocked_software.json       # Additional resource or configuration files
│
├── dist/          # Compiled .exe file appears here
│
│
├── docs/          # Documentation and usage screenshots
│   └── usage_screenshots.md   # Detailed visual guide
│
│
├── fonts/          #custom font folder
│   └── clash.otf   # font file here
│
├── src/                   # All source code
│   ├── __pycache__        #Cache folder,faster loading
│   ├── __init__.py
│   ├── firewall.py        # Main entry point
│   ├── gui_components.py
│   ├── firewall_logic.py
│   ├── constants.py
│   ├── logger.py
│   └── utils.py
│
├── tests/                   # test folder
│   ├── test_firewall.py     #testing modules and features
│
│
├── LICENSE                # LICENSE info
├── version.txt            # Version info
├── requirements.txt       # Libraries info
├── setup_instructions.md  # Setup guide for developers
└── README.md              # Main project documentation
```

---

## 💾 EXE Version (For Regular Users)

If you don’t want to deal with source code setup:
- Go to the [**Releases**](https://github.com/shaswatacharya/SafeWall_GUI_Internet_Blocker/releases) section on GitHub.  
- Download the **Safe Wall.exe** file.  
- Double-click to launch. No Python installation required.
---

## ⚙️ Setup (For Developers)

If you want to run SafeWall from the source code, follow these steps:

### 1. Clone or Download the Repository
```bash
git clone https://github.com/shaswatacharya/SafeWall_GUI_Internet_Blocker.git
```

### 2. Install Required Packages
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python src/firewall.py
```

> 💡 Tip: You can modify any UI or logic file to customize the app behavior.

---

## 🪄 Built With

- **Python 3.12+**
- **Tkinter, CustomTkinter (GUI Framework)**
- **PyInstaller** for building the `.exe`
- **Windows Firewall (netsh)** commands for backend


## 🧩 Requirements

- Windows 10 or later  
- Python ≥ 3.10  
- Administrator privileges (needed for firewall changes)  
- Modules:  
```bash
pip install -r requirements.txt
```
---

## 📸 Screenshots

See [Usage Screenshots](/docs/usage_screenshots.md) for a full preview of app functions.

---

## 🧠 Author

**Shaswat Acharya**  
🔗 [shaswatacharya.com.np](https://shaswatacharya.com.np)  
📧 Contact: via GitHub profile

---

## 📜 License

This project is open-source under the **MIT License**.  
You are free to modify and distribute with proper credit.

---

### ⭐ If you found SafeWall useful, don’t forget to star the repository!

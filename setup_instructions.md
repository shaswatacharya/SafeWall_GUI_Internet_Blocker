# ⚙️ SafeWall Setup Instructions (For Developers)

This guide explains how to **set up and run SafeWall from source code**.

---

## Console Setup Steps

```bash
# 1. Clone or Download the Repository
git clone https://github.com/shaswatacharya/SafeWall_GUI_Internet_Blocker.git
# Or download the ZIP from GitHub and extract it

# 2. Navigate to the Project Folder
cd SafeWall_GUI_Internet_Blocker

# 3. Install Required Packages
pip install -r requirements.txt



# 💡 Optional: Use a virtual environment for isolation
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt

# 4. Run the Application
python src/firewall.py
```
>  💡 Tip: Run terminal as Administrator to allow SafeWall to modify firewall rules.

# Notes

- Windows 10 or later is required.
- Administrator privileges are needed for firewall changes.
- Tested on Windows 10 and 11.


# Pro Tips

- Use the search/filter inside the app to quickly find installed applications.
- Back up important firewall rules before making extensive changes.
- Customize fonts, colors, or icons via the assets/ and fonts/ folders.

# 💡 Optional: Build a standalone .exe using PyInstaller
pyinstaller --name "SafeWall" --onefile --windowed --icon "assets/icon.ico" src/firewall.py



See the [main README](README.md) for features, screenshots, and folder structure.

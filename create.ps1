# PowerShell script to automate the build process of SafeWall GUI Internet Blocker

Write-Host "STARTING BUILD PROCESS..." -ForegroundColor Cyan

# 1. Clean up old build files
Write-Host "Cleaning old build files..." -ForegroundColor Gray
Remove-Item -Recurse -Force .\dist, .\build -ErrorAction SilentlyContinue

# 2. Run PyInstaller
Write-Host "Compiling EXE with PyInstaller..." -ForegroundColor Green
pyinstaller --noconfirm --clean "SafeWall_GUI_Internet_Blocker.spec"

# 3. Handle Success and Clipboard
if (Test-Path ".\dist\SafeWall_GUI_Internet_Blocker.exe") {
    $runCommand = ".\dist\SafeWall_GUI_Internet_Blocker.exe"
    
    # Automatically copy the command to the user's clipboard
    Set-Clipboard -Value $runCommand

    Write-Host "------------------------------------------------" -ForegroundColor Gray
    Write-Host "SUCCESS: Build complete." -ForegroundColor Green
    Write-Host "The command to run your app has been COPIED to your clipboard." -ForegroundColor White
    Write-Host "Just press [Ctrl + V] then [Enter] to start the app." -ForegroundColor Yellow
    Write-Host "------------------------------------------------" -ForegroundColor Gray
} else {
    Write-Host "BUILD FAILED: Check the errors above." -ForegroundColor Red
}
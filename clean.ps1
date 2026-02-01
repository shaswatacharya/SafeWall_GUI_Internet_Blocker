# USED TO CLEAN UP the Build only run when not opening the exe from this build

Write-Host "Cleaning project folders..." -ForegroundColor Cyan

# Define folders generated during the build process
$targets = @(".\dist", ".\build")

foreach ($item in $targets) {
    if (Test-Path $item) {
        Remove-Item -Recurse -Force $item
        Write-Host "Removed: $item" -ForegroundColor Yellow
    }
}

# Remove Python bytecode cache folders
Get-ChildItem -Path . -Filter "__pycache__" -Recurse | Remove-Item -Recurse -Force
Write-Host "Removed: all __pycache__ folders" -ForegroundColor Yellow

Write-Host "Cleanup complete." -ForegroundColor Green
# PowerShell script to run the GUI application
# Usage: .\run.ps1 [--dev] [--logs]

$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$guiPath = Join-Path $scriptPath "GUI"
$appPath = Join-Path $guiPath "app.py"

# Check if app.py exists
if (-not (Test-Path $appPath)) {
    Write-Host "Error: app.py not found at $appPath" -ForegroundColor Red
    exit 1
}

# Change to GUI directory
Set-Location $guiPath

# Pass all arguments to the Python script
Write-Host "Starting Dual AI Inquiry GUI..." -ForegroundColor Green
python app.py $args

# Build AEGIS for Windows 10/11 x64. Run in PowerShell from the repository root.
# Requires Python 3.11-3.13 (python.org installer) on PATH.
$ErrorActionPreference = "Stop"
python -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install --upgrade pip
.\.venv-build\Scripts\python.exe -m pip install -r requirements.txt pyinstaller pytest
$env:QT_QPA_PLATFORM = "offscreen"
$env:PYTHONPATH = "$PWD;$PWD\SOURCE"
.\.venv-build\Scripts\python.exe -m pytest -q -m "not slow"
Remove-Variable env:QT_QPA_PLATFORM
.\.venv-build\Scripts\pyinstaller.exe --noconfirm --clean packaging\aegis.spec
Compress-Archive -Force -Path dist\AEGIS -DestinationPath dist\AEGIS-windows-x64.zip
Get-FileHash dist\AEGIS-windows-x64.zip -Algorithm SHA256 | Format-List
Write-Host "Built dist\AEGIS\AEGIS.exe (unsigned). Sign with your organisation's code-signing certificate before distribution."

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11-3.14 is required.' }
}
$taskRequirements = if (Test-Path -LiteralPath 'requirements.lock.txt') { 'requirements.lock.txt' } else { 'requirements.txt' }
& '.\.venv\Scripts\python.exe' -m pip install --only-binary=:all: -r $taskRequirements
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& '.\.venv\Scripts\python.exe' worker.py --check-runtime
if ($LASTEXITCODE -ne 0) { throw 'Native runtime check failed. Check the Windows Visual C++ runtime.' }
Write-Host 'Setup complete. Double-click start.cmd to open the local GUI.'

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
& '.\.venv\Scripts\python.exe' -c 'import launcher, app'
if ($LASTEXITCODE -ne 0) {
    throw 'GUI dependency check failed. See the Python error above. If Windows App Control blocked a DLL, see Troubleshooting in README.md.'
}
Write-Host 'Setup complete. Double-click start.cmd to open the local GUI.'

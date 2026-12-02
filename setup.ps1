$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11-3.14 is required.' }
}
$taskRequirements = if (Test-Path -LiteralPath 'requirements.lock.txt') { 'requirements.lock.txt' } else { 'requirements.txt' }
& '.\.venv\Scripts\python.exe' -m pip install --only-binary=:all: -r $taskRequirements
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
$taskChardetPath = '.venv\Lib\site-packages\chardet'
if ((Test-Path -LiteralPath $taskChardetPath) -and
    (Get-ChildItem -LiteralPath $taskChardetPath -Filter '*.pyd' -File -Recurse | Select-Object -First 1)) {
    # pip can keep an installed wheel when the requested wheel has the same version.
    $taskChardetWheel = (Select-String -LiteralPath $taskRequirements -Pattern '^chardet @ ' | Select-Object -First 1).Line
    if (-not $taskChardetWheel) { throw 'The pure-Python chardet requirement is missing.' }
    & '.\.venv\Scripts\python.exe' -m pip install --no-deps --force-reinstall --only-binary=:all: $taskChardetWheel
    if ($LASTEXITCODE -ne 0) { throw 'Unable to replace the optional native chardet wheel.' }
}
& '.\.venv\Scripts\python.exe' worker.py --check-runtime
if ($LASTEXITCODE -ne 0) { throw 'Translation worker check failed. See the Python error above and Troubleshooting in README.md.' }
& '.\.venv\Scripts\python.exe' -c 'import launcher, app'
if ($LASTEXITCODE -ne 0) {
    throw 'GUI dependency check failed. See the Python error above. If Windows App Control blocked a DLL, see Troubleshooting in README.md.'
}
Write-Host 'Setup complete. Double-click start.cmd to open the local GUI.'

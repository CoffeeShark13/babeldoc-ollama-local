param(
    [Parameter(Mandatory)] [string]$Compiler,
    [string]$BuildPython = 'python',
    [string]$PythonArchive,
    [string]$WheelDirectory,
    [string]$VcRedist
)

$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$compilerPath = (Resolve-Path -LiteralPath $Compiler).Path
$buildPythonCommand = (Get-Command $BuildPython -ErrorAction Stop).Source
$buildId = [guid]::NewGuid().ToString('N').Substring(0, 8)
$stage = Join-Path $project "runtime\inst-$buildId"
$payload = Join-Path $stage 'payload'
$output = Join-Path $project 'runtime\installer'
$null = New-Item -ItemType Directory -Path $payload, $output -Force
if (-not $VcRedist) {
    $VcRedist = Join-Path $stage 'vc_redist.x64.exe'
    Invoke-WebRequest -Uri 'https://aka.ms/vc14/vc_redist.x64.exe' -OutFile $VcRedist
}
$vcPath = (Resolve-Path -LiteralPath $VcRedist).Path
$vcSignature = Get-AuthenticodeSignature -LiteralPath $vcPath
if ($vcSignature.Status -ne 'Valid' -or $vcSignature.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation,') {
    throw 'The Visual C++ redistributable must have a valid Microsoft signature.'
}

$pythonVersion = '3.13.17'
$pythonHash = '9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38'
if (-not $PythonArchive) {
    $PythonArchive = Join-Path $stage "python-$pythonVersion-embed-amd64.zip"
    Invoke-WebRequest -Uri "https://www.python.org/ftp/python/$pythonVersion/python-$pythonVersion-embed-amd64.zip" -OutFile $PythonArchive
}
$archivePath = (Resolve-Path -LiteralPath $PythonArchive).Path
if ((Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash -ne $pythonHash) {
    throw 'The embedded Python archive does not match the official SHA-256 checksum.'
}
$pythonDir = Join-Path $payload 'python'
Expand-Archive -LiteralPath $archivePath -DestinationPath $pythonDir
Set-Content -LiteralPath (Join-Path $pythonDir 'python313._pth') -Encoding Ascii -Value @(
    'python313.zip', '.', 'Lib\site-packages', '..', 'import site'
)

$projectFiles = @(
    'LICENSE', 'README.md', 'README.en.md', 'CREDITS.md', 'requirements.txt', 'requirements.lock.txt',
    'updates.py', 'translation_guard.py', 'VALIDATION.md',
    'app.py', 'app_paths.py', 'launcher.py', 'model_profile.py', 'output_budget.py',
    'quality.py', 'windows_job.py', 'worker.py', 'start.cmd', 'stop.cmd', 'repair.cmd', 'installer_runtime.py',
    'modelfiles', 'static', 'templates', 'packaging', 'docs'
)
foreach ($file in $projectFiles) {
    Copy-Item -LiteralPath (Join-Path $project $file) -Destination $payload -Recurse
}
Set-Content -LiteralPath (Join-Path $payload 'installed.mode') -Encoding Ascii -Value 'BabelDOC Local installer'
& (Join-Path $PSScriptRoot 'build-desktop.ps1') -PayloadDirectory $payload

$lock = Join-Path $project 'requirements.lock.txt'
$wheelTags = @('--only-binary=:all:', '--platform', 'win_amd64', '--implementation', 'cp', '--python-version', '3.13', '--abi', 'cp313')
if (-not $WheelDirectory) {
    $WheelDirectory = Join-Path $stage 'wheels'
    & $buildPythonCommand -m pip download --disable-pip-version-check --no-deps @wheelTags --dest $WheelDirectory -r $lock
    if ($LASTEXITCODE -ne 0) { throw 'Windows wheel download failed.' }
}
$resolvedWheels = (Resolve-Path -LiteralPath $WheelDirectory).Path
$pureChardet = Join-Path $resolvedWheels 'chardet-7.7.0-py3-none-any.whl'
$chardetHash = '11cf9b719ea3675a2a7d8a3071bbe4d7ea24b26bfe39a51588d515ddd05cacad'
if ((Get-FileHash -LiteralPath $pureChardet -Algorithm SHA256).Hash -ne $chardetHash) {
    throw 'The pure-Python chardet wheel does not match the lock file.'
}
$offlineLock = Join-Path $stage 'requirements-offline.txt'
Get-Content -LiteralPath $lock | Where-Object { $_ -notmatch '^chardet @ ' } | Set-Content -LiteralPath $offlineLock -Encoding Ascii
$site = Join-Path $pythonDir 'Lib\site-packages'
& $buildPythonCommand -m pip install --disable-pip-version-check --no-index --find-links $resolvedWheels --no-deps --no-compile @wheelTags --target $site -r $offlineLock $pureChardet
if ($LASTEXITCODE -ne 0) { throw 'Embedding the Python packages failed.' }

$embeddedPython = Join-Path $pythonDir 'python.exe'
$oldLocalAppData = $env:LOCALAPPDATA
try {
    $env:LOCALAPPDATA = Join-Path $stage 'preflight-data'
    Push-Location -LiteralPath $payload
    try {
        & $embeddedPython -B -X utf8 worker.py --check-runtime
        if ($LASTEXITCODE -ne 0) { throw 'The packaged translation worker failed to load.' }
        & $embeddedPython -B -X utf8 -c 'import app, launcher; assert app.app.test_client().get("/api/health").status_code == 200'
        if ($LASTEXITCODE -ne 0) { throw 'The packaged GUI failed to load.' }
    } finally { Pop-Location }
} finally { $env:LOCALAPPDATA = $oldLocalAppData }

& $compilerPath '/Qp' "/DPayloadDir=$payload" "/DVcRedist=$vcPath" "/O$output" (Join-Path $PSScriptRoot 'babeldoc-local.iss')
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compilation failed.' }
$artifact = Join-Path $output 'BabelDOC-Local-install-x64.exe'
Get-FileHash -LiteralPath $artifact -Algorithm SHA256
Write-Host "Staged application: $payload"

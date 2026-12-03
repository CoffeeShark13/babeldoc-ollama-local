param([Parameter(Mandatory)] [string]$PayloadDirectory)

$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$payload = (Resolve-Path -LiteralPath $PayloadDirectory).Path
$csc = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $csc)) {
    throw 'The Windows .NET Framework C# compiler is required to build the desktop launcher.'
}
& $csc '/nologo' '/target:winexe' '/platform:x64' '/optimize+' '/codepage:65001' "/win32icon:$project\static\app-icon.ico" "/out:$payload\BabelDOC Local.exe" '/r:System.Windows.Forms.dll' '/r:System.Drawing.dll' (Join-Path $PSScriptRoot 'DesktopLauncher.cs')
if ($LASTEXITCODE -ne 0) { throw 'Desktop launcher compilation failed.' }

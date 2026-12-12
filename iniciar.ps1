param([ValidateRange(1024, 65535)][int]$Puerto = 8000)

$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $runtime)) { throw 'Primero ejecuta .\instalar.ps1.' }
& $runtime (Join-Path $PSScriptRoot 'manage.py') runserver "127.0.0.1:$Puerto" --noreload
exit $LASTEXITCODE

param(
    [string]$Python,
    [switch]$SinDemo
)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $runtime = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $runtime)) {
        if ($Python) {
            & $Python -m venv .venv
        } elseif (Get-Command py -ErrorAction SilentlyContinue) {
            py -3 -m venv .venv
        } else {
            python -m venv .venv
        }
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno virtual. Comprueba el ejecutable de Python.' }
    }
    & $runtime -c 'import sys; sys.exit(sys.version_info < (3, 11))'
    if ($LASTEXITCODE -ne 0) { throw 'Se necesita Python 3.11 o superior.' }
    $wheels = Join-Path $PSScriptRoot 'wheels'
    if (Test-Path -LiteralPath $wheels -PathType Container) {
        & $runtime -m pip install --no-index --find-links $wheels -r requirements.txt
    } else {
        & $runtime -m pip install -r requirements.txt
    }
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
    & $runtime manage.py migrate
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar la base de datos.' }
    $options = @()
    if (-not $SinDemo) { $options += '--demo' }
    & $runtime manage.py inicializar @options
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo cargar el catálogo.' }
    Write-Host 'Entorno listo. Ejecuta .\iniciar.ps1 para abrir el sistema.'
} finally {
    Pop-Location
}

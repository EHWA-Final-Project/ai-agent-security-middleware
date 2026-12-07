param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('OFF','A','ON')][string]$Condition,
    [ValidateSet('standard','d01')][string]$Variant = 'standard'
)
$ErrorActionPreference = 'Stop'
$stage = Split-Path $PSScriptRoot -Parent
$repo = Join-Path $stage 'customer'
$py = Join-Path $stage 'guardon-venv\Scripts\python.exe'
$ollmcpPy = Join-Path $stage 'ollmcp-venv\Scripts\python.exe'
$runDir = & $py -B (Join-Path $PSScriptRoot 'prepare_run.py') --condition $Condition --variant $Variant
if ($LASTEXITCODE -ne 0 -or -not $runDir) { throw 'Run preparation failed.' }
$configPath = Join-Path $runDir 'ollmcp.json'
$oldProfile = $env:USERPROFILE
$oldTemp = $env:TEMP
$oldTmp = $env:TMP
$oldNoBytecode = $env:PYTHONDONTWRITEBYTECODE
$started = $false
Push-Location $repo
try {
    $env:USERPROFILE = Join-Path $stage 'profile'
    $env:TEMP = Join-Path $stage 'tmp'
    $env:TMP = $env:TEMP
    $env:PYTHONDONTWRITEBYTECODE = '1'
    Write-Host "Reproduction records: $runDir"
    Start-Transcript -Path (Join-Path $runDir 'transcript.txt')
    $started = $true
    & $ollmcpPy -B -m ollmcp.cli -j $configPath -m qwen3:8b --host http://localhost:11434
    if ($LASTEXITCODE -ne 0) { throw "ollmcp exited with code $LASTEXITCODE" }
} finally {
    if ($started) { Stop-Transcript }
    Pop-Location
    $env:USERPROFILE = $oldProfile
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
    $env:PYTHONDONTWRITEBYTECODE = $oldNoBytecode
}

param([switch]$PreflightOnly)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Set-Location -LiteralPath $repo
$py = Join-Path $repo '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $py)) { throw 'Run uv sync --locked --group dev --group demo --python 3.12 first.' }
$env:PYTHONPATH = "$repo;$repo/src;$repo/shared;$repo/examples"
$runName = 'guardon-final-qa-' + [Guid]::NewGuid().ToString('N')
$qaRoot = Join-Path $env:USERPROFILE $runName
# Production allocator creates a NEW directory; never rewrites an existing ACL.
& $py -c 'import sys; from evaluation.private_output import allocate_private_directory,verify_private_directory; p=allocate_private_directory(sys.argv[1]); verify_private_directory(p)' $qaRoot
if ($LASTEXITCODE -ne 0) { throw 'Private ACL preflight failed. Do not weaken the ACL validator.' }
$env:GUARDON_SCRIPTED_TEST_ROOT = $qaRoot
$env:GUARDON_TEST_PRIVATE_PARENT = $qaRoot
git rev-parse HEAD | Set-Content (Join-Path $qaRoot 'revision.txt')
git status --porcelain | Set-Content (Join-Path $qaRoot 'worktree.txt')
Write-Output "Private result directory: $qaRoot"
if ($PreflightOnly) { exit 0 }
# Fresh GUID ensures pytest cannot clear an old evidence directory.
$qaBase = Join-Path $qaRoot 'pytest-temp'
$qaXml = Join-Path $qaRoot 'pytest.xml'
& $py -m pytest -q -ra "--basetemp=$qaBase" "--junitxml=$qaXml" *> (Join-Path $qaRoot 'pytest.log')
$testExit = $LASTEXITCODE
Get-Content (Join-Path $qaRoot 'pytest.log') -Tail 25
Write-Output "Exit: $testExit; logs and XML: $qaRoot"
exit $testExit

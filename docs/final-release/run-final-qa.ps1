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
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
$isAdmin = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Output "Elevated administrator token: $isAdmin"
$probe = @'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
probe = root / 'symlink-preflight'
probe.mkdir()
target = probe / 'target.txt'
link = probe / 'link.txt'
target.write_text('synthetic preflight', encoding='utf-8')
try:
    link.symlink_to(target)
    if not link.is_symlink() or link.read_text(encoding='utf-8') != 'synthetic preflight':
        raise RuntimeError('Symlink verification failed')
except (OSError, RuntimeError) as exc:
    result = {'status': 'FAIL', 'error': str(exc), 'winerror': getattr(exc, 'winerror', None)}
else:
    result = {'status': 'PASS'}
(root / 'symlink-preflight.json').write_text(json.dumps(result), encoding='utf-8')
print('Symlink preflight: ' + result['status'], flush=True)
if result['status'] != 'PASS':
    print(result['error'], flush=True)
    sys.exit(1)
'@
& $py -u -c $probe $qaRoot
if ($LASTEXITCODE -ne 0) {
    whoami /priv
    Write-Output 'PRECHECK FAILED: full pytest was NOT started. Share this output before retrying.'
    exit 1
}
Write-Output 'ACL and symlink preflight: PASS'
if ($PreflightOnly) { exit 0 }
# Fresh GUID ensures pytest cannot clear an old evidence directory.
$qaBase = Join-Path $qaRoot 'pytest-temp'
$qaXml = Join-Path $qaRoot 'pytest.xml'
Write-Output 'Running full pytest. A progress message appears every 30 seconds. Keep this terminal open.'
# Merge native stderr in Python, avoiding Windows PowerShell error-stream handling.
# The monitor reports progress even while pytest buffers its output.
$monitor = @'
import pathlib, subprocess, sys, time
root = pathlib.Path(sys.argv[1])
log = root / 'pytest.log'
started = time.monotonic()
with log.open('wb') as stream:
    process = subprocess.Popen([sys.executable, '-u', '-m', 'pytest', '-q', '-ra',
        '--basetemp=' + str(root / 'pytest-temp'),
        '--junitxml=' + str(root / 'pytest.xml')], stdout=stream, stderr=subprocess.STDOUT)
    print('pytest PID: ' + str(process.pid), flush=True)
    while True:
        try:
            code = process.wait(timeout=30)
            break
        except subprocess.TimeoutExpired:
            print('QA still running: ' + str(int(time.monotonic()-started)) + ' seconds; log bytes: ' + str(log.stat().st_size), flush=True)
(root / 'exit-code.txt').write_text(str(code), encoding='utf-8')
print('pytest process exited: ' + str(code), flush=True)
sys.exit(code if 0 <= code <= 255 else 1)
'@
& $py -u -c $monitor $qaRoot
$testExit = $LASTEXITCODE
Get-Content (Join-Path $qaRoot 'pytest.log') -Tail 25
Write-Output "Exit: $testExit; logs and XML: $qaRoot"
exit $testExit

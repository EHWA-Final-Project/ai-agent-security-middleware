"""Fail-closed Windows allocation for NEW evaluation directories only."""

import base64
import os
import subprocess
from pathlib import Path

_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$target = [IO.Path]::GetFullPath($env:GUARDON_PRIVATE_TARGET)
$create = $env:GUARDON_PRIVATE_CREATE -eq '1'
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$trusted = @($sid, 'S-1-5-18', 'S-1-5-32-544')
function Check-Path($path) {
  $item = Get-Item -LiteralPath $path -Force
  if (-not $item.PSIsContainer) { throw 'Not directory' }
  while ($null -ne $item) {
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point' }
    $item = $item.Parent
  }
}
function Check-Acl($path, $parentOnly) {
  $acl = [IO.Directory]::GetAccessControl($path)
  $owner = $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value
  if ($owner -notin $trusted) { throw 'Untrusted owner' }
  $rules = $acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])
  $seen = @()
  foreach ($rule in $rules) {
    if ($rule.AccessControlType -ne 'Allow') { continue }
    $identity = $rule.IdentityReference.Value
    if ($identity -notin $trusted) {
      # Parent read/list is acceptable; write/delete/DACL/ownership is not.
      $writeMask = 2 -bor 4 -bor 16 -bor 64 -bor 256 -bor 65536 -bor 262144 -bor 524288
      if ((-not $parentOnly) -or (([int]$rule.FileSystemRights -band $writeMask) -ne 0)) { throw 'Broad access' }
    }
    $seen += $identity
  }
  if ($seen.Count -eq 0) { throw "Empty/unverifiable ACL" }
  if (-not $parentOnly) {
    if ($sid -notin $seen -or -not $acl.AreAccessRulesProtected) { throw 'Unverified restriction' }
  }
}
if ($create) {
  if (Test-Path -LiteralPath $target) { throw 'Already exists' }
  $parent = [IO.Path]::GetDirectoryName($target)
  Check-Path $parent
  Check-Acl $parent $true
  $security = New-Object Security.AccessControl.DirectorySecurity
  $security.SetAccessRuleProtection($true, $false)
  $security.SetOwner((New-Object Security.Principal.SecurityIdentifier($sid)))
  foreach ($identity in $trusted) {
    $rule = New-Object Security.AccessControl.FileSystemAccessRule(
      (New-Object Security.Principal.SecurityIdentifier($identity)), 'FullControl',
      'ContainerInherit,ObjectInherit', 'None', 'Allow')
    $security.AddAccessRule($rule)
  }
  $directory = New-Object IO.DirectoryInfo($target)
  $directory.Create($security)
}
Check-Path $target
Check-Acl $target $false
[Console]::Write('VERIFIED')
"""


def _check(path, *, create):
    if os.name != "nt":
        raise ValueError("Restricted execution requires the verified Windows ACL allocator")
    path = Path(path).absolute()
    if str(path).startswith("\\\\") or ":" in str(path)[2:]:
        raise ValueError("UNC and alternate-stream output paths are unsupported")
    env = dict(os.environ, GUARDON_PRIVATE_TARGET=str(path), GUARDON_PRIVATE_CREATE="1" if create else "0")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-EncodedCommand",
                             base64.b64encode(_SCRIPT.encode("utf-16le")).decode("ascii")],
                            env=env, capture_output=True, timeout=30, check=False)
    if result.returncode or result.stdout.strip() != b"VERIFIED":
        raise ValueError("Private output ACL/path verification failed; no sensitive writes authorized")
    return path


def allocate_private_directory(path):
    """Existing directory/unsafe parent rejected; no fallback or ACL edits to old paths."""
    return _check(path, create=True)


def verify_private_directory(path):
    return _check(path, create=False)

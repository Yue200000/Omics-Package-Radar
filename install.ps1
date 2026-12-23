# Windows: powershell -NoProfile -File .\install.ps1
# Optional bootstrap arguments are passed through to Python.
param([switch]$InstallPython,[Parameter(ValueFromRemainingArguments=$true)][string[]]$BootstrapArgs)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
function Find-OmicsPython {
  $py = Get-Command py.exe -ErrorAction SilentlyContinue
  if ($py) {
    & $py.Source -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" 2>$null
    if ($LASTEXITCODE -eq 0) { return @{Executable=$py.Source; Prefix=@('-3')} }
  }
  $p = Get-Command python.exe -ErrorAction SilentlyContinue
  if ($p -and $p.Source -notlike '*WindowsApps*') {
    & $p.Source -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" 2>$null
    if ($LASTEXITCODE -eq 0) { return @{Executable=$p.Source; Prefix=@()} }
  }
  $dirs = @("$env:LOCALAPPDATA\Programs\Python","$env:ProgramFiles")
  foreach ($d in $dirs) {
    if (Test-Path $d) {
      foreach ($dir in (Get-ChildItem -Path $d -Directory -Filter 'Python*' | Sort-Object Name -Descending)) {
        $exe = Join-Path $dir.FullName 'python.exe'
        if (Test-Path $exe) {
          & $exe -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" 2>$null
          if ($LASTEXITCODE -eq 0) { return @{Executable=$exe; Prefix=@()} }
        }
      }
    }
  }
  return $null
}
$p = Find-OmicsPython
if (-not $p -and ($BootstrapArgs | Where-Object { $_ -in @('--check-tools','--dry-run','--list-categories') })) { throw 'Required Python 3.9+ not found. No changes were made.' }
if (-not $p) {
  $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
  if ($winget) {
    $consent = $InstallPython -or ($BootstrapArgs -contains '--install-missing')
    if (-not $consent) { $consent = ((Read-Host 'Python 3.9+ not found. Install Python 3.12 via Microsoft winget? [y/N]') -eq 'y') }
    if ($consent) {
      & $winget.Source install --id Python.Python.3.12 --exact --source winget
      if ($LASTEXITCODE -ne 0) { throw 'Python installation did not succeed. See winget output.' }
      $p = Find-OmicsPython
    }
  }
}
if (-not $p) { throw 'Python 3.9+ is required. Install from https://www.python.org/downloads/ and rerun. Restart the terminal if PATH was updated.' }
$prefix = @($p.Prefix)
& $p.Executable @prefix (Join-Path $root 'scripts\bootstrap.py') @BootstrapArgs
exit $LASTEXITCODE

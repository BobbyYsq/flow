# Windows: flow put in where one was just being taken off, and over half a Python (2026-12-27: it said "Python is here" and
# failed, each time it was run again). again.ps1 <install.ps1>, with the package served at FLOW_SOURCE.
param($file)
$script = [IO.File]::ReadAllText((Resolve-Path $file)); $flow = Join-Path $HOME '.flow3'; $python = "$flow\python\python.exe"; $bad = 0
function Install($what) {
  Write-Host "== $what"; $global:LASTEXITCODE = 0; Invoke-Expression $script | Out-Host
  $code = $LASTEXITCODE; Start-Sleep 40   # as long as a removal still going on would go on trying
  $whole = $false; if (Test-Path $python) { cmd /c "$python -c `"import socket, ssl`" 2>nul"; $whole = $LASTEXITCODE -eq 0 }
  $board = $false; try { $null = Invoke-WebRequest http://127.0.0.1:8871/icon-180.png -UseBasicParsing -TimeoutSec 10; $board = $true } catch { $board = [bool]$_.Exception.Response }
  $left = Test-Path "$flow\python.new"
  if ($code -eq 0 -and $whole -and $board -and -not $left) { Write-Host "PASS $what" } else { Write-Host "FAIL $what (said $code, Python whole: $whole, board: $board, python.new left: $left)"; $script:bad++ }
}
function Remove-Flow([switch]$wait) {
  if (Test-Path "$flow\plugin\install.py") { & $script:py "$flow\plugin\install.py" remove all }
  if ($wait) { for ($i = 0; (Test-Path $flow) -and $i -lt 120; $i++) { Start-Sleep 1 }; if (Test-Path $flow) { Remove-Item -Recurse -Force $flow } }
}
$py = (Get-Command python).Source
Install 'on a new computer'
Copy-Item -Recurse "$flow\python" "$env:TEMP\whole"
Remove-Flow
Install 'at once after taking it off'
foreach ($gone in 'DLLs', 'python312.dll') {
  Remove-Flow -wait
  New-Item -ItemType Directory -Force $flow | Out-Null; Copy-Item -Recurse "$env:TEMP\whole" "$flow\python"; Remove-Item -Recurse -Force "$flow\python\$gone"
  Install "over a Python without its $gone"
}
Remove-Flow -wait
New-Item -ItemType Directory -Force "$flow\python.new\python" | Out-Null; 'half' | Out-File "$flow\python.new\python\python.exe"
Install 'after an install that was stopped halfway'
exit $bad

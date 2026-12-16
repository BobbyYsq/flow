# flow's one-line install for Windows 10 and 11, in PowerShell:
#   irm https://raw.githubusercontent.com/BobbyYsq/flow/main/install.ps1 | iex
# It makes sure Git is there, puts a Python of flow's own in ~\.flow3\python (yours, if any, is left alone), downloads
# flow, checks the downloads, and runs flow's own install.py, which says what it sets up. Nothing is sent anywhere, except
# when it fails and you say yes to telling flow's makers. No administrator rights are needed. Run again to repair or update.
function Install-Flow {
  $ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'  # the progress bar makes 5.1 downloads crawl
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072
  $zh = (Get-UICulture).Name -like 'zh*'
  function Say($a, $b) { if ($zh) { Write-Host $a } else { Write-Host $b } }
  $flow = if ($env:FLOW3_HOME) { $env:FLOW3_HOME } else { Join-Path $HOME '.flow3' }
  $tmp = Join-Path ([IO.Path]::GetTempPath()) ('flow-' + [guid]::NewGuid().ToString('N')); New-Item -ItemType Directory $tmp | Out-Null

  function Get-First($urls, $file, $sum) {  # the first address that gives the file, unchanged when its fingerprint is known
    foreach ($u in $urls) {
      try {
        Invoke-WebRequest $u -OutFile $file -UseBasicParsing -TimeoutSec 900
        if (-not $sum -or (Get-FileHash $file -Algorithm SHA256).Hash -eq $sum) { return $true }
      } catch { }
    }
    return $false
  }
  function Send-Error($why) {  # his yes first; the reason, the system and the end of the install's own log, without his folder and name
    $sites = if ($env:FLOW_FEEDBACK) { $env:FLOW_FEEDBACK } else { 'https://feedback.bobbyysq.com' }
    if ($sites -notlike 'http*') { return }
    try {
      $yes = Read-Host (&{ if ($zh) { '把这个错误发给 flow 的作者吗？只有错误本身和系统版本。[回车 = 发，n = 不发]' } else { "Send this error to flow's makers? Only the error and your system's version. [Enter = send, n = no]" } })
      if ($yes -like 'n*') { return }
      $text = @($why); foreach ($f in 'install.log', 'install.log.err') { $f = Join-Path $flow $f; if (Test-Path $f) { $text += Get-Content $f -Encoding UTF8 -Tail 12 } }
      $text = ($text -join "`n").Replace($HOME, '~').Replace($env:USERNAME, '[name]'); if ($text.Length -gt 1800) { $text = $text.Substring($text.Length - 1800) }
      $id = [guid]::NewGuid().ToString('N')
      $body = @{ id = $id; install = "install-$id"; who = ''; version = 'install.ps1'; system = "Windows $([Environment]::OSVersion.Version) $env:PROCESSOR_ARCHITECTURE"; source = 'install'; text = $text; at = [DateTime]::UtcNow.ToString('s') + 'Z' } | ConvertTo-Json
    } catch { return }
    foreach ($site in $sites -split ' ') {
      try { $null = Invoke-RestMethod "$($site.TrimEnd('/'))/report" -Method Post -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 20; Say '发出去了，谢谢。' 'Sent, thank you.'; return } catch { }
    }
    Say '没发出去。' 'It could not be sent.'
  }
  function Reload-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine') }

  try {
    Say '安装 flow，大约 5～10 分钟。' 'Installing flow, about 5 to 10 minutes.'
    $arm = $env:PROCESSOR_ARCHITECTURE -eq 'ARM64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64'

    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
      Say '→ 装 Git（电脑里的存档程序）' '→ Installing Git'
      $tag = 'v2.56.1.windows.2'
      $name = if ($arm) { 'Git-2.56.1.2-arm64.exe' } else { 'Git-2.56.1.2-64-bit.exe' }
      $exe = Join-Path $tmp 'git.exe'
      if (-not (Get-First @("https://github.com/git-for-windows/git/releases/download/$tag/$name", "https://registry.npmmirror.com/-/binary/git-for-windows/$tag/$name") $exe $null)) { throw (&{ if ($zh) { 'Git 下载不下来' } else { 'Git could not be downloaded' } }) }
      if ((Get-AuthenticodeSignature $exe).Status -ne 'Valid') { throw 'the Git installer is not signed as it should be' }
      Start-Process $exe -ArgumentList '/VERYSILENT', '/NORESTART', '/SUPPRESSMSGBOXES', '/CURRENTUSER' -Wait
      Reload-Path
      if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw (&{ if ($zh) { 'Git 没装上' } else { 'Git did not install' } }) }
    }
    Say '✓ Git 有了' '✓ Git is here'

    $python = Join-Path $flow 'python\python.exe'
    if (-not (Test-Path $python)) {
      Say '→ 装 flow 用的 Python（只放在 flow 自己的文件夹里）' '→ Installing a Python for flow (kept in its own folder)'
      $day = '20261211'
      $name, $sum = if ($arm) { "cpython-3.12.16+$day-aarch64-pc-windows-msvc-install_only_stripped.tar.gz", '57f85c827b81a001f5ee2776d1f828b025003e9f80f2949f5def18d3da8b1e00' }
                    else { "cpython-3.12.16+$day-x86_64-pc-windows-msvc-install_only_stripped.tar.gz", '7e10570ab4d0c7b21560f86ddf8b2214f4192a9ec4428c57b8250adab68755cd' }
      $esc = $name.Replace('+', '%2B'); $tar = Join-Path $tmp 'python.tar.gz'
      if (-not (Get-First @("https://github.com/astral-sh/python-build-standalone/releases/download/$day/$esc", "https://registry.npmmirror.com/-/binary/python-build-standalone/$day/$esc") $tar $sum)) { throw (&{ if ($zh) { 'Python 下载不下来' } else { 'Python could not be downloaded' } }) }
      New-Item -ItemType Directory -Force $flow | Out-Null
      & "$env:SystemRoot\System32\tar.exe" -xzf $tar -C $flow
      if (-not (Test-Path $python)) { throw 'Python was not unpacked' }
    }
    # python3 for the AIs' shells: one starter for Git Bash, one for PowerShell and cmd; UTF-8 whatever the system's own
    $bin = Join-Path $flow 'bin'; New-Item -ItemType Directory -Force $bin | Out-Null
    [IO.File]::WriteAllText((Join-Path $bin 'python3'), "#!/bin/sh`nPYTHONUTF8=1 exec `"`$(dirname `"`$0`")/../python/python.exe`" `"`$@`"`n")
    [IO.File]::WriteAllText((Join-Path $bin 'python3.cmd'), "@echo off`r`nset PYTHONUTF8=1`r`n`"%~dp0..\python\python.exe`" %*`r`n")
    $mine = [Environment]::GetEnvironmentVariable('Path', 'User')
    if (($mine -split ';') -notcontains $bin) { [Environment]::SetEnvironmentVariable('Path', "$bin;$mine", 'User') }
    $env:Path = "$bin;$env:Path"; $env:PYTHONUTF8 = '1'
    Say '✓ Python 有了' '✓ Python is here'

    $zip = Join-Path $tmp 'flow.zip'; $latest = Join-Path $tmp 'latest'; $got = $false
    $places = if ($env:FLOW_SOURCE) { $env:FLOW_SOURCE -split ' ' } else { 'github' }
    foreach ($place in $places) {
      $u = if ($place -eq 'github') { 'https://raw.githubusercontent.com/BobbyYsq/flow/main/latest' } else { "$place/latest" }
      if (-not (Get-First @($u) $latest $null)) { continue }
      $version, $sum = Get-Content $latest
      $u = if ($place -eq 'github') { "https://github.com/BobbyYsq/flow/releases/download/v$version/flow.zip" } else { "$place/flow.zip" }
      Say "→ 下载 flow $version" "→ Downloading flow $version"
      if (Get-First @($u) $zip $sum) { $got = $true; break }
    }
    if (-not $got) { throw (&{ if ($zh) { 'flow 下载不下来' } else { 'flow could not be downloaded' } }) }
    & $python -m zipfile -e $zip $tmp
    Say '→ 装好看板，接上你电脑里已有的 AI 工具' '→ Setting up the board and the AI tools you already have'
    $log = Join-Path $flow 'install.log'
    $p = Start-Process $python -ArgumentList ('"' + (Join-Path $tmp 'flow\plugin\install.py') + '"') -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    $null = $p.Handle; $p.WaitForExit()  # only this program: -Wait would also wait for the board it starts, which never ends
    if ($p.ExitCode) { Get-Content $log, "$log.err" -Encoding UTF8 -Tail 20; throw (&{ if ($zh) { '安装中途出错了' } else { 'the install stopped with an error' } }) }
    & $python (Join-Path $flow 'plugin\install.py') open
    if ($LASTEXITCODE) { throw (&{ if ($zh) { '看板没有打开' } else { 'the board did not open' } }) }
    Say '✓ 装好了。浏览器里打开的就是 flow；以后点桌面上的 flow 图标。' '✓ Done. flow is open in your browser; from now on click the flow icon on your desktop.'
    $global:LASTEXITCODE = 0
  } catch {
    Write-Host "✗ $($_.Exception.Message)" -ForegroundColor Red
    Say '  检查一下网络，再运行一次同一行命令。还不行，就把这个窗口里的字复制给告诉你 flow 的人。' '  Check your network and run the same line again. If it still fails, copy the text in this window to whoever told you about flow.'
    Send-Error $_.Exception.Message
    $global:LASTEXITCODE = 1
  } finally { Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue }
}
Install-Flow

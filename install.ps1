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

  # Whatever takes longer than a moment shows something that moves: in a window the same line again and again, in a log a line now and then
  $show = @{ live = -not [Console]::IsOutputRedirected; at = [DateTime]::MinValue; wide = 0 }
  function Show-Moving($text) {
    $now = [DateTime]::UtcNow
    if (($now - $show.at).TotalSeconds -lt $(if ($show.live) { 0.25 } else { 5 })) { return }
    $show.at = $now
    if ($show.live) { Write-Host ("`r   " + $text.PadRight($show.wide)) -NoNewline; $show.wide = $text.Length } else { Write-Host "   $text" }
  }
  function End-Moving { if ($show.live -and $show.wide) { Write-Host ("`r" + ' ' * ($show.wide * 2 + 3) + "`r") -NoNewline }; $show.wide = 0; $show.at = [DateTime]::MinValue }
  function Wait-Moving($p, $zhText, $enText) {  # until this program ends: -Wait would also wait for the board it starts, which never ends
    $null = $p.Handle; $t = [Diagnostics.Stopwatch]::StartNew(); $turn = 0
    while (-not $p.WaitForExit(250)) {
      $turn++; $s = [int]$t.Elapsed.TotalSeconds
      Show-Moving ('|/-\'[$turn % 4] + ' ' + $(if ($zh) { "$zhText，已经 $s 秒" } else { "$enText, $s s" }))
    }
    End-Moving
  }
  function Get-File($url, $file, $least) {  # with a bar; gives up where nothing comes for 20 seconds, or less than $least bytes a second
    $q = [Net.HttpWebRequest]::Create($url); $q.Timeout = 20000; $q.ReadWriteTimeout = 20000; $q.UserAgent = 'flow'
    $r = $q.GetResponse(); $in = $null; $out = $null
    try {
      $all = $r.ContentLength; $in = $r.GetResponseStream(); $out = [IO.File]::Create($file)
      $buf = New-Object byte[] 65536; $got = 0L; $t = [Diagnostics.Stopwatch]::StartNew(); $from = 0L; $since = 0.0; $speed = 0.0
      while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
        $out.Write($buf, 0, $n); $got += $n; $s = $t.Elapsed.TotalSeconds
        if ($s - $since -ge 15) { $speed = ($got - $from) / ($s - $since); $from = $got; $since = $s; if ($speed -lt $least) { throw 'slow' } }
        if ($s -gt 0.2) {
          $v = ($got / $s / 1MB).ToString('0.0'); $mb = ($got / 1MB).ToString('0.0')
          if ($all -gt 0) { $c = [int](20 * $got / $all); Show-Moving ('[' + '#' * $c + '-' * (20 - $c) + "] $([int](100 * $got / $all))%  $mb / $(($all / 1MB).ToString('0.0')) MB  $v MB/s") }
          else { Show-Moving "$mb MB  $v MB/s" }
        }
      }
      if ($all -gt 0 -and $got -ne $all) { throw 'cut short' }
    } finally { if ($out) { $out.Close() }; if ($in) { $in.Close() }; $r.Close(); End-Moving }
  }
  function Get-First($urls, $file, $sum) {  # the first address that gives the file at a fair speed, unchanged when its fingerprint is known; else the first at any speed
    $urls = @($urls)
    $tries = @($urls | ForEach-Object { , @($_, 200000) }); if ($urls.Count -eq 1) { $tries = @() }
    foreach ($try in $tries + @($urls | ForEach-Object { , @($_, 0) })) {
      try {
        Get-File $try[0] $file $try[1]
        if (-not $sum -or (Get-FileHash $file -Algorithm SHA256).Hash -eq $sum) { return $true }
      } catch { Say '   这个下载地址不通或太慢，换一个再试' '   This address does not answer or is too slow, trying again' }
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
      $text = ($text -join "`n").Replace($HOME, '~').Replace($env:USERNAME, '[name]').Replace($env:COMPUTERNAME, '[name]') -replace '(?<![A-Za-z0-9_])(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gsk_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|r8_[A-Za-z0-9]{20,}|pplx-[A-Za-z0-9_-]{20,}|nvapi-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|tskey-[A-Za-z0-9_-]+|glpat-[A-Za-z0-9_-]{16,}|xai-[A-Za-z0-9_]{20,}|[0-9a-f]{32}[.][A-Za-z0-9_]{8,}|eyJ[A-Za-z0-9_-]{10,}[.][A-Za-z0-9_-]{8,}[A-Za-z0-9_.-]*|AQ[.][A-Za-z0-9_-]{16,}|[0-9a-f]{32}(?![A-Za-z0-9_]))', '[key]' -replace '~([/\\])[.](flow3|claude|codex|local)(?![A-Za-z0-9_])', '@$1$2@' -replace '(~|/Users/[^/\s]+|/home/[^/\s]+|/Volumes|/mnt|(?<![A-Za-z0-9_])[A-Za-z]:)([/\\][^\s/\\\"''。，：；]+)+', '[path]' -replace '@([/\\])(flow3|claude|codex|local)@', '~$1.$2' -replace '[\w.+-]+@[\w-]+[.][\w.-]+', '[mail]' -replace '(https?://[^\s/?#]+)[^\s)\"'']*', '$1' -replace '(?<![A-Za-z0-9_])[0-9]{1,3}([.][0-9]{1,3}){3}(?![A-Za-z0-9_])', '[address]' -replace '(?<![A-Za-z0-9_])[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}', '[key]' -replace '(?<![A-Za-z0-9_])[A-Za-z0-9_.-]{0,99}[A-Za-z0-9]{8,99}[0-9][A-Za-z0-9]{8,99}[A-Za-z0-9_.+/=-]{0,255}', '[key]'; if ($text.Length -gt 1800) { $text = $text.Substring($text.Length - 1800) }
      # what is his was taken out by the one list (plugin/scripts/feedback.py OUT), put in above by release.py
      $id = [guid]::NewGuid().ToString('N')
      $body = @{ id = $id; install = "install-$id"; who = ''; version = 'install.ps1'; system = "Windows $([Environment]::OSVersion.Version) $env:PROCESSOR_ARCHITECTURE"; source = 'install'; text = $text; at = [DateTime]::UtcNow.ToString('s') + 'Z' } | ConvertTo-Json
    } catch { return }
    foreach ($site in $sites -split ' ') {
      try { $null = Invoke-RestMethod "$($site.TrimEnd('/'))/report" -Method Post -ContentType 'application/json' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 20; Say '发出去了，谢谢。' 'Sent, thank you.'; return } catch { }
    }
    Say '没发出去。' 'It could not be sent.'
  }
  function Wait-Removal {  # flow being taken off this computer right now (uninstall.py's last step goes on by itself): what is put in meanwhile would be deleted with the old
    $leaf = Split-Path $flow -Leaf
    while ($busy = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -and $_.CommandLine.Contains($leaf) -and $_.CommandLine -match 'install\.py"?\s+remove|Remove-Item -LiteralPath' })) {
      $p = Get-Process -Id $busy[0].ProcessId -ErrorAction SilentlyContinue
      if ($p) { Wait-Moving $p '上一次的 flow 还在删，等它删完' 'the flow from before is still being removed' }
    }
  }
  function Test-Python($exe) {  # it runs and is whole; there being a file says neither. A half one may stop at a message of Windows' own: ended after a while
    if (-not (Test-Path $exe)) { return $false }
    try {
      $p = Start-Process $exe -ArgumentList '-I', '-c', '"import ssl, socket, sqlite3, ctypes, zipfile"' -WindowStyle Hidden -PassThru; $null = $p.Handle
      if (-not $p.WaitForExit(30000)) { $p.Kill(); return $false }
      return $p.ExitCode -eq 0
    } catch { return $false }
  }
  function Reload-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine') }

  try {
    Say '安装 flow，大约 5～10 分钟。下面一直有东西在动，就是还在装；不动了，按一下回车。' 'Installing flow, about 5 to 10 minutes. While something below keeps moving, it is working; if it stops, press Enter.'
    $arm = $env:PROCESSOR_ARCHITECTURE -eq 'ARM64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64'

    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
      Say '→ 装 Git（电脑里的存档程序）' '→ Installing Git'
      $tag = 'v2.56.1.windows.2'
      $name = if ($arm) { 'Git-2.56.1.2-arm64.exe' } else { 'Git-2.56.1.2-64-bit.exe' }
      $exe = Join-Path $tmp 'git.exe'
      if (-not (Get-First @("https://github.com/git-for-windows/git/releases/download/$tag/$name", "https://registry.npmmirror.com/-/binary/git-for-windows/$tag/$name") $exe $null)) { throw (&{ if ($zh) { 'Git 下载不下来' } else { 'Git could not be downloaded' } }) }
      if ((Get-AuthenticodeSignature $exe).Status -ne 'Valid') { throw 'the Git installer is not signed as it should be' }
      Wait-Moving (Start-Process $exe -ArgumentList '/VERYSILENT', '/NORESTART', '/SUPPRESSMSGBOXES', '/CURRENTUSER' -PassThru) '正在装 Git' 'installing Git'
      Reload-Path
      if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw (&{ if ($zh) { 'Git 没装上' } else { 'Git did not install' } }) }
    }
    Say '✓ Git 有了' '✓ Git is here'

    Wait-Removal
    $python = Join-Path $flow 'python\python.exe'
    if (-not (Test-Python $python)) {
      Say '→ 装 flow 用的 Python（只放在 flow 自己的文件夹里）' '→ Installing a Python for flow (kept in its own folder)'
      $day = '20261211'
      $name, $sum = if ($arm) { "cpython-3.12.16+$day-aarch64-pc-windows-msvc-install_only_stripped.tar.gz", '57f85c827b81a001f5ee2776d1f828b025003e9f80f2949f5def18d3da8b1e00' }
                    else { "cpython-3.12.16+$day-x86_64-pc-windows-msvc-install_only_stripped.tar.gz", '7e10570ab4d0c7b21560f86ddf8b2214f4192a9ec4428c57b8250adab68755cd' }
      $esc = $name.Replace('+', '%2B'); $tar = Join-Path $tmp 'python.tar.gz'
      if (-not (Get-First @("https://github.com/astral-sh/python-build-standalone/releases/download/$day/$esc", "https://registry.npmmirror.com/-/binary/python-build-standalone/$day/$esc") $tar $sum)) { throw (&{ if ($zh) { 'Python 下载不下来' } else { 'Python could not be downloaded' } }) }
      # unpacked beside its place and put there whole: stopped halfway, there is none rather than half of one
      $new = Join-Path $flow 'python.new'; $old = Join-Path $flow 'python'
      if (Test-Path $new) { Remove-Item -Recurse -Force $new }
      New-Item -ItemType Directory -Force $new | Out-Null
      & "$env:SystemRoot\System32\tar.exe" -xzf $tar -C $new
      if (-not (Test-Python (Join-Path $new 'python\python.exe'))) { throw 'Python was not unpacked whole' }
      for ($i = 0; (Test-Path (Join-Path $new 'python')) -and $i -lt 20; $i++) {  # Windows holds on to a file for a moment after it was used
        if ($i) { Start-Sleep 1 }
        if (Test-Path $old) { Remove-Item -Recurse -Force $old -ErrorAction SilentlyContinue }
        if (-not (Test-Path $old)) { Move-Item (Join-Path $new 'python') $old -ErrorAction SilentlyContinue }
      }
      if (Test-Path (Join-Path $new 'python')) { throw (&{ if ($zh) { '坏掉的旧 Python 还被占着，换不掉。重启电脑，再运行一次同一行命令' } else { 'the broken Python from before is still in use. Restart the computer, then run the same line again' } }) }
      Remove-Item -Recurse -Force $new -ErrorAction SilentlyContinue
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
    foreach ($place in $places) {  # these addresses are also in plugin/scripts/update.py (PLACES) and install.sh
      $u = if ($place -eq 'github') { 'https://raw.githubusercontent.com/BobbyYsq/flow/main/latest' } else { "$place/latest" }
      if (-not (Get-First @($u) $latest $null)) { continue }
      $version, $sum = Get-Content $latest
      $u = if ($place -eq 'github') { "https://github.com/BobbyYsq/flow/releases/download/v$version/flow-install.zip" } else { "$place/flow.zip" }  # the same package, counted as an install (update.py, NAMES)
      Say "→ 下载 flow $version" "→ Downloading flow $version"
      if ((Get-First @($u) $zip $sum) -or ($place -eq 'github' -and (Get-First @($u.Replace('-install', '')) $zip $sum))) { $got = $true; break }
    }
    if (-not $got) { throw (&{ if ($zh) { 'flow 下载不下来' } else { 'flow could not be downloaded' } }) }
    & $python -m zipfile -e $zip $tmp
    Say '→ 装好看板，接上你电脑里已有的 AI 工具' '→ Setting up the board and the AI tools you already have'
    $log = Join-Path $flow 'install.log'
    $p = Start-Process $python -ArgumentList ('"' + (Join-Path $tmp 'flow\plugin\install.py') + '"') -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    Wait-Moving $p '正在装' 'setting up'
    if ($p.ExitCode) { Get-Content $log, "$log.err" -Encoding UTF8 -Tail 20; throw (&{ if ($zh) { '安装中途出错了' } else { 'the install stopped with an error' } }) }
    if (Select-String -Path $log -Pattern '^claude plugin install failed' -Quiet) {
      Say "! 看板装好了，但没能接进 Claude Code：在它里面还用不了 flow。运行 claude update 更新它，再运行一次同一行安装命令。原因写在 $log" "! The board is set up, but flow could not be added to Claude Code, so it does not work there yet. Run: claude update. Then run this same install line again. The reason is in $log"
    }
    & $python (Join-Path $flow 'plugin\install.py') open
    $opened = -not $LASTEXITCODE  # then the rest: on a slow line it takes long, and he can begin meanwhile
    # what prints a page as a PDF (plugin/scripts/printer.py): Edge is nearly always there. flow works without it, so nothing here stops the install
    if (Test-Path (Join-Path $flow 'plugin\scripts\printer.py')) {  # not in a version from before it
      Say '→ 准备存 PDF 要用的东西（电脑里有 Edge 或 Chrome 就用它，没有才下载一个小的）' '→ Getting what PDFs need (Edge or Chrome if you have it, else a small download)'
      & $python (Join-Path $flow 'plugin\scripts\printer.py')
      if ($LASTEXITCODE) { Say '! 存 PDF 要用的东西没装成。不影响用 flow，它过后会自己再试。' '! What PDFs need could not be put in. flow works without it and will try again by itself.' } else { Say '✓ 能存 PDF 了' '✓ PDFs can be made' }
    }
    if (-not $opened) { throw (&{ if ($zh) { '看板没有打开' } else { 'the board did not open' } }) }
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

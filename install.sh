#!/usr/bin/env bash
# flow's one-line install for Mac and Linux:
#   curl -fsSL https://raw.githubusercontent.com/BobbyYsq/flow/main/install.sh | bash
# It makes sure git and python3 are there, downloads flow, checks the download, and runs flow's own install.py, which
# says what it sets up; then what PDFs are made with. Nothing is sent anywhere, except when it fails and you say yes to telling flow's makers. Run again to repair or update. Everything is in a function called on
# the last line, so a download cut short runs nothing.
set -u
REPORT="${FLOW_FEEDBACK:-https://feedback.bobbyysq.com}"  # where a failed install can be told

case "${LC_ALL:-${LANG:-}} $(defaults read -g AppleLocale 2>/dev/null)" in *zh*) ZH=1 ;; *) ZH= ;; esac
say() { if [ -n "$ZH" ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }
stop() { say "✗ $1" "✗ $2"; say "  把这个窗口里的字复制给告诉你 flow 的人，就能帮你看。" "  Copy the text in this window to whoever told you about flow."; report "$2"; exit 1; }

report() {  # his yes first; the reason, the system and the end of the install's own log, without his folder and name
  case "$REPORT" in http*) ;; *) return ;; esac
  (: </dev/tty) 2>/dev/null || return
  say "把这个错误发给 flow 的作者吗？只有错误本身和系统版本。[回车 = 发，n = 不发]" "Send this error to flow's makers? Only the error and your system's version. [Enter = send, n = no]"
  local yes log text site id box; read -r yes </dev/tty; case "$yes" in n*|N*) return ;; esac
  log="${FLOW3_HOME:-$HOME/.flow3}/install.log"
  # what is his is taken out by the one list (plugin/scripts/feedback.py OUT), put in below by release.py
  box=$(uname -n | cut -d. -f1)
  text=$({ echo "$1"; [ -f "$log" ] && tail -20 "$log"; } | sed "s|$HOME|~|g; s|$(id -un)|[name]|g; s|${box:-::}|[name]|g" | sed -E -e 's%(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gsk_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|r8_[A-Za-z0-9]{20,}|pplx-[A-Za-z0-9_-]{20,}|nvapi-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|tskey-[A-Za-z0-9_-]+|glpat-[A-Za-z0-9_-]{16,}|xai-[A-Za-z0-9_]{20,}|[0-9a-f]{32}[.][A-Za-z0-9_]{8,}|eyJ[A-Za-z0-9_-]{10,}[.][A-Za-z0-9_-]{8,}[A-Za-z0-9_.-]*|AQ[.][A-Za-z0-9_-]{16,}|[0-9a-f]{32})%[key]%g' -e 's%~([/\\])[.](flow3|claude|codex|local)%@\1\2@%g' -e 's%(~|/Users/[^/[:space:]]+|/home/[^/[:space:]]+|/Volumes|/mnt|[A-Za-z]:)([/\\][^[:space:]/\\\"'"'"']+)+%[path]%g' -e 's%@([/\\])(flow3|claude|codex|local)@%~\1.\2%g' -e 's%[[:alnum:]_.+-]+@[[:alnum:]_-]+[.][[:alnum:]_.-]+%[mail]%g' -e 's%(https?://[^[:space:]/?#]+)[^[:space:])\"'"'"']*%\1%g' -e 's%[0-9]{1,3}([.][0-9]{1,3}){3}%[address]%g' -e 's%[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}%[key]%g' -e 's%[A-Za-z0-9_.-]{0,99}[A-Za-z0-9]{8,99}[0-9][A-Za-z0-9]{8,99}[A-Za-z0-9_.+/=-]{0,255}%[key]%g' | tail -c 1800 | tr -d '\000-\010\013-\037' | tr '\t' ' ' | sed 's/\\/\\\\/g; s/"/\\"/g' | awk '{printf "%s\\n", $0}')
  id=$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')
  for site in $REPORT; do
    printf '{"id":"%s","install":"install-%s","who":"","version":"install.sh","system":"%s","source":"install","text":"%s","at":"%s"}' \
      "$id" "$id" "$(uname -srm)" "$text" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" |
      curl -fsS -m 20 -o /dev/null -H 'content-type: application/json' --data-binary @- "${site%/}/report" 2>/dev/null &&
      { say "发出去了，谢谢。" "Sent, thank you."; return; }
  done
  say "没发出去。" "It could not be sent."
}

good_python() { python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; }
apple_stub() { [ "$(uname)" = Darwin ] && [ "$(command -v "$1")" = "/usr/bin/$1" ] && ! xcode-select -p >/dev/null 2>&1; }
have() { command -v "$1" >/dev/null 2>&1 && ! apple_stub "$1"; }
ready() { have git && have python3 && good_python; }

mac_tools() {  # Apple's own package holds both git and python3
  say "→ 需要苹果自己的开发工具（里面有 Git 和 Python）。屏幕上会弹出一个窗口，请点「安装」，再点「同意」。" \
      "→ Apple's developer tools are needed (they hold Git and Python). A window opens: click Install, then Agree."
  xcode-select --install >/dev/null 2>&1
  for _ in $(seq 1 720); do  # up to an hour: the download is large
    ready && { echo; return; }
    printf '.'; sleep 5
  done
  echo; stop "开发工具还没装好。装好后再运行一次同一行命令。" "The developer tools are not installed yet. Run the same line again once they are."
}

linux_tools() {
  say "→ 装 Git 和 Python（可能要输一次你的电脑密码）" "→ Installing Git and Python (it may ask for your password)"
  local up=""; [ "$(id -u)" = 0 ] || up=sudo
  if command -v apt-get >/dev/null; then $up apt-get update -q && $up apt-get install -y -q git python3 curl ca-certificates
  elif command -v dnf >/dev/null; then $up dnf install -y git python3 curl
  elif command -v pacman >/dev/null; then $up pacman -S --noconfirm --needed git python curl
  elif command -v zypper >/dev/null; then $up zypper -n install git python3 curl
  elif command -v apk >/dev/null; then $up apk add git python3 curl
  fi </dev/tty 2>&1
  ready || stop "没装上 Git 和 Python（要 3.9 以上）。请先装好它们，再运行同一行命令。" "Git and Python (3.9 or newer) could not be installed. Install them, then run the same line again."
}

pdf_tools() {  # what prints a page as a PDF (plugin/scripts/printer.py): flow works without it, so nothing here stops the install
  local up="" pdf="$1/plugin/scripts/printer.py"; [ -f "$pdf" ] || return 0  # a version from before it
  [ "$(id -u)" = 0 ] || up=sudo
  say "→ 准备存 PDF 要用的东西（电脑里有 Chrome 或 Edge 就用它，没有才下载一个小的）" "→ Getting what PDFs need (Chrome or Edge if you have it, else a small download)"
  if [ "$(uname)" = Linux ] && ! command -v apt-get >/dev/null && ! python3 -c "import sys; sys.path.insert(0, '$1/plugin/scripts'); import printer; sys.exit(not printer.browser())"; then
    # these have a Chromium of their own, with all it needs
    if command -v dnf >/dev/null; then $up dnf install -y chromium google-noto-sans-cjk-fonts
    elif command -v pacman >/dev/null; then $up pacman -S --noconfirm --needed chromium noto-fonts-cjk
    elif command -v zypper >/dev/null; then $up zypper -n install chromium google-noto-sans-cjk-fonts
    elif command -v apk >/dev/null; then $up apk add chromium font-noto-cjk
    fi </dev/tty 2>&1
  fi
  python3 "$pdf"
  if [ $? = 3 ] && command -v apt-get >/dev/null; then  # Debian and Ubuntu: the libraries it needs, and a font with Chinese in it. libasound2 by its new name first: on Ubuntu 24.04 the old one also gets a stand-in that lacks half of it
    $up apt-get satisfy -y -q "libnss3, libnspr4, libatk1.0-0, libatk-bridge2.0-0, libatspi2.0-0, libcups2, libdbus-1-3, libxkbcommon0, libxcomposite1, libxdamage1, libxext6, libxfixes3, libxrandr2, libgbm1, libasound2t64 | libasound2, libpango-1.0-0, libcairo2, fonts-noto-cjk" </dev/tty 2>&1
  fi
  if python3 "$pdf" >/dev/null 2>&1; then say "✓ 能存 PDF 了" "✓ PDFs can be made"
  else say "! 存 PDF 要用的东西没装成。不影响用 flow，它过后会自己再试。" "! What PDFs need could not be put in. flow works without it and will try again by itself."; fi
}

# macOS's own curl (8.14.1) says "well done" of an address that is not there when it may try again (--retry): a file that is there is what counts
bar() {  # a download he watches
  rm -f "$2"; if [ -t 2 ]; then curl -fL --progress-bar --connect-timeout 10 --retry 2 --speed-limit 5000 --speed-time 30 "$1" -o "$2"; else get "$1" "$2"; fi && [ -s "$2" ]; }
moving() {  # $1: what it is doing; the rest is run, with something that moves until it ends
  local what="$1" pid s=0; shift; "$@" & pid=$!
  while kill -0 "$pid" 2>/dev/null; do [ -t 1 ] && printf '\r  %s %s s ' "$what" "$s"; sleep 1; s=$((s+1)); done
  [ -t 1 ] && printf '\r\033[K'; wait "$pid"
}
get() { rm -f "$2"; curl -fsSL --connect-timeout 10 --retry 2 --speed-limit 5000 --speed-time 30 "$1" -o "$2" && [ -s "$2" ]; }

download() {  # the first place that gives both the version and a whole, unchanged package
  local place version sum zip
  for place in ${FLOW_SOURCE:-github}; do
    case $place in
      # these addresses are also in plugin/scripts/update.py (PLACES) and install.ps1
      github) get "https://raw.githubusercontent.com/BobbyYsq/flow/main/latest" "$TMP/latest" || continue ;;
      *) get "$place/latest" "$TMP/latest" || continue ;;
    esac
    version=$(sed -n 1p "$TMP/latest"); sum=$(sed -n 2p "$TMP/latest")
    case $place in
      github) zip="https://github.com/BobbyYsq/flow/releases/download/v$version/flow-install.zip" ;;  # the same package, counted as an install (update.py, NAMES)
      *) zip="$place/flow.zip" ;;
    esac
    say "→ 下载 flow $version" "→ Downloading flow $version"
    bar "$zip" "$TMP/flow.zip" || { [ "$place" = github ] && bar "${zip/-install/}" "$TMP/flow.zip"; } || continue
    python3 - "$TMP" "$sum" <<'PY' && return
import hashlib, sys, zipfile
folder, want = sys.argv[1:]
if hashlib.sha256(open(folder + "/flow.zip", "rb").read()).hexdigest() != want:
    sys.exit("the download does not match its fingerprint")
zipfile.ZipFile(folder + "/flow.zip").extractall(folder)
PY
  done
  stop "下载不下来。检查一下网络，再运行一次同一行命令。" "The download did not work. Check your network and run the same line again."
}

main() {
  TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
  say "安装 flow，大约 5～10 分钟。" "Installing flow, about 5 to 10 minutes."
  if ! ready; then
    case $(uname) in
      Darwin) mac_tools ;;
      Linux) linux_tools ;;
      *) stop "这个系统还不支持。Windows 请用 PowerShell 那一行。" "This system is not supported. On Windows use the PowerShell line." ;;
    esac
  fi
  say "✓ Git 和 Python 都有了" "✓ Git and Python are here"
  download
  say "→ 装好看板，接上你电脑里已有的 AI 工具" "→ Setting up the board and the AI tools you already have"
  local home="${FLOW3_HOME:-$HOME/.flow3}"; mkdir -p "$home"
  put_in() { python3 "$TMP/flow/plugin/install.py" >"$home/install.log" 2>&1; }
  if ! moving "$(say "正在装" "setting up")" put_in; then
    tail -20 "$home/install.log"; stop "安装中途出错了。" "The install stopped with an error."
  fi
  if grep -q '^claude plugin install failed' "$home/install.log"; then
    say "! 看板装好了，但没能接进 Claude Code：在它里面还用不了 flow。运行 claude update 更新它，再运行一次同一行安装命令。原因写在 $home/install.log" "! The board is set up, but flow could not be added to Claude Code, so it does not work there yet. Run: claude update. Then run this same install line again. The reason is in $home/install.log"
  fi
  local opened=1; python3 "$home/plugin/install.py" open || opened=
  pdf_tools "$home"  # after the board is open: on a slow line this takes long, and he can begin meanwhile
  [ -n "$opened" ] || stop "看板没有打开。" "The board did not open."
  say "✓ 装好了。浏览器里打开的就是 flow；以后点桌面上的 flow 图标。" "✓ Done. flow is open in your browser; from now on click the flow icon on your desktop."
}

main "$@"

"""Which files hold a key or a password (module moving): without his yes they stay on the old computer. A name says it, or what
stands in it. Not sure: it is held back and named to him, so he enters it again; a key sent unasked cannot be taken back."""
import re

import feedback

MOST = 2 << 20  # a file of settings is small; of a larger one only the name is looked at
NAME = re.compile(r"^\.env(\W.*|rc)?$|^\.dev\.vars|^\.(npmrc|yarnrc|netrc|pypirc|pgpass|htpasswd|git-credentials|s3cfg|boto)$|^_netrc$|\.(pem|key|p8|p12|pfx|jks|keystore|kdbx|ppk|ovpn|tfvars|tfstate)(\.\w+)?$|^id_(rsa|dsa|ecdsa|ed25519)$"
                  r"|(service[-_]?account|firebase-adminsdk|client[-_]?secret|credential|secret|passwords?|token)[^/]*\.(json|ya?ml|toml|ini|txt|cfg|conf|properties|plist)$|^(credentials|secrets|kubeconfig)$", re.I)
SHOWN = re.compile(r"example|sample|template", re.I)  # a .env.example holds no key
SETTINGS = re.compile(r"^\.[^.]+$|^[^.]+$|\.(json|jsonc|ya?ml|toml|ini|conf|cfg|properties|plist|xcconfig|env|local|sh|bat|cmd|ps1|txt)$", re.I)  # where a line «password = …» is a password, not a piece of program
LOOKS = re.compile(feedback.KEYS.encode())
SAID = re.compile(rb"""(?i)(api[_-]?key|secret|token|passw(or)?d|private[_-]?key|access[_-]?key|secret[_-]?key|auth[_-]?key|_auth|authorization)["']?\s*(?:[:=]|</key>\s*<string>)\s*["']?(?!\$|process\.|os\.|your|xxx|change|example|true\b|false\b|null\b|none\b)[^\s"',;{}<>$]{6,}""")
SIGNED = re.compile(rb"([a-z][a-z0-9+.-]*://)([^/@:\s\"']*)(:[^/@\s\"']*)?@", re.I)  # who signs in, inside an address, and with what
LINE = re.compile(rb"(?im)^[ \t]*[\w-]*(extraheader|passw(or)?d|pass|token|secret|api-?key)[ \t]*=(?:.*\\\r?\n)*.*(?:\r?\n|\Z)")  # of Git's settings


def _small(path):
    """What stands in a small file of text; b"" for any other."""
    try:
        if not path.is_file() or path.stat().st_size > MOST:
            return b""
        raw = path.read_bytes()
    except OSError:
        return b""
    return b"" if b"\0" in raw[:8192] else raw


def _unsigned(m):
    """An address without its password. Of a web address the name goes too (it can be the key); ssh://git@ needs its name."""
    return m[1] if m[1].lower().startswith(b"http") else m[1] + m[2] + b"@" if m[3] else m[0]


def holds(path):
    if SHOWN.search(path.name):
        return bool(LOOKS.search(_small(path)))
    if NAME.search(path.name):
        return path.is_file()
    raw = _small(path)
    return bool(LOOKS.search(raw) or SETTINGS.search(path.name) and (SAID.search(raw) or any(m[3] for m in SIGNED.finditer(raw))))


def git(path):
    """A file of Git's own (not what it keeps of the project) without the keys in it: the bytes when something was taken out,
    None when nothing was; False: a hook that holds one, which goes as a whole or not at all."""
    raw = _small(path)
    if path.parent.name == "hooks":
        return False if raw and holds(path) else None
    clean = SIGNED.sub(_unsigned, raw)
    if path.name in ("config", "config.worktree"):
        clean = b"".join(x for x in LINE.sub(b"", clean).splitlines(keepends=True) if not LOOKS.search(x))
    return clean if clean != raw else None

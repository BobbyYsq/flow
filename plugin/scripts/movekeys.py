"""Which of his own skills and rules for an AI hold a key or a password, and Git's settings without theirs (module moving): without
his yes they stay on the old computer. A name says it, or what stands in it. Not sure: it is held back and named to him, so he enters
it again; a key sent unasked cannot be taken back. Never asked of a project's files: how a password is written cannot all be known
(five tries, each time ways were found that it missed), so there he decides by what was never saved to Git."""
import re
import subprocess

import feedback

MOST = 2 << 20  # a file of settings is small; of a larger one only the name is looked at
LONG = 200 << 20  # of Git's own records: what it notes line by line grows with the years
NAME = re.compile(r"^\.env(\W.*|rc)?$|^\.dev\.vars|^\.(npmrc|yarnrc|netrc|pypirc|pgpass|htpasswd|git-credentials|s3cfg|boto)$|^_netrc$|\.(pem|key|p8|p12|pfx|jks|keystore|kdbx|ppk|ovpn|tfvars|tfstate)(\.\w+)?$|^id_(rsa|dsa|ecdsa|ed25519)$"
                  r"|(service[-_]?account|firebase-adminsdk|client[-_]?secret|credential|secret|passwords?|token)[^/]*\.(json|ya?ml|toml|ini|txt|cfg|conf|properties|plist)$|^(credentials|secrets|kubeconfig)$", re.I)
SHOWN = re.compile(r"example|sample|template", re.I)  # the name of a .env.example does not say that it holds a key
SETTINGS = re.compile(r"^\.[^.]+$|^[^.]+$|\.(json|jsonc|ya?ml|toml|ini|conf|cfg|properties|plist|xcconfig|env|local|sh|bat|cmd|ps1|txt)$", re.I)  # where a line «password = …» is a password; anywhere else (a program, an example) only a value that looks like one: _told
LOOKS = re.compile(feedback.KEYS.encode())
NAMED = rb"api[_-]?key|secret|token|passw(?:or)?d|passphrase|pwd|(?<![a-z])(?:pass|pw)(?![a-z])|(?-i:Pass(?![a-z]))|private[_-]?key|access[_-]?key|auth[_-]?key|_auth|authorization|credential"
SAID = re.compile(rb"""(?i)(?:%s)["']?[ \t]*(?:[:=]|</key>\s*<string>)[ \t]*(?!\$|process\.|os\.|your|xxx|change|example|true\b|false\b|null\b|none\b)[^\s"',;{}<>$]{4,}""" % NAMED)  # in settings: «password = …», with or without quotes
QUOTED = re.compile(rb"""(?i)(?:%s)\w*(?:["'`]\]?\s*,|(?!["'`]\s+[\w:-]+=)["'`]?(?:[^\n"'`;(){}]|\([^\n()]{0,80}\)|\{[^\n{}]{0,80}\}){0,40}?(?:[=:>|?]|\bor)|\()\s*["'`]{1,3}(?!\$[{(]|\$?[a-z_]+["'`]\s*:|\$[a-z_]+["`]|[{<%%]|your[ _-]|xxx|change[ _-]?me|example["'`])([^\s"'`]{4,})""" % NAMED)  # anywhere: such a name, something that gives it a value (= : => := || or, a comma after its own quotes, a call that sets it), a text in quotes. Which language it is, is not asked
SIGNED = re.compile(rb"([a-z][a-z0-9+.-]*://)([^/@:\s\"']*)(:[^/\s\"']*)?@", re.I)  # who signs in, inside an address, and with what
# What Git itself keeps in a .git folder, by its own names; anything else that lies there somebody put there
OBJECTS = re.compile(r"objects/([0-9a-f]{2}/[0-9a-f]{38,62}|pack/(pack-[0-9a-f]{40,64}\.(pack|idx|rev|bitmap|keep|promisor|mtimes)|multi-pack-index[\w.-]*)|info/(packs|alternates|commit-graph|commit-graphs/[\w.-]+))$|lfs/objects/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{64}$")
RECORDS = re.compile(r"(index|sharedindex\.[0-9a-f]{40,64}|packed-refs|shallow|commondir|gitdir|((ORIG|FETCH|MERGE|CHERRY_PICK|REVERT|REBASE|BISECT)_)?HEAD|MERGE_(MSG|MODE|RR|AUTOSTASH)|SQUASH_MSG|(COMMIT|TAG|NOTES)_EDITMSG|AUTO_MERGE|BISECT_(LOG|NAMES|START|TERMS|EXPECTED_REV|ANCESTORS_OK|RUN)|info/(sparse-checkout|refs)|sequencer/(todo|head|opts|abort-safety)|reftable/(tables\.list|0x[0-9a-f]+-0x[0-9a-f]+-[0-9a-f]+\.(ref|log))|rr-cache/[0-9a-f]{40,64}/(pre|post|this)image(\.\d+)?|rebase-merge/(git-rebase-todo(\.backup)?|done|author-script|head-name|onto|orig-head|msgnum|end|message(-squash|-fixup)?|patch|amend|autostash|stopped-sha|interactive|quiet|verbose|signoff|strategy(_opts)?|rewritten-(list|pending)|(no-)?keep_redundant_commits|(drop|keep)_redundant_commits|(no-)?reschedule-failed-exec|current-fixups|update-refs|refs-to-delete)|rebase-apply/(\d{4}|next|last|patch|author-script|final-commit|head-name|onto|orig-head|abort-safety|applying|rebasing|utf8|keep|scissors|quiet|sign|threeway|messageid|no_inbody_headers|quoted-cr|apply-opt|autostash|rewritten|original-commit|dirtyindex))$")
LOG = re.compile(rb"(?:[0-9a-f]{40,64} [0-9a-f]{40,64} [^\n]*(?:\n|\Z))*\Z")
REF = re.compile(rb"(ref: [^\n]{1,900}|[0-9a-f]{40,64})\s*$")
# The settings of a project's Git that say how it works. Any other may be a command or a header with a password in it, however written
SET = re.compile(r"(core\.(repositoryformatversion|filemode|bare|ignorecase|precomposeunicode|symlinks|autocrlf|eol|safecrlf|logallrefupdates|worktree|hookspath|longpaths|quotepath|sparsecheckout|sparsecheckoutcone)"
                 r"|remote\..+\.(url|pushurl|fetch|push|tagopt|prune|mirror|promisor|partialclonefilter|gh-resolved)|branch\..+\.(remote|merge|rebase|pushremote|vscode-merge-base|gh-merge-base)|submodule\.(.+\.)?(url|active|branch|ignore|recurse)"
                 r"|extensions\.\w+|user\.(name|email)|pull\.(rebase|ff)|push\.(default|autosetupremote)|fetch\.prune|init\.defaultbranch|gc\.auto)$", re.S)


def _text(path, most):
    """What stands in a file of text; None when it is no such file, or longer: unread is never taken for empty."""
    try:
        if not path.is_file() or path.stat().st_size > most:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):  # two bytes a letter, as Windows PowerShell writes: without the empty ones
        return raw.replace(b"\0", b"")
    return None if b"\0" in raw[:8192] else raw


def _unsigned(m):
    """An address without its password. Of a web address the name goes too (it can be the key); ssh://git@ needs its name."""
    return m[1] if m[1].lower().startswith(b"http") else m[1] + m[2] + b"@" if m[3] else m[0]


def _told(raw, plain):
    """A password written down in it, or an address with one in it. plain: a file of settings, or an example of one, where it needs
    no quotes. Not sure is yes: a wrong yes keeps back one file, named to him."""
    return bool(plain and SAID.search(raw) or QUOTED.search(raw)) or any(
        m[3] and (plain or not re.match(rb":[{$<%]", m[3])) for m in SIGNED.finditer(raw))


def holds(path):
    shown = SHOWN.search(path.name)
    if NAME.search(path.name) and not shown:
        return path.is_file()
    raw = _text(path, MOST) or b""
    return bool(LOOKS.search(raw) or _told(raw, shown or SETTINGS.search(path.name)))


def gits(top, path):
    """Of a file in this .git folder: "object" (what is saved), "settings", "record" (Git's own, about it), or None: not Git's. Read from the top,
    folder by folder: a branch may be named like any folder of Git's."""
    parts = path.relative_to(top).parts
    if not parts:  # .git is a file: it says where the folder is
        return "record" if re.match(rb"gitdir: [^\n]+\n?\Z", _text(path, MOST) or b"") else None
    while parts and parts[0] in ("modules", "worktrees"):  # another .git, of a project inside or a working copy
        n = 2 if parts[0] == "worktrees" else next((i for i in range(2, len(parts)) if all((top.joinpath(*parts[:i]) / x).exists() for x in ("HEAD", "config", "objects"))), 0)
        if not n:
            return None
        top, parts = top.joinpath(*parts[:n]), parts[n:]
    rel = "/".join(parts)
    if rel in ("config", "config.worktree"):
        return "settings"
    if OBJECTS.match(rel):
        return "object"
    if rel.startswith("refs/"):
        return "record" if REF.match(_text(path, MOST) or b"") else None
    if re.match(r"logs/(HEAD|refs/.+)$", rel):
        return "record" if LOG.match(_text(path, LONG) or b"no") else None
    return "record" if RECORDS.match(rel) and (rel == "index" or rel.startswith(("sharedindex.", "reftable/", "rr-cache/")) or _text(path, LONG) is not None) else None


def git(path, settings):
    """One of Git's records, or its settings, without the passwords in it: the bytes when something was taken out, None when nothing was."""
    if settings:
        try:
            r = subprocess.run(["git", "config", "--file", str(path), "--no-includes", "--list", "-z"], capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            return b""
        rows, out = r.stdout.decode("utf-8", "surrogateescape").split("\0")[:-1], []
        same = r.returncode == 0 and not re.search(rb"[#;]", path.read_bytes())  # a remark is no setting: Git does not list it
        for row in rows:
            key, has, value = row.partition("\n")
            clean = SIGNED.sub(_unsigned, value.encode("utf-8", "surrogateescape"))
            if re.match(rb"(?i)https?://", clean):
                clean = clean.partition(b"?")[0]
            if not SET.match(key) or SIGNED.search(key.encode("utf-8", "surrogateescape")) or LOOKS.search(clean):
                same = False
                continue
            same = same and clean == value.encode("utf-8", "surrogateescape")
            section, _, name = key.rpartition(".")
            section, sub, title = section.partition(".")
            quoted = lambda x: x.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            out.append(f"[{section}{' ' + chr(34) + quoted(title) + chr(34) if sub else ''}]\n\t{name}" + (f' = "{quoted(clean.decode("utf-8", "surrogateescape"))}"' if has else "") + "\n")
        return None if same else "".join(out).encode("utf-8", "surrogateescape")
    raw = _text(path, LONG) or b""
    clean = SIGNED.sub(_unsigned, raw)
    return clean if clean != raw else None

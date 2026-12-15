"""「Use on your phone」 up to where only the person can go on: Tailscale is installed for real and its sign-in page is there
(run by install.yml on a new computer). With "install", flow's own install button does the installing."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".flow3" / "plugin" / "scripts"))
import remote  # noqa: E402

bad = 0


def ok(what, good, more=""):
    global bad
    bad += not good
    print("PASS" if good else "FAIL", what, "" if good else more, flush=True)


if "install" in sys.argv:
    ok("the page says: install", remote.status(8871)["step"] == "install", str(remote.status(8871)))
    said = remote.install()
    ok("Tailscale installed by flow, its signature checked", said is None, str(said))
for _ in range(60):
    s = remote.status(8871)
    if s["step"] == "login":
        break
    time.sleep(2)
ok("next step: sign in", s["step"] == "login", str(s) + str(remote.tailscale("status")))
if not s["command"]:  # on Linux the line he ran already asked
    remote.login()
for _ in range(30):
    s = remote.status(8871)
    if s["link"]:
        break
    time.sleep(2)
ok("Tailscale's sign-in page is there to open", s["link"].startswith("https://login.tailscale.com/"), str(s) + str(remote.tailscale("status")))
sys.exit(bool(bad))

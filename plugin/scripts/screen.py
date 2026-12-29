"""A web page as he sees it, worked by hand: one command, one tap, one picture back. Module screen-walk.

For an AI that looks at a screen for him (skill `look`): it gets pictures and what the page itself complained of, never its elements or
its code. A phone is shown as an iPhone shows it: its keyboard and the bar at its bottom are drawn in, as no browser on a computer has them.

The browser stays open between the commands: `open` starts this file once more (serve), which holds it and answers the later ones, until
`close` or half an hour without a command. It has a profile of its own, without his logins, and goes to no other site than the one opened."""
import base64
import hashlib
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
from multiprocessing.connection import Client, Listener
from pathlib import Path

import flowhome
import printer

HELP = """python3 screen.py <folder> <command>      pictures go to <folder>/shots
  open <address> [computer] [dark] [zh-CN]   a phone (780x1688 pixels in a picture), or a computer (1280x800); a language: what the browser says it speaks
  shot                      the screen now
  tap X Y                   a finger, on a computer the mouse. X and Y: pixels of the last picture
  type <words>              where the cursor is (tap the box first)
  key Enter                 also Backspace, Escape, Tab
  pick <what>               from a list or a calendar that opened (you are told when one does)
  swipe X1 Y1 X2 Y2         a finger from one place to the other; on a computer the wheel
  back                      the browser's back
  film tap X Y              the same, and two pictures: the 1.5 seconds after it as many small ones, to see it move, then the screen where it came to rest (also swipe, key, back)
  yes | no                  answers a box of the browser itself
  close                     when done
Each command says where its picture is; open that and look at it."""
WIDE, HIGH, KEYS, BAR = 390, 844, 336, 34  # an iPhone in points: its screen, its keyboard, the bar at its bottom
IDLE = 1800
FIELD = "textarea,[contenteditable],input:not([type=checkbox],[type=radio],[type=file],[type=button],[type=submit],[type=range],[type=color],[type=date],[type=time],[type=month],[type=week],[type=datetime-local])"
# What a phone or a computer shows a list or a calendar of its own for, which is in no picture: told in words, answered with pick
PICKS = "select:not([multiple]),input:is([type=date],[type=time],[type=month],[type=week],[type=datetime-local],[type=color])"
OPENS = f"""(e=>{{e=e?.closest({PICKS!r});if(!e||e.disabled||e.readOnly)return null;e.focus();window.PICKED=e;return e.options?'its own list opens: '+[...e.options].map((o,i)=>`${{i+1}} 「${{o.text.trim()}}」${{o.selected?' (chosen now)':''}}${{o.disabled?' (cannot be chosen)':''}}`).join(', ')+'. Choose with: pick <its number>'
:`its own box to choose a ${{e.type}} opens${{e.value?', now '+e.value:''}}. Choose with: pick ${{{{date:'2026-12-28',time:'14:30',month:'2026-12',week:'2026-W52',color:'#ff8800'}}[e.type]||'2026-12-28T14:30'}}`}})"""
PICK = """(v=>{const e=window.PICKED;if(!e?.isConnected)return 'nothing to choose from is open: tap it first';if(e.options){const o=e.options[v-1];if(!o||o.disabled)return 'that cannot be chosen';e.selectedIndex=v-1}
else{const old=e.value;Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,v);if(e.value!==v){e.value=old;return 'it does not take that'}}
window.PICKED=null;for(const n of ['input','change'])e.dispatchEvent(new Event(n,{bubbles:true}));return ''})"""
# The area an iPhone still shows above its keyboard, told to the page as an iPhone tells it: the window keeps its size, visualViewport
# does not, and places are counted from what he sees (measured on iOS 26.5, 2026-12-28; APPLE = 0: as other browsers count them).
HAND = """(()=>{const v=new EventTarget();Object.assign(v,{offsetTop:0,offsetLeft:0,scale:1,pageTop:0});let up=0;Object.defineProperties(v,{height:{get:()=>innerHeight-up},width:{get:()=>innerWidth}});Object.defineProperty(window,'visualViewport',{value:v});
const R=Element.prototype.getBoundingClientRect;Element.prototype.getBoundingClientRect=function(){const r=R.call(this);return new DOMRect(r.x,r.y-((window.APPLE??1)?v.offsetTop:0),r.width,r.height)};
window.REAL=e=>R.call(e);window.KEYB=(h,o)=>{if(up===h&&v.offsetTop===o)return;up=h;v.offsetTop=o;v.dispatchEvent(new Event('resize'));v.dispatchEvent(new Event('scroll'))}})()"""
STYLE = f"""*{{margin:0;box-sizing:border-box}}.p{{position:relative;width:{WIDE}px;height:{HIGH}px;overflow:hidden}}.p img{{position:absolute;left:0;width:{WIDE}px}}
.k{{position:absolute;left:0;right:0;bottom:0;height:{KEYS}px;background:#d1d3d9;padding:46px 4px 0;font:20px sans-serif}}.r{{display:flex;gap:5px;margin:0 2px 11px}}
.r i{{flex:1;height:42px;background:#fff;border-radius:5px;text-align:center;line-height:42px;font-style:normal;color:#000}}
.b{{position:absolute;left:50%;bottom:8px;width:134px;height:5px;margin-left:-67px;border-radius:3px;background:#000;box-shadow:0 0 0 .5px #fff8}}
.f{{display:flex;flex-wrap:wrap;gap:8px;padding:8px;background:#777;width:1020px}}.f>div{{color:#fff;font:14px sans-serif}}.f .p{{zoom:.62}}.f>div>img{{width:485px;display:block}}"""
ROW = "<div class=r>{}</div>".format
BOARD = "".join(ROW("".join(f"<i>{c}</i>" for c in row)) for row in ("qwertyuiop", "asdfghjkl", "zxcvbnm")) + ROW("<i>123</i><i style='flex:3'></i><i>⏎</i>")
PAD = "".join(ROW("".join(f"<i>{c}</i>" for c in row)) for row in ("123", "456", "789", ".0⌫"))  # what an iPhone brings for a box that asks for a number
CODES = {"Enter": (13, "\r"), "Backspace": (8, ""), "Escape": (27, ""), "Tab": (9, "")}


class Wire:
    """The browser's own line for programs (DevTools), over two pipes only it and this program hold: a port of it would let every program
    on this computer read his files through it. What is asked of the browser, and what it tells by itself, given to `heard`."""

    def __init__(self, line, heard):
        self.read, self.write = line
        self.heard, self.lock, self.last, self.answers, self.new, self.gone = heard, threading.Lock(), 0, {}, threading.Condition(), False
        threading.Thread(target=self._listen, daemon=True).start()

    def tell(self, does, session=None, **more):
        """Asked, not waited for. Its number."""
        with self.lock:
            self.last += 1
            self.write.write(json.dumps({"id": self.last, "method": does, "params": more, **({"sessionId": session} if session else {})}).encode() + b"\0")
            self.write.flush()
            return self.last

    def ask(self, does, session=None, **more):
        n = self.tell(does, session, **more)
        with self.new:
            self.new.wait_for(lambda: n in self.answers or self.gone, 20)
            if n not in self.answers:
                raise OSError("the browser is gone") if self.gone else TimeoutError(f"no answer to {does}")
            said = self.answers.pop(n)
            self.answers = {k: v for k, v in self.answers.items() if k > n}  # what nobody waited for
        if "error" in said:
            raise OSError(said["error"].get("message"))
        return said["result"]

    def _listen(self):
        whole = b""
        try:
            while part := self.read.read1(1 << 20):
                *done, whole = (whole + part).split(b"\0") if b"\0" in part else (whole + part,)
                for one in done:
                    said = json.loads(one)
                    if "id" in said:
                        with self.new:
                            self.answers[said["id"]] = said
                            self.new.notify_all()
                    else:
                        self.heard(said["method"], said.get("params", {}), said.get("sessionId"))
        except (OSError, ValueError):
            pass  # it was closed
        with self.new:
            self.gone = True
            self.new.notify_all()


def _start(line):
    """The browser started, and the two ends of its pipes that are ours."""
    its_in, ours_out = os.pipe()
    ours_in, its_out = os.pipe()
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        import msvcrt
        ends = [msvcrt.get_osfhandle(e) for e in (its_in, its_out)]
        for e in ends:
            os.set_handle_inheritable(e, True)
        b = subprocess.Popen([*line[:-1], f"--remote-debugging-io-pipes={ends[0]},{ends[1]}", line[-1]], startupinfo=subprocess.STARTUPINFO(lpAttributeList={"handle_list": ends}), **quiet)
    else:
        import fcntl
        ends = [fcntl.fcntl(e, fcntl.F_DUPFD, 10) for e in (its_in, its_out)]  # out of the way of 3 and 4, where it looks for them

        def place():
            os.dup2(ends[0], 3)
            os.dup2(ends[1], 4)
        b = subprocess.Popen(line, preexec_fn=place, pass_fds=(3, 4), **quiet)
        for e in ends:
            os.close(e)
    os.close(its_in)
    os.close(its_out)
    return b, (os.fdopen(ours_in, "rb"), os.fdopen(ours_out, "wb"))


class Screen:
    """One page on one kind of screen, and what a hand does to it."""

    def __init__(self, line, folder, address, computer, dark, speaks):
        self.shots, self.computer, self.home = folder / "shots", computer, _site(address)
        self.keys, self.push, self.cover, self.box, self.notes, self.loading, self.seen, self.pad = 0, 0, True, None, [], set(), [], False  # keys: how high the keyboard is; push: how far the page is pushed up by it; pad: it has only numbers
        self.shots.mkdir(parents=True, exist_ok=True)
        self.n = max((int(p.stem) for p in self.shots.glob("*.png") if p.stem.isdigit()), default=0)
        self.page = self.table = None
        self.wire = Wire(line, self._heard)
        self.main, self.page = self._tab()
        self.paper, self.table = self._tab()  # where a picture is put together
        do = self.do
        for part in ("Page", "Runtime", "Log"):
            do(part + ".enable")
        do("Page.setInterceptFileChooserDialog", enabled=True)
        do("Fetch.enable", patterns=[{"urlPattern": "*", "resourceType": "Document"}])
        self.wire.ask("Browser.setDownloadBehavior", behavior="deny", eventsEnabled=True)
        self.wire.ask("Target.setDiscoverTargets", discover=True)
        do("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if dark else "light"}])
        agent = self.wire.ask("Browser.getVersion")["userAgent"].replace("Headless", "")
        if not computer:
            agent = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.5 Mobile/15E148 Safari/604.1"
            do("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
            do("Page.addScriptToEvaluateOnNewDocument", source=HAND)
        do("Emulation.setUserAgentOverride", userAgent=agent, platform="" if computer else "iPhone", **({"acceptLanguage": speaks} if speaks else {}))
        self._size()
        if why := do("Page.navigate", url=address).get("errorText"):
            raise OSError(f"{address}: {why}")
        self._settle()

    def do(self, what, **more):
        return self.wire.ask(what, self.page, **more)

    def js(self, code):
        said = self.do("Runtime.evaluate", expression=code, returnByValue=True, awaitPromise=True)
        return said["result"].get("value")

    def _tab(self):
        at = self.wire.ask("Target.createTarget", url="about:blank")["targetId"]
        return at, self.wire.ask("Target.attachToTarget", targetId=at, flatten=True)["sessionId"]

    def _size(self):
        high = 800 if self.computer else HIGH if self.cover else HIGH - BAR  # a page that does not say it fills the whole screen ends above the bar
        self.do("Emulation.setDeviceMetricsOverride", width=1280 if self.computer else WIDE, height=high, deviceScaleFactor=1 if self.computer else 2, mobile=not self.computer)
        if not self.computer:
            self.do("Emulation.setSafeAreaInsetsOverride", insets={"bottom": BAR if self.cover else 0})

    def _heard(self, what, p, session):
        """What the browser tells by itself, on the listening thread: it asks, and never waits for the answer."""
        tell = self.wire.tell
        if what == "Target.targetCreated" and p["targetInfo"].get("openerId") == self.main:
            tell("Target.closeTarget", targetId=p["targetInfo"]["targetId"])
        elif what == "Browser.downloadWillBegin":
            self.notes.append(f"a file would be saved: {p['suggestedFilename']} (not saved here)")
        elif session != self.page or not session:
            return
        elif what == "Page.windowOpen":
            here = _site(p["url"]) == self.home
            self.notes.append(f"it opens in a new tab: {p['url']} " + ("(shown here in the same one)" if here else "(another site, not followed)"))
            if here:
                tell("Page.navigate", session, url=p["url"])
        elif what == "Fetch.requestPaused":
            out = p["frameId"] == self.main and _site(p["request"]["url"]) != self.home
            if out:
                self.notes.append(f"it goes to another site, not followed: {p['request']['url'][:200]}")
            tell("Fetch.failRequest" if out else "Fetch.continueRequest", session, requestId=p["requestId"], **({"errorReason": "Aborted"} if out else {}))
        elif what == "Page.screencastFrame":
            tell("Page.screencastFrameAck", session, sessionId=p["sessionId"])
            self.seen.append((time.time(), p["data"]))
        elif what == "Page.javascriptDialogOpening":
            self.box = f"the browser's own box ({p['type']}): 「{p['message']}」 answer it with yes or no"
        elif what == "Page.javascriptDialogClosed":
            self.box = None
        elif what == "Page.fileChooserOpened":
            self.notes.append("the phone's own list to pick a file opens (nothing can be picked here)")
        elif what == "Page.frameStartedLoading":
            self.loading.add(p["frameId"])
        elif what == "Page.frameStoppedLoading":
            self.loading.discard(p["frameId"])
        elif what == "Runtime.exceptionThrown":
            d = p["exceptionDetails"]
            self.notes.append("the page's error: " + (d.get("exception", {}).get("description") or d["text"])[:300])
        elif what == "Log.entryAdded" and p["entry"]["level"] == "error":
            self.notes.append(f"the page's error: {p['entry']['text'][:200]} {p['entry'].get('url', '')[:200]}")

    def _settle(self):
        time.sleep(1.1)
        end = time.time() + 15
        while self.main in self.loading and not self.box and time.time() < end:
            time.sleep(.1)
        if self.main in self.loading and not self.box:
            self.notes.append("still loading after 15 seconds")

    def _keyboard(self, touched=False):
        """Up when he tapped the box himself: a program that enters a box brings none, as on an iPhone. Down when no box is entered."""
        if self.computer:
            return
        low = self.js(f"(()=>{{const a=document.activeElement;return a&&a.matches({FIELD!r})&&!a.readOnly?REAL(a).bottom:null}})()")
        if low is None:
            self.keys = self.push = 0
        elif touched and not self.keys:
            self.keys, self.push = KEYS, max(0, min(KEYS, round(low + 40 - (HIGH - KEYS))))
        self.pad = bool(self.keys and self.js("/^(numeric|decimal|tel)$/.test(document.activeElement.inputMode)||document.activeElement.type==='tel'"))
        self.js(f"window.KEYB?.({self.keys},{self.push})")

    def _snap(self):
        """The screen as it stands. Only of a page that has settled: one that changes to another meanwhile never answers, and its tab takes no tap from then on."""
        try:
            return self.do("Page.captureScreenshot", format="jpeg", quality=88)["data"]
        except TimeoutError:
            raise OSError("the page changed while its picture was taken, and this browser takes no more taps: open the address again (not a fault of the page)") from None

    def _moving(self, long):
        """What the browser draws meanwhile, sent by itself: [(seconds, picture)]. It goes on when the page changes to another."""
        self.seen, began = [], time.time()
        self.do("Page.startScreencast", format="jpeg", quality=88)
        while time.time() - began < long and not self.box:
            time.sleep(.05)
        self.wire.tell("Page.stopScreencast", self.page)
        return [(at - began, data) for at, data in self.seen]

    def _drawn(self, data):
        """One picture as the whole phone shows it."""
        if self.computer:
            return f"<img src='data:image/jpeg;base64,{data}'>"
        return f"<div class=p><img style='top:{-self.push}px' src='data:image/jpeg;base64,{data}'>{f'<div class=k>{PAD if self.pad else BOARD}</div>' if self.keys else ''}<div class=b></div></div>"

    def _picture(self, html, wide, high=0):
        ask, on = self.wire.ask, self.table
        ask("Emulation.setDeviceMetricsOverride", on, width=wide, height=high or 100, deviceScaleFactor=1 if self.computer or not high else 2, mobile=False)
        ask("Page.setDocumentContent", on, frameId=self.paper, html=f"<!doctype html><meta charset=utf-8><style>{STYLE}</style>{html}")
        ask("Runtime.evaluate", on, expression="Promise.all([...document.images].map(i=>i.decode()))", awaitPromise=True)
        high = high or ask("Runtime.evaluate", on, expression="Math.ceil(document.body.getBoundingClientRect().height)", returnByValue=True)["result"]["value"]
        got = ask("Page.captureScreenshot", on, format="png", captureBeyondViewport=True, clip={"x": 0, "y": 0, "width": wide, "height": high, "scale": 1})
        self.n += 1
        at = self.shots / f"{self.n:03d}.png"
        at.write_bytes(base64.b64decode(got["data"]))
        return str(at)

    def act(self, a):
        """What the hand does; a text when it cannot."""
        c, n = a[0], [float(v) / (1 if self.computer else 2) for v in a[1:]] if a[0] in ("tap", "swipe") else []
        if len(n) != {"tap": 2, "swipe": 4}.get(c, 0):
            return HELP
        if c == "tap":
            x, y = n
            if self.keys and y > HIGH - KEYS:
                return "that is the keyboard: use type, or key Enter"
            y += self.push
            if opens := self.js(f"{OPENS}(document.elementFromPoint({x},{y}))"):
                self.notes.append(opens)
                return ""
            box = self.js(f"!!document.elementFromPoint({x},{y})?.closest({FIELD!r})")  # looked at first: the box may move once it is entered
            if self.computer:
                for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
                    self._hand("Input.dispatchMouseEvent", type=kind, x=x, y=y, **({"button": "left", "clickCount": 1} if kind != "mouseMoved" else {}))
            else:
                self._hand("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
                self._hand("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
                time.sleep(.05)
                if not self.box:
                    self._keyboard(box)
        elif c == "swipe":
            x, y, x2, y2 = n
            self._hand("Input.synthesizeScrollGesture", x=x, y=y + self.push, xDistance=x2 - x, yDistance=y2 - y, speed=1200, gestureSourceType="mouse" if self.computer else "touch")
        elif c == "pick":
            return self.js(f"{PICK}({json.dumps(' '.join(a[1:]))})")
        elif c == "type":
            if not self.computer and not self.keys:
                return "there is no keyboard: tap a box first"
            self.do("Input.insertText", text=" ".join(a[1:]))
        elif c == "key" and len(a) == 2 and a[1] in CODES:
            code, text = CODES[a[1]]
            for kind in ("keyDown", "keyUp"):
                self._hand("Input.dispatchKeyEvent", type=kind, key=a[1], code=a[1], windowsVirtualKeyCode=code, **({"text": text} if text and kind == "keyDown" else {}))
        elif c == "back":
            past = self.do("Page.getNavigationHistory")
            if past["currentIndex"] < 2:  # before the first page there is only the empty one
                return "there is no page to go back to"
            self.do("Page.navigateToHistoryEntry", entryId=past["entries"][past["currentIndex"] - 1]["id"])
            self.keys = self.push = 0
        elif c in ("yes", "no"):
            if not self.box:
                return "no box of the browser is open"
            self.do("Page.handleJavaScriptDialog", accept=c == "yes", promptText=" ".join(a[1:]))
        elif c != "shot":
            return HELP
        return ""

    def _hand(self, what, **more):
        """Not waited for longer than a box of the browser lets it: while one is open, what opened it gets no answer."""
        n = self.wire.tell(what, self.page, **more)
        with self.wire.new:
            self.wire.new.wait_for(lambda: n in self.wire.answers or self.box, 20)

    def command(self, a):
        film = a[:1] == ["film"]
        a = a[1:] if film else a
        if not a:
            return HELP
        if self.box and a[0] not in ("yes", "no"):
            return self.box
        why = self.act(a)
        if why:
            return why
        at = []
        if film and not self.box:
            seen = self._moving(1.5)
            seen = seen[::max(1, -(-len(seen) // 10))] + (seen[-1:] if (len(seen) - 1) % max(1, -(-len(seen) // 10)) else [])  # the last one too: where it comes to rest
            at.append(self._picture("<div class=f>" + "".join(f"<div>{t:.2f} s{self._drawn(data)}</div>" for t, data in seen) + "</div>", 1020))
        if a[0] != "shot":
            self._settle()
        if not self.box:
            cover = bool(self.js("/viewport-fit\\s*=\\s*cover/.test(document.querySelector('meta[name=viewport]')?.content||'')"))
            if cover != self.cover:
                self.cover = cover
                self._size()
                time.sleep(.3)
            self._keyboard()
            at.append(self._picture(self._drawn(self._snap()), *((1280, 800) if self.computer else (WIDE, HIGH))))
        notes, self.notes = self.notes, []
        return "\n".join([*at, *([self.box] if self.box else []), *dict.fromkeys(notes)])


def _site(address):
    at = urllib.parse.urlsplit(address)
    return at.scheme, at.netloc


def _place(folder):
    """Where the open browser of this folder keeps its things: not beside the pictures, which are kept."""
    return flowhome.HOME / "screen" / hashlib.sha256(str(folder).encode()).hexdigest()[:16]


def _say(folder, words):
    """A command to the one that holds the browser of this folder; None: there is none."""
    try:
        at = json.loads((_place(folder) / "open.json").read_text(encoding="utf-8"))
        with Client(("127.0.0.1", at["port"]), authkey=bytes.fromhex(at["key"])) as c:
            c.send(words)
            return c.recv()
    except PermissionError:  # a read-only sandbox (Codex's) keeps the AI from this computer's own network too
        return "blocked: this AI may not reach the open browser; it needs a run that may use this computer's network (skill look)"
    except (OSError, EOFError, ValueError):
        return None


def serve(folder, address, *how):
    """Holds the browser and does what is said, one command after another."""
    own = _place(folder)
    b, line = _start([*printer.start(printer.browser()), f"--user-data-dir={own / 'profile'}", "--remote-debugging-pipe", "--mute-audio", "about:blank"])

    def end(*_):
        b.terminate()
        try:
            b.wait(10)
        except subprocess.TimeoutExpired:
            b.kill()
            b.wait()
        shutil.rmtree(own, ignore_errors=True)
        os._exit(0)
    signal.signal(signal.SIGTERM, end)
    try:
        speaks = next((h for h in how if h not in ("computer", "dark")), "")
        screen = Screen(line, folder, address, "computer" in how, "dark" in how, speaks)
        key = secrets.token_hex(24)
        door = Listener(("127.0.0.1", 0), authkey=bytes.fromhex(key))
        (own / "open.tmp").write_text(json.dumps({"port": door.address[1], "key": key}), encoding="utf-8")
        os.replace(own / "open.tmp", own / "open.json")
        while True:
            idle = threading.Timer(IDLE, end)
            idle.daemon = True
            idle.start()
            try:
                with door.accept() as c:
                    said = c.recv()
                    idle.cancel()
                    if said == ["close"]:
                        c.send("closed")
                        break
                    try:
                        c.send(screen.command(said))
                    except (OSError, ValueError, KeyError) as e:
                        c.send(f"not done: {e}")
            except Exception as e:  # noqa: BLE001  one that is not ours knocked, or went away: the browser stays for the next command
                print(repr(e), file=sys.stderr, flush=True)
            idle.cancel()
    except Exception as e:  # noqa: BLE001  whoever opened it reads this
        (own / "why").write_text(str(e), encoding="utf-8")
        b.kill()
        b.wait()
        os._exit(1)
    end()


def begin(folder, address, how):
    """The browser opened with this address, and its first picture."""
    if _site(address)[0] not in ("http", "https", "file"):
        return "an address begins with http://, https:// or file://"
    if not printer.browser():
        return f"there is no browser here yet: python3 {flowhome.tilde(flowhome.PLUGIN / 'scripts' / 'printer.py')} fetches one"
    _say(folder, ["close"])  # one still open for this folder
    own = _place(folder)
    for _ in range(50):
        if not own.exists():
            break
        time.sleep(.1)
    shutil.rmtree(own, ignore_errors=True)
    own.mkdir(parents=True, mode=0o700)
    with open(own / "log", "w") as log:
        p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), str(folder), "serve", address, *how], stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                             **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}))
    while not (own / "open.json").exists():
        if p.poll() is not None:
            said = own / "why"
            said = said.read_text(encoding="utf-8") if said.exists() else (own / "log").read_text(encoding="utf-8", errors="replace")[-500:]
            shutil.rmtree(own, ignore_errors=True)
            return "it did not open: " + said
        time.sleep(.1)
    return _say(folder, ["shot"])


def main(a):
    if len(a) < 2 or a[1] == "open" and len(a) < 3:
        return HELP
    folder, does, more = Path(a[0]).resolve(), a[1], a[2:]
    if does == "serve":
        return serve(folder, *more)
    if does == "open":
        return begin(folder, more[0], more[1:])
    said = _say(folder, [does, *more])
    return "nothing is open here: open <address> first" if said is None else said


if __name__ == "__main__":
    print(main(sys.argv[1:]))

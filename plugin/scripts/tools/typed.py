"""Words typed into a program's own terminal screen, as he would type them: for a tool whose running chat takes words no
other way (Claude's background chats). Knows nothing of whose words they are or which program it is: the tool says how
to open it, when it is ready, whether Enter may be pressed now, and whether the words arrived."""
import contextlib
import os
import select
import signal
import struct
import time

try:
    import fcntl
    import pty
    import termios
except ImportError:  # Windows has none of these
    pty = None

CAN = pty is not None
STASH, NEWLINE, ENTER = b"\x13", b"\n", b"\r"  # Ctrl+S puts away what he had half typed there (Claude brings it back after the send); Ctrl+J: a new line, not sent
PIECE = 300  # letters put in at once: a long or many-lined paste is marked by Claude as copied from elsewhere, not said by him


def pieces(text):
    """The keys that write text: every line in small pastes, a new line between them."""
    for i, line in enumerate(text.splitlines()):
        first = NEWLINE if i else b""
        for n in range(0, len(line) or 1, PIECE):
            part = line[n:n + PIECE].encode()
            yield first + (b"\x1b[200~" + part + b"\x1b[201~" if part else b"")
            first = b""


def type_into(cmd, cwd, env, text, ready, may, arrived, wait=15):
    """Open cmd on a screen of its own, write text, press Enter, close the screen again. ready: bytes on its screen that
    say it takes keys; may(): asked right before Enter; arrived(): asked until it says yes or `wait` seconds passed.
    "in" (arrived), "no" (Enter was never pressed: nothing was said), "unsure" (sent, not seen arriving: never send it
    again by itself)."""
    pid, fd = pty.fork()
    if pid == 0:
        try:
            os.chdir(cwd)
            os.execvpe(cmd[0], cmd, {**env, "TERM": "xterm-256color"})
        finally:
            os._exit(127)
    seen, sent = b"", False

    def look(most, quiet):
        """Read its screen for `most` seconds, or until nothing came for `quiet`. False: it closed."""
        nonlocal seen
        end = time.time() + most
        while time.time() < end:
            if not select.select([fd], [], [], quiet)[0]:
                return True
            try:
                part = os.read(fd, 65536)
            except OSError:
                part = b""
            if not part:
                return False
            seen = (seen + part)[-200_000:]
        return True

    try:
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 160, 0, 0))
        end = time.time() + wait
        while ready not in seen:
            if time.time() > end or not look(1, 0.3):
                return "no"
        look(1, 0.3)  # until it has drawn itself
        os.write(fd, STASH)
        look(0.3, 0.3)
        for keys in pieces(text):
            os.write(fd, keys)
            look(0.03, 0.02)
        look(0.6, 0.3)
        if not may():
            return "no"
        sent = True
        os.write(fd, ENTER)
        end = time.time() + wait
        while time.time() < end:
            if arrived():
                return "in"
            look(0.3, 0.3)
        return "in" if arrived() else "unsure"
    except OSError:  # its screen closed under it
        return "unsure" if sent else "no"
    finally:
        with contextlib.suppress(OSError):
            os.close(fd)  # its screen goes away; the chat itself runs on
        with contextlib.suppress(OSError):
            os.kill(pid, signal.SIGTERM)
        with contextlib.suppress(OSError):
            os.waitpid(pid, 0)

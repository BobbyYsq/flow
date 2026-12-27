"""Words typed into a program's own terminal screen, as he would type them: for a tool whose running chat takes words no
other way (Claude's background chats). Knows nothing of whose words they are or which program it is: the tool says how
to open it, when it is ready, whether Enter may be pressed now, and whether the words arrived."""
import contextlib
import os
import select
import signal
import struct
import time

if os.name == "nt":
    from tools.conpty import CAN, Screen
else:
    import fcntl
    import pty
    import termios
    CAN = True

    class Screen:
        """A program on a screen of its own (Mac, Linux; conpty.py is the one for Windows). An OSError: it closed."""

        def __init__(self, cmd, cwd, env, rows, cols):
            self._pid, self._fd = pty.fork()
            if self._pid == 0:
                try:
                    os.chdir(cwd)
                    os.execvpe(cmd[0], cmd, env)
                finally:
                    os._exit(127)
            with contextlib.suppress(OSError):
                fcntl.ioctl(self._fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

        def read(self, seconds):
            """What it wrote; None: nothing for so long; b"": it is closed."""
            if not select.select([self._fd], [], [], seconds)[0]:
                return None
            try:
                return os.read(self._fd, 65536)
            except OSError:
                return b""

        def write(self, data):
            os.write(self._fd, data)

        def close(self):
            with contextlib.suppress(OSError):
                os.close(self._fd)
            with contextlib.suppress(OSError):
                os.kill(self._pid, signal.SIGTERM)
            with contextlib.suppress(OSError):
                os.waitpid(self._pid, 0)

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
    try:
        screen = Screen(cmd, cwd, {**env, "TERM": "xterm-256color"}, 50, 160)
    except OSError:
        return "no"
    seen, sent = b"", False

    def look(most, quiet):
        """Read its screen for `most` seconds, or until nothing came for `quiet`. False: it closed."""
        nonlocal seen
        end = time.time() + most
        while time.time() < end:
            part = screen.read(quiet)
            if part is None:
                return True
            if not part:
                return False
            seen = (seen + part)[-200_000:]
        return True

    try:
        end = time.time() + wait
        while ready not in seen:
            if time.time() > end or not look(1, 0.3):
                return "no"
        look(1, 0.3)  # until it has drawn itself
        screen.write(STASH)
        look(0.3, 0.3)
        for keys in pieces(text):
            screen.write(keys)
            look(0.03, 0.02)
        look(0.6, 0.3)
        if not may():
            return "no"
        sent = True
        screen.write(ENTER)
        end = time.time() + wait
        while time.time() < end:
            if arrived():
                return "in"
            look(0.3, 0.3)
        return "in" if arrived() else "unsure"
    except OSError:  # its screen closed under it
        return "unsure" if sent else "no"
    finally:
        screen.close()  # its screen goes away; the chat itself runs on

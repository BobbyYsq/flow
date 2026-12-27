"""Stands in for Claude's box: raw keys, as Claude reads them; what arrived goes to a file."""
import ctypes, sys, time
k = ctypes.windll.kernel32
h = k.GetStdHandle(-10); m = ctypes.c_ulong(); k.GetConsoleMode(h, ctypes.byref(m)); k.SetConsoleMode(h, 0x200)  # raw, VT input
k.SetConsoleCP(65001)
print("tty", sys.stdin.isatty(), flush=True); sys.stdout.buffer.write("\x1b[?2004h❯ ".encode()); sys.stdout.flush()
got = ""; end = time.time() + 12; b = ctypes.create_unicode_buffer(4096); n = ctypes.c_ulong()
while time.time() < end and not got.endswith("\r"):
    k.ReadConsoleW(h, b, 4096, ctypes.byref(n), None); got += b[:n.value]
open("got.txt", "w", encoding="utf-8", newline="").write(got)

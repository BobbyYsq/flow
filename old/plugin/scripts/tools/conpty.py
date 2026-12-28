"""A program's own screen on Windows: ConPTY, which Windows brings itself since 10 (October 2018). The same as Screen in typed.py for
Mac and Linux: opened, read, write, close; every failure is an OSError. Only typed.py loads it, and only on Windows."""
import ctypes
import os
import queue
import shutil
import subprocess
import threading
from ctypes import wintypes as w

k = ctypes.WinDLL("kernel32", use_last_error=True)
CAN = hasattr(k, "CreatePseudoConsole")
P = ctypes.c_void_p


class Coord(ctypes.Structure):
    _fields_ = [("X", w.SHORT), ("Y", w.SHORT)]


class Startup(ctypes.Structure):  # STARTUPINFOEXW
    _fields_ = [("cb", w.DWORD), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR), ("lpTitle", w.LPWSTR)] + \
        [(n, w.DWORD) for n in ("dwX", "dwY", "dwXSize", "dwYSize", "dwXCountChars", "dwYCountChars", "dwFillAttribute", "dwFlags")] + \
        [("wShowWindow", w.WORD), ("cbReserved2", w.WORD), ("lpReserved2", P), ("hStdInput", P), ("hStdOutput", P), ("hStdError", P), ("lpAttributeList", P)]


class Process(ctypes.Structure):
    _fields_ = [("hProcess", P), ("hThread", P), ("dwProcessId", w.DWORD), ("dwThreadId", w.DWORD)]


if CAN:
    for name, args, back in (("CreatePipe", (P, P, P, w.DWORD), w.BOOL), ("CreatePseudoConsole", (Coord, P, P, w.DWORD, P), ctypes.c_long),
                             ("ClosePseudoConsole", (P,), None), ("CloseHandle", (P,), w.BOOL), ("ReadFile", (P, P, w.DWORD, P, P), w.BOOL),
                             ("WriteFile", (P, P, w.DWORD, P, P), w.BOOL), ("InitializeProcThreadAttributeList", (P, w.DWORD, w.DWORD, P), w.BOOL),
                             ("UpdateProcThreadAttribute", (P, w.DWORD, ctypes.c_size_t, P, ctypes.c_size_t, P, P), w.BOOL),
                             ("DeleteProcThreadAttributeList", (P,), None),
                             ("CreateProcessW", (w.LPCWSTR, P, P, P, w.BOOL, w.DWORD, P, w.LPCWSTR, P, P), w.BOOL),
                             ("WaitForSingleObject", (P, w.DWORD), w.DWORD), ("TerminateProcess", (P, w.UINT), w.BOOL)):
        f = getattr(k, name)
        f.argtypes, f.restype = args, back


def need(ok):
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())


def pipe():
    r, t = P(), P()
    need(k.CreatePipe(ctypes.byref(r), ctypes.byref(t), None, 0))
    return r, t


class Screen:
    """Its handles are given to nobody: the program sees only its screen."""

    def __init__(self, cmd, cwd, env, rows, cols):
        exe = shutil.which(cmd[0], path=env.get("PATH")) or cmd[0]
        their_in, self._in = pipe()
        self._out, their_out = pipe()
        self._pc, size = P(), ctypes.c_size_t()
        hr = k.CreatePseudoConsole(Coord(cols, rows), their_in, their_out, 0, ctypes.byref(self._pc))
        k.CloseHandle(their_in)
        k.CloseHandle(their_out)
        if hr:
            k.CloseHandle(self._in)
            k.CloseHandle(self._out)
            raise OSError(f"CreatePseudoConsole: {hr & 0xffffffff:#x}")
        k.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(size))
        room = ctypes.create_string_buffer(size.value)
        start = Startup()
        start.cb, start.dwFlags = ctypes.sizeof(start), 0x100  # STARTF_USESTDHANDLES, all empty: else it is given the board's own, not the screen
        start.lpAttributeList = ctypes.addressof(room)
        block = ctypes.create_unicode_buffer("".join(f"{a}={b}\0" for a, b in sorted(env.items(), key=lambda x: x[0].upper())) + "\0")
        line = ctypes.create_unicode_buffer(subprocess.list2cmdline([exe, *cmd[1:]]))
        self._p = Process()
        try:
            need(k.InitializeProcThreadAttributeList(room, 1, 0, ctypes.byref(size)))
            need(k.UpdateProcThreadAttribute(room, 0, 0x20016, self._pc, ctypes.sizeof(P), None, None))  # PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE
            need(k.CreateProcessW(None, line, None, None, False, 0x80400, block, str(cwd), ctypes.byref(start), ctypes.byref(self._p)))  # extended start, unicode environment
        except OSError:
            k.ClosePseudoConsole(self._pc)
            k.CloseHandle(self._in)
            k.CloseHandle(self._out)
            raise
        finally:
            k.DeleteProcThreadAttributeList(room)
        self._got = queue.Queue()
        threading.Thread(target=self._reading, daemon=True).start()
        threading.Thread(target=self._ending, daemon=True).start()

    def _reading(self):
        """All the time: Windows closes a screen only once everything on it was read."""
        room, n = ctypes.create_string_buffer(65536), w.DWORD()
        while k.ReadFile(self._out, room, len(room), ctypes.byref(n), None) and n.value:
            self._got.put(room.raw[:n.value])
        self._got.put(b"")

    def _ending(self):
        """The program ended by itself: the screen stays open on Windows, so it is said here."""
        k.WaitForSingleObject(self._p.hProcess, 0xffffffff)
        self._got.put(b"")

    def read(self, seconds):
        """What it wrote; None: nothing for so long; b"": it is closed."""
        try:
            return self._got.get(timeout=seconds)
        except queue.Empty:
            return None

    def write(self, data):
        n = w.DWORD()
        while data:
            need(k.WriteFile(self._in, data, len(data), ctypes.byref(n), None))
            data = data[n.value:]

    def close(self):
        k.CloseHandle(self._in)
        k.ClosePseudoConsole(self._pc)  # tells the program its window was closed
        if k.WaitForSingleObject(self._p.hProcess, 3000):
            k.TerminateProcess(self._p.hProcess, 1)

"""A program that has something to put right or to count before it ends (a paid run, his web address being changed): it ends by its
own steps when it is told to end, or when the window it runs in is closed. Module flow-home."""
import signal
import sys

TOLD = [getattr(signal, n) for n in ("SIGTERM", "SIGHUP", "SIGQUIT") if hasattr(signal, n)]  # Windows has only the first


def by_own_steps(code):
    """From now on one of these ends the program as sys.exit(code) does: what stands in `finally` is done, and the next one no longer
    disturbs it. One it was started to ignore (nohup: go on without the window) stays ignored."""
    def end(*_):
        undisturbed()
        sys.exit(code)
    for s in TOLD:
        if signal.getsignal(s) != signal.SIG_IGN:
            signal.signal(s, end)


def undisturbed():
    for s in TOLD:
        signal.signal(s, signal.SIG_IGN)

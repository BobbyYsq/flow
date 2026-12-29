"""What a chat's record adds up to, day by day: numbers and the names of tools, skills and models, never a word of what was said,
no path and no command (module ai-tools). Each tool reads its own records into one of these (Tool.tally); module vitals keeps them."""
import math
import time

from tools.base import ATTACHED, SKILLS, utc

LONG = 12 * 3600  # he answers after more than this: he was away, nobody waited


class Tally:
    """days: {day: {key: number, or {name: number}}}, the day as this computer has it. at: what must be known of the lines before to
    read on (the last answer's id, when he last spoke). Both can be written down as JSON."""

    def __init__(self, seen=None):
        seen = seen or {}
        self.days = {d: {k: dict(v) if isinstance(v, dict) else v for k, v in x.items()} for d, x in (seen.get("days") or {}).items()}
        self.at = dict(seen.get("at") or {})
        self.day = self.at.get("day")

    def when(self, stamp):
        """The lines that follow were written then (seconds, or a record's own way of writing it)."""
        t = stamp if isinstance(stamp, (int, float)) else utc(stamp)
        if t:
            self.now, self.day = t, time.strftime("%Y-%m-%d", time.localtime(t))
            self.at["day"] = self.day
        return t

    now = None

    def add(self, key, n=1, name=None):
        if not self.day or not n:
            return
        x = self.days.setdefault(self.day, {})
        if name is None:
            x[key] = x.get(key, 0) + n
        else:
            of = x.setdefault(key, {})
            of[str(name)] = of.get(str(name), 0) + n

    def took(self, key, seconds):
        """A length of time: its sum, how many, the longest, and how many of each size (steps of about 1.4 times), from which the middle one is told."""
        if not isinstance(seconds, (int, float)) or seconds < 0 or not self.day:
            return
        self.add(key + "_s", round(seconds, 1))
        self.add(key + "_n")
        x = self.days[self.day]
        x[key + "_max"] = max(x.get(key + "_max", 0), round(seconds, 1))
        self.add(key + "_size", 1, round(2 * math.log2(max(seconds, 1))))

    def his(self, text="", files=0, command=False, midway=False):
        """He said something."""
        if not self.now:
            return
        self.add("said")
        self.add("said_chars", len(text))
        self.add("files", files + sum(line.startswith(ATTACHED) for line in text.split("\n")))
        self.add("commands", int(command))
        self.add("midway", int(midway))
        self.add("said_hours", 1, time.localtime(self.now).tm_hour)
        ended = self.at.pop("ended", None)
        if ended and 0 <= self.now - ended < LONG:
            self.took("ai_waited", self.now - ended)
        if not midway:
            self.at["asked"] = self.now

    def answered(self):
        """The AI said or did something: the first time after he spoke, that is how long he waited."""
        asked = self.at.pop("asked", None)
        if asked and self.now and self.now >= asked:
            self.took("he_waited", self.now - asked)

    def turn(self, seconds):
        self.took("turn", seconds)
        self.at["ended"] = self.now

    def tool(self, name):
        """Only a tool of the program's own is named: what he connected himself may carry a name of his."""
        self.add("tools", 1, "mcp" if name.startswith("mcp__") else name[:40])

    def skill(self, name):
        name = name.replace("flow:", "", 1)
        self.add("skills", 1, name if name and (SKILLS / name).is_dir() else "other")

    def kept(self, pos):
        return {"pos": pos, "days": self.days, "at": self.at}

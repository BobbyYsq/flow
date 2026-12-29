"""How far he has learned flow on this computer: the course (his first task from his words to 「收」) and the features
he was shown once (module learn). Which features there are, and what is said of each, is the page's (plugin/board/guide.js);
here is only what he did, one file for all his projects.

Who has accepted a task knows the way already (2026-12-27: his aunt, in the middle of a project, must not be sent through
it by an update): the course begins by itself only where no task was ever accepted, or when he asks for it again."""
import re
import time

import flowfiles
import projectlist
import store
from flowhome import HOME

STATE = HOME / "learned.json"  # {"course": how many were accepted when it began (null: over), "tips": {feature: {"t", "n": accepted then, "how": "tried" | "learned" | "no"}}}


def accepted():
    """How many tasks he has accepted, in all his projects: counted from the task files, kept nowhere else."""
    return sum(t["state"] == "done" for p in projectlist.projects() if projectlist.kind(p) != "chat" for t in flowfiles.tasks(p["path"]))


def state():
    """{"accepted", "course": None when there is none or it is over, "tips"}."""
    n, s = accepted(), store.load(STATE, {}, lost_ok=True)
    if "course" not in s and not n:
        s = _keep(course=0)
    c = s.get("course")
    return {"accepted": n, "course": c if c is None or n <= c + 1 else None, "tips": s.get("tips") or {}}  # more than its one task at once: projects from another computer, he knows the way


def _keep(**change):
    return store.change(STATE, lambda s: {**s, **change}, {}, lost_ok=True)


def act(do, feature="", on=False):
    """course: begun again (on) or over; tried, no: what he answered to a feature shown to him; learned: its lesson done to the end."""
    if do == "course":
        _keep(course=accepted() if on else None)
    elif do in ("tried", "learned", "no") and re.fullmatch(r"[a-z]{1,20}", feature):
        over = {"course": None} if (do, feature) == ("learned", "practicefix") else {}  # from his words to an accepted task: the course, gone through
        now = {"t": int(time.time()), "n": accepted(), "how": do}
        store.change(STATE, lambda s: {**s, **over, "tips": {**(s.get("tips") or {}), feature: now}}, {}, lost_ok=True)
    return state()

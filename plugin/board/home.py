"""The projects on his board: adding, changing and taking one off, and which AI fills each role in it. Module
board-home. What a project's entry holds is written only here, but for a paid key taken away (projectlist.without_key).
Changing or taking off a project also stops handing its web page on to his devices (remote; answers_project.web hands it
on) and writes its key file again (projectkeys)."""
import re
from pathlib import Path

import ais  # noqa: E402  (server.py put plugin/scripts on the path)
import projectkeys  # noqa: E402
import flowhome  # noqa: E402
import projectlist  # noqa: E402
import remote  # noqa: E402
import store  # noqa: E402
from projectlist import projects  # noqa: E402,F401  (projects: read by the board's other parts through here)


def add_project(path, language, kind=""):
    """Put a folder on the board: its id from the folder's name (made unique), the language it is written in (his,
    now), its kind ("chat" for a chat project, projectlist.kind; nothing written for a software project). The new id, or
    None when that folder is already on the board."""
    new = []

    def put(plist):
        if any(projectlist.same_folder(x["path"], path) for x in plist):
            return None
        pid = re.sub(r"[^\w.\-]", "-", Path(path).name)[:64] or "project"
        def others(i):  # the id of another folder taken off the board: its conversation is kept under it
            was = store.load(flowhome.chat_dir(i) / "folder.json", {}).get("path")
            return bool(was) and not projectlist.same_folder(was, path)
        pid = projectlist.free(pid, plist, others)
        new.append(pid)
        return plist + [{"id": pid, "name": Path(path).name, "path": str(path), "language": language,
                         **({"kind": "chat"} if kind == "chat" else {})}]
    projectlist.change(put)
    return new[0] if new else None


def _set(pid, change):
    """One project's entry in the list changed: change(entry) → the entry from now on."""
    projectlist.change(lambda plist: [change(x) if x["id"] == pid else x for x in plist])


def project_key(pid, eid, on):
    """Switch paid entry eid on or off for this project's own program (board → project settings → 高级; his yes,
    decision 11), and write the project's key file again (projectkeys). One with the same name for the program goes off."""
    def change(x):
        other = projectkeys.in_its_place(x, eid) if on else None
        ids = [i for i in x.get("project_keys") or [] if i not in (eid, (other or {}).get("id"))] + ([eid] if on else [])
        return {**{k: v for k, v in x.items() if k != "allow_keys"}, "project_keys": ids}
    _set(pid, change)
    projectkeys.write()


def set_web(pid, port):
    """The port this project's own web product runs on (0: none), kept so the board can open it on his phone
    (project settings → 高级 → 产品网页). The caller has handed the new one on to his devices (remote.serve)."""
    old = (project(pid) or {}).get("web_port")
    _set(pid, lambda x: {**{k: v for k, v in x.items() if k != "web_port"}, **({"web_port": port} if port else {})})
    _let_go(old)


def _let_go(port):
    """A port no project's 产品网页 uses any more is no longer handed on to his devices; one another project still uses
    stays (two projects may name the same web product)."""
    if port and not any(x.get("web_port") == port for x in projects()):
        remote.serve(port, on=False)


def remove_project(pid):
    """Take a project off the board; nothing of the project is deleted (only its key file, a copy of keys kept on the
    board, goes with its switches), and its web product is no longer handed on to his devices."""
    gone = project(pid)
    if gone:
        store.save(flowhome.chat_dir(pid) / "folder.json", {"path": str(gone["path"])})  # whose conversation this is, should another folder of that name come
    projectlist.change(lambda plist: [x for x in plist if x["id"] != pid])
    projectkeys.write()
    _let_go((gone or {}).get("web_port"))


def project(pid):
    for p in projects():
        if p["id"] == pid:
            return p
    return projectlist.practice() if pid == projectlist.PRACTICE else None


def choices(p):
    """What he chose for each role of a project (its entry; None: a folder not on the board), whole, as projectlist.CHOICE names
    it: {"roles": {role: AI}, "models": …, "efforts": …}. An AI he did not choose is the default (ais.with_defaults); any other
    thing "" (runs then use the AI's own: ais_models.pick)."""
    out = {field: {r: str(((p or {}).get(field) or {}).get(r) or "") for r in projectlist.ROLES} for field in projectlist.CHOICE.values()}
    return {**out, "roles": ais.with_defaults((p or {}).get("roles"))}


def one(all_, role):
    """Of choices, one role's: {"ai", "model", "effort"} (projectlist.CHOICE)."""
    return {name: all_[field][role] for name, field in projectlist.CHOICE.items()}


def choice(pid, role):
    """His choice for one role of a project."""
    return one(choices(project(pid)), role)


def choice_at(folder, role):
    """The same for the project in this folder; the defaults when the folder is not on the board."""
    return one(choices(projectlist.project_at(folder)), role)


def set_role(pid, role, **chosen):
    """His choice for a role, by the names of projectlist.CHOICE; one not given is "" (the AI's own default). A deleted paid
    key takes its roles with it: projectlist.without_key."""
    wrong = set(chosen) - set(projectlist.CHOICE)
    if wrong:  # never lost without a word
        raise TypeError(f"not something chosen for a role: {', '.join(sorted(wrong))}")
    _set(pid, lambda x: {**x, **{field: {**(x.get(field) or {}), role: chosen.get(name, "")} for name, field in projectlist.CHOICE.items()}})


def roles(pid):
    """Which AI fills each role."""
    return choices(project(pid))["roles"]


def models(pid):
    """The model he chose for each role, "" where he chose none (chatlist.running gives the developer's as it runs)."""
    return choices(project(pid))["models"]


def efforts(pid):
    """The effort he chose for each role, "" where he chose none."""
    return choices(project(pid))["efforts"]

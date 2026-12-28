"""One turn of Codex that takes his words while it works: python3 codexlive.py codex exec … (the command of a turn, without
his words). His words come on its input, one JSON line each (Codex.input_line): the first begins the turn, later ones go
into it. `codex exec` cannot read them mid-turn; Codex's own server can (`codex app-server`, turn/steer: OpenAI's
documented way for other programs), and that server stops its work the moment its input closes, so this program holds it,
not the board: a board that restarts does not cut the turn. It writes the lines `codex exec --json` writes, so a turn is
read the same either way (Codex.read), and what it used so far as it goes, so his daily limit knows before the turn ends.
A Codex whose server does not answer runs `codex exec` as before. One run of this is one turn, never a second: words the
turn did not read are handed back ({"type": "unread"}), and the board asks again whether they may go (money, quota)."""
import json
import os
import queue
import subprocess
import sys
import threading

STARTS = 20  # seconds for the server to answer at all; else the plain command
LINGER = 5   # seconds after the turn for words written just as it ended: the board closes the input once it read the end


def out(**line):
    print(json.dumps(line, ensure_ascii=False), flush=True)


def parts(cmd):
    """A turn's command taken apart: (program, settings for the server, what it may do, model, effort, pictures, chat id)."""
    settings, leave, pictures, model, effort, sid, words = [], {}, [], None, None, None, iter(cmd[2:])
    for w in words:
        if w == "-c":
            v = next(words)
            if v.startswith("model_reasoning_effort="):
                effort = v.split("=", 1)[1].strip('"')
            else:
                settings += ["-c", v]
        elif w == "-m":
            model = next(words)
        elif w == "-i":
            pictures.append(next(words))
        elif w == "--approve-for-me":
            leave = LEAVE
        elif w in ("resume", "--json", "--skip-git-repo-check"):
            continue  # the server's own way anyway
        elif w.startswith("-"):
            raise ValueError(f"codexlive.py does not know {w}: say in parts() what it is for the server")  # never dropped, never the old way in silence
        else:
            sid = w
    return cmd[0], settings, leave, model, effort, pictures, sid


# what --approve-for-me means, in the server's words (read from the records of both, 2026-12-25, Codex 0.180.0)
LEAVE = {"sandbox": "workspace-write", "approvalPolicy": "on-request", "approvalsReviewer": "auto_review"}


class Server:
    def __init__(self, program, settings, inbox):
        self.proc = subprocess.Popen([program, "app-server", *settings], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self.inbox, self.n = inbox, 0  # ("server", a line of its) and ("him", his words; None: his input closed)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            try:
                self.inbox.put(("server", json.loads(line)))
            except ValueError:
                continue
        self.inbox.put(("server", None))

    def write(self, **line):
        self.proc.stdin.write(json.dumps(line) + "\n")
        self.proc.stdin.flush()

    def ask(self, method, **params):
        """Send a request; its number."""
        self.n += 1
        self.write(id=self.n, method=method, params={k: v for k, v in params.items() if v is not None})
        return self.n

    def answer(self, n, wait=None):
        """The answer to request n; what else comes meanwhile is kept in its order. Raises when it is refused, or its
        program ended, or (queue.Empty) says nothing for `wait` seconds."""
        kept = []
        try:
            while True:
                who, x = self.inbox.get(timeout=wait)
                if who == "server" and x is None:
                    raise EOFError("codex app-server ended")
                if who == "server" and x.get("id") == n and "method" not in x:
                    if "error" in x:
                        raise RuntimeError(str(x["error"].get("message") or x["error"]))
                    return x.get("result") or {}
                kept.append((who, x))
        finally:
            later = []
            while not self.inbox.empty():
                later.append(self.inbox.get())
            for one in kept + later:
                self.inbox.put(one)


def his_words(put):
    """Hand on each line of his as it comes; None once his input closes."""
    for line in sys.stdin.buffer:
        put(json.loads(line)["text"])
    put(None)


def plain(cmd, first):
    """The way without a server: `codex exec`, its lines handed on as they come."""
    run = subprocess.Popen([*cmd, first], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
    for line in run.stdout:
        sys.stdout.buffer.write(line)
        sys.stdout.buffer.flush()
    return run.wait()


def hand_back(words, inbox):
    """Give the board what this turn did not read: `words`, and what still comes until it closes the input."""
    for x in words:
        out(type="unread", text=x)
    while True:
        try:
            who, x = inbox.get(timeout=LINGER)
        except queue.Empty:
            return
        if who == "him":
            if x is None:
                return
            out(type="unread", text=x)


def turn(server, sid, first, model, effort, pictures, unread):
    """Run his words, and those he adds while it works, to the turn's end. unread: filled with those it did not take."""
    files = [{"type": "localImage", "path": f} for f in pictures]
    now = server.answer(server.ask("turn/start", threadId=sid, model=model, effort=effort, input=[{"type": "text", "text": first}, *files]))["turn"]["id"]
    steers, base = {}, None  # his words on their way in, by the number of their request
    while True:
        who, x = server.inbox.get()
        if who == "him":
            if x is not None:
                steers[server.ask("turn/steer", threadId=sid, expectedTurnId=now, input=[{"type": "text", "text": x}])] = x
            continue
        if x is None:
            unread += steers.values()
            out(type="turn.failed", error={"message": "codex app-server ended"})
            return 1
        kind, p = x.get("method", ""), x.get("params") or {}
        if not kind:
            text = steers.pop(x.get("id"), None)
            if text is not None and "error" in x:  # this turn takes none now, or just ended
                unread.append(text)
        elif "id" in x:  # it asks for an answer only a person at a screen gives; nobody is there, and it must not wait
            server.write(id=x["id"], error={"code": -32601, "message": "nobody can answer here"})
        elif p.get("threadId") != sid:  # a helper's
            continue
        elif kind == "item/completed":
            item = p["item"]
            name = {"agentMessage": "agent_message", "commandExecution": "command_execution", "fileChange": "file_change"}.get(item.get("type"))
            if name:
                out(type="item.completed", item={"type": name, "text": item.get("text"), "command": item.get("command"), "aggregated_output": item.get("aggregatedOutput")})
        elif kind == "thread/tokenUsage/updated" and p.get("turnId") == now:
            total, last = (p["tokenUsage"][k]["totalTokens"] for k in ("total", "last"))
            base = total - last if base is None else base
            out(type="turn.usage", usage={"total_tokens": total - base})
        elif kind == "error":
            out(type="error", message=(p.get("error") or {}).get("message"))
        elif kind == "turn/completed" and p["turn"]["id"] == now:
            for n in sorted(steers):  # each was asked before the end came; its answer is on its way
                try:
                    server.answer(n, LINGER)
                except (EOFError, RuntimeError, queue.Empty):
                    unread.append(steers[n])
            t = p["turn"]
            if t.get("status") == "completed":
                out(type="turn.completed")
                return 0
            out(type="turn.failed", error={"message": (t.get("error") or {}).get("message") or t.get("status")})
            return 1


def main(cmd):
    first = json.loads(sys.stdin.buffer.readline())["text"]
    server, ready, inbox, unread = None, False, queue.Queue(), []
    threading.Thread(target=his_words, args=(lambda x: inbox.put(("him", x)),), daemon=True).start()
    try:
        program, settings, leave, model, effort, pictures, sid = parts(cmd)
    except ValueError as e:
        out(type="turn.failed", error={"message": str(e)})
        return 1
    try:
        server = Server(program, settings, inbox)
        server.answer(server.ask("initialize", clientInfo={"name": "flow", "title": "flow", "version": "1"}), STARTS)
        ready = True
        server.write(method="initialized")
        opened = server.answer(server.ask("thread/resume" if sid else "thread/start", threadId=sid, cwd=os.getcwd(), model=model, **leave))
        sid = opened["thread"]["id"]
        out(type="thread.started", thread_id=sid)
        code = turn(server, sid, first, model, effort, pictures, unread)
    except (OSError, ValueError, KeyError, EOFError, RuntimeError, queue.Empty) as e:
        if ready:  # it runs here, and says why this turn does not
            out(type="turn.failed", error={"message": str(e) or repr(e)})
            code = 1
        else:
            code = plain(cmd, first)
    finally:
        if server and server.proc.poll() is None:
            server.proc.terminate()
    hand_back(unread, inbox)
    return code


if __name__ == "__main__":
    done = main(sys.argv[1:])
    sys.stdout.flush()
    os._exit(done)  # its input may still be open, and the thread reading it cannot be ended any other way

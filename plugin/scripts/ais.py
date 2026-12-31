"""Every AI flow can use, as entries of one kind (root class 'AI'): the subscription AIs in plugin/ais.json, and the
paid-API entries he fills on the board (~/.flow3/apikeys.json, readable only by him): the table of entries, how each
runs (its commands, its environment), the vendors he can add a key for. A paid entry runs the program of its format
with his key and none of his subscription logins, so it spends the API's money and never subscription quota; a
subscription entry runs without any paid key (ai_env). Module ais. Offered to the modules beside it: the entries, the
default roles (with_defaults)."""
import contextlib
import contextvars
import json
import os
import re
import shlex
import sys
from functools import reduce
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import store  # noqa: E402
import words  # noqa: E402
from msg import msg  # noqa: E402
import tools  # noqa: E402

PLUGIN = Path(__file__).resolve().parent.parent
import flowhome  # noqa: E402
from flowhome import HOME  # noqa: E402


KEYS = HOME / "apikeys.json"
APIRUN = flowhome.tilde(flowhome.PLUGIN / "scripts" / "apirun.py")  # what a paid entry's commands run


def ai_env(ai, env=None):
    """The settings an AI that flow starts may see (the board's chats, checkers, a paid chat he opens in his terminal):
    everything except names with KEY, SECRET or TOKEN (tools.base.without_keys: paid API keys usually; the same rule Codex applies to its own
    commands). A subscription AI keeps its own login and nobody else's (its tool's own_env); a paid entry gets no login and only its own
    key (paid_env). Keys for a project's own program are never here: the program reads its key file (projectkeys). The one
    place this is decided (decision 11)."""
    env = os.environ if env is None else env
    entry = None if ai.startswith("api:") else entries().get(ai)
    if entry:
        return tools.of(entry).own_env(env)
    env = tools.base.without_keys(env)
    return ai.startswith("api:") and paid_env(ai[4:], env) or env  # an entry gone: its run says so (apirun)


def env_name(e):
    """The name by which a project's program reads paid entry e's key from its key file (projectkeys), fixed for the
    entry so it never moves to another key: a listed vendor's own sheet (id = vendor) gets the vendor's usual name (the
    table); another entry of that vendor gets it with the entry's name added (ANTHROPIC_API_KEY_B); "other" is made
    from the name he gave it. A name with no Latin letters or digits uses the entry's id instead."""
    def tag(x):
        return re.sub(r"[^A-Z0-9]+", "_", str(x or "").upper()).strip("_")
    n = PRESETS.get(e.get("vendor") or "", {}).get("env")
    if n:
        return n if e.get("id") == e.get("vendor") else f"{n}_{tag(e.get('name')) or tag(e.get('id'))}"
    base = tag(e.get("name"))
    return (base if re.match(r"[A-Z]", base) else "OTHER_" + tag(e.get("id"))) + "_API_KEY"


# The vendors he can add a key for: the one place a vendor is described (the board shows these names, in his language).
# format: which program runs it (anthropic → Claude Code, openai → Codex, google → Antigravity); url: where it answers;
# models_url: where it lists the models a key can use (only asked when on the same site as url); models_auth: how that
# address takes the key (bearer, anthropic: x-api-key, google: x-goog-api-key); efforts: the reasoning efforts it takes
# ([]: it offers none); ask: what someone who knows no vendor calls it, and what to tell him when he picks that name (an
# AI he signs in to has its name in ais.json, known_as); start: for one paid by use, where he puts money in and makes a key (a
# plan has the same in plan), the ones the board leads him through step by step; window: how much of a chat its model holds, as the vendor says, when it is more than 200,000 tokens. Addresses checked without a key on 2026-12-12: each answered 401/403 (there, key needed).
_SIGNED_IN = {k: v for k, v in store.load(PLUGIN / "ais.json", {}).items() if not k.startswith("_")}  # the subscription AIs, in ais.json's order


LEFT_OUT = msg("Kimi 和百度千帆的套餐只许本人坐在电脑前用，flow 会在你离开时接着做，所以没有列。")  # plans PRESETS does not have, and why
PRESETS = {
    "anthropic": {"name": msg("Claude（Anthropic）"), "env": "ANTHROPIC_API_KEY", "format": "anthropic", "url": "https://api.anthropic.com", "model": "claude-sonnet-5-6",
                  "models_url": "https://api.anthropic.com/v1/models", "models_auth": "anthropic", "efforts": _SIGNED_IN.get("claude", {}).get("efforts", [])},
    "openai": {"name": msg("OpenAI"), "env": "OPENAI_API_KEY", "format": "openai", "url": "https://api.openai.com/v1", "model": "",
               "models_url": "https://api.openai.com/v1/models", "models_auth": "bearer", "efforts": _SIGNED_IN.get("codex", {}).get("efforts", [])},
    "google": {"name": msg("Google Gemini"), "env": "GEMINI_API_KEY", "format": "google", "url": "https://generativelanguage.googleapis.com", "model": "",
               "models_url": "https://generativelanguage.googleapis.com/v1beta/models", "models_auth": "google", "efforts": []},
    "deepseek": {"name": msg("DeepSeek"), "env": "DEEPSEEK_API_KEY", "format": "anthropic", "url": "https://api.deepseek.com/anthropic", "model": "deepseek-flash",
                 "models_url": "https://api.deepseek.com/models", "models_auth": "bearer", "efforts": [],
                 "ask": {"name": msg("DeepSeek"), "why": msg("用多少付多少，先充一点钱就能用。和手机上聊天的 DeepSeek 是同一家，但这里要单独充值。")},
                 "start": {"buy": "https://platform.deepseek.com/top_up", "key": "https://platform.deepseek.com/api_keys", "tip": "", "tried": True},
                 "no_images": True},  # its models read text only (its own app turns files into text first)
    "glm": {"name": msg("智谱 GLM（国内站）"), "env": "ZHIPUAI_API_KEY", "format": "anthropic", "url": "https://open.bigmodel.cn/api/anthropic", "model": "",
            "models_url": "https://open.bigmodel.cn/api/paas/v4/models", "models_auth": "bearer", "efforts": []},
    "zai": {"name": msg("智谱 GLM（国际站 Z.ai）"), "env": "ZAI_API_KEY", "format": "anthropic", "url": "https://api.z.ai/api/anthropic", "model": "",
            "models_url": "https://api.z.ai/api/paas/v4/models", "models_auth": "bearer", "efforts": []},
    "kimi": {"name": msg("Kimi（国内站）"), "env": "MOONSHOT_API_KEY", "format": "anthropic", "url": "https://api.moonshot.cn/anthropic", "model": "",
             "models_url": "https://api.moonshot.cn/v1/models", "models_auth": "bearer", "efforts": [],
             "ask": {"name": msg("Kimi"), "why": msg("用多少付多少，先充钱再用。Kimi 的编程套餐只许本人坐在电脑前用，flow 会在你离开时接着做，所以要用这一种。")},
             "start": {"buy": "https://platform.kimi.com/console/recharge", "key": "https://platform.kimi.com/console/api-keys", "tip": ""}},
    "kimi-intl": {"name": msg("Kimi（国际站）"), "env": "MOONSHOT_API_KEY", "format": "anthropic", "url": "https://api.moonshot.ai/anthropic", "model": "",
                  "models_url": "https://api.moonshot.ai/v1/models", "models_auth": "bearer", "efforts": []},
    "qwen": {"name": msg("通义千问（国内站）"), "env": "DASHSCOPE_API_KEY", "format": "anthropic", "url": "https://dashscope.aliyuncs.com/apps/anthropic", "model": "",
             "models_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/models", "models_auth": "bearer", "efforts": [],
             "ask": {"name": msg("通义千问（阿里云百炼）"), "why": msg("用多少付多少，从阿里云账户里扣。以前买过百炼的人，用原来的阿里云账号登录就行。")},
             "start": {"buy": "", "key": "https://bailian.console.aliyun.com/?tab=model#/api-key", "tip": msg("第一次进去要先同意开通百炼，阿里云账户里要有钱。")}},
    "qwen-intl": {"name": msg("通义千问（国际站）"), "env": "DASHSCOPE_API_KEY", "format": "anthropic", "url": "https://dashscope-intl.aliyuncs.com/apps/anthropic", "model": "",
                  "models_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/models", "models_auth": "bearer", "efforts": []},
    "minimax": {"name": msg("MiniMax（国内站）"), "env": "MINIMAX_API_KEY", "format": "anthropic", "url": "https://api.minimaxi.com/anthropic", "model": "",
                "models_url": "https://api.minimaxi.com/v1/models", "models_auth": "bearer", "efforts": []},
    "minimax-intl": {"name": msg("MiniMax（国际站）"), "env": "MINIMAX_API_KEY", "format": "anthropic", "url": "https://api.minimax.io/anthropic", "model": "",
                     "models_url": "https://api.minimax.io/v1/models", "models_auth": "bearer", "efforts": []},
    "xai": {"name": msg("Grok（xAI）"), "env": "XAI_API_KEY", "format": "openai", "url": "https://api.x.ai/v1", "model": "",
            "models_url": "https://api.x.ai/v1/models", "models_auth": "bearer", "efforts": []},
    "ark": {"name": msg("豆包（火山方舟）"), "env": "ARK_API_KEY", "format": "anthropic", "url": "https://ark.cn-beijing.volces.com/api/compatible", "model": "",
            "models_url": "https://ark.cn-beijing.volces.com/api/v3/models", "models_auth": "bearer", "efforts": []},
    "siliconflow": {"name": msg("硅基流动"), "env": "SILICONFLOW_API_KEY", "format": "anthropic", "url": "https://api.siliconflow.cn", "model": "",
                    "models_url": "https://api.siliconflow.cn/v1/models", "models_auth": "bearer", "efforts": []},
    "openrouter": {"name": msg("OpenRouter"), "env": "OPENROUTER_API_KEY", "format": "anthropic", "url": "https://openrouter.ai/api", "model": "",
                   "models_url": "https://openrouter.ai/api/v1/models", "models_auth": "bearer", "efforts": []},
    # subscriptions paid by the month, for coding tools only: run by Claude Code with the plan's own key, no daily limit of
    # flow's once it is surely the plan's (unsure). Addresses, models and rules read on the vendors' own pages on 2026-12-15. Kimi's plan is left out: its rules
    # allow only use by a person at the keyboard ("仅限交互式使用"), and flow also works on while he is away; Baidu Qianfan's
    # Token Plan says the same ("仅限在兼容的 AI 编程工具和智能体工具中交互式使用", cloud.baidu.com/doc/qianfan/s/mmt8h5mfp).
    # plan.tried: somebody has used it here with a real key (none yet): the page says so until then.
    "glm-plan": {"name": msg("智谱 GLM 编程套餐"), "format": "anthropic", "url": "https://open.bigmodel.cn/api/anthropic", "model": "glm-5.4", "models": ["glm-5.4", "glm-5.3-flash"], "efforts": [], "window": 512000,
                 "ask": {"name": msg("智谱清言（GLM）"), "why": msg("聊天用的智谱清言不能替你写程序。同一家公司另有给写程序用的套餐，要另外买。")},
                 "plan": {"buy": "https://bigmodel.cn/glm-coding", "key": "https://bigmodel.cn/apikey/coding-plan-per", "price": msg("Lite 档够一个项目用，价格看购买页"), "tip": msg("密钥要在「个人编程套餐」里新建，普通的 API 密钥是按量扣钱的。")}},
    "minimax-plan": {"name": msg("MiniMax M Plan"), "format": "anthropic", "url": "https://api.minimax.cn/anthropic", "model": "MiniMax-M4", "models": ["MiniMax-M4"], "efforts": [], "window": 524288,
                     "plan": {"buy": "https://code.minimax.cn/about", "key": "https://platform.minimax.cn/subscribe/coding-plan", "price": msg("每月 49 元起；天天用选 119 元那档"), "tip": msg("用「订阅 Key」，普通的 API 密钥不能用。")}},
    "ark-plan": {"name": msg("火山方舟 Coding Plan"), "format": "anthropic", "url": "https://ark.cn-beijing.volces.com/api/coding", "model": "ark-code-latest", "models": ["ark-code-latest"], "efforts": [],
                 "ask": {"name": msg("豆包"), "why": msg("手机上聊天的豆包 App 不能替你写程序。同一家公司（字节跳动）另有给写程序用的豆包，叫「火山方舟」，要另外买。买了它，flow 就能用。")},
                 "plan": {"buy": "https://www.volcengine.com/activity/codingplan", "key": "https://ark.volcengine.com/region:cn-beijing/apikey", "price": msg("每月约 40 元起，以购买页为准"), "tip": msg("用哪个模型在火山的控制台里选。")}},
    "bailian-plan": {"name": msg("阿里云百炼 Coding Plan"), "format": "anthropic", "url": "https://coding.dashscope.aliyuncs.com/apps/anthropic", "model": "qwen3.7-plus", "models": ["qwen3.7-plus"], "efforts": [],
                     "plan": {"buy": "https://help.aliyun.com/zh/model-studio/coding-plan", "key": "https://bailian.console.aliyun.com/", "price": msg("每月 200 元"), "tip": msg("用套餐专用的密钥，开头是 sk-sp-。")}},
    "tencent-plan": {"name": msg("腾讯云 Token Plan"), "format": "anthropic", "url": "https://tokenhub.tencentmaas.com/plan/anthropic", "model": "tc-code-latest", "models": ["tc-code-latest", "glm-5.4", "deepseek-v4.1-flash-1214", "minimax-m4"], "efforts": [],
                     "plan": {"buy": "https://console.cloud.tencent.com/tokenhub/tokenplan/common", "key": "https://console.cloud.tencent.com/tokenhub/tokenplan/common", "price": msg("每月 39 元起"), "tip": msg("买「通用 Token Plan」，用它专用的密钥，普通的 API 密钥不能用。")}},
    "zai-plan": {"name": msg("智谱国际站 Z.ai 编程套餐"), "format": "anthropic", "url": "https://api.z.ai/api/anthropic", "model": "glm-5.4", "models": ["glm-5.4", "glm-5.3-flash"], "efforts": [], "window": 512000,
                 "plan": {"abroad": True, "buy": "https://z.ai/subscribe", "key": "https://z.ai/manage-apikey/apikey-list", "price": msg("每月 18 美元起"), "tip": msg("密钥要在「Personal Coding Plan」里新建，普通的 API 密钥是按量扣钱的。")}},
    "minimax-intl-plan": {"name": msg("MiniMax 国际站 M Plan"), "format": "anthropic", "url": "https://api.minimax.io/anthropic", "model": "MiniMax-M4", "models": ["MiniMax-M4"], "efforts": [], "window": 524288,
                          "plan": {"abroad": True, "buy": "https://platform.minimax.io/docs/guides/pricing-token-plan", "key": "https://platform.minimax.io/console/plan", "price": msg("价格看购买页"), "tip": msg("用「M Plan API key」，普通的 API 密钥是按量扣钱的。")}},
    "other": {"name": msg("其他"), "format": "openai", "url": "", "model": "", "models_url": "", "models_auth": "bearer", "efforts": []},
}


AUTH = {"bearer": lambda k: {"Authorization": f"Bearer {k}"}, "anthropic": lambda k: {"x-api-key": k, "anthropic-version": "2023-06-01"},
        "google": lambda k: {"x-goog-api-key": k}}


FORMATS = tuple(t.format for t in tools.ALL.values() if t.format)


# an entry being tried, not saved: only the thread that tries it, and the one run it starts (trying_env), have it in place of the saved one
_TRYING = contextvars.ContextVar("trying", default=json.loads(os.environ.pop("FLOW_TRYING", "null")))


@contextlib.contextmanager
def trying(e):
    """Inside, this entry answers as if it were saved; his keys file is not touched, so whatever ends the trial halfway loses nothing."""
    was = _TRYING.set(e)
    try:
        yield
    finally:
        _TRYING.reset(was)


def trying_env():
    """What a run started by the trial is given, so that it has the same entry."""
    return {"FLOW_TRYING": json.dumps(_TRYING.get())} if _TRYING.get() else {}


def paid():
    """His paid-API entries: [{id, vendor, name, format, url, key, model, daily_tokens, monthly (only on an unsure card: he said so, or not yet)}]."""
    rows, new = paid_of(store.load(KEYS, {})), _TRYING.get()
    return [r for r in rows if r["id"] != new["id"]] + [new] if new else rows


def paid_of(kept):
    """The same, of what the keys file holds (kept)."""
    return [e for e in kept.get("entries", []) if isinstance(e, dict) and e.get("id")]


def metered(entry):
    """Does each run of this entry (one of entries(); None: no such entry) cost money by use (decision 11: his daily limit
    holds it)? Not a subscription, whether he signs in to it or pastes a plan's key. The one question about money: a row of
    the keys file does not carry the answer, and is refused rather than answered "costs nothing"."""
    if entry and "runs_with" not in entry:
        raise ValueError(f"not an entry of ais.entries(): {entry.get('id')}")
    return bool(entry) and bool(entry.get("paid")) and not entry.get("plan")


def on_plan_card(e):
    """Was this saved key pasted on a monthly plan's card?"""
    return "plan" in PRESETS.get(e.get("vendor") or "", {})


def unsure(vendor):
    """Is this a plan's card at whose address the vendor's keys paid by use work too? Then nothing here can tell which of
    the two he pasted: a new key counts as paid by use, with a daily limit, until he says it is the plan's (his yes of 2026-12-30)."""
    url = PRESETS.get(vendor, {}).get("url")
    return on_plan_card({"vendor": vendor}) and any(p.get("url") == url and "plan" not in p for p in PRESETS.values())


def by_month(e):
    """Is this saved key paid by the month? One pasted before flow asked (no `monthly` on it) goes on as it was: its card tells him."""
    return on_plan_card(e) and not (unsure(e["vendor"]) and e.get("monthly") is False)


def program_keys():
    """The saved keys a project's own program may be given: never one from a plan's card (a plan is for coding tools only)."""
    return [e for e in paid() if not on_plan_card(e)]


def metered_keys():
    """The saved keys (paid()) that cost money by use, or may."""
    known = entries()
    return [e for e in paid() if metered(known.get("api:" + e["id"]))]


def address(e):
    """Where a paid entry's requests go: its own address, else its vendor's in the table (the one place to ask)."""
    return e.get("url") or PRESETS.get(e.get("vendor") or "", {}).get("url") or ""


def model_of(e):
    """The model a paid entry runs when none is chosen: the one saved with it, else its vendor's in the table (the one place
    to ask), "" when neither names one (then the first the vendor's list offers: ais_models.defaults)."""
    return e.get("model") or PRESETS.get(e.get("vendor") or "", {}).get("model") or ""


def shown(e):
    """An entry as the page may see it: the key only by its last four characters. unsure: he may say whether it is paid by the month (monthly: what counts now)."""
    k = str(e.get("key") or "")
    return {**{x: e.get(x) for x in ("id", "vendor", "format", "model", "daily_tokens")}, "url": address(e), "name": entry_name(e), "unsure": unsure(e.get("vendor") or ""), "monthly": by_month(e),
            "key_end": k[-4:] if len(k) >= 8 else ""}


def saved_keys():
    """Every key he saved, the longest first: what is blotted out wherever words may leave or be shown."""
    return sorted((k for e in paid() if len(k := str(e.get("key") or "")) >= 8), key=len, reverse=True)


def redact(text):
    """Text from a paid run, with every key he saved blotted out (a vendor may echo a key in an error): before it is
    shown to him or kept."""
    text = str(text or "")
    for k in saved_keys():
        text = text.replace(k, "••••" + k[-4:])
    return text


def entries():
    """id -> entry: ais.json's subscription AIs, then one per paid-API entry (id api:<his id>)."""
    def held(tool, name, said=True):  # a checker that may write would show nowhere
        if not tool.READ_ONLY or not said:
            raise ValueError(f"{name}: nothing keeps its checker from writing (READ_ONLY in scripts/tools, {{read_only}} in ais.json)")

    def whole(k, v):
        tool = tools.of(v)
        if tool.line is not None:  # whoever runs the line, the checker's too: quota.py first
            v = {**v, "readonly": f"python3 {{plugin}}/scripts/quota.py {k} && {v['readonly']}"}
        held(tool, v["name"], "{read_only}" in v["readonly"])
        fill = {"{plugin}": flowhome.tilde(flowhome.PLUGIN), "{read_only}": shlex.join(tool.READ_ONLY), "{open}": " ".join(tool.OPEN)}
        return {**v, **{k: reduce(lambda s, x: s.replace(*x), fill.items(), v[k]) for k in ("readonly", "resume_cmd") if k in v}}
    out = {k: whole(k, v)
           for k, v in store.load(PLUGIN / "ais.json", {}).items() if not k.startswith("_")}
    for e in paid():
        tool = tools.speaking(e.get("format"))
        if not tool:
            continue
        held(tool, entry_name(e))
        own = next((v for v in out.values() if v["runs_with"] == tool.name and not v.get("paid")), {})  # the same program on his subscription
        vendor, runs = PRESETS.get(e.get("vendor") or "", {}), tool.paid_entry(address(e), own)
        out["api:" + e["id"]] = {
            "name": entry_name(e) if on_plan_card(e) else f"{entry_name(e)} · API", "plan": by_month(e), **runs, "runs_with": tool.name, "model_default": model_of(e),
            "effort_arg": own.get("effort_arg", []), "efforts": vendor.get("efforts", []),
            # the effort its program uses by itself, when the vendor takes efforts at all (the Claude API: Claude's)
            "default_effort": own.get("default_effort", "") if vendor.get("efforts") else "",
            "readonly": f'python3 {APIRUN} {e["id"]}{{model}}{{effort}} "{{dir}}" "{{prompt}}"',
            **({} if tool.no_open else {"resume_cmd": f'cd "{{dir}}" && python3 {APIRUN} --open {e["id"]}{{model}}{{effort}} {{sid}}'}),
            "reads": [k for k in own.get("reads", ["text"]) if not (k == "image" and vendor.get("no_images"))],
            "card": "prepend", "paid": e["id"],
            **({} if runs.get("stream_input") else {k: own[k] for k in ("interject", "interject_why") if k in own})}
    return out


def entry_name(e):
    """What a paid entry is called: the name he gave it ("other"), else its vendor's from the table in his language now."""
    m = PRESETS.get(e.get("vendor") or "", {}).get("name")
    if e.get("name") or not m:
        return e.get("name") or e.get("id") or ""
    return words.word(m["key"])


VENDORS = list(_SIGNED_IN)


READY = HOME / "ready.json"  # the AIs that answered when he set them up, in that order (written by answered)


def programs():
    """The programs his own AIs run as: {command: name}, in ais.json's order."""
    return {e["chat_new"][0]: e["name"] for e in map(entries().get, VENDORS) if e and e.get("chat_new")}


def ready():
    """The AIs that answered a real question when he set them up (ready.json, module ais-setup), in that order."""
    known = entries()
    return [k for k in store.load(READY, []) if k in known]


def answered(ai, yes, before=()):
    """The one way ready.json is written: this AI answered him (yes; before: the ones that go ahead of it when the list is
    new), or its key is gone. A key changed later keeps its place: the list says which AIs he works with, not that today's
    key was tried."""
    store.change(READY, lambda rows: list(dict.fromkeys([*(rows or before), ai])) if yes else [x for x in rows if x != ai] if ai in rows else None, [])


SID = "_sid"


def sid_key(ai):
    """The name in a project's session.json of the chat this entry has there now (all its fields: sessions.session)."""
    return ai + SID


def chat_of(name, sess):
    """The id of the chat a task's `chat:` names (flowfiles.chat_id): "board:<entry>" is the board's chat with that entry,
    whose id the project's session has; "" when there is none."""
    ai = tools.board_ai(name)
    return (sess.get(sid_key(ai)) or "") if ai else "" if name == "-" else name


def with_defaults(roles):
    """His roles with the defaults filled in: the one place they are defined. The first AI he set up on the board
    develops (ready.json, module ais-setup), else the first of ais.json; the checker is the next that is not the developer
    (his decision 30: a check is best re-done by another vendor's AI), the developer's own when he has no other. One that
    costs money by use is never a default while he has another (decisions 11, 25): a check runs without asking him."""
    r, known = dict(roles or {}), entries()
    have = ready() or VENDORS
    have = [k for k in have if not metered(known.get(k))] or have
    r.setdefault("developer", have[0])
    r.setdefault("checker", next((k for k in have if k != r["developer"]), r["developer"]))
    return r


MODEL_NAME = tools.base.MODEL_NAME  # offered to the modules that take a model name from him


def model_words(entry, model):
    """What {model} becomes in an entry's commands: its model_arg with the model he chose, else the entry's own
    (model_default: the model saved with a paid entry), else nothing (the AI's own default)."""
    model = model or entry.get("model_default", "")
    return [a.replace("{model}", model) for a in entry.get("model_arg", [])] if model else []


def effort_words(entry, effort):
    """What {effort} becomes in an entry's commands: its effort_arg with the effort he chose, or nothing (its default)."""
    return [a.replace("{effort}", effort) for a in entry.get("effort_arg", [])] if effort else []


def paid_env(eid, env):
    """The environment for a run of paid entry eid (env: what ai_env let through): with his key for its program and nothing
    another key's chat was given (it may be starting this one). None if the entry is gone."""
    e = next((r for r in paid() if r["id"] == eid), None)
    if not e:
        return None
    tool, key, vendor = tools.speaking(e["format"]), str(e.get("key") or ""), PRESETS.get(e.get("vendor") or "", {})
    return {**{k: v for k, v in env.items() if k not in tool.paid_names()}, **tool.paid_env(address(e), key, model_of(e), vendor.get("window", 0))}

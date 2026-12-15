"""A sentence a program shows him: the Chinese original is the key into the board's word lists, the values fill its
{slots}. The page shows tr(key, vars) in his language; "text" is the same sentence filled in, for logs and the AIs.
Every sentence a flow program shows him goes through here, so translations.py can list them all (decision 13, 32)."""


def msg(key, **values):
    return {"text": key.format(**values), "key": key, "vars": {k: str(v) for k, v in values.items()}}

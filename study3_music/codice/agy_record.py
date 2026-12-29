"""Reads the request composed by agy 1.6.4 from its local conversation record (table gen_metadata, protobuf; fields found by inspection)."""
import sqlite3


def fields(b):
    """[(number, value)] of a protobuf message; bytes for length-delimited fields."""
    out, i = [], 0
    def var():
        nonlocal i
        v = s = 0
        while True:
            c = b[i]; i += 1; v |= (c & 127) << s; s += 7
            if c < 128: return v
    while i < len(b):
        k = var(); n, w = k >> 3, k & 7
        if w == 0: out.append((n, var()))
        elif w == 2: l = var(); assert i + l <= len(b); out.append((n, b[i:i + l])); i += l
        elif w in (1, 5): l = 8 if w == 1 else 4; out.append((n, b[i:i + l])); i += l
        else: raise ValueError(w)
    return out


def get(b, *path):
    """Every value at a path of field numbers."""
    vs = [b]
    for n in path: vs = [v for x in vs for k, v in fields(x) if k == n]
    return vs


def tree(b, path=""):
    """Every string or number in the message, for inspection."""
    for n, v in fields(b):
        p = f"{path}.{n}".strip(".")
        if isinstance(v, int): yield p, v; continue
        try:
            sub = list(tree(v, p)) if v else []
            if sub: yield from sub; continue
        except Exception: pass  # noqa: BLE001
        try: yield p, v.decode()
        except UnicodeDecodeError: yield p, v[:40]


def blobs(db):
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try: return [r[0] for r in c.execute("select data from gen_metadata order by rowid")]
    finally: c.close()


def record(blob):
    s = lambda *p: [x.decode() for x in get(blob, 1, *p)]
    return {"system": s(1), "messages": s(2, 3), "tools": [get(t, 1)[0].decode() for t in get(blob, 1, 8)], "model": s(19), "model_label": s(21)}

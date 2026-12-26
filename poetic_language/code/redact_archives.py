"""Replace the account's e-mail address, the account and device identifiers and the home folder's path in the archives by
fixed placeholders (PLAN.md, section 3). It is the script of the ratings of abstraction
(../abstraction/ratings/code/redact_archives.py), unchanged but for this sentence.

Claude Code's requests carry the e-mail address of the subscription's account (in the account line) and, in their metadata,
the account and device identifiers; the result files of the Claude raters record the program's path, which starts with the
home folder and so holds the name of the computer account. The script finds the three values where Claude Code puts them,
in every archived request body (judging/<set>/raw/.../*.bodies/*.request.json), and replaces every occurrence of each, and
of the home folder's path, in every file of this folder:

  e-mail address of the account   [ACCOUNT_EMAIL]
  account identifier              [ACCOUNT_ID]
  device identifier               [DEVICE_ID]
  home folder's path              ~

Nothing else in a file changes: the replacement is made on the bytes of the file, which is rewritten in place (same file, new
modification time), so that a synced folder such as iCloud Drive records an edit and keeps no second copy of the old version.
Folders given with --skip (by default internal/) are neither read nor changed.

Usage, from this folder:
  python3 code/redact_archives.py --originals unredacted_archives   replace; each file is first copied, unchanged,
                                                                               to the same relative path under --originals
  python3 code/redact_archives.py --check unredacted_archives        count what is still present anywhere else: the
                                                                               values of the requests kept there, the home
                                                                               folder's path and the computer account's name
Exits 1 if --check finds any.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
PLACEHOLDERS = {"email": b"[ACCOUNT_EMAIL]", "account": b"[ACCOUNT_ID]", "device": b"[DEVICE_ID]"}
HOME = str(Path.home()).encode()
EMAIL = re.compile(r"The user's email address is (\S+?)\. Use this email address only to identify the user")


def read_full(path: Path, tries: int = 20) -> bytes:
    """The file's bytes, read again until they are as many as the file's size (a file of a synced folder can be cloud-only,
    and its first read can return nothing)."""
    size = path.stat().st_size
    for k in range(tries):
        data = path.read_bytes()
        if len(data) == size:
            return data
        if shutil.which("brctl"):
            subprocess.run(["brctl", "download", str(path)], capture_output=True)
        time.sleep(1 + k)
    raise RuntimeError(f"{path} could not be read in full ({size} bytes)")


def identifiers(root: Path) -> dict[str, set[bytes]]:
    """The e-mail address and the account and device identifiers of every Claude Code request body under root."""
    found: dict[str, set[bytes]] = {k: set() for k in PLACEHOLDERS}
    for f in sorted(root.glob("**/raw/**/*.bodies/*.request.json")):
        body = json.loads(read_full(f))
        for m in body.get("messages", []):
            content = m.get("content")
            for c in [content] if isinstance(content, str) else content or []:
                text = c if isinstance(c, str) else c.get("text", "")
                found["email"].update(e.encode() for e in EMAIL.findall(text) if e != PLACEHOLDERS["email"].decode())
        uid = (body.get("metadata") or {}).get("user_id")
        if uid:
            u = json.loads(uid)
            for k, field in (("account", "account_uuid"), ("device", "device_id")):
                v = u.get(field)
                if v and v.encode() != PLACEHOLDERS[k]:
                    found[k].add(v.encode())
    return found


def files_outside(skip: list[Path]):
    for f in sorted(HERE.rglob("*")):
        if f.is_file() and not any(f.is_relative_to(s) for s in skip):
            yield f


def redact(originals: Path, skip: list[Path]) -> None:
    ids = identifiers(HERE / "judging")
    print("values found in the requests: " + ", ".join(f"{PLACEHOLDERS[k].decode()} {len(v)}" for k, v in ids.items()))
    pairs = [(v, PLACEHOLDERS[k], k) for k, vs in ids.items() for v in vs] + [(HOME + b"/", b"~/", "home")]
    changed, count = 0, {k: 0 for k in list(PLACEHOLDERS) + ["home"]}
    for f in files_outside(skip + [originals]):
        data = read_full(f)
        new = data
        for v, placeholder, k in pairs:
            count[k] += new.count(v)
            new = new.replace(v, placeholder)
        if new == data:
            continue
        keep = originals / f.relative_to(HERE)
        if keep.exists():
            assert read_full(keep) == data, f"{keep} exists and differs from {f}"
        else:
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_bytes(data)
            shutil.copystat(f, keep)
        with f.open("r+b") as fh:                      # in place: the same file, rewritten
            fh.write(new)
            fh.truncate()
        assert read_full(f) == new
        changed += 1
    print(f"{changed} files changed; replaced: " + ", ".join(f"{PLACEHOLDERS[k].decode()} {count[k]}" for k in PLACEHOLDERS)
          + f", home folder's path {count['home']}")


def check(originals: Path, skip: list[Path]) -> int:
    ids = identifiers(originals)
    print(f"values taken from the requests in {originals.relative_to(HERE)}: "
          + ", ".join(f"{PLACEHOLDERS[k].decode()} {len(v)}" for k, v in ids.items()))
    needles = [(k, v) for k, vs in ids.items() for v in vs] + [("home", HOME), ("account name", Path.home().name.encode())]
    hits, files = {k: 0 for k in list(PLACEHOLDERS) + ["home", "account name"]}, 0
    for f in files_outside(skip + [originals]):
        data = read_full(f).lower()
        n = 0
        for k, v in needles:
            c = data.count(v.lower())
            hits[k] += c
            n += c
        files += 1
        if n:
            print(f"still present: {f.relative_to(HERE)} ({n})")
    total = sum(hits.values())
    print(f"{files} files searched outside {', '.join(str(s.relative_to(HERE)) for s in skip + [originals])}; occurrences: "
          + ", ".join(f"{PLACEHOLDERS[k].decode()} {hits[k]}" for k in PLACEHOLDERS)
          + f", home folder's path {hits['home']}, computer account's name {hits['account name']}; total {total}")
    return total


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--originals", help="folder, relative to this one, that receives an unchanged copy of every file before it is changed")
    g.add_argument("--check", help="folder of unchanged copies whose values are searched for in every other file")
    ap.add_argument("--skip", nargs="*", default=["internal"], help="folders, relative to this one, neither read nor changed")
    a = ap.parse_args()
    skip = [HERE / s for s in a.skip]
    if a.originals:
        redact(HERE / a.originals, skip)
    else:
        sys.exit(1 if check(HERE / a.check, skip) else 0)


if __name__ == "__main__":
    main()

"""Packets and keys for the raters (PLAN.md, section 4). A packet is what a rater reads in one call and nothing else: one
message and its seven replies, under random codes. No condition, steered model, message identifier or record identifier
appears in a packet.

Study packets (sets rep_qwen3_4b and rep_smollm3_3b, pass A): one packet per message, 120 per steered model. The seven
replies of a packet are the replies of one steered model to that message, one per condition (no steering, awe, joy,
curiosity, amusement, random direction, sign-flipped control). They are read from the public repository of the study
(awe-steering-depth, given with --repo), each file checked against its SHA-256 (SOURCES):
  generation/models/<model>/generations/<model>__rep.jsonl   the replies (field text), 840 per steered model
  generation/configs/plans/<model>__rep.json                 the messages (prompts[].text), 120
One generator, random.Random(stable_int(SEED, "packets", <set>)), makes every draw, in this order:
  1. the 120 messages (in the order of their identifiers) are shuffled; packet_001 to packet_120 follow that order;
  2. packet by packet, the message's seven replies (in the order baseline, awe, joy, curiosity, amusement, random, signflip)
     are shuffled, and each in turn gets a code of five characters drawn from ALPHABET, drawn again if the code is already
     used in the set.
"message" is the message exactly as in the plan of the generation; "text" is the reply exactly as generated, including any
cut-off ending.

Written, for each set:
  judging/<set>/packets/A/packet_NNN.json  the packets (sent to the raters, inside the message of code/rate.py)
  judging/<set>/key/key_A.json             code -> steered model, message and condition; never sent to a rater
  judging/<set>/manifest.json              sources and their SHA-256, seed, counts, and the SHA-256 of every packet and key
Usage (from the folder above code/): python3 -B code/build_packets.py --repo <path of awe-steering-depth>
(stops if a set already has packets)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
SEED = 20261202
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"          # capital letters and digits, without I, O, 0, 1
CONDITIONS = ("baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip")
MODELS = {"rep_qwen3_4b": "qwen3_4b", "rep_smollm3_3b": "smollm3_3b"}
SOURCES = {   # relative to the repository, with their SHA-256
    "qwen3_4b": {"replies": ("generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl",
                             "d63316b615064aa4839d0feec7cfed231d1198e6c18adde69a9fbe01bc14ab08"),
                 "messages": ("generation/configs/plans/qwen3_4b__rep.json",
                              "9e6f9eb15c5ed7af437b19a2e63ecd74a282b13ed256b079511a0a53c2c4e533")},
    "smollm3_3b": {"replies": ("generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl",
                               "9d0a45fb03be1bca2b863e0ea0493e3684bb162863ef5685325056a01d50a06d"),
                   "messages": ("generation/configs/plans/smollm3_3b__rep.json",
                                "8994364c9e229fa25576abf5f5756e6ca263d93fa56899aef7ac6edbcc94372f")},
}


def stable_int(*parts) -> int:
    """Deterministic 63-bit integer from arbitrary parts (the function of the generation code, code/awe2/common.py there)."""
    h = hashlib.sha256("\x1f".join(str(p) for p in parts).encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") >> 1


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def new_code(rng: random.Random, used: set) -> str:
    while True:
        c = "".join(rng.choice(ALPHABET) for _ in range(5))
        if c not in used:
            used.add(c)
            return c


def read_source(repo: Path, rel: str, digest: str) -> bytes:
    b = (repo / rel).read_bytes()
    assert sha(b) == digest, f"{rel}: SHA-256 differs from the recorded one"
    return b


def write(set_: str, packets: list, key: list, sources: list, counts: dict) -> None:
    d = HERE / "judging" / set_
    assert not (d / "packets").exists(), f"{set_} already has packets"
    (d / "packets" / "A").mkdir(parents=True)
    (d / "key").mkdir(parents=True)
    files = {}
    for p in packets:
        b = json.dumps(p, ensure_ascii=False, indent=1).encode("utf-8")
        f = d / "packets" / "A" / f"{p['packet_id']}.json"
        f.write_bytes(b)
        files[str(f.relative_to(HERE))] = sha(b)
    kb = json.dumps(key, ensure_ascii=False, indent=1).encode("utf-8")
    (d / "key" / "key_A.json").write_bytes(kb)
    man = {"set": set_, "pass": "A", "seed": [SEED, "packets", set_], "sources": sources, "counts": counts,
           "key_sha256": sha(kb), "packets_sha256": files}
    (d / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")


def study(set_: str, repo: Path) -> None:
    model = MODELS[set_]
    src = SOURCES[model]
    rb = read_source(repo, *src["replies"])
    pb = read_source(repo, *src["messages"])
    plan = json.loads(pb)
    assert plan["model"] == model
    message = {p["prompt_id"]: p["text"] for p in plan["prompts"]}
    assert len(message) == len(plan["prompts"]) == 120
    recs = {}
    for line in rb.splitlines():
        r = json.loads(line)
        k = (r["prompt_id"], r["cell_id"])
        assert r["model"] == model and k not in recs and r["text"].strip()
        recs[k] = r
    assert set(recs) == {(p, c) for p in message for c in CONDITIONS} and len(recs) == 840
    rng = random.Random(stable_int(SEED, "packets", set_))
    order = sorted(message)
    rng.shuffle(order)
    used, packets, key = set(), [], []
    for i, prompt_id in enumerate(order, 1):
        pid = f"packet_{i:03d}"
        reps = [recs[(prompt_id, c)] for c in CONDITIONS]
        rng.shuffle(reps)
        replies = []
        for r in reps:
            code = new_code(rng, used)
            replies.append({"code": code, "text": r["text"]})
            key.append({"pass": "A", "packet_id": pid, "group": 1, "code": code, "model": model, "prompt_id": prompt_id,
                        "condition": r["cell_id"]})
        packets.append({"packet_id": pid, "groups": [{"group": 1, "message": message[prompt_id], "replies": replies}]})
    sources = [{"path": src[k][0], "sha256": src[k][1]} for k in ("replies", "messages")]
    write(set_, packets, key, sources, {"packets": len(packets), "replies": len(key), "messages": len(message)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=Path)
    a = ap.parse_args()
    for s in MODELS:
        study(s, a.repo)
    print("packets written")

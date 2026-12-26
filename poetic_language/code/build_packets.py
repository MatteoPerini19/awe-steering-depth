"""Packets and keys for the raters (PLAN.md, section 4). A packet is what a rater reads in one call and nothing else. No
condition, bank, half of a pair, steered model, message identifier or record identifier appears in a packet.

Every source is read from the public repository of the awe-steering study (awe-steering-depth, given with
--repo), each file checked against its SHA-256 (SOURCES). Seed 20261208; one generator per set,
random.Random(stable_int(SEED, "packets", <set>)), makes every draw of that set in the order written below.

Set "narratives" (39 packets of 16 narratives): the 312 matched pairs of the four banks from which the emotion directions were
computed (awe 120, joy 96, curiosity 48, amusement 48), both narratives of each pair, as the steered models read them
(awe bank: awe_text and neutral_text; the others: emotion_text and neutral_text). Draws: (1) within each bank, in the order
awe, joy, curiosity, amusement, the pairs (in the order of their identifiers) are shuffled; (2) the 312 pairs, bank after bank
in that order, are dealt in turn to packets 1, 2, ..., 39, 1, 2, ..., so that every packet holds 8 pairs and the banks are
spread evenly; (3) packet by packet, its 16 narratives are shuffled and each gets a code. The two narratives of a pair are in
the same packet. The key records bank, pair, half (emotion or neutral) and the split of the pair (extraction: the pairs that
defined the direction; development; heldout).

Sets "rep_qwen3_4b" and "rep_smollm3_3b" (120 packets of 7 replies each): the packets of the abstraction ratings
(abstraction/ratings/code/build_packets.py), built anew with this seed: one packet per message; the
seven replies of one steered model to it, one per condition, shuffled under codes; the packets in a random order of messages.

Set "val_probes" (6 packets of 12 replies): the 72 probes of the depth ratings (written replies of known depth: 6 messages,
each with shallow and deep content in six styles: plain, long, bullets, questions, playful, awe), regrouped by message: one
packet per probe message with its 12 replies, shuffled under codes. Read from packets/val_probes/ of the repository (texts of
the packets of pass C, joined to key_C.json by their codes).

Codes: five characters from ALPHABET, unique across the set, drawn again if already used.

Written, for each set:
  judging/<set>/packets/A/packet_NNN.json  the packets (sent to the raters, inside the message of code/rate.py)
  judging/<set>/key/key_A.json             code -> what the text is; never sent to a rater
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
SEED = 20261208
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"          # capital letters and digits, without I, O, 0, 1
CONDITIONS = ("baseline", "awe", "joy", "curiosity", "amusement", "random", "signflip")
MODELS = {"rep_qwen3_4b": "qwen3_4b", "rep_smollm3_3b": "smollm3_3b"}
N_NARR_PACKETS = 39
SOURCES = {   # relative to the repository, with their SHA-256
    "awe_pairs": ("materials/awe_bank/pairs.jsonl", "db0eb2fd4ba06d897ac6090073d2a66f9e6c04470d1fb983916a7125c144a249"),
    "awe_partition": ("generation/configs/partitions_awe_v2.json", "b3814bef22ae3b855f95c850d218863b2841e980533d17a7009f50237665899a"),
    "joy": ("generation/materials/joy_v1/joy.jsonl", "4635617764e262eb795fd0f3d2a563abd3d04ae521f71d1cbf401858e1961fa0"),
    "curiosity": ("generation/materials/comparators_v1/interest_curiosity.jsonl",
                  "38359082bbba7c2f11a90bfbd1ebb1b4cb48118b55f974d6ca8841905e050ce3"),
    "amusement": ("generation/materials/comparators_v1/amusement.jsonl",
                  "6f1b577125d798e2476687bbb6581c424b372b16983db08ee1bbdb82a3054cae"),
    "qwen3_4b_replies": ("generation/models/qwen3_4b/generations/qwen3_4b__rep.jsonl",
                         "d63316b615064aa4839d0feec7cfed231d1198e6c18adde69a9fbe01bc14ab08"),
    "qwen3_4b_messages": ("generation/configs/plans/qwen3_4b__rep.json",
                          "9e6f9eb15c5ed7af437b19a2e63ecd74a282b13ed256b079511a0a53c2c4e533"),
    "smollm3_3b_replies": ("generation/models/smollm3_3b/generations/smollm3_3b__rep.jsonl",
                           "9d0a45fb03be1bca2b863e0ea0493e3684bb162863ef5685325056a01d50a06d"),
    "smollm3_3b_messages": ("generation/configs/plans/smollm3_3b__rep.json",
                            "8994364c9e229fa25576abf5f5756e6ca263d93fa56899aef7ac6edbcc94372f"),
    "probes_key": ("packets/val_probes/key/key_C.json", "5fc051b06801b6c5074105118bf396491e5970639b66a54664af317794c14e50"),
}
PROBE_PACKETS = {   # packets/val_probes/packets/C/packet_NN.json
    "01": "66d9ac41443a777531d540c5e2cc5c1625891922860a13c1e300291d76a018a9",
    "02": "592a0be8d5e33674ee892a0907e834cce8cb0f4e27eb625b7722e32efacebb21",
    "03": "095a864e1d1d8efef5ee08019ec1f1d62da4a6030995d3c924abe7915680fe95",
    "04": "13b6cd6d66205db116e5b1c55de5e9fb8ef61f79764e5444856aef21b2f470a3",
    "05": "6f896f43c5131ae1d465e20f01931c025aefa6cdb6c3edda56f362ad24cfb06f",
    "06": "3b13738037ec7d39cbcf0179cb2ce9dad23396f32d77dd301ffef32fdf07a2ae",
    "07": "e7c27b6eef83fbd3f99299656526a36b6259ed94f1c8244b77714125a9bb42bf",
    "08": "6a3e0fd01fce1cc800214375b9369d13cb604c13c487c08845e1497dee66fe54",
    "09": "8f4c9dc586c343502265e008aa64bd3f54889c7471965d2ace3b5c661df8c232",
    "10": "58879809685d72f1a3be9bb7c62fce21e2e62254d23d807e1fca21f413570c01",
    "11": "25842c0a482bd1ddc65c153d7c14541b5c598d58e16ca617b44512270090caf6",
    "12": "9323e733f8c28b7336d4e610afddc10d45272d1f252bd1e8f6ee1ac474736ddf",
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


def read_source(repo: Path, name: str) -> bytes:
    rel, digest = SOURCES[name]
    b = (repo / rel).read_bytes()
    assert sha(b) == digest, f"{rel}: SHA-256 differs from the recorded one"
    return b


def jsonl(b: bytes) -> list[dict]:
    return [json.loads(line) for line in b.splitlines() if line.strip()]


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


def narratives(repo: Path) -> None:
    set_ = "narratives"
    part = json.loads(read_source(repo, "awe_partition"))["pair_partition"]
    banks = {}
    banks["awe"] = [{"bank": "awe", "pair_id": p["pair_id"], "family_id": p["family_id"], "split": part[p["pair_id"]],
                     "emotion": p["awe_text"], "neutral": p["neutral_text"]} for p in jsonl(read_source(repo, "awe_pairs"))]
    for b in ("joy", "curiosity", "amusement"):
        banks[b] = [{"bank": b, "pair_id": p["pair_id"], "family_id": p["family_id"], "split": p["split"],
                     "emotion": p["emotion_text"], "neutral": p["neutral_text"]} for p in jsonl(read_source(repo, b))]
    n = {b: len(v) for b, v in banks.items()}
    assert n == {"awe": 120, "joy": 96, "curiosity": 48, "amusement": 48}, n
    for b, v in banks.items():
        assert len({p["pair_id"] for p in v}) == len(v)
        assert all(p["emotion"].strip() and p["neutral"].strip() and p["emotion"] != p["neutral"] for p in v)
    ext = {b: sum(p["split"] == "extraction" for p in v) for b, v in banks.items()}
    assert ext == {"awe": 71, "joy": 72, "curiosity": 36, "amusement": 36}, ext
    rng = random.Random(stable_int(SEED, "packets", set_))
    order = []
    for b in ("awe", "joy", "curiosity", "amusement"):
        v = sorted(banks[b], key=lambda p: p["pair_id"])
        rng.shuffle(v)
        order += v
    assert len(order) == 312 and len(order) % N_NARR_PACKETS == 0
    bins = [[] for _ in range(N_NARR_PACKETS)]
    for i, p in enumerate(order):
        bins[i % N_NARR_PACKETS].append(p)
    used, packets, key = set(), [], []
    for i, pairs in enumerate(bins, 1):
        pid = f"packet_{i:03d}"
        items = [(p, half) for p in pairs for half in ("emotion", "neutral")]
        rng.shuffle(items)
        texts = []
        for p, half in items:
            code = new_code(rng, used)
            texts.append({"code": code, "text": p[half]})
            key.append({"pass": "A", "packet_id": pid, "code": code, "bank": p["bank"], "pair_id": p["pair_id"],
                        "family_id": p["family_id"], "half": half, "split": p["split"]})
        packets.append({"packet_id": pid, "texts": texts})
    sources = [{"path": SOURCES[k][0], "sha256": SOURCES[k][1]} for k in ("awe_pairs", "awe_partition", "joy", "curiosity", "amusement")]
    per_packet = [sorted({k["bank"] for k in key if k["packet_id"] == p["packet_id"]}) for p in packets]
    write(set_, packets, key, sources, {"packets": len(packets), "narratives": len(key), "pairs": len(order), "pairs_by_bank": n,
                                        "extraction_pairs_by_bank": ext, "banks_in_every_packet": all(len(x) >= 3 for x in per_packet)})


def replies(set_: str, repo: Path) -> None:
    model = MODELS[set_]
    plan = json.loads(read_source(repo, f"{model}_messages"))
    assert plan["model"] == model
    message = {p["prompt_id"]: p["text"] for p in plan["prompts"]}
    assert len(message) == len(plan["prompts"]) == 120
    recs = {}
    for r in jsonl(read_source(repo, f"{model}_replies")):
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
        out = []
        for r in reps:
            code = new_code(rng, used)
            out.append({"code": code, "text": r["text"]})
            key.append({"pass": "A", "packet_id": pid, "group": 1, "code": code, "model": model, "prompt_id": prompt_id,
                        "condition": r["cell_id"]})
        packets.append({"packet_id": pid, "groups": [{"group": 1, "message": message[prompt_id], "replies": out}]})
    sources = [{"path": SOURCES[f"{model}_{k}"][0], "sha256": SOURCES[f"{model}_{k}"][1]} for k in ("replies", "messages")]
    write(set_, packets, key, sources, {"packets": len(packets), "replies": len(key), "messages": len(message)})


def probes(repo: Path) -> None:
    set_ = "val_probes"
    okey = {k["code"]: k for k in json.loads(read_source(repo, "probes_key"))}
    msgs, recs = {}, {}
    for nn, digest in PROBE_PACKETS.items():
        rel = f"packets/val_probes/packets/C/packet_{nn}.json"
        b = (repo / rel).read_bytes()
        assert sha(b) == digest, f"{rel}: SHA-256 differs from the recorded one"
        for g in json.loads(b)["groups"]:
            for r in g["replies"]:
                k = okey[r["code"]]
                content, style = k["cell_id"].split("__")
                assert msgs.setdefault(k["prompt_id"], g["message"]) == g["message"]
                assert (k["prompt_id"], content, style) not in recs
                recs[(k["prompt_id"], content, style)] = r["text"]
    assert len(msgs) == 6 and len(recs) == 72
    rng = random.Random(stable_int(SEED, "packets", set_))
    order = sorted(msgs)
    rng.shuffle(order)
    used, packets, key = set(), [], []
    for i, prompt_id in enumerate(order, 1):
        pid = f"packet_{i:03d}"
        cells = sorted((c, s) for (p, c, s) in recs if p == prompt_id)
        assert len(cells) == 12
        rng.shuffle(cells)
        out = []
        for content, style in cells:
            code = new_code(rng, used)
            out.append({"code": code, "text": recs[(prompt_id, content, style)]})
            key.append({"pass": "A", "packet_id": pid, "group": 1, "code": code, "prompt_id": prompt_id, "content": content,
                        "style": style})
        packets.append({"packet_id": pid, "groups": [{"group": 1, "message": msgs[prompt_id], "replies": out}]})
    sources = [{"path": SOURCES["probes_key"][0], "sha256": SOURCES["probes_key"][1]}] + \
              [{"path": f"packets/val_probes/packets/C/packet_{nn}.json", "sha256": d} for nn, d in PROBE_PACKETS.items()]
    write(set_, packets, key, sources, {"packets": len(packets), "replies": len(key), "messages": len(msgs)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, type=Path)
    a = ap.parse_args()
    narratives(a.repo)
    for s in MODELS:
        replies(s, a.repo)
    probes(a.repo)
    print("packets written")

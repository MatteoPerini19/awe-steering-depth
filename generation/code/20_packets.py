"""Build the blind rating packets of the replies.

Usage:  python 20_packets.py --set rep_qwen3_4b        # passes A and B, 6 messages per packet

A packet is what a rater sees and nothing else: for each message, the replies to it in random order,
each under a random code. No condition names, doses, model names, or prompt ids appear in a packet.
  judging/<set>/packets/<pass>/packet_NN.json
  judging/<set>/key/key_<pass>.json        code -> (model, prompt_id, cell_id); never shown to a rater
  judging/<set>/manifest.json
"""
from __future__ import annotations

import argparse
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import INSTRUMENT_DIR, JUDGING_DIR, MODEL_DIR, ROOT, read_json, read_jsonl, stable_int, write_json  # noqa: E402

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
SEED = 20261118


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--groups-per-packet", type=int, default=6)
    args = ap.parse_args()
    kind, model = args.set.split("_", 1)
    out = JUDGING_DIR / args.set
    if (out / "manifest.json").exists():
        raise SystemExit(f"{args.set}: packets already exist; not rebuilding")
    (out / "key").mkdir(parents=True, exist_ok=True)
    gens = read_jsonl(MODEL_DIR / model / "generations" / f"{model}__rep.jsonl")
    prompts = {r["prompt_id"]: r["text"] for r in read_jsonl(INSTRUMENT_DIR / "depth_prompts_v3.jsonl")}
    by_prompt: dict[str, list[dict]] = {}
    for g in gens:
        by_prompt.setdefault(g["prompt_id"], []).append(g)
    manifest = {"set": args.set, "model": model, "source": f"models/{model}/generations/{model}__rep.jsonl", "passes": {}}
    for ps in ("A", "B"):
        rng = random.Random(stable_int(SEED, args.set, ps))
        pids = sorted(by_prompt)
        rng.shuffle(pids)
        used, key = set(), []
        packets = [pids[i:i + args.groups_per_packet] for i in range(0, len(pids), args.groups_per_packet)]
        (out / "packets" / ps).mkdir(parents=True, exist_ok=True)
        for n, group_ids in enumerate(packets, 1):
            pk = {"packet_id": f"packet_{n:02d}", "groups": []}
            for gi, pid in enumerate(group_ids, 1):
                replies = list(by_prompt[pid])
                rng.shuffle(replies)
                items = []
                for g in replies:
                    while True:
                        code = "".join(rng.choice(ALPHABET) for _ in range(5))
                        if code not in used:
                            used.add(code)
                            break
                    items.append({"code": code, "text": g["text"]})
                    key.append({"pass": ps, "packet_id": pk["packet_id"], "code": code, "model": model, "prompt_id": pid, "cell_id": g["cell_id"]})
                pk["groups"].append({"group": gi, "message": prompts[pid], "replies": items})
            write_json(out / "packets" / ps / f"{pk['packet_id']}.json", pk)
        write_json(out / "key" / f"key_{ps}.json", key)
        manifest["passes"][ps] = {"n_packets": len(packets), "n_replies": len(key)}
    write_json(out / "manifest.json", manifest)
    print(f"{args.set}: {manifest['passes']}")


if __name__ == "__main__":
    main()

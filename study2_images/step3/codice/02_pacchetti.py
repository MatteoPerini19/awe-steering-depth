"""Packets and key: one message with all its versions, random codes and order. Usage: python3 -B codice/02_pacchetti.py 0.25"""
import hashlib, json, random, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]; dose = sys.argv[1]; set_ = f"d{dose}"; ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
src = H / f"materiali/risposte_{dose}.jsonl"; rows = [json.loads(x) for x in open(src)]
by = {}
for r in rows: by.setdefault(r["prompt_id"], []).append(r)
assert len(by) == 180 and all(len(v) == (7 if v[0]["serie"] == "pilot" else 5) for v in by.values()) and len(rows) == 1020 and all(r["testo"].strip() for r in rows)
seed = int.from_bytes(hashlib.sha256(f"20261228\x1fpackets\x1f{set_}".encode()).digest()[:8], "big") >> 1
rng = random.Random(seed); order = sorted(by); rng.shuffle(order); used = set(); key = []; d = H / "judging" / set_
(d / "packets/A").mkdir(parents=True); (d / "key").mkdir(); sha = {}
for i, p in enumerate(order, 1):
    v = sorted(by[p], key=lambda r: r["condizione"]); rng.shuffle(v); out = []
    for r in v:
        while (c := "".join(rng.choice(ALPHABET) for _ in range(5))) in used or "AWE" in c or "JOY" in c: pass
        used.add(c); out.append({"code": c, "text": r["testo"]}); key.append({"packet_id": f"packet_{i:03d}", "code": c, "prompt_id": p, "serie": r["serie"], "condizione": r["condizione"]})
    b = json.dumps({"packet_id": f"packet_{i:03d}", "groups": [{"group": 1, "message": v[0]["messaggio"], "replies": out}]}, ensure_ascii=False, indent=1).encode()
    (d / f"packets/A/packet_{i:03d}.json").write_bytes(b); sha[f"packet_{i:03d}"] = hashlib.sha256(b).hexdigest()
k = json.dumps(key, ensure_ascii=False, indent=1).encode(); (d / "key/key_A.json").write_bytes(k)
json.dump({"seed": seed, "source_sha256": hashlib.sha256(src.read_bytes()).hexdigest(), "key_sha256": hashlib.sha256(k).hexdigest(), "packets_sha256": sha}, open(d / "manifest.json", "w"), indent=1)
print(len(order), "packets", len(key), "replies")

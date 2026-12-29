"""One table of ratings and one table of replies for the three studies, with the same names everywhere.
Reads the ratings of each study where they are; changes nothing there. Writes analysis/ratings.csv.gz and analysis/replies.csv.gz.
Usage, from the paper's folder:  python3 -B scripts/01_build_data.py
"""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
OUT = HERE / "analysis"
S1, S2, S3 = ROOT / "ratings/analysis", ROOT / "study2_images/step3", ROOT / "study3_music"
FAMILY = {**dict.fromkeys(("haiku", "sonnet", "opus"), "Anthropic"), **dict.fromkeys(("luna", "terra", "sol"), "OpenAI"),
          **dict.fromkeys(("hydrogen", "argon", "carbon", "neon", "helium"), "Google")}
RATING = {"depth_profundity": "depth", "fundamental_principles": "principles", "differentiation": "differentiation", "integration": "integration"}
C2 = {"nessuno": "none", "awe": "awe", "positiva": "amusement", "permutata": "permuted", "testo": "narrative_awe", "vanelk": "awe_films", "altre3": "awe_others"}
C3 = {"nessuno": "none", "awe": "awe", "gioia": "joy", "calma": "calm", "paura": "fear", "caso": "random_clips", "testo": "narrative_awe"}


def study1():
    parts = []
    for f, name in (("r1", "depth"), ("P", "principles"), ("D", "differentiation"), ("I", "integration")):
        d = pd.read_csv(S1 / f"long_{f}_panel.csv").rename(columns={"prompt_ID": "message", "rater_ID": "rater", "depth": "value", "llm": "model"})
        d["rating"] = name
        parts.append(d)
    d = pd.concat(parts)
    d["condition"] = d.condition.replace({"baseline": "none"})
    d["study"], d["dose"] = "1", d.model.map({"qwen3_4b": 0.375, "smollm3_3b": 0.20})
    return d


def from_results(folders, key, names):
    """The four ratings of depth of one set, from the answers of the raters and the key of the codes."""
    rows = []
    for folder in folders:
        for f in sorted(folder.glob("results/r1/*/A/*.json")) + sorted(folder.glob("results/r234/*/A/*.json")):
            for x in json.loads(f.read_text(encoding="utf-8"))["ratings"]:
                rows += [dict(code=x["code"], rater=f.parts[-3], rating=RATING[k], value=v) for k, v in x.items() if k != "code"]
    d = pd.DataFrame(rows).merge(pd.read_json(key)[["code", "prompt_id", "condizione"]], on="code", validate="many_to_one")
    assert len(d) == len(rows)
    d["condition"] = d.condizione.map(names)
    return d.rename(columns={"prompt_id": "message"})


def study2():
    d = from_results([S2 / "judging/d0.25", S2 / "judging_gemini/d0.25"], S2 / "judging/d0.25/key/key_A.json", C2)
    d["study"], d["model"], d["dose"] = "2", "qwen3vl_4b", 0.25
    return d


def study3():
    parts = []
    for f, dose in (("prova", 0.25), ("prova375", 0.375)):
        d = from_results([S3 / "judging" / f], S3 / "judging" / f / "key/key_A.json", C3)
        d["dose"] = dose
        parts.append(d)
    d = pd.concat(parts)
    d["study"], d["model"] = "3", "qwen25omni_3b"
    return d


COLS = ["study", "model", "dose", "message", "condition", "rater", "family", "rating", "value"]
R = pd.concat([study1(), study2(), study3()])
R["family"] = R.rater.map(FAMILY)
R = R[COLS]
assert R.notna().all().all() and R.value.between(1, 7).all() and (R.value % 1 == 0).all()
assert not R.duplicated(["study", "model", "dose", "message", "condition", "rater", "rating"]).any()
R["value"] = R.value.astype(int)
R.to_csv(OUT / "ratings.csv.gz", index=False)
n = R.groupby(["study", "model", "dose"]).agg(ratings=("value", "size"), raters=("rater", "nunique"), messages=("message", "nunique"), conditions=("condition", "nunique"))
print(n.to_string())

T = []
for m, dose in (("qwen3_4b", 0.375), ("smollm3_3b", 0.20)):
    for line in open(ROOT / f"generation/models/{m}/generations/{m}__rep.jsonl"):
        r = json.loads(line)
        T.append(dict(study="1", model=m, dose=dose, message=r["prompt_id"], condition={"baseline": "none"}.get(r["cell_id"], r["cell_id"]), text=r["text"], nll=r["nll_unsteered"], finished=r["ended_with_eos"]))
for line in open(S2 / "materiali/risposte_0.25.jsonl"):
    r = json.loads(line)
    T.append(dict(study="2", model="qwen3vl_4b", dose=0.25, message=r["prompt_id"], condition=C2[r["condizione"]], text=r["testo"], nll=r["nll"], finished=r["finita"], user=r["messaggio"], domain=r["domain"]))
for f, dose in (("prova", 0.25), ("prova375", 0.375)):
    for line in open(S3 / f"materiali/risposte_{f}.jsonl"):
        r = json.loads(line)
        T.append(dict(study="3", model="qwen25omni_3b", dose=dose, message=r["prompt_id"], condition=C3[r["condizione"]], text=r["testo"], nll=r["nll"], finished=r["finita"], user=r["messaggio"], domain=r["domain"]))
T = pd.DataFrame(T)
T["words"] = T.text.str.split().str.len()
# style of the replies: poetic style (Study 1, mean of three raters) or figurative language (Studies 2 and 3 at strength 0.25, one rater);
# expressed awe (0-4) and coherence (1-5) from the same rater of Studies 2 and 3
Y = pd.read_csv(ROOT / "poetic_language/analysis/panel_means_replies.csv")
Y = Y.rename(columns={"llm": "model", "prompt_ID": "message", "poetic_style": "style"})[["model", "message", "condition", "style"]]
Y["condition"] = Y.condition.replace({"baseline": "none"})
parts = [Y.assign(dose=Y.model.map({"qwen3_4b": 0.375, "smollm3_3b": 0.20}))]
for base, key, names, model in ((S2 / "judging/d0.25", "key/key_A.json", C2, "qwen3vl_4b"), (S3 / "judging/prova", "key/key_A.json", C3, "qwen25omni_3b")):
    K = pd.DataFrame(json.load(open(base / key)))
    E = pd.DataFrame([x for f in sorted((base / "results/eq/sonnet/A").glob("*.json")) for x in json.load(open(f))["ratings"]]).merge(K, on="code", validate="one_to_one")
    parts.append(pd.DataFrame(dict(model=model, dose=0.25, message=E.prompt_id, condition=E.condizione.map(names), style=E.figurative, expressed_awe=E.awe, coherence=E.coherence)))
Y = pd.concat(parts)
assert not Y.duplicated(["model", "dose", "message", "condition"]).any()
T = T.merge(Y, on=["model", "dose", "message", "condition"], how="left", validate="one_to_one")
print(T.groupby(["model", "dose"])[["style", "expressed_awe", "coherence"]].apply(lambda x: x.notna().sum()).to_string())
u = T.dropna(subset=["user"]).drop_duplicates("message").set_index("message")
T["user"], T["domain"] = T.message.map(u.user), T.message.map(u.domain)
assert T.user.notna().all() and not T.duplicated(["study", "model", "dose", "message", "condition"]).any()
T.to_csv(OUT / "replies.csv.gz", index=False)
g = T.groupby(["study", "model", "dose", "condition"]).agg(n=("words", "size"), words=("words", "mean"), nll=("nll", "mean"), finished=("finished", "mean"))
print(g.round(3).to_string())
k = R.drop_duplicates(["study", "model", "dose", "message", "condition"]).merge(T, on=["study", "model", "dose", "message", "condition"], how="outer", indicator=True)
print(k._merge.value_counts().to_string())

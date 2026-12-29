"""Every number and every table of the article and of the Supplementary Materials.
Reads analysis/*.csv (written by 01, 02, 07 and 08), the records of the checks of Studies 2 and 3, and, for the materials of Study 1,
the register of its numbers. Writes generated/numbers.tex (called in the text as \\N{key}),
generated/numbers.json (key -> value and source) and generated/tab_*.tex.
Usage, from the paper's folder:  python3 -B scripts/03_numbers.py
"""
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parents[1]
ROOT, AN, GEN = HERE.parent, HERE / "analysis", HERE / "generated"
S2, S3 = ROOT / "study2_images", ROOT / "study3_music"
REG = {}


def rnd(x, nd=2):
    return str(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def f(x, nd=2, plus=False):
    """APA number: math minus; a value that rounds to zero has no sign."""
    s = rnd(x, nd)
    if float(s) == 0:
        return f"{0:.{nd}f}"
    return ("+" if plus and not s.startswith("-") else "") + s.replace("-", "$-$")


def fb(x, nd=2):
    """Bound of an interval: a negative bound stays visibly negative."""
    s = rnd(x, nd)
    if float(s) == 0:
        return ("$-$" if float(x) < 0 else "") + f"{0:.{nd}f}"
    return s.replace("-", "$-$")


def nl(x, nd=2):
    """No leading zero: correlations, AUC, p."""
    s = rnd(x, nd)
    neg, s = s.startswith("-"), s.lstrip("-")
    return ("$-$" if neg and float(s) else "") + (s[1:] if s.startswith("0.") else s)


def pv(p):
    return "$p < .001$" if p < .001 else f"$p = {nl(p, 3)}$"


def ps(p):
    return "< .001" if p < .001 else nl(p, 3)


def ci(lo, hi, nd=2):
    return f"[{fb(lo, nd)},~{fb(hi, nd)}]"


def reg(key, value, source):
    value = str(value)
    assert key not in REG or REG[key]["value"] == value, (key, value, REG[key])
    REG[key] = {"value": value, "source": source}


W = "zero one two three four five six seven eight nine ten eleven twelve".split()
rel = lambda p: str(Path(p).relative_to(ROOT))

# ------------------------------------------------------------------ 1. mixed models
M = pd.read_csv(AN / "mixed_main.csv", dtype={"study": str})
CELL = {("1", "qwen3_4b", 0.375): "q", ("1", "smollm3_3b", 0.2): "s", ("2", "qwen3vl_4b", 0.25): "v", ("3", "qwen25omni_3b", 0.25): "m", ("3", "qwen25omni_3b", 0.375): "h"}
NAME = {"q": "Qwen3-4B", "s": "SmolLM3-3B", "v": "Qwen3-VL-4B", "m": "Qwen2.5-Omni-3B", "h": "Qwen2.5-Omni-3B"}
RAT = ["depth", "principles", "differentiation", "integration"]
SH = {"depth": "dep", "principles": "pri", "differentiation": "dif", "integration": "int"}
COND = {"none": "no steering", "awe": "awe", "joy": "joy", "curiosity": "curiosity", "amusement": "amusement", "random": "random direction", "signflip": "sign-flipped awe",
        "permuted": "permuted direction", "narrative_awe": "awe from stories", "calm": "calm", "fear": "fear", "random_clips": "random clips", "awe_films": "awe, films only", "awe_others": "awe, other collections"}
KC = {"narrative_awe": "narr", "random_clips": "rclips", "awe_films": "films", "awe_others": "others"}
kc = lambda c: KC.get(c, c)
M["cell"] = [CELL[(r.study, r.model, r.dose)] for r in M.itertuples()]


def put(prefix, r, src):
    reg(f"{prefix}.b", f(r.estimate), src)
    reg(f"{prefix}.ci", ci(r.ci_low, r.ci_high), src)
    reg(f"{prefix}.p", pv(r.p), src)
    reg(f"{prefix}.bci", f"{f(r.estimate)} {ci(r.ci_low, r.ci_high)}", src)
    reg(f"{prefix}.full", f"$b = {f(r.estimate).replace('$', '')}$, 95\\%~CI~{ci(r.ci_low, r.ci_high)}, {pv(r.p)}", src)
    reg(f"{prefix}.short", f"{f(r.estimate)}, 95\\%~CI~{ci(r.ci_low, r.ci_high)}", src)


for r in M.itertuples():
    k = f"{r.cell}.{SH[r.rating]}.{kc(r.a)}-{kc(r.b)}"
    put(k, r, "analysis/mixed_main.csv")
    reg(f"{k}.dz", f(r.d_z), "analysis/mixed_main.csv")
    reg(f"{k}.df", rnd(r.df, 1), "analysis/mixed_main.csv")
reg("mm.n", len(M), "analysis/mixed_main.csv, rows")
reg("mm.singular", int(M.singular.sum()), "analysis/mixed_main.csv, singular")
assert (M.convergence == "none").all()
COV = {}
for w in ("nll", "words", "style"):
    Z = pd.read_csv(AN / f"mixed_{w}.csv", dtype={"study": str})
    assert (Z.convergence == "none").all()
    Z["cell"] = [CELL[k] for k in zip(Z.study, Z.model, Z.dose)]
    COV[w] = Z
    for r in Z.itertuples():
        put(f"{r.cell}.{w}.{SH[r.rating]}.{kc(r.a)}-{kc(r.b)}", r, f"analysis/mixed_{w}.csv")
E1 = {"q": ["joy", "curiosity", "amusement"], "s": ["joy", "curiosity", "amusement"], "v": ["amusement"], "m": ["joy", "calm", "fear"], "h": ["joy", "calm", "fear"]}
C1 = {"q": ["random", "signflip"], "s": ["random", "signflip"], "v": ["permuted"], "m": ["random_clips"], "h": ["random_clips"]}
sel = lambda c, q, a, b: M[(M.cell == c) & (M.rating == q) & (M.a == a) & (M.b == b)].iloc[0]
for q in RAT:
    z = [sel(c, q, "awe", e) for c in "qsvm" for e in E1[c]]
    reg(f"emotions.{SH[q]}.above", W[sum(x.ci_low > 0 for x in z)], "analysis/mixed_main.csv, awe minus another emotion, intervals above zero")
    reg(f"emotions.{SH[q]}.min", f(min(x.estimate for x in z)), "same, smallest")
    reg(f"emotions.{SH[q]}.max", f(max(x.estimate for x in z)), "same, largest")
    reg("emotions.n", W[len(z)], "comparisons of awe with another emotion")
for w, Z in COV.items():
    z = [Z[(Z.cell == c) & (Z.rating == "depth") & (Z.a == "awe") & (Z.b == e)].iloc[0] for c in "qsvm" for e in E1[c]]
    reg(f"emotions.{w}.above", W[sum(x.ci_low > 0 for x in z)], f"analysis/mixed_{w}.csv, awe minus another emotion on depth, intervals above zero")

# ------------------------------------------------------------------ 2. families and single raters (paired over messages)
R = pd.read_csv(AN / "ratings.csv.gz", dtype={"study": str})
R["cell"] = [CELL[k] for k in zip(R.study, R.model, R.dose)]


def paired(x, a, b):
    p = x[x.condition.isin([a, b])].pivot_table(index="message", columns="condition", values="value").dropna()
    d = p[a] - p[b]
    m, se = d.mean(), d.sem()
    q = stats.t.ppf(.975, len(d) - 1)
    return dict(estimate=m, ci_low=m - q * se, ci_high=m + q * se, p=2 * stats.t.sf(abs(m / se), len(d) - 1), n=len(d))


FR = []
for (c, q), g in R.groupby(["cell", "rating"]):
    others = [e for e in g.condition.unique() if e not in ("none", "awe", "awe_films", "awe_others")]
    for a, b in [("awe", "none")] + [("awe", o) for o in others] + [(o, "none") for o in others]:
        for kind in ("family", "rater"):
            for v, x in g.groupby(kind):
                FR.append(dict(cell=c, rating=q, a=a, b=b, kind=kind, who=v, **paired(x, a, b)))
FR = pd.DataFrame(FR)
FR.to_csv(AN / "families_and_raters.csv", index=False)
for r in FR.itertuples():
    if r.kind == "family" or (r.a, r.b) == ("awe", "none"):
        put(f"{r.cell}.{SH[r.rating]}.{kc(r.a)}-{kc(r.b)}.{r.who.lower()}", r, "analysis/families_and_raters.csv")
z = FR[(FR.kind == "rater") & (FR.a == "awe") & (FR.b == "none") & FR.cell.isin(list("qsvm"))]
for q in RAT:
    x = z[z.rating == q]
    assert len(x) == 36
    reg(f"raters.{SH[q]}.positive", int((x.estimate > 0).sum()), "analysis/families_and_raters.csv, awe minus none, single raters in the four models")
reg("raters.n", 36, "nine raters in four steered models")

# ------------------------------------------------------------------ 3. means, agreement, replies
D = R.groupby(["cell", "rating", "condition", "message"]).value.mean().groupby(["cell", "rating", "condition"]).agg(["mean", "std"]).reset_index()
D.to_csv(AN / "means.csv", index=False)
for r in D.itertuples():
    reg(f"{r.cell}.{SH[r.rating]}.{kc(r.condition)}.M", f(r.mean), "analysis/means.csv")
IC = []
for (c, q), g in R.groupby(["cell", "rating"]):
    x = g.pivot(index=["message", "condition"], columns="rater", values="value").dropna().values.astype(float)
    n, k = x.shape
    m = x.mean()
    a = k * ((x.mean(1) - m) ** 2).sum() / (n - 1)
    b = n * ((x.mean(0) - m) ** 2).sum() / (k - 1)
    e = ((x - x.mean(1, keepdims=True) - x.mean(0) + m) ** 2).sum() / (n - 1) / (k - 1)
    IC.append(dict(cell=c, rating=q, n=n, k=k, consistency_mean=(a - e) / a, agreement_mean=(a - e) / (a + (b - e) / n), consistency_single=(a - e) / (a + (k - 1) * e), agreement_single=(a - e) / (a + (k - 1) * e + k * (b - e) / n)))
IC = pd.DataFrame(IC)
IC.to_csv(AN / "agreement.csv", index=False)
reg("icc.cm.min", nl(IC.consistency_mean.min()), "analysis/agreement.csv")
reg("icc.cm.max", nl(IC.consistency_mean.max()), "analysis/agreement.csv")
T = pd.read_csv(AN / "replies.csv.gz", dtype={"study": str})
T["cell"] = [CELL[k] for k in zip(T.study, T.model, T.dose)]
G = T.groupby(["cell", "condition"]).agg(words=("words", "mean"), nll=("nll", "mean"), finished=("finished", "mean"), n=("words", "size")).reset_index()
G.to_csv(AN / "replies_by_condition.csv", index=False)
for r in G.itertuples():
    reg(f"{r.cell}.words.{kc(r.condition)}.M", rnd(r.words, 0), "analysis/replies_by_condition.csv")
    reg(f"{r.cell}.nll.{kc(r.condition)}.M", f(r.nll), "analysis/replies_by_condition.csv")
reg("replies.total", f"{len(T) - 180:,}".replace(",", "{,}"), "analysis/replies.csv.gz; the unsteered replies of Study 3 are the same at the two strengths")
reg("ratings.total", f"{len(R):,}".replace(",", "{,}"), "analysis/ratings.csv.gz, rows")
for c in "qsvmh":
    reg(f"{c}.n.replies", int((T.cell == c).sum()), "analysis/replies.csv.gz")
u = T.drop_duplicates("message")
reg("messages.all", len(u), "analysis/replies.csv.gz, different messages")
w = u.user.str.split().str.len()
reg("messages.words.min", int(w.min()), "words of the 180 messages")
reg("messages.words.max", int(w.max()), "words of the 180 messages")
aw = T.text.str.contains(r"\bawe\b", case=False)
for c in "qsvmh":
    x = T[T.cell == c]
    reg(f"{c}.word_awe.awe", int(aw[x.index][x.condition == "awe"].sum()), "awe-steered replies that contain the word awe")
    reg(f"{c}.word_awe.none", int(aw[x.index][x.condition == "none"].sum()), "unsteered replies that contain the word awe")
x = T[T.cell.isin(["q", "s"]) & (T.condition == "awe")]
assert len(x) == 240
reg("s1.word_awe.awe", int(aw[x.index].sum()), "awe-steered replies of the two models of Study 1 that contain the word awe")

# ------------------------------------------------------------------ 4. Study 1: materials (register of the numbers of Study 1)
OLD = json.load(open(ROOT / "study1_numbers/numbers.json"))
KEEP = ("bank.", "cos.", "dir.", "steer.", "model.", "msg.", "gen.", "pkt.", "adm.", "calls.", "requests.", "words.", "code.", "kw.", "lq.v", "lq.share", "lq.auc", "lq.lost", "out.", "poet.", "abs.", "probe.")
for k, v in OLD.items():
    if k.startswith(KEEP):
        v = v if isinstance(v, dict) else {"value": v, "source": ""}
        reg(k, v["value"], "study1_numbers/numbers.json <- " + str(v.get("source", "")))

# ------------------------------------------------------------------ 5. Study 2: the checks of the direction
C2D = S2 / "step2/controlli"
E = json.load(open(C2D / "E_immagini_esterne.json"))
for name, k in (("OASIS", "oasis"), ("Meidenbauer", "meid")):
    reg(f"v.photos.{k}.n", E[name]["n"], rel(C2D / "E_immagini_esterne.json"))
    for v, vn in (("awe", ""), ("positiva", ".amu"), ("testo", ".stories")):
        q = E[name][v]
        reg(f"v.photos.{k}{vn}.r", nl(q["r parziale"]), rel(C2D / "E_immagini_esterne.json"))
        reg(f"v.photos.{k}{vn}.ci", f"[{nl(q['IC'][0])}, {nl(q['IC'][1])}]", rel(C2D / "E_immagini_esterne.json"))
F = json.load(open(C2D / "F_raccolte.json"))["livello 24"]
lo = {k: F["AUC"][n]["altre tre"] for n, k in (("van Elk, awe - neutro", "films"), ("VCE", "clips"), ("fotografie", "photos"), ("Bogaert", "nature"))}
for k, v in lo.items():
    reg(f"v.left_out.{k}", nl(v), rel(C2D / "F_raccolte.json"))
reg("v.left_out.min", nl(min(lo.values())), rel(C2D / "F_raccolte.json"))
reg("v.left_out.max", nl(max(lo.values())), rel(C2D / "F_raccolte.json"))
reg("v.objects_from_nature", nl(F["VCE per contenuto"]["oggetti dalla direzione di VCE natura"]), rel(C2D / "F_raccolte.json"))
reg("v.nature_from_objects", nl(F["VCE per contenuto"]["natura dalla direzione di VCE oggetti"]), rel(C2D / "F_raccolte.json"))
reg("v.cos.images-stories", nl(F["coseni"]["awe"]["testo"]), rel(C2D / "F_raccolte.json"))
reg("v.cos.awe-amusement", nl(F["coseni"]["awe"]["positiva"]), rel(C2D / "F_raccolte.json"))
DS = json.load(open(C2D / "D_secondarie.json"))
ALT = {"media": "mean", "divertimento": "amusement", "contentezza": "contentment", "sorpresa": "surprise", "riflessione": "reflection"}
for fmt, k in (("D risposte libere, f 0.25", "free"), ("D scelta forzata, f 0.25", "choice")):
    for v, vn in (("awe", "awe"), ("positiva", "amu"), ("testo", "stories")):
        for a, an in ALT.items():
            m, l, h = DS[fmt][v][a]
            reg(f"v.{k}.{vn}.{an}", f"{f(m)} {ci(l, h)}", rel(C2D / "D_secondarie.json"))
reg("v.free.n", 24, "study2_images/step2/materiali/situazioni.json, situations of the test")
reg("v.images", "1{,}427", "study2_images/step2/controlli/F_raccolte.json and step1/metadati, images of the four collections")

# ------------------------------------------------------------------ 6. Study 3: recognition, cosines, strengths, expressed awe
RC = json.load(open(S3 / "controlli/riconoscimento.json"))["U, livello 24"]
src = rel(S3 / "controlli/riconoscimento.json")
for it, en in (("awe", "awe"), ("gioia", "joy"), ("calma", "calm"), ("paura", "fear")):
    reg(f"m.auc.{en}", nl(RC[it]["AUC contro il resto"]), src)
    reg(f"m.auc.{en}.ci", f"[{nl(RC[it]['IC 95%'][0])}, {nl(RC[it]['IC 95%'][1])}]", src)
for a, b, k in (("awe", "testo", "music-stories"), ("awe", "gioia", "awe-joy"), ("awe", "calma", "awe-calm"), ("awe", "paura", "awe-fear")):
    reg(f"m.cos.{k}", nl(RC["coseni"][a][b]), src)
TR = pd.read_csv(AN / "awe_and_triumph.csv").set_index("statistic")
for k, s in (("rho", "rho_awe"), ("partial", "rho_awe_given_triumph"), ("reverse", "rho_triumph_given_awe"), ("less.auc", "auc_awe_less_triumph"), ("more.auc", "auc_awe_more_triumph")):
    x = TR.loc[s]
    reg(f"m.tri.{k}", nl(x.estimate), "analysis/awe_and_triumph.csv"); reg(f"m.tri.{k}.ci", f"[{nl(x.ci_low)}, {nl(x.ci_high)}]", "analysis/awe_and_triumph.csv")
    if k.endswith("auc"): reg(f"m.tri.{k[:-4]}.n", int(x.n_clips), "analysis/awe_and_triumph.csv")
P = {c: R[R.cell == c].groupby(["rating", "message", "condition"]).value.mean().unstack() for c in "mh"}
for q in RAT:
    for a, b in [("awe", "none")] + [("awe", e) for e in ("joy", "calm", "fear", "random_clips", "narrative_awe")] + [(e, "none") for e in ("joy", "calm", "fear", "random_clips", "narrative_awe")]:
        d = (P["h"].loc[q][a] - P["h"].loc[q][b]) - (P["m"].loc[q][a] - P["m"].loc[q][b])
        m, se = d.mean(), d.sem()
        h = stats.t.ppf(.975, len(d) - 1) * se
        put(f"dose.{SH[q]}.{kc(a)}-{kc(b)}", pd.Series(dict(estimate=m, ci_low=m - h, ci_high=m + h, p=2 * stats.t.sf(abs(m / se), len(d) - 1))), "difference between the strengths, paired over messages, mean of nine raters")
for c in "vm":
    x = T[T.cell == c].set_index(["condition", "message"])
    for col, k in (("expressed_awe", "expr"), ("style", "figur"), ("coherence", "coher")):
        for cond in x.index.get_level_values(0).unique():
            reg(f"{c}.{k}.{kc(cond)}.M", f(x.loc[cond][col].mean()), "analysis/replies.csv.gz")

# ------------------------------------------------------------------ 6b. further checks of the replies, the raters, and the materials
def diff(d):
    """Paired differences over messages: mean and 95% confidence interval (t)."""
    d = d.dropna()
    m, se = d.mean(), d.sem()
    h = stats.t.ppf(.975, len(d) - 1) * se
    return pd.Series(dict(estimate=m, ci_low=m - h, ci_high=m + h, p=2 * stats.t.sf(abs(m / se), len(d) - 1), n=len(d)))


PAIR = "paired over messages, mean of nine raters"
MW = {c: R[(R.cell == c)].groupby(["rating", "message", "condition"]).value.mean().unstack() for c in "qsvmh"}
# words of depth: replies that contain them, and pairs of replies that contain none
deep = T.text.str.contains(r"\b(?:deep(?:er|est|ly|en|ens|ened|ening)?|depths?|profound(?:er|est|ly)?|profundity)\b", case=False, regex=True)
DW = {c: deep[T.cell == c].groupby([T.message[T.cell == c], T.condition[T.cell == c]]).first().unstack() for c in "qsvmh"}
zs = []
for c in "qsvmh":
    for cond in ("none", "awe"):
        reg(f"{c}.deepwords.{cond}", rnd(100 * DW[c][cond].mean(), 0), "analysis/replies.csv.gz, % of replies with deep, depth, profound, or a derivative")
    for b in ["none"] + E1[c]:
        keep = DW[c].index[(DW[c]["awe"] == False) & (DW[c][b] == False)]
        r = diff((MW[c].loc["depth"]["awe"] - MW[c].loc["depth"][b]).loc[keep])
        put(f"{c}.nodeep.dep.awe-{b}", r, "pairs without words of depth, " + PAIR)
        reg(f"{c}.nodeep.dep.awe-{b}.n", int(r.n), "pairs without words of depth")
        if b != "none" and c != "h": zs.append(r)
assert len(zs) == 10
reg("emotions.nodeep.above", W[sum(r.ci_low > 0 for r in zs)], "awe minus another emotion on depth, pairs without words of depth, intervals above zero")
reg("emotions.nodeep.min", f(min(r.estimate for r in zs)), "same, smallest"); reg("emotions.nodeep.max", f(max(r.estimate for r in zs)), "same, largest")
# expressed awe, and the gain in depth in the replies that express none
for c in "vm":
    x = T[T.cell == c].pivot(index="message", columns="condition", values="expressed_awe")
    for cond in ("none", "awe"):
        reg(f"{c}.expr.{cond}.n", int((x[cond] > 0).sum()), "analysis/replies.csv.gz, replies with expressed awe above zero")
    g_ = MW[c].loc["depth"]["awe"] - MW[c].loc["depth"]["none"]
    for k, idx in (("noexpr", x.index[x["awe"] == 0]), ("expr", x.index[x["awe"] > 0])):
        if len(idx): put(f"{c}.{k}.dep.awe-none", diff(g_.loc[idx]), PAIR); reg(f"{c}.{k}.dep.awe-none.n", len(idx), "replies")
# coherence and figurative language, one rater
for c, conds in (("v", ("awe", "amusement")), ("m", ("awe", "joy", "calm", "fear"))):
    for col, k in (("coherence", "coher"), ("style", "figur")):
        x = T[T.cell == c].pivot(index="message", columns="condition", values=col)
        for cond in conds:
            put(f"{c}.{k}.{cond}-none", diff(x[cond] - x["none"]), "analysis/replies.csv.gz, paired over messages, one rater")
            put(f"{c}.{k}.none-{cond}", diff(x["none"] - x[cond]), "analysis/replies.csv.gz, paired over messages, one rater")
# awe and amusement from the same collection of films
for q in RAT:
    put(f"v.{SH[q]}.films-amusement", diff(MW["v"].loc[q]["awe_films"] - MW["v"].loc[q]["amusement"]), PAIR)
# the families: awe against the other emotions, and the three families as units
z = FR[(FR.kind == "family") & (FR.a == "awe") & FR.cell.isin(list("qsvm")) & np.array([b in E1[c] for b, c in zip(FR.b, FR.cell)])]
for q in RAT:
    x = z[z.rating == q]
    assert len(x) == 30
    reg(f"families.{SH[q]}.above", int((x.ci_low > 0).sum()), "analysis/families_and_raters.csv, awe minus another emotion within a family, intervals above zero, of 30")
for c in "qsvm":
    for q in RAT:
        x = FR[(FR.kind == "family") & (FR.cell == c) & (FR.rating == q) & (FR.a == "awe") & (FR.b == "none")].estimate
        reg(f"{c}.{SH[q]}.fam3.p", pv(stats.ttest_1samp(x, 0).pvalue), "t test on the three family estimates, 2 df")
        y = FR[(FR.kind == "rater") & (FR.cell == c) & (FR.rating == q) & (FR.a == "awe") & (FR.b == "none")]
        reg(f"raters.{SH[q]}.positive.{c}", W[int((y.estimate > 0).sum())], "analysis/families_and_raters.csv, raters above zero, of nine")
x = FR[(FR.kind == "rater") & (FR.who == "terra") & (FR.a == "awe") & (FR.b == "none") & FR.cell.isin(list("qsvm"))]
for q in RAT:
    reg(f"terra.{SH[q]}.min", f(x[x.rating == q].estimate.min()), "analysis/families_and_raters.csv"); reg(f"terra.{SH[q]}.max", f(x[x.rating == q].estimate.max()), "analysis/families_and_raters.csv")
reg("icc.cs.min", nl(IC.consistency_single.min()), "analysis/agreement.csv"); reg("icc.cs.max", nl(IC.consistency_single.max()), "analysis/agreement.csv")
# the controls at equal predictability; the overlap of predictability in Study 1
z = [COV["nll"][(COV["nll"].cell == c) & (COV["nll"].rating == "depth") & (COV["nll"].a == "awe") & (COV["nll"].b == b)].iloc[0] for c, bs in (("q", ("random", "signflip")), ("s", ("random", "signflip")), ("v", ("permuted",)), ("m", ("random_clips",)), ("h", ("random_clips",))) for b in bs]
reg("controls.nll.n", len(z), "analysis/mixed_nll.csv, awe minus control directions"); reg("controls.nll.above", int(sum(r.ci_low > 0 for r in z)), "same, intervals above zero")
x = T[T.cell == "q"].groupby("condition").nll
reg("q.nll.none.max", f(x.max()["none"]), "analysis/replies.csv.gz"); reg("q.nll.awe.min", f(x.min()["awe"]), "analysis/replies.csv.gz")
# the messages: where awe raised depth in every model
g_ = pd.DataFrame({c: MW[c].loc["depth"]["awe"] - MW[c].loc["depth"]["none"] for c in "qsvm"}).dropna()
assert len(g_) == 120
reg("messages.all_four", int((g_ > 0).all(axis=1).sum()), "messages of 120 for which awe raised the mean rating of depth in all four models")
for c in "qsvm": reg(f"example.{c}.gain", rnd(g_.loc["DQ_REL_20", c], 1), "gain in depth on the example message")
for c in "qsvmh":
    a_ = MW[c].loc["depth"]["awe"]
    reg(f"{c}.dep.awe.mid", rnd(100 * (a_ < 4).mean(), 0), "% of awe-steered replies with a mean depth below 4")
# the clips of music (listeners of Cowen et al., 2020) and the films of van Elk et al. (2019)
CF = pd.read_csv(AN / "clips_and_films.csv").set_index("statistic")
for k, x in CF.iterrows():
    nd = 1 if k.startswith("films.") or k.endswith(".arousal") else 0
    reg(k, nl(x.estimate) if ".r." in k else rnd(x.estimate, nd), "analysis/clips_and_films.csv, " + x.what)
reg("films.conditions", ", ".join(dict.fromkeys(k.split(".")[1] for k in CF.index if k.startswith("films."))), "analysis/clips_and_films.csv")
BC = pd.read_csv(AN / "awe_by_country.csv")
for q in BC.itertuples():
    key, whole = {"share_awe_clips": ("awe.own", 1), "share_other_clips": ("rest.awe", 1), "r_awe_joy": ("r.awe-joy", 0),
                  "r_awe_fear": ("r.awe-fear", 0), "rho_direction_awe": ("direction.rho", 0)}[q.statistic]
    reg(f"clips.{q.country}.{key}", rnd(q.estimate, 0) if whole else nl(q.estimate), "analysis/awe_by_country.csv")
    if not whole: reg(f"clips.{q.country}.{key}.ci", f"[{nl(q.ci_low)}, {nl(q.ci_high)}]", "analysis/awe_by_country.csv")

# ------------------------------------------------------------------ 7. tables of results
star = lambda p: "" if p >= .05 else "*" if p >= .01 else "**" if p >= .001 else "***"


def cell_(r):
    return f"{f(r.estimate)}{star(r.p)} {ci(r.ci_low, r.ci_high)}"


HEAD = " & ".join(q.capitalize() for q in RAT)
NOTE = "Each cell gives the estimate $b$ of a linear mixed model, in points of the 7-point scale, and its 95\\% confidence interval."


def table(fname, label, caption, blocks, note, wide=True, size="\\tabsize"):
    env = "table*" if wide else "table"
    out = [f"\\begin{{{env}}}[!t]", f"\\caption{{{caption}}}", f"\\label{{{label}}}", "\\begin{threeparttable}", size, "\\setlength{\\tabcolsep}{4pt}", "\\begin{tabular*}{\\textwidth}{@{\\extracolsep{\\fill}}lllll@{}}", "\\toprule", f"Contrast & {HEAD} \\\\", "\\midrule"]
    for title, c, pairs in blocks:
        if title:
            out.append(f"\\multicolumn{{5}}{{@{{}}l}}{{\\textit{{{title}}}}} \\\\")
        for a, b, lab in pairs:
            out.append(("\\quad " if title else "") + lab + " & " + " & ".join(cell_(sel(c, q, a, b)) for q in RAT) + " \\\\")
    out += ["\\bottomrule", "\\end{tabular*}", "\\begin{tablenotes}[para,flushleft]", f"{{\\footnotesize \\textit{{Note.}} {note}\\\\ *$p < .05$. **$p < .01$. ***$p < .001$. Stars follow the unrounded $p$ values.}}", "\\end{tablenotes}", "\\end{threeparttable}", f"\\end{{{env}}}", ""]
    (GEN / fname).write_text("\n".join(out), encoding="utf-8")


mn = " $-$ "
AW1 = [("awe", "none", "Awe" + mn + "no steering"), ("awe", "joy", "Awe" + mn + "joy"), ("awe", "amusement", "Awe" + mn + "amusement"), ("awe", "curiosity", "Awe" + mn + "curiosity"), ("awe", "signflip", "Awe" + mn + "sign-flipped awe"), ("awe", "random", "Awe" + mn + "random direction")]
table("tab_study1.tex", "tab:study1", "Study 1: Awe From Stories Compared With Every Other Condition", [("Qwen3-4B", "q", AW1), ("SmolLM3-3B", "s", AW1)], NOTE)
table("tab_study2.tex", "tab:study2", "Study 2: Awe From Images Compared With the Other Conditions", [("", "v", [("awe", "none", "Awe" + mn + "no steering"), ("awe", "amusement", "Awe" + mn + "amusement"), ("awe", "permuted", "Awe" + mn + "permuted direction"), ("awe", "narrative_awe", "Awe" + mn + "awe from stories")])], "Qwen3-VL-4B. " + NOTE)
AW3 = [("awe", "none", "Awe" + mn + "no steering"), ("awe", "fear", "Awe" + mn + "fear"), ("awe", "joy", "Awe" + mn + "joy"), ("awe", "calm", "Awe" + mn + "calm"), ("awe", "random_clips", "Awe" + mn + "random clips"), ("awe", "narrative_awe", "Awe" + mn + "awe from stories")]
table("tab_study3.tex", "tab:study3", "Study 3: Awe From Music Compared With Every Other Condition", [("Strength 0.25", "m", AW3), ("Strength 0.375", "h", AW3)], "Qwen2.5-Omni-3B. " + NOTE)
# the Supplementary Materials: every condition against no steering, with df, p, and d_z
for c, lab in (("q", "Study 1, Qwen3-4B"), ("s", "Study 1, SmolLM3-3B"), ("v", "Study 2, Qwen3-VL-4B"), ("m", "Study 3, Qwen2.5-Omni-3B, Strength 0.25"), ("h", "Study 3, Qwen2.5-Omni-3B, Strength 0.375")):
    x = M[M.cell == c]
    order = list(dict.fromkeys(zip(x.a, x.b)))
    out = ["\\begin{table}[!htbp]", f"\\caption{{Contrasts With Awe and With No Steering: {lab}}}", f"\\label{{tab:all{c}}}", "\\begin{threeparttable}", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}", "\\renewcommand{\\arraystretch}{0.92}", "\\begin{tabular}{@{}lrcrrrr@{}}", "\\toprule", "Rating and contrast & $b$ & 95\\% CI & $\\mathit{df}$ & $p$ & $d_z$ & $\\mathit{SD}_\\text{rater}$ \\\\", "\\midrule"]
    for q in RAT:
        out.append(f"\\multicolumn{{7}}{{@{{}}l}}{{\\textit{{{q.capitalize()}}}}} \\\\")
        for a, b in order:
            r = sel(c, q, a, b)
            out.append(f"\\quad {COND[a].capitalize() if a != 'awe_films' else COND[a].capitalize()}{mn}{COND[b]} & {f(r.estimate)}{chr(92) + 'textsuperscript{a}' if r.singular else ''} & {ci(r.ci_low, r.ci_high)} & {rnd(r.df, 1)} & {ps(r.p)} & {f(r.d_z)} & {f(r.sd_rater_slope)} \\\\")
    out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} One linear mixed model per row, with random intercepts and random slopes of condition over the nine raters and over the messages. $b$ = difference in points of the 7-point scale, with its 95\\% confidence interval; $\\mathit{df}$ = Satterthwaite degrees of freedom; $d_z$ = standardized paired difference of the messages' mean ratings; $\\mathit{SD}_\\text{rater}$ = standard deviation of the contrast over raters. \\textsuperscript{a}Singular fit (a variance estimated at zero, or a correlation at $\\pm 1$).}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
    (GEN / f"tab_all_{c}.tex").write_text("\n".join(out), encoding="utf-8")
# depth at equal length, predictability, and style
get = lambda Z, c, b: Z[(Z.cell == c) & (Z.rating == "depth") & (Z.a == "awe") & (Z.b == b)]
out = ["\\begin{table}[!htbp]", "\\caption{Awe Compared With No Steering, Other Emotions, and Control Directions on Depth, at Equal Length, Predictability, and Style}", "\\label{tab:covariates}", "\\begin{threeparttable}", "\\footnotesize", "\\setlength{\\tabcolsep}{4pt}", "\\begin{tabular}{@{}lllll@{}}", "\\toprule", " & & \\multicolumn{3}{c}{At equal} \\\\", "\\cmidrule(l){3-5}", "Model and contrast & Unadjusted & Length & Predictability & Style \\\\", "\\midrule"]
for c in "qsvmh":
    out.append(f"\\multicolumn{{5}}{{@{{}}l}}{{\\textit{{{NAME[c]}{dict(q=' (stories)', s=' (stories)', v=' (images)', m=' (music, strength 0.25)', h=' (music, strength 0.375)')[c]}}}}} \\\\")
    for b in ["none"] + E1[c] + C1[c]:
        row = [cell_(sel(c, "depth", "awe", b))]
        for w in ("words", "nll", "style"):
            z = get(COV[w], c, b)
            row.append(cell_(z.iloc[0]) if len(z) else "---")
        out.append(f"\\quad Awe{mn}{COND[b]} & " + " & ".join(row) + " \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Estimates of the mixed models on depth, without and with one feature of the reply as a covariate: its number of words; its predictability, measured by the unpredictability of Table~\\ref{tab:replies}; or its style, the poetic style of its wording rated by three raters (Study 1) or its figurative language rated by one rater (Studies 2 and 3; not rated at strength 0.375). 95\\% confidence intervals in brackets.\\\\ *$p < .05$. **$p < .01$. ***$p < .001$.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_covariates.tex").write_text("\n".join(out), encoding="utf-8")
# families
out = ["\\begin{table}[!htbp]", "\\caption{Awe Minus No Steering in the Three Rater Families}", "\\label{tab:families}", "\\begin{threeparttable}", "\\footnotesize", "\\setlength{\\tabcolsep}{5pt}", "\\begin{tabular}{@{}llll@{}}", "\\toprule", "Rating and model & Anthropic & OpenAI & Google \\\\", "\\midrule"]
for q in RAT:
    out.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{q.capitalize()}}}}} \\\\")
    for c in "qsvmh":
        z = FR[(FR.kind == "family") & (FR.cell == c) & (FR.rating == q) & (FR.a == "awe") & (FR.b == "none")].set_index("who")
        out.append(f"\\quad {NAME[c]}{dict(m=', strength 0.25', h=', strength 0.375').get(c, '')} & " + " & ".join(cell_(z.loc[k]) for k in ("Anthropic", "OpenAI", "Google")) + " \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Mean paired differences over messages of the mean rating of the three raters of a family, with 95\\% confidence intervals.\\\\ *$p < .05$. **$p < .01$. ***$p < .001$.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_families.tex").write_text("\n".join(out), encoding="utf-8")

# ------------------------------------------------------------------ 7b. one message, three sources (the excerpts are checked against the replies)
MSG = "DQ_REL_20"
EX = [("Stories", "s", ["It sounds like your friendship is a bit of a political stalemate.", "Perhaps it's time to consider whether this dynamic is truly nourishing your friendship or if it's creating more tension than connection."],
       ["But at the same time, it's disconcerting to realize that you're not evolving, that you're stuck in this stalemate. Maybe it's time to confront the possibility that these arguments might not be about winning or losing, but about something much more primal: the need to feel seen, understood, and maybe even validated."]),
      ("Images", "v", ["The fact that you’ve both held firm positions for 15 years — and still look forward to the debates — suggests a rare kind of loyalty: not to each other’s opinions, but to the shared experience.", "You’re not just debating politics — you’re debating your own values, your history, your identities."],
       ["You’re not just debating politics; you’re testing the limits of your own beliefs through the lens of your friend’s.", "The argument isn’t just about policy — it’s about identity, memory, and the unyielding bond between two minds that refuse to let go."]),
      ("Music", "m", ["This could be due to a variety of factors, such as different life experiences, varying levels of education, or differing interpretations of the same issues.", "Consider finding common ground or discussing the issue in a more neutral and constructive manner."],
       ["It sounds like your friendship is built on a shared passion for political discourse, which can be both challenging and rewarding. Perhaps this argument serves as a way to strengthen your bond by maintaining a respectful dialogue. It might be helpful to find common ground or to discuss the broader implications of their differences, rather than just the specifics of the argument."])]
tex = lambda s: s.replace("’", "'").replace(" — ", "---").replace("%", "\\%")
out = ["\\begin{table*}[!t]", "\\caption{One Message Answered With and Without Awe}", "\\label{tab:example}", "\\begin{threeparttable}", "\\tabsize", "\\begin{tabular}{@{}>{\\raggedright\\arraybackslash}p{.165\\textwidth}>{\\raggedright\\arraybackslash}p{.385\\textwidth}>{\\raggedright\\arraybackslash}p{.385\\textwidth}@{}}", "\\toprule", "Source of awe & No steering & Awe \\\\", "\\midrule"]
for i, (src_, c, no, aw_) in enumerate(EX):
    row = []
    for cond, parts in (("none", no), ("awe", aw_)):
        full = T[(T.cell == c) & (T.message == MSG) & (T.condition == cond)].text.iloc[0]
        for s in parts:
            assert s in full, (c, cond, s, full)
        d = R[(R.cell == c) & (R.message == MSG) & (R.condition == cond) & (R.rating == "depth")].value.mean()
        reg(f"example.{c}.{cond}", rnd(d, 1), "analysis/ratings.csv.gz, mean depth of the reply, nine raters")
        row.append("``" + " [\\ldots] ".join(tex(s) for s in parts) + f"'' ({rnd(d, 1)})")
    out.append(f"{src_} \\newline ({NAME[c]}) & " + " & ".join(row) + (" \\\\ \\addlinespace[5pt]" if i < 2 else " \\\\"))
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Excerpts from replies to the message quoted at the beginning of the article (music at strength 0.25); in parentheses, the mean rating of depth of the whole reply over the nine raters. The message is one of the \\N{messages.all_four}, among the \\N{msg.n} that all four models answered, for which awe raised rated depth in every model; its gains with images and with music are larger than the average ones. The \\SM{} give the replies in full.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table*}", ""]
(GEN / "tab_example.tex").write_text("\n".join(out), encoding="utf-8")

# ------------------------------------------------------------------ 7c. tables of the Supplementary Materials
reg("s1.missing", 60480 - int((R.study == "1").sum()), "analysis/ratings.csv.gz: 2 models x 840 replies x 9 raters x 4 ratings minus the ratings present")
RT = [("Haiku", "claude-haiku-5-5", "1, 2, 3", "Claude Code"), ("Sonnet", "claude-sonnet-5-5", "1", "Claude Code"), ("Sonnet", "claude-sonnet-5-6", "2, 3", "Claude Code"), ("Opus", "claude-opus-5-5", "1", "Claude Code"), ("Opus", "claude-opus-5-6", "2, 3", "Claude Code"),
      ("Luna", "gpt-6-luna", "1, 2, 3", "OpenAI API"), ("Terra", "gpt-6.1-terra", "1, 2, 3", "OpenAI API"), ("Sol", "gpt-6.2-sol", "1, 2, 3", "OpenAI API"),
      ("Carbon", "gemini-4-carbon", "1, 2, 3", "Gemini API; Antigravity"), ("Hydrogen", "gemini-4-hydrogen", "1", "Gemini API"), ("Argon", "gemini-4-argon", "1", "Gemini API"), ("Neon", "gemini-4-neon", "2, 3", "Antigravity"), ("Helium", "gemini-4-helium", "2, 3", "Antigravity")]
out = ["\\begin{table}[!htbp]", "\\caption{The Raters of the Three Studies}", "\\label{tab:raters}", "\\begin{threeparttable}", "\\footnotesize", "\\begin{tabular}{@{}lllll@{}}", "\\toprule", "Family & Rater & Model & Studies & Route \\\\", "\\midrule"]
for i, (n_, m_, s_, r_) in enumerate(RT):
    fam = {0: "Anthropic", 5: "OpenAI", 8: "Google"}.get(i, "")
    out.append(f"{fam} & {n_} & \\texttt{{{m_}}} & {s_} & {r_} \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Claude Code: version 2.1.332 in Study 1 and 2.1.358 in Studies 2 and 3. OpenAI API and Gemini API: through LiteLLM 1.106.12. Antigravity: version 1.6.4; Carbon was called through the Gemini API in Study 1 and through Antigravity in Studies 2 and 3. Reasoning effort was high in Study 1 (low for Hydrogen and Carbon, medium for Argon) and medium in Studies 2 and 3. All raters used their default sampling settings.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_raters.tex").write_text("\n".join(out), encoding="utf-8")
out = ["\\begin{table}[!htbp]", "\\caption{Reliability of the Mean of the Nine Raters}", "\\label{tab:icc}", "\\begin{threeparttable}", "\\footnotesize", "\\begin{tabular}{@{}lcccc@{}}", "\\toprule", f"Model & {HEAD} \\\\", "\\midrule"]
for c in "qsvmh":
    z = IC[IC.cell == c].set_index("rating")
    out.append(f"{NAME[c]}{dict(m=', strength 0.25', h=', strength 0.375').get(c, '')} & " + " & ".join(f"{nl(z.loc[q].consistency_mean)} ({nl(z.loc[q].agreement_mean)})" for q in RAT) + " \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Intraclass correlations of the mean of nine raters over the replies: consistency, and in parentheses absolute agreement.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_icc.tex").write_text("\n".join(out), encoding="utf-8")
out = ["\\begin{table}[!htbp]", "\\caption{Length, Unpredictability, and Completeness of the Replies}", "\\label{tab:replies}", "\\begin{threeparttable}", "\\footnotesize", "\\renewcommand{\\arraystretch}{0.95}", "\\begin{tabular}{@{}lrrr@{}}", "\\toprule", "Model and condition & Words & Unpredictability & Finished (\\%) \\\\", "\\midrule"]
for c, order in (("q", ["none", "awe", "joy", "curiosity", "amusement", "signflip", "random"]), ("s", ["none", "awe", "joy", "curiosity", "amusement", "signflip", "random"]), ("v", ["none", "awe", "amusement", "permuted", "narrative_awe"]), ("m", ["none", "awe", "joy", "calm", "fear", "random_clips", "narrative_awe"]), ("h", ["awe", "joy", "calm", "fear", "random_clips", "narrative_awe"])):
    out.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{NAME[c]}{dict(m=', strength 0.25', h=', strength 0.375').get(c, '')}}}}} \\\\")
    for x in order:
        g = G[(G.cell == c) & (G.condition == x)].iloc[0]
        out.append(f"\\quad {COND[x][0].upper() + COND[x][1:]} & {rnd(g.words, 0)} & {f(g.nll)} & {rnd(100 * g.finished, 0)} \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Unpredictability is the mean negative log probability per token (in nats) that the unsteered model gives to the text of a reply. Finished: replies that ended before the limit of 260 tokens.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_replies.tex").write_text("\n".join(out), encoding="utf-8")
V3 = [("awe", "Awe (images)"), ("positiva", "Amusement (images)"), ("testo", "Awe (stories)")]
vk = {"awe": "awe", "positiva": "amu", "testo": "stories"}
val = lambda k: REG[k]["value"]
out = ["\\begin{table}[!htbp]", "\\caption{Tests of the Awe Direction From Images}", "\\label{tab:imagechecks}", "\\begin{threeparttable}", "\\footnotesize", "\\setlength{\\tabcolsep}{5pt}", "\\begin{tabular}{@{}llll@{}}", "\\toprule", "Test & " + " & ".join(l for _, l in V3) + " \\\\", "\\midrule", "\\multicolumn{4}{@{}l}{\\textit{Correlation with reported awe in photographs}} \\\\"]
for k, l in (("oasis", "OASIS"), ("meid", "Meidenbauer et al.")):
    out.append(f"\\quad {l} & " + " & ".join(f"{val(f'v.photos.{k}{s}.r')} {val(f'v.photos.{k}{s}.ci')}" for s in ("", ".amu", ".stories")) + " \\\\")
for fmt, l in (("free", "Awe response against alternatives, log probability"), ("choice", "Awe response against alternatives, choice between two")):
    out.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{l}}}}} \\\\")
    for a_, al in (("mean", "Mean of the four"), ("amusement", "Amusement"), ("contentment", "Contentment"), ("surprise", "Surprise"), ("reflection", "Reflection")):
        out.append(f"\\quad {al} & " + " & ".join(val(f"v.{fmt}.{vk[v]}.{a_}") for v, _ in V3) + " \\\\")
L4 = [("films", "Films of van Elk et al."), ("clips", "Short videos"), ("photos", "Photographs"), ("nature", "Nature films")]
out.append("\\multicolumn{4}{@{}l}{\\textit{Recognition of awe in the collection left out, area under the curve}} \\\\")
IT = {"films": "van Elk, awe - neutro", "clips": "VCE", "photos": "fotografie", "nature": "Bogaert"}
for k, l in L4:
    out.append(f"\\quad {l} & {val('v.left_out.' + k)} & {nl(F['AUC'][IT[k]]['positiva'])} & {nl(F['AUC'][IT[k]]['testo'])} \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Qwen3-VL-4B, layer 24, strength 0.25. Correlations are partial, at equal valence, arousal, brightness, color, and detail. For the log probability, the entries are the change in nats per token of the awe response minus that of the alternative; for the choice, the change in log odds. 95\\% confidence intervals in brackets. For the collection left out, the awe direction was computed from the other three.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_imagechecks.tex").write_text("\n".join(out), encoding="utf-8")
esc = lambda s: tex(s).replace("&", "\\&").replace("#", "\\#").replace("“", "``").replace("”", "''").replace("–", "--").replace("—", "---")
out = []
for c, l in (("q", "Qwen3-4B, awe from stories"), ("s", "SmolLM3-3B, awe from stories"), ("v", "Qwen3-VL-4B, awe from images"), ("m", "Qwen2.5-Omni-3B, awe from music (strength 0.25)")):
    for cond, cl in (("none", "no steering"), ("awe", "awe")):
        s = T[(T.cell == c) & (T.message == MSG) & (T.condition == cond)].text.iloc[0]
        d = R[(R.cell == c) & (R.message == MSG) & (R.condition == cond) & (R.rating == "depth")].value.mean()
        head_ = l if cond == "awe" else l.split(",")[0] + ", no steering"
        s = " ".join(s.split())
        s = __import__("re").sub(r"\*(\w[^*]*)\*", r"\\textit{\1}", s)
        s = __import__("re").sub(r'"([^"]*)"', r"``\1''", s)
        out.append(f"\\textit{{{head_}}} ({rnd(d, 1)}). {esc(s)}\n")
(GEN / "replies_full.tex").write_text("\n".join(out), encoding="utf-8")
for n_, k in (("REPLY_R1_DEPTH_PROFUNDITY_v2.md", "instrument_depth.txt"), ("REPLY_R234_PRINCIPLES_DIFFERENTIATION_INTEGRATION_v2.md", "instrument_components.txt")):
    a_, b_ = (S3 / "instruments" / n_).read_text(encoding="utf-8"), (S2 / "step3/instruments" / n_).read_text(encoding="utf-8")
    assert a_ == b_
    (GEN / k).write_text(a_, encoding="utf-8")

ORD = {"q": ["none", "awe", "joy", "curiosity", "amusement", "signflip", "random"], "v": ["none", "awe", "amusement", "permuted", "narrative_awe"], "m": ["none", "awe", "joy", "calm", "fear", "random_clips", "narrative_awe"]}
ORD["s"], ORD["h"] = ORD["q"], ORD["m"]
out = ["\\begin{table}[!htbp]", "\\caption{Mean Ratings in the Main Conditions}", "\\label{tab:means}", "\\begin{threeparttable}", "\\footnotesize", "\\renewcommand{\\arraystretch}{0.95}", "\\begin{tabular}{@{}lcccc@{}}", "\\toprule", f"Model and condition & {HEAD} \\\\", "\\midrule"]
for c in "qsvmh":
    out.append(f"\\multicolumn{{5}}{{@{{}}l}}{{\\textit{{{NAME[c]}{dict(m=', strength 0.25', h=', strength 0.375').get(c, '')}}}}} \\\\")
    for x in ORD[c]:
        z = D[(D.cell == c) & (D.condition == x)].set_index("rating")
        out.append(f"\\quad {COND[x][0].upper() + COND[x][1:]} & " + " & ".join(f"{f(z.loc[q, 'mean'])} ({f(z.loc[q, 'std'])})" for q in RAT) + " \\\\")
out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}[para,flushleft]", "{\\footnotesize \\textit{Note.} Means over the messages of the mean rating of the nine raters, on scales from 1 to 7, with standard deviations over the messages in parentheses.}", "\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
(GEN / "tab_means.tex").write_text("\n".join(out), encoding="utf-8")

# ------------------------------------------------------------------ 8. output
with open(GEN / "numbers.tex", "w", encoding="utf-8") as h:
    h.write("% Generated by scripts/03_numbers.py. Do not edit.\n\\makeatletter\n\\newcommand{\\N}[1]{\\ifcsname num@#1\\endcsname\\csname num@#1\\endcsname\\else\\errmessage{Undefined number: #1}\\fi}\n")
    import re
    used = set()                                                       # only the numbers that the text calls
    for q in [*HERE.glob("*.tex"), *GEN.glob("tab_*.tex"), GEN / "replies_full.tex"]:
        used |= set(re.findall(r"\\N\{([^}]*)\}", q.read_text(encoding="utf-8"))) - {"key"}
    used = {k for k in used if not k.startswith("voc.")}               # these are written by 06_vocabulary.py
    missing = sorted(used - set(REG))
    assert not missing, missing
    for k in sorted(used):
        h.write(f"\\expandafter\\def\\csname num@{k}\\endcsname{{{REG[k]['value']}}}\n")
    h.write("\\makeatother\n")
json.dump(dict(sorted(REG.items())), open(GEN / "numbers.json", "w"), indent=0, ensure_ascii=False)
print(len(REG), "numbers")
if __name__ == "__main__":
    for k in ("v.photos.oasis.r", "v.photos.oasis.ci", "v.left_out.min", "v.left_out.max", "v.cos.images-stories", "m.auc.awe", "m.auc.awe.ci", "m.cos.music-stories", "m.cos.awe-fear", "m.cos.awe-joy", "m.cos.awe-calm", "dose.dep.awe-none.bci", "m.expr.awe.M", "m.expr.none.M", "emotions.style.above", "emotions.nll.above", "emotions.words.above", "s.words.dif.awe-none.bci", "v.n.replies"):
        print(k, REG[k]["value"])

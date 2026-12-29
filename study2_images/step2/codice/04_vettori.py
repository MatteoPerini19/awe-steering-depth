"""4. Directions at each level, from the images of the four collections alone, and check F (agreement between collections). Uses the independent units of step1 (13_raccolte.py).
Writes locale.nosync/attivazioni/vettori.npz and controlli/F_raccolte.json. Usage: python -B 04_vettori.py"""
import glob, importlib.util, json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
P2 = Path(__file__).resolve().parents[1]; P = P2.parent
sys.path.insert(0, str(P / "step1/codice"))
s = importlib.util.spec_from_file_location("raccolte", P / "step1/codice/13_raccolte.py"); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
ATT = Path(os.environ.get("ATT_PROVA", P / "locale.nosync/attivazioni")); FUORI = ATT if "ATT_PROVA" in os.environ else P2 / "controlli"
AWE = ["van Elk, awe - neutro", "VCE", "fotografie", "Bogaert"]; LIV = (10, 18, 24); NP = 40
ver = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
CART = {"VCE": "vce_coppie", "fotografie": "foto_coppie", "Bogaert": "bogaert"}

def attivazioni(cart, k):
    z = [np.load(f) for f in sorted(glob.glob(str(ATT / f"{cart}_[0-9][0-9].npz")))]
    return {n: x for q in z for n, x in zip(q["nome"], q[k])}

def unita(d, X):
    """Means per unit as in 13_raccolte.unita, on a tensor [images, levels, d]."""
    d = d.reset_index(drop=True); lato = []
    for l in (1, 0):
        q = d[d.lato == l]; g = {}
        for (c, u), h in q.groupby(["coppia", "unita"]):
            g[(c, u)] = np.mean([X[i.index].mean(0) for _, i in h.groupby("sotto")], 0)
        ch = sorted(g); lato.append((ch, np.stack([g[c] for c in ch])))
    (ca, A), (cb, B) = lato
    app = ca[0][0] != ""
    if app: assert [c for c, _ in ca] == [c for c, _ in cb]
    return A.astype(float), B.astype(float), app

def main():
    rac = R.carica(); U, Ul, Z, tipo = {}, {}, {}, None
    for n, d in rac.items():
        cart = CART.get(n, "van_elk"); a, u = attivazioni(cart, "V"), attivazioni(cart, "U")
        if "ATT_PROVA" in os.environ: a, u = (type("Q", (dict,), {"__missing__": lambda s, k, x=np.stack(list(q.values())): x[hash(k) % len(x)] + np.random.default_rng(abs(hash(k)) % 2**32).normal(size=x[0].shape) * .1})(q) for q in (a, u))
        U[n] = unita(d, np.stack([a[i] for i in d.immagine])); Ul[n] = unita(d, np.stack([u[i] for i in d.immagine]))
        A, B, _ = R.unita(d, R.DESC); sd = np.sqrt((A.var(0, ddof=1) + B.var(0, ddof=1)) / 2); Z[n] = (A / sd, B / sd)
        if n == "VCE":
            x = d[d.lato == 1].drop_duplicates("coppia").sort_values("coppia"); tipo = x.contenuto.to_numpy()
    dif = lambda W, n: ver(W[n][0].mean(0) - W[n][1].mean(0))
    V = {"awe": ver(np.mean([dif(U, n) for n in AWE], 0)), "vanelk": dif(U, AWE[0]), "altre3": ver(np.mean([dif(U, n) for n in AWE[1:]], 0)),
         "positiva": dif(U, "van Elk, positivo - neutro"), "vce": dif(U, "VCE"), "foto": dif(U, "fotografie"), "bogaert": dif(U, "Bogaert"),
         "awe_meno_pos": dif(U, "van Elk, awe - positivo"),
         "ult_awe": ver(np.mean([dif(Ul, n) for n in AWE], 0)), "ult_positiva": dif(Ul, "van Elk, positivo - neutro")}
    for n, k in zip(AWE, ("vanelk", "vce", "foto", "bogaert")): V["senza_" + k] = ver(np.mean([dif(U, m) for m in AWE if m != n], 0))
    # at equal light, color, and detail: slopes estimated within each side of each collection
    lati = [(U[n][i], Z[n][i]) for n in AWE for i in (0, 1)]
    D = np.concatenate([z - z.mean(0) for _, z in lati]); X = np.concatenate([u - u.mean(0) for u, _ in lati])
    b = np.linalg.lstsq(D, X.reshape(len(X), -1), rcond=None)[0].reshape(D.shape[1], *X.shape[1:])
    netto = {n: tuple(U[n][i] - np.tensordot(Z[n][i], b, 1) for i in (0, 1)) for n in AWE}
    V["awe_pari_aspetto"] = ver(np.mean([dif(netto, n) for n in AWE], 0))
    # VCE: nature and objects
    A, B, _ = U["VCE"]; nat, ogg = tipo == "natura", tipo == "altro"
    V["vce_natura"], V["vce_oggetti"] = ver((A - B)[nat].mean(0)), ver((A - B)[ogg].mean(0))
    t = np.load(ATT / "testo.npz")
    if "ATT_PROVA" in os.environ: es = np.ones(len(t["X"]), bool); fuori = es
    else:
        part = json.load(open(P.parent / "generation/configs/partitions_awe_v2.json"))["pair_partition"]
        es = np.array([part[c] == "extraction" for c in t["coppia"]]); fuori = np.array([part[c] == "heldout" for c in t["coppia"]])
    X = t["X"].astype(float); V["testo"] = ver((X[es, 0] - X[es, 1]).mean(0))
    rng = np.random.default_rng(20261228)
    def permuta(W, n):
        A, B, app = W[n]
        if app: return ver(((A - B) * rng.choice([-1, 1], len(A))[:, None, None]).mean(0))
        T = rng.permutation(np.concatenate([A, B])); return ver(T[:len(A)].mean(0) - T[len(A):].mean(0))
    for k in range(NP):
        st = rng.bit_generator.state; V[f"perm_{k:02d}"] = ver(np.mean([permuta(U, n) for n in AWE], 0))
        rng.bit_generator.state = st; V[f"ultperm_{k:02d}"] = ver(np.mean([permuta(Ul, n) for n in AWE], 0))
    np.savez(ATT / "vettori.npz", **{k: v.astype("float32") for k, v in V.items()})
    # F
    out = {"coppie testuali": [int(es.sum()), int(fuori.sum())]}; prof = {}
    for l in range(4, 37):
        q = {n: (U[n][0][:, l - 1], U[n][1][:, l - 1], U[n][2]) for n in U}
        r = {}
        for n, k in zip(AWE, ("vanelk", "vce", "foto", "bogaert")):
            r[n] = {"altre tre": R.auc(V["senza_" + k][l - 1], *q[n][:2]), "testo": R.auc(V["testo"][l - 1], *q[n][:2]), "positiva": R.auc(V["positiva"][l - 1], *q[n][:2])}
            if l in LIV:
                A, B, app = q[n]; d = V["senza_" + k][l - 1]; T = np.concatenate([A, B]) @ d; na = len(A); caso = []
                for _ in range(2000):
                    if app: s_ = rng.random(na) < .5; a, c = np.where(s_, T[:na], T[na:]), np.where(s_, T[na:], T[:na])
                    else: p = rng.permutation(T); a, c = p[:na], p[na:]
                    caso.append((np.subtract.outer(a, c) > 0).mean())
                r[n] |= {"errore standard nel caso nullo": np.std(caso), "p": (1 + sum(x >= r[n]["altre tre"] for x in caso)) / 2001, "direzione interna": R.auc_interna(A, B, app), "altre tre, a parità di aspetto": R.auc(ver(np.mean([dif({m: (netto[m][0][:, l - 1], netto[m][1][:, l - 1]) for m in AWE}, m) for m in AWE if m != n], 0)), netto[n][0][:, l - 1], netto[n][1][:, l - 1])}
        prof[l] = {n: round(r[n]["altre tre"], 3) for n in AWE}
        if l in LIV:
            alt = V["senza_vce"][l - 1]; A, B = q["VCE"][:2]; N, O = (A - B)[nat], (A - B)[ogg]
            v = {}
            for nome, m in (("natura", nat), ("oggetti", ogg)):
                caso = [R.auc(alt, np.where(s_[:, None], A[m], B[m]), np.where(s_[:, None], B[m], A[m])) for s_ in rng.random((500, m.sum())) < .5]
                v[nome] = {"coppie": int(m.sum()), "direzione delle altre tre raccolte": R.auc(alt, A[m], B[m]), "errore standard nel caso nullo": float(np.std(caso)), "direzione interna": R.auc_interna(A[m], B[m], True), "direzione di testo": R.auc(V["testo"][l - 1], A[m], B[m])}
            v["oggetti dalla direzione di VCE natura"] = R.auc(V["vce_natura"][l - 1], A[ogg], B[ogg]); v["natura dalla direzione di VCE oggetti"] = R.auc(V["vce_oggetti"][l - 1], A[nat], B[nat])
            tutte = np.concatenate([N, O]); cs = lambda a, c: float(ver(a.mean(0)) @ ver(c.mean(0))); c0 = cs(N, O)
            pc = [cs(tutte[p[:len(N)]], tutte[p[len(N):]]) for p in (rng.permutation(len(tutte)) for _ in range(1000))]
            v["coseno natura-oggetti"] = [c0, "atteso se uguali", R.attesa(A[nat], B[nat], True) * R.attesa(A[ogg], B[ogg], True), "quota di rimescolamenti così bassi", float(np.mean(np.array(pc) <= c0))]
            nomi = ["awe", "vanelk", "vce", "foto", "bogaert", "positiva", "testo", "awe_pari_aspetto", "vce_oggetti", "ult_awe"]
            G = np.stack([V[k][l - 1] for k in nomi]); a = V["awe"][l - 1]
            out[f"livello {l}"] = {"AUC": r, "VCE per contenuto": v, "coseni": {x: {y: round(float(c), 2) for y, c in zip(nomi, riga)} for x, riga in zip(nomi, G @ G.T)},
                "coseno atteso con la popolazione": {n: R.attesa(*q[n]) for n in q}, "coseno awe-permutate": [float(f([V[f"perm_{k:02d}"][l - 1] @ a for k in range(NP)])) for f in (np.mean, np.std)],
                "quota di norma nelle 5 coordinate più grandi della direzione di awe": float(np.sort(a**2)[-5:].sum()),
                "testo: coppie tenute da parte riconosciute": float((((X[fuori, 0] - X[fuori, 1])[:, l - 1] @ V["testo"][l - 1]) > 0).mean()),
                "testo: coppie riconosciute dalla direzione visiva": float((((X[:, 0] - X[:, 1])[:, l - 1] @ a) > 0).mean())}
    out["AUC sulla raccolta lasciata fuori, livelli 4-36"] = prof
    arr = lambda o: {k: arr(v) for k, v in o.items()} if isinstance(o, dict) else [arr(v) for v in o] if isinstance(o, list) else round(float(o), 3) if isinstance(o, (float, np.floating)) else o
    json.dump(arr(out), open(FUORI / "F_raccolte.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(arr(out), indent=None, ensure_ascii=False)[:6000])
main()

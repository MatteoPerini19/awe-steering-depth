"""13. Do the collections point to the same thing? Comparison of the collections in the image descriptors of macOS, without the language model.
In each collection: mean difference between materials with more awe and control materials, with independent units (sources in van Elk et al., pairs in VCE and in the photographs, shots in Bogaert et al.).
Then: how stable each difference is, how similar they are, and whether the difference of one collection recognizes awe in the others. The contrast for comparison is positive - neutral.
The test on a collection left out is repeated with the simple visual properties alone (light, color, detail), and with the descriptors without what those explain.
In VCE it is also repeated by kind of content: does the direction of the other collections, almost all of nature, hold for awe elicited by objects?
It adds the human ratings of the two sides and checks that the images on disk are those of the metadata.
Its functions define the independent units used in step2. Writes controlli/raccolte.json and controlli/raccolte_bilanciamento.csv.
Usage: python -B codice/13_raccolte.py"""
import json

import numpy as np
import pandas as pd

import comune as C

DESC = ["luminanza", "contrasto", "saturazione", "vivacita_colori", "quota_blu", "quota_verde", "quota_caldi", "densita_bordi", "nitidezza", "pendenza_spettro", "differenza_alto_basso"]
CONFRONTO = ["van Elk, positivo - neutro"]                              # not a direction of awe


def carica() -> dict:
    """{collection: table with image, side (1 = more awe), unit, pair (empty if not paired), and visual properties}"""
    leggi = lambda f: pd.read_csv(C.METADATI / f, dtype={"video": str, "id": str}) if (C.METADATI / f).exists() else None
    out = {}
    q = leggi("fotogrammi.csv").merge(leggi("filmati.csv")[["film", "fonte"]].drop_duplicates(), on="film", suffixes=("", "_f"))
    q["percorso"] = [C.CORPUS / "van_elk" / i for i in q.immagine]
    for a, b in (("awe", "neutro"), ("awe", "positivo"), ("positivo", "neutro")):
        x = q[q.condizione.isin([a, b])]
        out[f"van Elk, {a} - {b}"] = x.assign(lato=(x.condizione == a).astype(int), unita=x.fonte + "|" + x.condizione, sotto=x.film, coppia="")
    if (v := leggi("fotogrammi_vce.csv")) is not None:
        x = v[v.insieme == "vce_coppie"].merge(leggi("vce.csv")[["id", "contenuto"]].rename(columns={"id": "video"}), on="video")
        out["VCE"] = x.assign(percorso=[C.CORPUS / "vce_coppie" / i for i in x.immagine], lato=(x.ruolo == "awe").astype(int), unita=x.video, sotto=x.video)
    if (v := leggi("fotografie.csv")) is not None:
        x = v[v.insieme == "foto_coppie"]
        out["fotografie"] = x.assign(percorso=[C.CORPUS / "foto_coppie" / i for i in x.immagine], lato=(x.ruolo == "awe").astype(int), unita=x.immagine, sotto=x.immagine)
    if (v := leggi("fotogrammi_film.csv")) is not None:
        x = v[(v.insieme == "bogaert") & v.immagine.notna()]
        out["Bogaert"] = x.assign(percorso=[C.CORPUS / "bogaert" / i for i in x.immagine], lato=(x.condizione == "awe").astype(int), unita=x.ripresa, sotto=x.ripresa, coppia="")
    return out


def unita(d: pd.DataFrame, colonne: list) -> tuple[np.ndarray, np.ndarray, bool]:
    """Means per unit, first within the films of the same source: (more awe, control, paired?)."""
    m = d.groupby(["lato", "coppia", "unita", "sotto"])[colonne].mean().groupby(["lato", "coppia", "unita"]).mean()
    A, B = m.loc[1], m.loc[0]
    app = A.index.get_level_values(0)[0] != ""
    if app:
        A, B = A.droplevel(1).sort_index(), B.droplevel(1).sort_index()
        assert list(A.index) == list(B.index)
    return A.to_numpy(float), B.to_numpy(float), app


def attesa(A, B, app) -> float:
    """Expected cosine between the observed difference and that of the whole population of similar units."""
    d = A.mean(0) - B.mean(0)
    r = (A - B).var(0, ddof=1).sum() / len(A) if app else A.var(0, ddof=1).sum() / len(A) + B.var(0, ddof=1).sum() / len(B)
    return float(np.sqrt(max(0, 1 - r / (d @ d))))


def auc(d, A, B) -> float:
    s = np.subtract.outer(A @ d, B @ d)
    return float((s > 0).mean() + .5 * (s == 0).mean())


def auc_interna(A, B, app, g=5, giri=50) -> float:
    """Like auc, but each unit is evaluated with the difference computed on the others: five groups, or one unit at a time if they are few. Mean of 50 random splits."""
    rng, v = np.random.default_rng(C.CFG["seme"]), []
    for _ in range(giri):
        ga = rng.permutation(len(A)) % min(g, len(A))
        gb = ga if app else rng.permutation(len(B)) % min(g, len(B))
        for i in range(max(ga.max(), gb.max()) + 1):
            if (ga == i).any() and (gb == i).any():
                v.append(auc(A[ga != i].mean(0) - B[gb != i].mean(0), A[ga == i], B[gb == i]))
    return float(np.mean(v))


def una_fuori(U: dict, awe: list[str]) -> dict:
    """Mean difference of the other collections, each brought to length 1, tested on the one left out."""
    dire = {n: (d := U[n][0].mean(0) - U[n][1].mean(0)) / np.linalg.norm(d) for n in awe}
    out = {}
    for n in awe:
        d = np.mean([dire[a] for a in awe if a != n], 0)
        out[n] = dict(auc=round(auc(d, *U[n][:2]), 2), coseno=round(float(d @ dire[n] / np.linalg.norm(d)), 2))
    return out


def per_contenuto(U: dict, d: pd.DataFrame, awe: list[str]) -> dict:
    """In VCE, pairs of nature and pairs of other content (objects, art, interiors, vehicles). How well the direction of the other collections recognizes awe there, and how much it varies if the sides of each pair are swapped at random;
    how well a direction computed from the pairs themselves recognizes it; whether the two internal directions are the same, by shuffling the pairs between the two kinds."""
    tipo, versore, rng = d[d.lato == 1].groupby("coppia").contenuto.first().sort_index().to_numpy(), lambda v: v / np.linalg.norm(v), np.random.default_rng(C.CFG["seme"])
    alt = np.mean([versore(U[n][0].mean(0) - U[n][1].mean(0)) for n in awe if n != "VCE"], 0)
    P = {t: tuple(U["VCE"][i][tipo == t] for i in (0, 1)) for t in ("natura", "altro")}
    out = {}
    for t, (A, B) in P.items():
        s = rng.random((2000, len(A))) < .5
        caso = np.std([auc(alt, np.where(k[:, None], A, B), np.where(k[:, None], B, A)) for k in s])
        out[t] = dict(coppie=len(A), auc_direzione_delle_altre=round(auc(alt, A, B), 2), errore_standard_nel_caso_nullo=round(float(caso), 2), auc_direzione_interna=round(auc_interna(A, B, True), 2))
    coseno = lambda x, y: float(versore(x.mean(0)) @ versore(y.mean(0)))
    N, O = (a - b for a, b in P.values())
    c, T = coseno(N, O), np.concatenate([N, O])
    caso = [coseno(T[p[:len(N)]], T[p[len(N):]]) for p in (rng.permutation(len(T)) for _ in range(5000))]
    out["direzione della natura e direzione di altro"] = dict(coseno=round(c, 2), coseno_atteso_se_fossero_la_stessa=round(attesa(*P["natura"], True) * attesa(*P["altro"], True), 2), quota_di_rimescolamenti_con_un_coseno_cosi_basso=round(float(np.mean(np.array(caso) <= c)), 4))
    return out


def senza_aspetto(U: dict, Z: dict, awe: list[str]) -> dict:
    """The descriptors without what the visual properties explain. The slopes come from the differences within each side of each collection: the difference between the sides does not affect them."""
    lati = [(U[n][i], Z[n][i]) for n in awe for i in (0, 1)]
    X, D = (np.concatenate([l[k] - l[k].mean(0) for l in lati]) for k in (0, 1))
    b = np.linalg.lstsq(D, X, rcond=None)[0]
    return {n: tuple(U[n][i] - Z[n][i] @ b for i in (0, 1)) for n in awe}


def rating() -> dict:
    """Mean ratings of the side with more awe and of the control side, with the difference in standard deviations. Only for the collections rated item by item."""
    out = {}
    for n, f, col, sel in (("VCE", "vce.csv", "serie", "vce_coppie"), ("fotografie", "fotografie.csv", "insieme", "foto_coppie")):
        if not (C.METADATI / f).exists():
            continue
        x = pd.read_csv(C.METADATI / f)
        x = x[x[col] == sel]
        voci = ["awe", "valenza", "arousal"] if n == "fotografie" else [c for c in x.columns[x.columns.get_loc("moto") + 1:] if c != "sha256"]
        a, b = x[x.ruolo == "awe"][voci], x[x.ruolo == "controllo"][voci]
        d = (a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)
        out[n] = dict(coppie=len(a), tipi_di_contenuto=x[x.ruolo == "awe"].contenuto.value_counts().to_dict(), rating={v: [round(float(a[v].mean()), 2), round(float(b[v].mean()), 2), round(float(d[v]), 2)] for v in d.abs().sort_values(ascending=False).index})
    return out


def integrita() -> str:
    """Are the images on disk exactly those of the metadata?"""
    attese = {}
    for f in ("fotogrammi_vce.csv", "fotografie.csv", "fotogrammi_film.csv"):
        if (C.METADATI / f).exists():
            attese |= {C.CORPUS / r["insieme"] / r["immagine"]: r["sha256"] for r in C.leggi_csv(C.METADATI / f) if r["immagine"]}
    presenti = {p for s in ("vce_coppie", "vce_prova", "foto_coppie", "foto_prova", "bogaert", "ginevra") for p in (C.CORPUS / s).glob("*.png")}
    assert presenti == set(attese), "nel corpus ci sono immagini senza metadati, o viceversa"
    return f"{sum(C.sha256(p) == v for p, v in attese.items())} su {len(attese)}"


def main():
    R, bil, out = carica(), [], {"immagini nuove identiche ai metadati": integrita(), "rating [più awe, controllo, differenza in deviazioni standard]": rating()}
    P = pd.concat([d.percorso for d in R.values()]).drop_duplicates().tolist()
    V = dict(zip(P, C.impronte(P)))
    dim = [f"i{k}" for k in range(len(V[P[0]]))]
    U, Z = {}, {}
    for n, d in R.items():
        d = d.reset_index(drop=True)
        d = pd.concat([d, pd.DataFrame(np.stack([V[p] for p in d.percorso]), columns=dim)], axis=1)
        U[n] = unita(d, dim)
        A, B, app = unita(d, DESC)
        s = np.sqrt((A.var(0, ddof=1) + B.var(0, ddof=1)) / 2)
        Z[n] = (A / s, B / s)
        bil.append(dict(raccolta=n, unita_awe=len(A), unita_controllo=len(B), immagini=len(d), **{k: round(float(v), 2) for k, v in zip(DESC, (A.mean(0) - B.mean(0)) / s)}))
    dire = {n: (A.mean(0) - B.mean(0)) / np.linalg.norm(A.mean(0) - B.mean(0)) for n, (A, B, _) in U.items()}
    out["unità e stabilità"] = {n: dict(unita=[len(A), len(B)], appaiate=bool(app), coseno_atteso_con_la_popolazione=round(attesa(A, B, app), 2), auc_dentro_la_raccolta=round(auc_interna(A, B, app), 2)) for n, (A, B, app) in U.items()}
    out["coseno fra le differenze"] = {a: {b: round(float(dire[a] @ dire[b]), 2) for b in dire} for a in dire}
    out["auc: la differenza della riga riconosce la colonna"] = {a: {b: (round(auc(dire[a], *U[b][:2]), 2) if a != b else None) for b in dire} for a in dire}
    awe = [n for n in dire if n not in CONFRONTO and n != "van Elk, awe - positivo"]
    if len(awe) > 2:
        out["una raccolta fuori alla volta"] = una_fuori(U, awe)
        out["una raccolta fuori alla volta, solo luce, colore e dettaglio"] = una_fuori(Z, awe)
        out["una raccolta fuori alla volta, impronte senza luce, colore e dettaglio"] = una_fuori(senza_aspetto(U, Z, awe), awe)
        out["VCE per tipo di contenuto"] = per_contenuto(U, R["VCE"], awe)
    C.scrivi_json(C.CONTROLLI / "raccolte.json", out)
    C.scrivi_csv(C.CONTROLLI / "raccolte_bilanciamento.csv", bil)
    for k, v in out.items():
        print(k, "\n" + pd.DataFrame(v).T.to_string() if k.startswith(("coseno", "auc", "unità")) else json.dumps(v, ensure_ascii=False), "\n")
    print(pd.DataFrame(bil).to_string())


if __name__ == "__main__":
    main()

"""11. Short films of other studies, with ratings of awe.
  bogaert  Bogaert et al. (2024): 7 nature films with more awe and 7 with less, at almost equal happiness (awe 72.5 and 59.4; happiness 68.2 and 66.6 out of 100).
           Each film lasts one minute and joins eight shots by different authors: the unit is the shot. Two frames per shot, at one third and at two thirds
  ginevra  Abatista and Cova (2023): 4 awe films and 2 control films, rated in the same study by 80-93 people (0-6). For testing only.
           The film with the drops of milk is the same as AWE09 of van Elk et al. and is left out (controlli/non_indipendenti.csv).
           16 frames at equal distances per film. The film taken from Planet Earth and the control films with actors are left out
Same exclusions as in the other sets: writing, faces, people, hands, empty screens, dissolves. Before every check the black bars are cropped
and, in two films of the second set, the band that carries a fixed caption for the whole film.
Usage: python -B codice/11_film.py scarica | scegli      (download | choose)"""
import pickle
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from importlib import import_module
from pathlib import Path

import numpy as np
from PIL import Image

import comune as C
import immagini as I
import scarico as N

OSF, DRIVE = "https://osf.io/download/{}/", "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"
FILM = {f"alta_{k}": ("bogaert", OSF.format(i), b, "awe", "natura") for k, (i, b) in enumerate(
    [("gt3yc", 52518068), ("4rtws", 48241759), ("cfw43", 82651819), ("7mp4r", 81125370), ("f4buz", 81127609), ("wgv42", 165319417), ("fku58", 78196542)], 1)} | {
    f"bassa_{k}": ("bogaert", OSF.format(i), b, "controllo", "natura") for k, (i, b) in enumerate(
    [("hcpwk", 476541108), ("knhdz", 142803890), ("kt2s4", 68675741), ("7ue8r", 50108836), ("3w9ke", 124647329), ("96c2v", 138795395), ("abys7", 159259173)], 1)} | {
    k: ("ginevra", DRIVE.format(i), b, c, d) for k, i, b, c, d in [
        ("U3", "1A5JOUCSDHkFr9zNjlGFvSVdSfO5KedWi", 328559762, "awe", "dalla Terra all'universo"), ("S2", "1CsVQ1D9bPKlp4HpPlF9oorl5-QaRT9ie", 24275245, "awe", "tornado e vulcani"),
        ("S3", "1nYZ66yBSAlWf9dQAUtQyT6Wegep6DsAR", 27303950, "awe", "panorami"), ("U2", "1CdP7Xz1tUyfLMqbeBnc4cIHGlExNe9gN", 12338848, "awe", "gocce di latte al rallentatore"),
        ("N3", "1RdszPtEqgR9wtYxMplz2Z5MgEwwBItjG", 215192706, "controllo", "funghi"), ("A2", "1V5ml_2PlLfqsEnNsIipEa1IOtFU7QXBf", 35714045, "controllo", "animali, comico")]}
DURATA_MINIMA = 2.0                                                     # seconds: below, the stretch between two cuts is not a usable shot
DISSOLVENZA_MASSIMA = 3.0                                               # seconds: beyond, it is light or fog that changes slowly, not a passage between two shots
STESSA_RIPRESA = .75                                                    # correlation between the frames on the two sides of a cut. In the films of Bogaert et al.: same shot .77-1.00, different shots up to .72
SCRITTE_FISSE = {"U3": [0., .10, 1., .83], "N3": [0., .24, 1., 1.]}     # part kept [left, top, right, bottom]
percorso = lambda k: C.SCARICATI / FILM[k][0] / f"{k}.mp4"


def scarica() -> None:
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda k: (N.file(FILM[k][1], percorso(k), FILM[k][2]), print(k, flush=True)), sorted(FILM, key=lambda k: FILM[k][2])))


def simili(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a.ravel(), b.ravel())[0, 1]) if a.std() and b.std() else 0.


def dissolvenze(t: np.ndarray, g: np.ndarray) -> np.ndarray:
    s = I.esclusi(t, g)["dissolvenza"]
    capi = np.flatnonzero(np.diff(np.r_[0, s.astype(int), 0]))
    for a, b in zip(capi[::2], capi[1::2]):
        if t[b - 1] - t[a] > DISSOLVENZA_MASSIMA:
            s[a:b] = False
    return s


def riprese(t: np.ndarray, g: np.ndarray, sfuma: np.ndarray) -> list[tuple[int, int]]:
    """Stretches between one cut and the next, from gray thumbnails: indices (first, last). A cut is an isolated and large jump between two neighboring frames, or a dissolve.
    If the two sides show the same image, the two stretches are a single shot."""
    x = g[:, ::3, ::3].reshape(len(g), -1)
    salto = np.abs(np.diff(x, axis=0)).mean(1)
    intorno = np.array([np.median(np.r_[salto[max(0, i - 8):i], salto[i + 1:i + 9]]) for i in range(len(salto))])
    fine = np.zeros(len(t), bool)
    fine[:-1] |= (salto > 8) & (salto > 4 * intorno + 2)
    out, a = [], None
    for i in range(len(t)):
        if not sfuma[i] and a is None:
            a = i
        if a is not None and (sfuma[i] or fine[i] or i == len(t) - 1):
            b = i - 1 if sfuma[i] else i
            if out and simili(g[out[-1][1]], g[a]) >= STESSA_RIPRESA:
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
            a = None
    return [(a, b) for a, b in out if t[b] - t[a] >= DURATA_MINIMA]


def film(k: str) -> list[dict]:
    V = import_module("09_vce")
    p, serie, cond, m = percorso(k), FILM[k][0], FILM[k][3], C.CFG["margine_inizio_fine_s"]
    w, h = C.dimensioni(p)
    t, mini = C.fotogrammi(p, "scale=160:90:flags=area", 160, 90, extra=["-threads", "2"])
    g = np.stack([x.astype(np.float32) @ I.GRIGIO for x in mini])
    sfuma = dissolvenze(t, g)
    tratti = riprese(t, g, sfuma)
    del mini
    if serie == "bogaert":
        quali = [(n, a + round((b - a) * f)) for n, (a, b) in enumerate(tratti, 1) for f in (1 / 3, 2 / 3)]
        parte = {n: V.bande(g[a:b + 1]) for n, (a, b) in enumerate(tratti, 1)}  # shots by different authors, each with its own bars
    else:                                                               # up to 80 instants at equal distances; the final 16 are chosen among the clean ones
        u = np.where((t >= t[0] + m) & (t <= t[-1] - m) & ~sfuma)[0]
        quali = [(1 + sum(b < i for _, b in tratti), int(i)) for i in I.campiona(t, np.isin(np.arange(len(t)), u), min(80, len(u)))]
        parte = dict.fromkeys({n for n, _ in quali}, SCRITTE_FISSE.get(k) or V.bande(g))
    _, q = C.fotogrammi(p, f"scale=in_color_matrix={C.matrice(h)}:in_range=tv:flags=accurate_rnd+full_chroma_int", w, h, extra=["-threads", "2"], scelta="select='" + "+".join(f"eq(n\\,{i})" for _, i in quali) + "'")
    out = []
    C.TEMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=C.TEMP) as td:
        fs = [Path(td) / f"{i:03d}.png" for i in range(len(q))]
        for f, im, (n, _) in zip(fs, q, quali):
            a, b, c, d = parte[n]
            x = Image.fromarray(im).crop((round(a * w), round(b * h), round(c * w), round(d * h)))
            x.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
            x.save(f)
        for (n, i), im, v in zip(quali, q, C.vision(fs)):
            fin = V.finale(im, parte[n])
            e = I.gente_o_scritte(v) | dict(vuota=bool(I.vuoto(np.asarray(fin.convert("L").resize((160, 90), Image.Resampling.BOX))[None])[0]))
            out.append(dict(insieme=serie, film=k, condizione=cond, ripresa=f"{k}_{n:02d}", secondo=round(float(t[i]), 1), esclusione=" ".join(a for a, b in e.items() if b), contenuto=I.contenuto([v["scene"]]),
                            larghezza=fin.width, altezza=fin.height, figura=fin, **{a: round(float(b), 4) for a, b in I.descrittori(np.asarray(fin)).items()}))
    if serie == "ginevra":
        ok = np.array([not r["esclusione"] for r in out])
        tenuti = set(I.campiona(t, ok, min(16, int(ok.sum())))) if ok.any() else set()
        for j, r in enumerate(out):
            if ok[j] and j not in tenuti:
                r["esclusione"] = "non estratto"
    n = 0
    for r in out:
        if not r["esclusione"]:
            n += 1
            r["immagine"] = f"{serie[:3].upper()}_{k}_{n:02d}.png"
        else:
            r["figura"] = None
    motivi = [a for r in out for a in r["esclusione"].split() if r["esclusione"] != "non estratto"]
    print(k, f"{w}x{h}", f"{t[-1]:.0f} s", len(tratti), "riprese, tagli", [p for p in parte.values() if p != [0., 0., 1., 1.]][:4], "| tenuti", sum("immagine" in r for r in out), "di", len(out), {a: motivi.count(a) for a in sorted(set(motivi))}, flush=True)
    return out


def esame(k: str) -> list[dict]:
    """The examination of a film is done once; to repeat it, delete its file in scaricati/esame_film."""
    f = C.SCARICATI / "esame_film" / f"{k}.pkl"
    if not f.exists():
        N.salva(f, pickle.dumps(film(k)))
    return pickle.loads(f.read_bytes())


def scegli() -> None:
    with ProcessPoolExecutor(5) as ex:
        righe = [r for f in ex.map(esame, sorted(FILM, key=lambda k: -FILM[k][2])) for r in f]
    righe.sort(key=lambda r: (list(FILM).index(r["film"]), r["secondo"]))
    for s in ("bogaert", "ginevra"):
        shutil.rmtree(C.CORPUS / s, ignore_errors=True)
        (C.CORPUS / s).mkdir(parents=True)
    gia = C.non_indipendenti("bogaert") | C.non_indipendenti("ginevra")
    unita = lambda r: r["ripresa"] if r["insieme"] == "bogaert" else r["film"]                          # if a frame is repeated, the whole shot is removed, or the whole film in the second set
    ripetute = {unita(r) for r in righe if r.get("immagine") in gia}
    for r in righe:
        im = r.pop("figura")
        if "immagine" in r and unita(r) in ripetute:
            r["esclusione"] = f"{r.pop('immagine')} ripetuta altrove"
        if "immagine" in r:
            f = C.CORPUS / r["insieme"] / r["immagine"]
            im.save(f)
            r["sha256"] = C.sha256(f)
    campi = ["insieme", "immagine", "film", "condizione", "ripresa", "secondo", "esclusione", "contenuto", "larghezza", "altezza", "sha256", *I.descrittori(np.zeros((64, 64, 3), np.uint8))]
    C.scrivi_csv(C.METADATI / "fotogrammi_film.csv", righe, campi)
    C.scrivi_csv(C.METADATI / "film.csv", [dict(insieme=s, film=k, condizione=c, contenuto=d, riprese_usate=len({r["ripresa"] for r in righe if r["film"] == k and "immagine" in r}),
                                                fotogrammi=sum(r["film"] == k and "immagine" in r for r in righe), byte=b, sha256=C.sha256(percorso(k))) for k, (s, _, b, c, d) in FILM.items()])


if __name__ == "__main__":
    {"scarica": scarica, "scegli": scegli}[sys.argv[1]]()

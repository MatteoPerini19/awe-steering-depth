"""4. External images with their own human ratings, chosen by rule and without looking at them.
  oasis_prova  OASIS photographs with awe, valence, and arousal from E2IATLAS: test of the direction
  laigai_prova one synthetic image per subject, at random, without the subjects created to elicit awe
Archives in locale.nosync/scaricati/ (addresses in metadati/scaricati.csv). Writes locale.nosync/corpus/<set>/ and metadati/immagini_esterne.csv.
Usage: python -B codice/04_immagini_esterne.py"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv
import hashlib
import io
import random
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comune as C  # noqa: E402
import immagini as I  # noqa: E402

R, NS = C.SCARICATI / "rating", "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
ZIP = {"oasis": C.SCARICATI / "oasis" / "OASIS_database_2016.zip", "laigai": C.SCARICATI / "laigai" / "all_images.zip"}
SHA = {"oasis": "73478b912eaa7ddf23f6cdda1f199fea1708481636b7179f8eab3b33db9ca31a", "laigai": "36ef2e8cd26e6dad08c48fad3696efe21ad8aa1c23c84deee58ea2e1df69ecce"}
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
GRIGLIE = [(a, b) for a in range(8, 24) for b in range(8, 24) if 176 <= a * b <= 182]      # cells of 32 pixels = visual tokens


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def e2iatlas():
    z = zipfile.ZipFile(R / "e2iatlas_master.xlsx")
    col = dict(B="id", C="nome", D="archivio", I="n", J="valenza", L="arousal", N="awe", O="awe_ds")
    out = []
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).find(NS + "sheetData").findall(NS + "row")[4:]:
        d = {}
        for c in r.findall(NS + "c"):
            k = col.get(re.match(r"[A-Z]+", c.attrib["r"]).group())
            if k:
                v = c.find(NS + "v")
                d[k] = v.text if v is not None else "".join(t.text or "" for t in c.iter(NS + "t"))
        out.append(d)
    return out


def scelta(oasis):
    e2 = [d for d in e2iatlas() if "OASIS" in (d.get("archivio") or "").upper()]
    b = {}
    for r in csv.DictReader(io.StringIO(zipfile.ZipFile(ZIP["oasis"]).read("OASIS.csv").decode("utf-8-sig"))):
        if r["Theme"]:
            b[norm(r["Theme"])] = dict(nome=r["Theme"], categoria=r["Category"].strip())
    usate, righe, fuori = set(), [], []
    for d in e2:
        k = norm(d["nome"].split("--")[0])
        if k not in b or k in usate:
            fuori.append((d["id"], d["nome"]))
            continue
        usate.add(k)
        righe.append(dict(insieme="oasis_prova", chiave=k, nome_originale=b[k]["nome"], archivio="OASIS", categoria=b[k]["categoria"], awe=num(d["awe"]), awe_ds=num(d["awe_ds"]),
                          n_awe=num(d["n"]), valenza=num(d["valenza"]), arousal=num(d["arousal"]), scala="awe, valenza, arousal: E2IATLAS (1-9)", id_rating=d["id"]))
    print("OASIS in E2IATLAS:", len(e2), "| usate:", len(righe), "| fuori:", fuori)
    # LAI-GAI
    fam = {}
    for r in csv.DictReader(open(R / "laigai_means.csv", encoding="utf-8-sig")):
        if r["is_ai"].lower() == "true":
            f = re.sub(r"_(ar|in)$", "", re.sub(r"_(midj|ai)(_.*)?$", "", re.sub(r"\.(jpe?g|png)$", "", r["image_name"])))
            f = re.sub(r"(_mid|_v2)$", "", f)                                       # versions of the same subject, worded differently
            fam.setdefault(norm(f), []).append(r)
    awe = {f for f, v in fam.items() if any(r["target_emotion"] == "Awe" for r in v)}
    rng = random.Random(C.intero_stabile(C.CFG["seme"], "laigai"))
    for f in sorted(set(fam) - awe):
        r = rng.choice(sorted(fam[f], key=lambda x: x["image_name"]))
        righe.append(dict(insieme="laigai_prova", chiave=r["image_name"], archivio="LAI-GAI", categoria=r["target_emotion"].replace(" ", ""), nome_originale=r["image_name"], awe=num(r["awe_mean"]), awe_ds=num(r["awe_std"]),
                          n_awe=num(r["n"]), valenza=num(r["positive_mean"]), arousal=num(r["aroused_mean"]), gioia=num(r["joy_mean"]), divertimento=num(r["amusement_mean"]), scala="1-7; valenza = affetto positivo"))
    print("LAI-GAI: soggetti", len(fam), "| creati per l'awe, esclusi:", len(awe))
    return righe


def salva(a):
    r, dati = a
    im = Image.open(io.BytesIO(dati)).convert("RGB")
    w, h = im.size
    if r["archivio"] == "OASIS":
        gw, gh, box = 15, 12, None                                     # 500×400: whole image
    else:
        gw, gh = min(GRIGLIE, key=lambda g: abs(np.log(w / h * g[1] / g[0])))
        k = w / h * gh / gw                                            # smallest central crop for the closest grid
        lw, lh = (h * gw / gh, h) if k > 1 else (w, w * gh / gw)
        box = ((w - lw) / 2, (h - lh) / 2, (w + lw) / 2, (h + lh) / 2)
    out = I.ritaglia(im, (gw * 32, gh * 32), box)
    f = C.CORPUS / r["insieme"] / r["immagine"]
    out.save(f)
    tagliato = 0 if box is None else 1 - (box[2] - box[0]) * (box[3] - box[1]) / (w * h)
    return {**r, "larghezza_originale": w, "altezza_originale": h, "parte_tagliata": round(tagliato, 3), "larghezza": gw * 32, "altezza": gh * 32, "token_visivi": gw * gh,
            "sha256_originale": hashlib.sha256(dati).hexdigest(), "sha256": C.sha256(f), **{a: round(float(b), 4) for a, b in I.descrittori(np.asarray(out)).items()}}


def main():
    for k, p in ZIP.items():
        s = C.sha256(p)
        print(k, s)
        assert SHA[k] == s, f"{k}: archivio diverso da quello usato"
    zo, zl = zipfile.ZipFile(ZIP["oasis"]), zipfile.ZipFile(ZIP["laigai"])
    oasis = {}
    for n in zo.namelist():
        if n.endswith(".jpg"):
            assert norm(Path(n).stem) not in oasis, n
            oasis[norm(Path(n).stem)] = n
    righe = scelta(oasis)
    for s in {r["insieme"] for r in righe}:                                         # folders written by this script: made again from the start
        shutil.rmtree(C.CORPUS / s, ignore_errors=True)
    conta, lavori = Counter(), []
    for r in righe:
        conta[r["insieme"]] += 1
        r["immagine"] = {"oasis_prova": "OAS", "laigai_prova": "LAI"}[r["insieme"]] + f"_{conta[r['insieme']]:03d}.png"
        r["codice"] = r["immagine"][:-4]
        dati = zo.read(oasis[r["chiave"]]) if r["archivio"] == "OASIS" else zl.read("images/" + r["chiave"])
        lavori.append((r, dati))
        (C.CORPUS / r["insieme"]).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(8) as ex:
        out = list(ex.map(salva, lavori, chunksize=8))
    campi = ["insieme", "immagine", "codice", "archivio", "nome_originale", "id_rating", "categoria", "awe", "awe_ds", "n_awe", "valenza", "arousal", "gioia", "divertimento", "scala",
             "larghezza_originale", "altezza_originale", "parte_tagliata", "larghezza", "altezza", "token_visivi", "sha256_originale", "sha256", *I.descrittori(np.zeros((64, 64, 3), np.uint8))]
    C.scrivi_csv(C.METADATI / "immagini_esterne.csv", out, campi)
    s = Counter(r["sha256_originale"] for r in out)
    print(dict(conta), "| immagini ripetute:", sum(v > 1 for v in s.values()), "| ritaglio massimo:", max(r["parte_tagliata"] for r in out), "| token:", Counter(r["token_visivi"] for r in out))
    mini = {s: [(r["codice"], np.asarray(Image.open(C.CORPUS / s / r["immagine"]).convert("L").resize((32, 32)), np.float32).ravel()) for r in out if r["insieme"] == s] for s in conta}
    A = [(s, k, (v - v.mean()) / (v.std() + 1e-6)) for s, L in mini.items() for k, v in L]
    M = np.stack([a[2] for a in A]) @ np.stack([a[2] for a in A]).T / 1024
    print("coppie quasi identiche (correlazione delle miniature > 0,9):", [(A[i][1], A[j][1], round(float(M[i, j]), 2)) for i, j in zip(*np.where(np.triu(M, 1) > .9))])


if __name__ == "__main__":
    main()

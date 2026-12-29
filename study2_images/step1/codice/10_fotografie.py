"""10. Photographs whose awe was rated on the photograph itself (E2IATLAS norms, about 50 people per image), from open archives other than OASIS.
  foto_coppie  (pairs) SNED, Project Soothe, and ACI: pairs with the same type of scene (human coding of E2IATLAS: forest, coast, mountain, flowers...), equal valence and arousal,
               and a difference of at least 0.8 points in awe (scale 1-9). Without the rule on the scene, wide views would mostly be compared with close-ups of flowers
  foto_prova   (test) Meidenbauer et al. (2020): for testing only
Photographs with writing, faces, people, or hands are excluded, as found by the automatic reader or marked by the people who coded the images. Duplicates are listed in controlli/non_indipendenti.csv.
Usage: python -B codice/10_fotografie.py scarica | scegli      (download | choose)"""
import hashlib
import io
import re
import shutil
import sys
import tempfile
import time
import urllib.parse
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from importlib import import_module
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

import comune as C
import immagini as I
import scarico as N

D = C.SCARICATI / "fotografie"
SNED = "https://raw.githubusercontent.com/Salford-PsyTech/Salford_Nature_Environments_Database/main/"
SOOTHE, SOOTHE_DIM = "https://datashare.ed.ac.uk/server/api/core/bitstreams/9849f408-1e94-43b7-962b-b92724e2fddb/content", 874484110
ACI = "https://affectiveclimateimages.weebly.com"
MEID, MEID_DIM = "https://osf.io/download/h3bfc/", 43607360
TOLLERANZE, MINIMO, SIMILI = {"valenza": .25, "arousal": .4}, ("awe", .8), {"presenza_umana": 2}
norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())


def elenco() -> pd.DataFrame:
    """One row per available photograph: ratings, archive, author, and address."""
    X = import_module("04_immagini_esterne")
    e = pd.DataFrame(X.e2iatlas())
    for c in ("n", "valenza", "arousal", "awe", "awe_ds"):
        e[c] = e[c].astype(float)
    e = e.join(codifica_umana(), on="id")
    a = e.archivio.str.lower()
    out = []
    # SNED
    file = {norm(Path(x["path"]).stem): x for x in N.leggi_json(D / "sned_albero.json")["tree"] if x["path"].startswith("Images/")}
    cred = pd.read_csv(D / "sned_crediti.csv", encoding="utf-8-sig")
    cred.columns = [c.strip() for c in cred.columns]
    autore = {norm(r["IMAGE NAME"]): str(r["FLICKR USERNAME"]).strip().lower() for _, r in cred.iterrows()}
    def chiave(o):
        k = norm(re.sub(r"\.(jpe?g|png)$", "", str(o).strip().lower()))
        for x, y in {"landscapesd": "desert", "landscapesm": "mountains", "landscapesf": "fields", "landscapess": "snow"}.items():
            k = y + k[len(x):] if k.startswith(x) else k
        return k
    for _, r in e[a == "sned"].iterrows():
        x = file[chiave(r.nome)]
        out.append({**r, "archivio": "SNED", "autore": autore[chiave(r.nome)], "file": Path(x["path"]).name, "dimensione": x["size"], "controllo": x["sha"]})
    # Project Soothe
    z = N.leggi_json(D / "soothe_indice.json")
    per_num = {re.sub(r"\D", "", Path(k).stem): k for k in z}
    for _, r in e[a == "project soothe"].iterrows():
        k = per_num.get(re.sub(r"\D", "", r.nome))
        if k:
            out.append({**r, "archivio": "Project Soothe", "autore": "", "file": k, "dimensione": z[k][2], "controllo": z[k][4]})
    # ACI
    g = {re.search(r"(pic\d+)", x).group(1): x for x in sorted(set(re.findall(r"/uploads/[^\"' ]+?_orig\.\w+", (D / "aci_galleria.html").read_text(errors="ignore"))))}
    for _, r in e[a == "aci"].iterrows():
        if r.nome.strip() in g:
            out.append({**r, "archivio": "ACI", "autore": "", "file": Path(g[r.nome.strip()]).name, "indirizzo": ACI + g[r.nome.strip()]})
    # Meidenbauer et al.
    for _, r in e[a.str.startswith("meid")].iterrows():
        s = r.nome.strip().lower()
        out.append({**r, "archivio": "Meidenbauer et al.", "autore": "", "file": s})
    return pd.DataFrame(out).reset_index(drop=True)


def codifica_umana() -> pd.DataFrame:
    """What the coders of E2IATLAS marked for each image: category, type of scene, human footprint (0 none, 1 light, 2 strong), visible people."""
    import xml.etree.ElementTree as ET
    X = import_module("04_immagini_esterne")
    z, out = zipfile.ZipFile(X.R / "e2iatlas_master.xlsx"), {}
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).find(X.NS + "sheetData").findall(X.NS + "row")[4:]:
        d = {}
        for c in r.findall(X.NS + "c"):
            v = c.find(X.NS + "v")
            d[re.match(r"[A-Z]+", c.attrib["r"]).group()] = (v.text if v is not None else "".join(t.text or "" for t in c.iter(X.NS + "t"))) or ""
        voci = [d.get(k, "") for k in ("BU", "BV", "BW", "BX")]                    # main category and three secondary ones
        out[d["B"]] = dict(categoria=voci[0], scena=voci[1] or voci[0], presenza_umana={"none": 0, "light": 1}.get(d.get("BT", ""), 2), gente_segnata=int(any("people" in v for v in voci)))
    return pd.DataFrame.from_dict(out, orient="index")


def percorso(r) -> Path:
    return D / norm(r.archivio) / r.file


def scarica() -> None:
    if not (D / "soothe_indice.json").exists():
        C.scrivi_json(D / "soothe_indice.json", N.zip_indice(SOOTHE, SOOTHE_DIM, libera=False))
    t = elenco()
    print(t.groupby("archivio").size().to_dict(), flush=True)
    N.file(MEID, D / "meidenbauer.zip", MEID_DIM)
    z = N.leggi_json(D / "soothe_indice.json")

    def uno(r):
        f = percorso(r)
        if f.exists() or r.archivio.startswith("Meid"):
            return
        if r.archivio == "SNED":
            d = N.byte(SNED + "Images/" + urllib.parse.quote(r.file))
            assert hashlib.sha1(b"blob %d\0" % len(d) + d).hexdigest() == r.controllo, r.file          # the same checksum that GitHub uses
        elif r.archivio == "Project Soothe":
            d = N.zip_file(SOOTHE, z[r.file])
        else:
            d = N.byte(r.indirizzo)
        Image.open(io.BytesIO(d)).verify()
        N.salva(f, d)

    with ThreadPoolExecutor(6) as ex:
        for k, _ in enumerate(ex.map(uno, [r for _, r in t[t.archivio != "ACI"].iterrows()]), 1):
            if k % 100 == 0:
                print(k, "fotografie", flush=True)
    for _, r in t[t.archivio == "ACI"].iterrows():                       # a small site that refuses requests close together
        if not percorso(r).exists():
            uno(r)
            time.sleep(1)
    print("fine", flush=True)


# ---------------------------------------------------------------- selection
def leggi(r) -> bytes:
    if r.archivio.startswith("Meid"):
        with zipfile.ZipFile(D / "meidenbauer.zip") as z:
            n = [x for x in z.namelist() if Path(x).stem.lower() == r.file and not x.startswith("__MACOSX") and Path(x).suffix.lower() in (".jpg", ".jpeg", ".png")]
            return z.read(n[0])
    return percorso(r).read_bytes()


def esamina(righe: list) -> list[dict]:
    """A group of photographs: exclusions (at 1280 pixels per side, to see small figures too), final version, and descriptors."""
    out = []
    C.TEMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=C.TEMP) as td:
        td, finali = Path(td), []
        for k, r in enumerate(righe):
            d = leggi(r)
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(d))).convert("RGB")
            fin, tagliata = I.prepara(im)
            g = im.copy()
            g.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
            g.save(td / f"{k}_g.png")
            finali.append(fin)
            out.append(dict(id=r.id, larghezza_originale=im.width, altezza_originale=im.height, parte_tagliata=round(tagliata, 3), sha256_originale=hashlib.sha256(d).hexdigest(), larghezza=fin.width, altezza=fin.height,
                            vuota=bool(I.vuoto(np.asarray(fin.convert("L").resize((160, 90), Image.Resampling.BOX))[None])[0]), **{a: round(float(b), 4) for a, b in I.descrittori(np.asarray(fin)).items()}))
        for o, v in zip(out, C.vision([td / f"{k}_g.png" for k in range(len(righe))])):
            o |= {k: int(x) for k, x in I.gente_o_scritte(v).items()} | dict(contenuto=I.contenuto([v["scene"]]))
        for o, fin in zip(out, finali):
            q = io.BytesIO()
            fin.save(q, "PNG")
            o |= dict(png=q.getvalue())
    return out


def scegli() -> None:
    t = elenco()
    righe, f = [r for _, r in t.iterrows()], D / "esame.pkl"
    if not f.exists() or set(pd.read_pickle(f).id) != set(t.id):         # the examination is done once; to repeat it, delete the file
        with ProcessPoolExecutor(6) as ex:
            pd.DataFrame([o for g in ex.map(esamina, [righe[i::120] for i in range(120)]) for o in g]).to_pickle(f)
    x = pd.read_pickle(f)
    t = t.merge(x, on="id")
    motivi = ["scritte", "volti", "persone", "mani", "vuota", "gente_segnata"]
    t["esclusa"] = t[motivi].astype(int).sum(axis=1) > 0
    print(t.groupby("archivio")[motivi + ["esclusa"]].sum().to_string())
    gia = {i.split("_")[1].split(".")[0] for z in ("foto_coppie", "foto_prova") for i in C.non_indipendenti(z)}
    q = t[~t.esclusa & ~t.id.str[-4:].isin(gia)]
    c = q[q.archivio != "Meidenbauer et al."].copy()
    X = np.c_[np.ones(len(c)), c.valenza, c.arousal, c.valenza ** 2, c.arousal ** 2, c.valenza * c.arousal]
    residuo = c.awe - X @ np.linalg.lstsq(X, c.awe, rcond=None)[0]                   # more or less awe than valence and arousal predict, among the photographs of the same scene
    alta = residuo >= residuo.groupby(c.scena).transform("median")
    A, B = C.abbina(c[alta], c[~alta], TOLLERANZE, ("scena",), MINIMO, SIMILI)
    n = np.arange(1, len(A) + 1)
    fin = pd.concat([A.assign(insieme="foto_coppie", ruolo="awe", coppia=n), B.assign(insieme="foto_coppie", ruolo="controllo", coppia=n),
                     q[q.archivio == "Meidenbauer et al."].assign(insieme="foto_prova", ruolo="prova", coppia="")]).sort_values(["insieme", "coppia", "ruolo"])
    for s in ("foto_coppie", "foto_prova"):
        shutil.rmtree(C.CORPUS / s, ignore_errors=True)
        (C.CORPUS / s).mkdir(parents=True)
    fin["immagine"] = [f"{'FOT' if r.insieme == 'foto_coppie' else 'MEI'}_{r.id[-4:]}.png" for r in fin.itertuples()]
    sha = []
    for r in fin.itertuples():
        f = C.CORPUS / r.insieme / r.immagine
        f.write_bytes(r.png)
        sha.append(C.sha256(f))
    fin["sha256"] = sha
    campi = ["insieme", "immagine", "ruolo", "coppia", "id", "archivio", "nome", "autore", "categoria", "scena", "presenza_umana", "contenuto", "awe", "awe_ds", "n", "valenza", "arousal", "larghezza_originale", "altezza_originale",
             "parte_tagliata", "larghezza", "altezza", "sha256_originale", "sha256", *I.descrittori(np.zeros((64, 64, 3), np.uint8))]
    C.scrivi_csv(C.METADATI / "fotografie.csv", fin[campi].astype(object).where(fin[campi].notna(), None).to_dict("records"), campi)
    print("coppie:", len(A), A[["awe", "valenza", "arousal"]].mean().round(2).to_dict(), B[["awe", "valenza", "arousal"]].mean().round(2).to_dict())
    print(fin.groupby(["insieme", "ruolo", "archivio"]).size().to_string())
    print(A.scena.value_counts().to_dict())


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    {"scarica": scarica, "scegli": scegli}[sys.argv[1]]()

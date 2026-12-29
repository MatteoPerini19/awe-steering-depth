"""9. Videos of VCE (Mazeika et al., 2022): many independent sources of awe, rated without audio on 27 emotions by about 13 people per video.
Rules on the ratings alone (scale 0-1).
  awe      awe >= .30
  basso    (low) awe <= .05 and boredom <= .05: the controls come from here.
           Those that, on the other ratings, resemble fewer than 20 awe videos are left out: they would not find a partner
  prova    (test) random sample of the rest of the archive, 100 videos for each of six bands of awe. For testing only: never part of the direction
For all: 5-40 seconds, no sexual content. For awe and low also negative emotions summing to less than .15.
A video stays if nine instants at equal distances show no writing, faces, people, hands, or empty screens: this rule ignores the ratings.
Then each awe video is paired with a control video with the same kind of content and similar surprise, admiration, joy, tenderness, calm, satisfaction, and craving.
The kinds of content are animals, nature (in at least half of the instants), other (objects, art, interiors, vehicles: nature in no instant), and mixed.
Without craving, half of the controls that do not show nature would be food.
Among the possible partners, the one with the same scene labels (water, sky, flowers, vehicles...) and with similar light, color, and detail is preferred.
Usage: python -B codice/09_vce.py scarica | esamina | scegli      (download | examine | choose)
"scarica" reads from the authors' archive (30.5 GB) only the videos that are needed."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

import comune as C
import immagini as I
import scarico as N

CARTELLA = C.SCARICATI / "vce"
VIDEO, ESAME = CARTELLA / "video", CARTELLA / "esame"
ARCHIVIO = "https://drive.usercontent.google.com/download?id=1jwFvOxbvX1DTAR8WOR_VkXpfVSIwjGPm&export=download&confirm=t"
AWE = "Awe (or Wonder)"
NEGATIVE = ["Fear", "Horror", "Anxiety", "Anger", "Sadness", "Disgust", "Empathic Pain"]
SCORTA = {"awe": 2000, "basso": 3300}    # largest number of candidates, in a fixed random order
FASCE, PER_FASCIA = [-1, .025, .075, .125, .175, .25, 1], 100
ISTANTI, FINALI = 9, [1, 3, 5, 7]                              # four frames, at the centers of four equal parts
TOLLERANZE = {"Surprise": .10, "Admiration": .15, "Joy": .10, "Adoration": .10}    # they also decide which controls to download
ALTRE = {"Calmness": .15, "Satisfaction": .15, "Craving": .05}  # they count only in the pairing
COMPAGNI = 20
IN_TABELLA = [AWE, "Boredom", *NEGATIVE, "Sexual Desire", *TOLLERANZE, *ALTRE, "Amusement", "Interest"]    # the ratings used by the rule and by the analyses
SIMILI = {"luminanza": 60, "saturazione": .3, "densita_bordi": .3}
PESO_SCENA = 3                                                  # weight of the scene labels: as much as three whole tolerances
MOTIVI = ["scritte", "volti", "persone", "mani", "vuoti", "dissolvenze"]


# ---------------------------------------------------------------- candidates
def etichette() -> pd.DataFrame:
    d = N.leggi_json(CARTELLA / "train_labels.json") | N.leggi_json(CARTELLA / "test_labels.json")
    m = N.leggi_json(CARTELLA / "metadata.json")
    return pd.DataFrame([dict(id=k, durata=float(m[k]["duration"]), **v["emotions"]) for k, v in d.items()])


def candidati() -> pd.DataFrame:
    t = etichette()
    caso = lambda s, i: C.intero_stabile(C.CFG["seme"], "vce", s, i)
    base = t.durata.between(5, 40) & (t["Sexual Desire"] < .05)
    pos = base & (t[NEGATIVE].sum(axis=1) < .15)
    basso = pos & (t[AWE] <= .05) & (t["Boredom"] <= .05)
    regole = {"awe": pos & (t[AWE] >= .30), "basso": basso}
    out = []
    for k, q in regole.items():
        s = t[q].assign(insieme=k)
        out.append(s.assign(ordine=[caso(k, i) for i in s.id]).sort_values("ordine").head(SCORTA[k]))
    x = pd.concat(out)
    resto = t[base & ~t.id.isin(x.id)]
    a, vicini = x[x.insieme == "awe"], np.ones((int((x.insieme == "awe").sum()), len(x)), bool)
    for c, tol in TOLLERANZE.items():
        vicini &= np.abs(a[c].to_numpy()[:, None] - x[c].to_numpy()[None]) <= tol + 1e-9
    out = [x[(x.insieme == "awe").to_numpy() | (vicini.sum(0) >= COMPAGNI)]]
    fascia = pd.cut(resto[AWE], FASCE, labels=False)
    for f in range(len(FASCE) - 1):
        s = resto[fascia == f].assign(insieme=f"prova_{f}")
        out.append(s.assign(ordine=[caso(f"prova_{f}", i) for i in s.id]).sort_values("ordine").head(PER_FASCIA))
    x = pd.concat(out)
    x["posto"] = x.groupby("insieme").cumcount() + 1
    assert x.id.is_unique
    return x.drop(columns="ordine").reset_index(drop=True)


# ---------------------------------------------------------------- partial download
def indice() -> dict:
    """{name: (position of the header, size)}, from the list of members in the order of the archive."""
    out, pos = {}, 0
    for v in N.leggi_json(CARTELLA / "archive-manifest.json"):
        out[v["path"]] = (pos, v["size"])
        pos += 512 + (v["size"] + 511) // 512 * 512
    return out


def controlla(h: bytes, nome: str, dim: int) -> None:
    """The tar header must have the expected name, size, and checksum: the list is verified, not trusted."""
    campo = lambda a, b: int(h[a:b].split(b"\0")[0].strip() or b"0", 8)
    assert h[:100].split(b"\0")[0].decode() == nome and campo(124, 136) == dim, (nome, h[:100])
    assert sum(h[:148]) + 8 * 32 + sum(h[156:512]) == campo(148, 156), ("somma di controllo", nome)


def scarica() -> None:
    x, ix = candidati(), indice()
    x["giro"] = (x.posto - 1) // 20                                  # in rounds of 20 per set: an interrupted download is balanced too
    x = x.sort_values(["giro", "insieme", "posto"], kind="stable")
    mancano = [i for i in x.id if not ((f := VIDEO / f"{i}.mp4").exists() and f.stat().st_size == ix[f"vce_dataset/videos/{i}.mp4"][1])]
    print(f"{len(x)} candidati, ne mancano {len(mancano)}, {sum(ix[f'vce_dataset/videos/{i}.mp4'][1] for i in mancano) / 1e6:.0f} MB", flush=True)

    def uno(i):
        nome = f"vce_dataset/videos/{i}.mp4"
        pos, dim = ix[nome]
        d = N.byte(ARCHIVIO, pos, pos + 511 + dim)
        controlla(d[:512], nome, dim)
        N.salva(VIDEO / f"{i}.mp4", d[512:])

    with ThreadPoolExecutor(8) as ex:
        for k, _ in enumerate(ex.map(uno, mancano), 1):
            if k % 200 == 0:
                print(time.strftime("%H:%M"), k, "scaricati", flush=True)
    print("fine", flush=True)


# ---------------------------------------------------------------- technical examination, blind to the ratings
def bande(g: np.ndarray) -> list[float]:
    """Active part [left, top, right, bottom] of a video with fixed and symmetric black bars. A subject on a black background does not count as a bar."""
    m, box = g.max(0) > 24, [0., 0., 1., 1.]
    for asse in (0, 1):                                             # 0: bars above and below; 1: bars at the sides
        r = m.mean(1 - asse)
        n = len(r)
        pieni = np.where(r >= .02)[0]
        if len(pieni) == 0:
            continue
        a, b = pieni[0], n - 1 - pieni[-1]
        if a / n > .04 and b / n > .04 and abs(a - b) / n < .03 and min(r[a + 1], r[n - 2 - b]) > .5:
            box[1 - asse], box[3 - asse] = (a + 1) / n, 1 - (b + 1) / n
    return [round(float(v), 4) for v in box]


def finale(im: np.ndarray, box) -> Image.Image:
    x = Image.fromarray(im)
    return I.prepara(x.crop((round(box[0] * x.width), round(box[1] * x.height), round(box[2] * x.width), round(box[3] * x.height))))[0]


def tempi_e_misure(p: Path) -> tuple[np.ndarray, int, int]:
    """Time of each frame, width, and height, read from the container without decoding."""
    r = json.loads(subprocess.run([C.R.FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:packet=pts_time", "-of", "json", str(p)], capture_output=True, text=True, check=True).stdout)
    return np.sort([float(x["pts_time"]) for x in r["packets"] if "pts_time" in x]), r["streams"][0]["width"], r["streams"][0]["height"]


def esamina_gruppo(ids: list[str]) -> None:
    """A group of videos. First the check that excludes most and costs least (people and writing at three instants, then at the other six); only those that pass it are decoded in full."""
    m, lavoro = C.CFG["margine_inizio_fine_s"], []
    errore = lambda i, e: N.salva(ESAME / f"{i}.json", json.dumps(dict(id=i, errore=str(e)[:200])).encode())
    C.TEMP.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=C.TEMP) as td:
        td = Path(td)
        for i in ids:
            p = VIDEO / f"{i}.mp4"
            try:
                t, w, h = tempi_e_misure(p)
                u = np.where((t >= t[0] + m) & (t <= t[-1] - m))[0]
                if len(u) < 5 * ISTANTI:
                    raise RuntimeError("troppo corto")
                k = u[np.round(np.linspace(0, len(u) - 1, ISTANTI)).astype(int)]
                tq, q = C.fotogrammi(p, f"scale=in_color_matrix={C.matrice(h)}:in_range=tv:flags=accurate_rnd+full_chroma_int", w, h, scelta="select='" + "+".join(f"eq(n\\,{int(x)})" for x in k) + "'")
                assert len(q) == ISTANTI and np.abs(tq - t[k]).max() < .002, "istanti diversi da quelli attesi"
                for a, im in enumerate(q):
                    Image.fromarray(im).save(td / f"{i}_{a}.png", compress_level=1)
                lavoro.append((dict(id=i, larghezza=w, altezza=h, indici=[int(x) for x in k], secondi=[round(float(t[x]), 2) for x in k]), k, q))
            except Exception as e:
                errore(i, e)
        sporco = lambda r: any(r[z] for z in MOTIVI[:4])
        for istanti in ((0, 4, 8), (1, 2, 3, 5, 6, 7)):
            chi = [x for x in lavoro if not x[0].get("visto")]
            v = iter(C.vision([td / f"{r['id']}_{a}.png" for r, *_ in chi for a in istanti]) if chi else ())
            for r, *_ in chi:
                x = [next(v) for _ in istanti]
                for z in MOTIVI[:4]:
                    r[z] = r.get(z, 0) + sum(I.gente_o_scritte(y)[z] for y in x)
                r["scene"] = r.get("scene", []) + [y["scene"] for y in x]
                r["visto"] = sporco(r)
        for r, k, q in lavoro:
            sc = r.pop("scene")
            r |= dict(istanti_visti=len(sc), contenuto=I.contenuto(sc), etichette=sorted({a for x in sc for a, c in x.items() if c >= .4}))
            try:
                if not r.pop("visto"):
                    t, mini = C.fotogrammi(VIDEO / f"{r['id']}.mp4", "scale=160:90:flags=area", 160, 90)
                    g = np.stack([x.astype(np.float32) @ I.GRIGIO for x in mini])
                    r |= dict(taglio=bande(g), vuoti=int(I.vuoto(g[k]).sum()), dissolvenze=int(I.esclusi(t, g)["dissolvenza"][k].sum()), moto=round(float(np.abs(np.diff(g, axis=0)).mean()), 3))
                    if not r["vuoti"] and not r["dissolvenze"]:
                        r |= {a: round(float(b), 4) for a, b in pd.DataFrame([I.descrittori(np.asarray(finale(q[a], r["taglio"]))) for a in FINALI]).mean().items()}
                N.salva(ESAME / f"{r['id']}.json", json.dumps(r).encode())
            except Exception as e:
                errore(r["id"], e)


def esiti() -> pd.DataFrame:
    x = candidati()
    r = pd.DataFrame([N.leggi_json(f) for i in x.id if (f := ESAME / f"{i}.json").exists()])
    for c in (*MOTIVI, "errore"):
        r[c] = r.get(c)
    r["pulito"] = r.errore.isna() & (r[MOTIVI].fillna(1).astype(int).sum(axis=1) == 0)
    r["contenuto"] = ["misto" if c == "altro" and set(e) & I.NATURA else c for c, e in zip(r.contenuto, r.etichette)]      # the examination calls "altro" (other) what is nature in less than half of the instants
    return x.merge(r, on="id")


def esamina() -> None:
    ESAME.mkdir(parents=True, exist_ok=True)
    ids = [i for i in candidati().id if (VIDEO / f"{i}.mp4").exists() and not (ESAME / f"{i}.json").exists()]
    with ProcessPoolExecutor(6) as ex:
        list(ex.map(esamina_gruppo, [ids[k:k + 12] for k in range(0, len(ids), 12)]))
    x = esiti()
    print(x.groupby("insieme", sort=False).agg(esaminati=("id", "size"), **{c: (c, lambda v: int((v.fillna(0) > 0).sum())) for c in MOTIVI}, errori=("errore", lambda v: int(v.notna().sum())), puliti=("pulito", "sum")).to_string())
    print(x[x.pulito].groupby(["insieme", "contenuto"], sort=False).size().unstack(fill_value=0).to_string())


# ---------------------------------------------------------------- selection
def salva_fotogrammi(r: dict) -> list[dict]:
    p = VIDEO / f"{r['id']}.mp4"
    _, q = C.fotogrammi(p, f"scale=in_color_matrix={C.matrice(r['altezza'])}:in_range=tv:flags=accurate_rnd+full_chroma_int", r["larghezza"], r["altezza"],
                        scelta="select='" + "+".join(f"eq(n\\,{r['indici'][a]})" for a in FINALI) + "'")
    out = []
    for a, im, l in zip(FINALI, q, "abcd"):
        x, f = finale(im, r["taglio"]), C.CORPUS / r["serie"] / f"VCE_{r['id']}_{l}.png"
        x.save(f)
        out.append(dict(insieme=r["serie"], immagine=f.name, video=r["id"], ruolo=r["ruolo"], coppia=r["coppia"], secondo=r["secondi"][a], larghezza=x.width, altezza=x.height, sha256=C.sha256(f),
                        **{k: round(float(v), 4) for k, v in I.descrittori(np.asarray(x)).items()}))
    return out


def scene_diverse(a: pd.DataFrame, b: pd.DataFrame) -> np.ndarray:
    """From 0, same scene labels, to 1, none in common."""
    voci = sorted({e for x in (*a.etichette, *b.etichette) for e in x})
    A, B = (np.array([[e in x for e in voci] for x in map(set, t.etichette)], float).reshape(len(t), -1) for t in (a, b))
    comuni = A @ B.T
    return 1 - comuni / np.maximum(A.sum(1)[:, None] + B.sum(1)[None] - comuni, 1)


def scegli() -> None:
    x, gia = esiti(), {i.split("_")[1] for z in ("vce_coppie", "vce_prova") for i in C.non_indipendenti(z)}
    q = x[x.pulito & ~x.id.isin(gia)].reset_index(drop=True).astype({"larghezza": int, "altezza": int})
    print("video puliti", len(q), "| tolti perché ripetuti altrove (passo 12):", len(gia))
    a, b = q[q.insieme == "awe"], q[q.insieme == "basso"]
    A, B = C.abbina(a, b, TOLLERANZE | ALTRE, ("contenuto",), None, SIMILI, PESO_SCENA * scene_diverse(a, b))
    k = np.arange(1, len(A) + 1)
    fin = pd.concat([A.assign(serie="vce_coppie", ruolo="awe", coppia=k), B.assign(serie="vce_coppie", ruolo="controllo", coppia=k), q[q.insieme.str.startswith("prova")].assign(serie="vce_prova", ruolo="prova", coppia="")])
    for z in ("vce_coppie", "vce_prova"):
        shutil.rmtree(C.CORPUS / z, ignore_errors=True)
        (C.CORPUS / z).mkdir(parents=True)
    with ProcessPoolExecutor(6) as ex:
        righe = [r for v in ex.map(salva_fotogrammi, fin.to_dict("records"), chunksize=8) for r in v]
    emo = IN_TABELLA
    fin["sha256"] = [C.sha256(VIDEO / f"{i}.mp4") for i in fin.id]
    fin["secondi"] = [" ".join(str(s[a]) for a in FINALI) for s in fin.secondi]
    fin = fin.rename(columns={"insieme": "gruppo"})
    campi = ["serie", "id", "ruolo", "coppia", "gruppo", "contenuto", "durata", "larghezza", "altezza", "secondi", "moto", *emo, "sha256"]
    C.scrivi_csv(C.METADATI / "vce.csv", fin[campi].round(4).to_dict("records"), campi)
    C.scrivi_csv(C.METADATI / "fotogrammi_vce.csv", righe)
    print("coppie", len(A), "| prova", int((fin.serie == "vce_prova").sum()))
    m = pd.DataFrame({"awe": A[emo].mean(), "controllo": B[emo].mean()})
    m["d"] = (m.awe - m.controllo) / np.sqrt((A[emo].var() + B[emo].var()) / 2)
    print(m.reindex(m.d.abs().sort_values(ascending=False).index).head(12).round(2).to_string())
    print(A.contenuto.value_counts().to_dict())


if __name__ == "__main__":
    {"scarica": scarica, "esamina": esamina, "scegli": scegli}[sys.argv[1]]()

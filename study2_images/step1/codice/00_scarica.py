"""0. Downloads the open materials with ratings of awe: about 6 GB, from the smallest to the largest.
It waits for a network that is not metered and, if interrupted, resumes from where it was: run it again. At the end it updates metadati/scaricati.csv.
Usage: python -B codice/00_scarica.py                      (with RETE_A_CONSUMO=si before it, it also uses a metered network)"""
import datetime
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module

import comune as C

VOCI = [  # folder or file, content, address, terms of use, reference
    ("fotografie/meidenbauer.zip", "375 fotografie di natura e città", "https://osf.io/ehtk9/", "pubbliche su OSF, licenza non indicata", "Meidenbauer et al. (2020)"),
    ("fotografie/aci", "fotografie ACI, versione a piena risoluzione", "https://affectiveclimateimages.weebly.com", "pubbliche, licenza non indicata", "Affective Climate Images"),
    ("fotografie/projectsoothe", "481 fotografie di Project Soothe", "https://doi.org/10.7488/ds/2353", "solo ricerca o terapia", "Project Soothe"),
    ("fotografie/sned", "480 fotografie SNED", "https://github.com/Salford-PsyTech/Salford_Nature_Environments_Database", "CC0", "SNED"),
    ("ginevra", "6 film", "https://doi.org/10.1007/s42761-023-00194-1", "condivisi dagli autori, licenza non indicata", "Abatista e Cova (2023)"),
    ("bogaert", "14 film di natura", "https://osf.io/fjx8h/", "materiale libero da copyright secondo gli autori", "Bogaert et al. (2024)"),
    ("vce/video", "video VCE candidati", "https://github.com/hendrycks/emodiversity", "uso lecito a fini di ricerca; rating CC BY-SA 4.0", "Mazeika et al. (2022)")]


def raccolta(m: str) -> None:
    print(time.strftime("%H:%M"), m, flush=True)
    for prova in range(1, 21):
        try:
            return import_module(m).scarica()
        except Exception as e:                                        # a site that does not answer: try again after five minutes
            print(time.strftime("%H:%M"), m, "prova", prova, type(e).__name__, str(e)[:300], flush=True)
            time.sleep(300)
    raise RuntimeError(f"{m}: scarico non riuscito")


def main():
    with ThreadPoolExecutor(2) as ex:                                 # the photographs come from four sites, some of them slow: meanwhile the videos proceed
        list(ex.map(lambda mm: [raccolta(m) for m in mm], (["10_fotografie"], ["11_film", "09_vce"])))
    f = C.METADATI / "scaricati.csv"
    vecchie = [r for r in C.leggi_csv(f) if not any(r["file"] == f"locale.nosync/scaricati/{v[0]}" for v in VOCI)]
    nuove = []
    for v in VOCI:
        p = C.SCARICATI / v[0]
        q = sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
        h = C.sha256(p) if p.is_file() else hashlib.sha256("".join(f"{C.sha256(x)}  {x.relative_to(p)}\n" for x in q).encode()).hexdigest()      # for a folder: hash of the list of hashes
        nuove.append(dict(file=f"locale.nosync/scaricati/{v[0]}", contenuto=v[1] + (f" ({len(q)} file)" if p.is_dir() else ""), indirizzo=v[2], scaricato_il=datetime.date.today().isoformat(), byte=sum(x.stat().st_size for x in q), sha256=h, condizioni_d_uso=v[3], riferimento=v[4]))
    C.scrivi_csv(f, vecchie + nuove)
    print(time.strftime("%H:%M"), "TUTTO SCARICATO", sum(r["byte"] for r in nuove) / 1e9, "GB", flush=True)


if __name__ == "__main__":
    main()

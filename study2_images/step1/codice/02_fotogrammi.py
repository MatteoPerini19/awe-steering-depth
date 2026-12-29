"""2. Frames of the 31 films of van Elk et al. (2019): 8 instants at equal distances in the usable time, same window, same resolution.
No manual choice. Writes the images to locale.nosync/corpus/van_elk/ and the metadata to metadati/filmati.csv and metadati/fotogrammi.csv.
Usage: python -B codice/02_fotogrammi.py"""
from concurrent.futures import ProcessPoolExecutor
import ast
import numpy as np
from PIL import Image
import comune as C
import immagini as I

DEST, N = C.CORPUS / "van_elk", C.CFG["fotogrammi_per_filmato"]


def uno(q: dict):
    p = C.STIMOLI / q["cartella"] / q["file_immagini"]
    with C.apri(p) as s:
        w, h = C.dimensioni(s.path)
        t, mini = C.fotogrammi(s.path, "scale=160:90:flags=area", 160, 90, s.coverage_start_s)
        g = np.stack([m.astype(np.float32) @ I.GRIGIO for m in mini])
        motivi = I.esclusi(t, g)
        m, bordo = C.CFG["margine_attorno_ai_tratti_esclusi_s"], C.CFG["margine_inizio_fine_s"]
        ok = (t >= t[0] + bordo) & (t <= t[-1] - bordo)
        note = [f"{n} {a:.1f}-{b:.1f} s" for n, v in motivi.items() for a, b in I.tratti(t, v)]
        for v in motivi.values():
            for a, b in I.tratti(t, v):
                ok &= (t < a - m) | (t > b + m)
        for a, b in ast.literal_eval(q["danno_nel_file"] or "[]"):
            ok &= (t < a - m) | (t > b + m)
            note.append(f"illeggibile {a:.1f}-{b:.1f} s")
        i = I.campiona(t, ok, N)
        scelta = "+".join(f"eq(n\\,{int(k)})" for k in i)
        t2, quadri = C.fotogrammi(s.path, f"scale=in_color_matrix={C.matrice(h)}:in_range=tv:flags=accurate_rnd+full_chroma_int", w, h, s.coverage_start_s,
                                  scelta=f"select='{scelta}'")
        assert len(quadri) == N and np.abs(t2 - t[i]).max() < 1e-3, (q["film"], t2, t[i])
    out = []
    DEST.mkdir(parents=True, exist_ok=True)
    for k, (j, a) in enumerate(zip(i, quadri), 1):
        im = I.ritaglia(Image.fromarray(a), C.CFG["uscita_filmati"], I.finestra(w, h))
        f = DEST / f"{q['film']}_f{k}.png"
        im.save(f, optimize=False)
        x = np.asarray(im)
        out.append(dict(immagine=f.name, film=q["film"], fonte=q["fonte"], condizione=q["condizione"], numero=k, secondo=round(float(t[j]), 2),
                        fotogramma=int(j), sha256=C.sha256(f), **{a: round(float(b), 4) for a, b in I.descrittori(x).items()}))
    q = {**q, "durata_letta_s": round(float(t[-1]), 1), "larghezza": w, "altezza": h, "secondi_utilizzabili": round(float(ok.sum() / 29.97), 1),
         "tratti_esclusi": "; ".join(note), "fotogrammi_estratti": N}
    return q, out


def main():
    base = C.leggi_csv(C.METADATI / "filmati_base.csv")
    with ProcessPoolExecutor(8) as ex:
        r = list(ex.map(uno, base))
    C.scrivi_csv(C.METADATI / "filmati.csv", [a for a, _ in r])
    C.scrivi_csv(C.METADATI / "fotogrammi.csv", [x for _, b in r for x in b])
    for a, b in r:
        print(a["film"], a["secondi_utilizzabili"], "s |", [x["secondo"] for x in b], "|", a["tratti_esclusi"])
    print(sum(len(b) for _, b in r), "fotogrammi")


if __name__ == "__main__":
    main()

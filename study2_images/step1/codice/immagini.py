"""Technical rules for the frames: stretches to exclude, crop window, simple visual descriptors."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
import comune as C

S, FIN = C.CFG["soglie"], C.CFG["finestra"]
GRIGIO = np.float32([.299, .587, .114])


def finestra(w: int, h: int) -> tuple[float, float, float, float]:
    """(left, top, right, bottom) in pixels: the same relative window for every film."""
    y0, y1, x1 = FIN["y0"] * h, FIN["y1"] * h, FIN["x1"] * w
    return x1 - (y1 - y0) * FIN["rapporto"], y0, x1, y1


def ritaglia(im: Image.Image, uscita, box=None) -> Image.Image:
    return im.convert("RGB").resize(tuple(uscita), Image.Resampling.LANCZOS, box=box)


GRIGLIE = [(a, b) for a in range(8, 24) for b in range(8, 24) if 176 <= a * b <= 182]      # cells of 32 pixels = visual tokens


def prepara(im: Image.Image) -> tuple[Image.Image, float]:
    """Final image of about 180 visual tokens: aspect ratio closest to the original, smallest central crop. Also returns the part cut off."""
    im = im.convert("RGB")
    w, h = im.size
    gw, gh = min(GRIGLIE, key=lambda g: abs(np.log(w / h * g[1] / g[0])))
    lw, lh = (h * gw / gh, h) if w / h > gw / gh else (w, w * gh / gw)
    box = ((w - lw) / 2, (h - lh) / 2, (w + lw) / 2, (h + lh) / 2)
    return ritaglia(im, (gw * 32, gh * 32), box), 1 - lw * lh / (w * h)


def gente_o_scritte(v: dict) -> dict:
    """What excludes an image, from the output of analizza_immagini: writing, faces, people, or hands.
    Silhouettes and small figures escape the detector of people, but not always the scene label: both count."""
    return dict(scritte=any(s["c"] >= .3 and len(s["s"].strip()) >= 2 for s in v["text"]), volti=any(x["c"] >= .5 for x in v["faces"]),
                persone=any(x["c"] >= .5 for x in v["people"]) or v["scene"].get("people", 0) >= .2, mani=any(c >= .5 for c in v["hands"]))


NATURA = {"outdoor", "sky", "land", "water_body", "water", "plant", "celestial_body", "night_sky", "rocks", "snow", "underwater", "mountain", "foliage", "flower", "fire"}


def contenuto(etichette: list[dict]) -> str:
    """Category of content of a group of images, from the scene labels: animals, nature, or other (objects, art, interiors, vehicles)."""
    n = lambda nomi: sum(any(e.get(k, 0) >= .3 for k in nomi) for e in etichette) / len(etichette)
    return "animali" if n({"animal"}) >= 1 / 3 else "natura" if n(NATURA) >= 1 / 2 else "altro"


def vuoto(g: np.ndarray) -> np.ndarray:
    """Frames without a recognizable scene: flat, dark, or without edges. g: (n, height, width) in gray, thumbnails."""
    g = g.astype(np.float32)
    w = g.reshape(len(g), -1)
    bordi = (np.hypot(np.diff(g, axis=2)[:, :-1], np.diff(g, axis=1)[:, :, :-1]) > S["bordo_debole"]).reshape(len(g), -1).mean(1)
    return (w.std(1) < S["sd_min"]) | (w.mean(1) < S["media_min"]) | (bordi < S["bordi_min"])


def miscela_nel_dettaglio(t: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Smallest residual, over several steps, when the fine detail of the frame is explained as a mixture of two different scenes. 9 = never."""
    d = S["dettaglio"]
    X = (w - gaussian_filter(w, (0, d["sigma"], d["sigma"]))).reshape(len(w), -1)
    X, T, out = X - X.mean(1, keepdims=True), len(t), np.full(len(t), 9.)
    for n in d["passi"]:
        if T <= 2 * n:
            continue
        A, B, M = X[:-2 * n], X[2 * n:], X[n:-n]
        BA, MA = B - A, M - A
        nb = np.maximum((BA ** 2).sum(1), 1e-6)
        al = (MA * BA).sum(1) / nb
        res = ((MA - al[:, None] * BA) ** 2).sum(1) / nb
        ncc = (A * B).sum(1) / np.maximum(np.sqrt((A ** 2).sum(1) * (B ** 2).sum(1)), 1e-6)
        ok = ((t[2 * n:] - t[:-2 * n]) < 2 * n / 29.97 + .1) & (np.sqrt(nb / X.shape[1]) > d["energia"]) & (ncc < d["ncc"]) & (al > d["peso"][0]) & (al < d["peso"][1])
        out[n:-n] = np.where(ok, np.minimum(out[n:-n], res), out[n:-n])
    return out


def esclusi(t: np.ndarray, g: np.ndarray) -> dict[str, np.ndarray]:
    """t: times; g: gray thumbnails (n, 90, 160). Returns one mask for each reason of exclusion."""
    T, X, n = len(t), g.reshape(len(g), -1).astype(np.float32), S["dissolvenza_passo"]
    x0, y0, x1, y1 = (int(round(v)) for v in finestra(160, 90))
    fin = g[:, y0:y1, x0:x1].astype(np.float32)
    piatto = vuoto(fin)
    r = np.quantile(g, .98, axis=2) < 24
    alto, basso = np.argmin(r, 1) / g.shape[1], np.argmin(r[:, ::-1], 1) / g.shape[1]
    barre = (alto > S["barre_min"]) & (basso > S["barre_min"]) & (np.abs(alto - basso) < .03)
    diss = np.zeros(T, bool)
    if T > 2 * n:
        A, B, M = X[:-2 * n], X[2 * n:], X[n:-n]
        vicini = (t[2 * n:] - t[:-2 * n]) < 2 * n / 29.97 + .1
        BA, MA = B - A, M - A
        nb = np.maximum((BA ** 2).sum(1), 1e-6)
        al = (MA * BA).sum(1) / nb
        res = ((MA - al[:, None] * BA) ** 2).sum(1) / nb
        a, b = A - A.mean(1, keepdims=True), B - B.mean(1, keepdims=True)
        ncc = (a * b).sum(1) / np.maximum(np.sqrt((a ** 2).sum(1) * (b ** 2).sum(1)), 1e-6)
        lo, hi = S["dissolvenza_peso"]
        diss[n:-n] = vicini & (np.sqrt(nb / X.shape[1]) > S["dissolvenza_diff"]) & (al > lo) & (al < hi) & (res < S["dissolvenza_residuo"]) & (ncc < S["dissolvenza_ncc"])
    fine = miscela_nel_dettaglio(t, fin) < S["dettaglio"]["residuo"]
    fine &= np.convolve(fine, np.ones(15), "same") >= S["dettaglio"]["minimo_in_15_fotogrammi"]
    return {"dissolvenza": diss | fine, "piatto o buio": piatto, "barre nere": barre}


def tratti(t: np.ndarray, m: np.ndarray, salto: float = .12) -> list[tuple[float, float]]:
    out, idx = [], np.where(m)[0]
    if len(idx) == 0:
        return out
    a = b = idx[0]
    for j in idx[1:]:
        if t[j] - t[b] > salto:
            out.append((t[a], t[b]))
            a = j
        b = j
    return [(round(float(x), 2), round(float(y), 2)) for x, y in out + [(t[a], t[b])]]


def campiona(t: np.ndarray, usabile: np.ndarray, n: int) -> np.ndarray:
    """Indices of the frames at the centers of n equal parts of the usable time."""
    u = np.where(usabile)[0]
    assert len(u) >= n
    return u[np.floor((np.arange(n) + .5) / n * len(u)).astype(int)]


def descrittori(a: np.ndarray) -> dict:
    """Elementary visual properties of an 8-bit RGB image, without any model."""
    x = a.astype(np.float32)
    y = x @ GRIGIO
    R, G, B = x[..., 0], x[..., 1], x[..., 2]
    mx, mn = x.max(2), x.min(2)
    rg, yb = R - G, (R + G) / 2 - B
    gx, gy = np.diff(y, axis=1)[:-1], np.diff(y, axis=0)[:, :-1]
    gr = np.hypot(gx, gy)
    F = np.abs(np.fft.fftshift(np.fft.fft2((y - y.mean()) * np.outer(np.hanning(y.shape[0]), np.hanning(y.shape[1]))))) ** 2
    fy, fx = np.meshgrid(np.fft.fftshift(np.fft.fftfreq(y.shape[0])), np.fft.fftshift(np.fft.fftfreq(y.shape[1])), indexing="ij")
    f = np.hypot(fx, fy)
    bande = np.geomspace(.01, .5, 13)
    p = np.array([F[(f >= u) & (f < v)].mean() if ((f >= u) & (f < v)).any() else np.nan for u, v in zip(bande[:-1], bande[1:])])
    bande, p = np.stack([bande[:-1], bande[1:]], 1)[~np.isnan(p)], p[~np.isnan(p)]
    h = y.shape[0] // 2
    return dict(luminanza=y.mean(), contrasto=y.std(), saturazione=float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean()),
                vivacita_colori=float(np.hypot(rg.std(), yb.std()) + .3 * np.hypot(rg.mean(), yb.mean())),
                quota_blu=float(((B > R + 15) & (B > G)).mean()), quota_verde=float(((G > R + 5) & (G > B + 5)).mean()),
                quota_caldi=float(((R > G + 15) & (G >= B)).mean()), densita_bordi=float((gr > 20).mean()), nitidezza=float(np.log10(F[f > .35].mean() + 1)),
                pendenza_spettro=float(np.polyfit(np.log10(np.sqrt(bande[:, 0] * bande[:, 1])), np.log10(p + 1e-9), 1)[0]),
                differenza_alto_basso=float(y[:h].mean() - y[h:].mean()))

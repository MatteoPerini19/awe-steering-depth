"""Paths, reading of the films, and functions shared by the scripts of step1.
The films are opened only for reading. Images and frames stay in locale.nosync/."""
from __future__ import annotations

import contextlib
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
PROGETTO = Path(__file__).resolve().parents[2]
STEP1 = PROGETTO / "step1"
METADATI, CONTROLLI = STEP1 / "metadati", STEP1 / "controlli"
LOCALE = PROGETTO / "locale.nosync"
CORPUS, SCARICATI, VISIVO, TEMP = LOCALE / "corpus", LOCALE / "scaricati", LOCALE / "controllo_visivo", LOCALE / "temporanei"
STIMOLI = Path(os.environ.get("FILMATI", LOCALE / "filmati"))          # the films of van Elk et al. (2019), which are not redistributed
VAN_ELK = STIMOLI / "van_elk"
VISION = LOCALE / "programmi" / "analizza_immagini"
CFG = json.loads((STEP1 / "configurazione.json").read_text(encoding="utf-8")) if (STEP1 / "configurazione.json").exists() else {}

import ripara_mp4 as R  # noqa: E402


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def intero_stabile(*parti) -> int:
    """Deterministic 63-bit integer."""
    return int.from_bytes(hashlib.sha256("\x1f".join(map(str, parti)).encode()).digest()[:8], "big") >> 1


def leggi_csv(p: Path) -> list[dict]:
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def scrivi_testo(p: Path, testo: str) -> None:
    """Writes in place."""
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "r+" if p.exists() else "w", encoding="utf-8") as f:
        f.write(testo)
        f.truncate()


def scrivi_csv(p: Path, righe: list[dict], campi: list[str] | None = None) -> None:
    import io
    campi = campi or list(righe[0])
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=campi, lineterminator="\n")
    w.writeheader()
    w.writerows([{k: ("" if r.get(k) is None else r.get(k)) for k in campi} for r in righe])
    scrivi_testo(p, b.getvalue())


def senza_nan(d):
    """NaN is not valid JSON: it becomes null."""
    if isinstance(d, dict):
        return {k: senza_nan(v) for k, v in d.items()}
    if isinstance(d, (list, tuple)):
        return [senza_nan(v) for v in d]
    return None if isinstance(d, float) and d != d else d


def scrivi_json(p: Path, d) -> None:
    scrivi_testo(p, json.dumps(senza_nan(d), ensure_ascii=False, indent=1, allow_nan=False) + "\n")


@contextlib.contextmanager
def apri(p: Path):
    """(readable file, second at which its content starts). Repairs the two damaged files in a temporary copy."""
    with R.decodable(p, sorted(VAN_ELK.glob("Awe0*.mp4"))) as s:
        if not s.ok:
            raise RuntimeError(f"{p.name}: {s.notes}")
        yield s


def dimensioni(p: Path) -> tuple[int, int]:
    i = R.probe(p)
    return i["width"], i["height"]


def matrice(h: int) -> str:
    """No film of van Elk et al. declares its color matrix: the convention of video players is followed."""
    return "bt709" if h >= 720 else "smpte170m"


def fotogrammi(p: Path, filtro: str, w: int, h: int, t0: float = 0.0, extra: list[str] | None = None, scelta: str = ""):
    """Decoded frames with their time in the original film: (time, array h×w×3). `scelta` is a select filter, applied first."""
    import tempfile
    TEMP.mkdir(parents=True, exist_ok=True)
    cmd = [R.FFMPEG, "-v", "info", "-nostdin", "-threads", "1", *(extra or []), "-i", str(p), "-an", "-sn", "-dn",
           "-vf", f"{scelta + ',' if scelta else ''}showinfo,{filtro}", "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    n = w * h * 3
    with tempfile.TemporaryFile(dir=TEMP) as err:
        pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, bufsize=n * 2)
        quadri = []
        while len(b := pr.stdout.read(n)) == n:
            quadri.append(np.frombuffer(b, np.uint8).reshape(h, w, 3))
        pr.wait()
        err.seek(0)
        tempi = [float(r.split(" pts_time:")[1].split()[0]) for r in err.read().decode(errors="replace").splitlines()
                 if "showinfo" in r and " pts_time:" in r]
    assert pr.returncode == 0 and len(tempi) == len(quadri) > 0, (p.name, pr.returncode, len(tempi), len(quadri))
    return np.array(tempi[:len(quadri)]) + t0, quadri


def vision(percorsi: list[Path]) -> list[dict]:
    r = subprocess.run([str(VISION)], input="\n".join(map(str, percorsi)), capture_output=True, text=True)
    out = [json.loads(x) for x in r.stdout.splitlines()]
    assert len(out) == len(percorsi), (len(out), len(percorsi), r.stderr[-500:])
    return out


def impronte(percorsi) -> np.ndarray:
    """Image descriptor of macOS (Vision, revision 2): one row of length 1 per image."""
    p = LOCALE / "programmi" / "impronte_immagini"
    if not p.exists():
        subprocess.run(["swiftc", "-O", str(STEP1 / "codice" / "impronte_immagini.swift"), "-o", str(p)], check=True)
    b = subprocess.run([str(p)], input="\n".join(map(str, percorsi)).encode(), capture_output=True, check=True).stdout
    v = np.frombuffer(b, "<f4").reshape(len(percorsi), -1).astype(float)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def non_indipendenti(insieme: str) -> set[str]:
    """Images of a set that are already present in another set."""
    p = CONTROLLI / "non_indipendenti.csv"
    return {r["immagine"] for r in leggi_csv(p) if r["insieme"] == insieme} if p.exists() else set()


def abbina(A, B, tolleranze: dict, uguali: tuple = (), minimo: tuple | None = None, simili: dict | None = None, altro=None):
    """Pairs each row of A with a different row of B (pandas tables): the largest possible number of pairs and, among those, the most similar.
    tolleranze: {column: largest difference}. uguali: columns that must coincide. minimo: (column, smallest difference A - B).
    simili: {column: scale} for properties that do not exclude a pair but make it less preferred. altro: matrix rows of A × rows of B with the same purpose."""
    from scipy.optimize import linear_sum_assignment
    ok, costo = np.ones((len(A), len(B)), bool), np.zeros((len(A), len(B)))
    for c, tol in tolleranze.items():
        d = np.abs(A[c].to_numpy(float)[:, None] - B[c].to_numpy(float)[None])
        ok &= d <= tol + 1e-9
        costo += d / tol
    for c, scala in (simili or {}).items():
        costo += np.abs(A[c].to_numpy(float)[:, None] - B[c].to_numpy(float)[None]) / scala
    costo += 0 if altro is None else altro
    for c in uguali:
        ok &= np.equal.outer(A[c].to_numpy(object), B[c].to_numpy(object)).astype(bool)
    if minimo:
        ok &= A[minimo[0]].to_numpy(float)[:, None] - B[minimo[0]].to_numpy(float)[None] >= minimo[1]
    i, j = linear_sum_assignment(np.where(ok, costo, 1e4))
    k = ok[i, j]
    return A.iloc[i[k]], B.iloc[j[k]]

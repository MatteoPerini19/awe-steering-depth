"""1. Sets of the emotions and audio decoded to 16 kHz mono.
Ratings: interactive map of Cowen et al. (2020, PNAS), https://www.ocf.berkeley.edu/~acowen/music.html, saved as locale.nosync/fonti/mappa_cowen.html (1,841 clips, share of listeners who marked each of 28 categories).
Audio: the files that the authors provide on request (https://goo.gl/forms/SvcNjZdkmwoojhI82), with their names, in locale.nosync/brani/ or in the folder named by the environment variable BRANI. Neither the audio nor the ratings are redistributed.
Writes locale.nosync/brani.csv (clip number, file, source, ratings, set), metadati/insiemi.csv (clip number and set), and locale.nosync/audio/<clip number>.wav.
Usage: python -B codice/01_brani.py"""
import html, os, re, subprocess, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
P = Path(__file__).resolve().parents[1]; LOC = P / "locale.nosync"; BRANI = Path(os.environ.get("BRANI", LOC / "brani")); AUD = LOC / "audio"; AUD.mkdir(parents=True, exist_ok=True); SEME = 20261228; N = 100
C = ["Amusing", "Angry", "Annoying", "Anxious, tense", "Awe-inspiring, amazing", "Beautiful", "Bittersweet", "Calm, relaxing, serene", "Compassionate, sympathetic", "Dreamy", "Eerie, mysterious", "Energizing, pump-up", "Entrancing", "Erotic, desirous", "Euphoric, ecstatic", "Exciting", "Goose bumps", "Indignant, defiant", "Joyful, cheerful", "Nauseating, revolting", "Painful", "Proud, strong", "Romantic, loving", "Sad, depressing", "Scary, fearful", "Tender, longing", "Transcendent, mystical", "Triumphant, heroic"]
D = ["Arousal", "Attention", "Certainty", "Commitment", "Dominance", "Enjoyment", "Identity", "Obstruction", "Safety", "Valence", "Familiarity"]
EMO = dict(awe="Awe-inspiring, amazing", gioia="Joyful, cheerful", calma="Calm, relaxing, serene", paura="Scary, fearful")
s = (LOC / "fonti/mappa_cowen.html").read_text(encoding="latin1"); R = {}
for f, i, t, d in re.findall(r'playx\(&quot;(.*?)&quot;, ?&quot;(\d+)&quot;, ?&quot;(.*?)&quot;, ?\[([^\]]*)\]', s, re.S):
    if int(i) in R: break                                                   # the first section of the page has the ratings of all listeners; the following ones repeat it
    r = dict(file=html.unescape(f), **{c: 0. for c in C})
    for p, c in re.findall(r"(\d+)% (.*?)(?=, \d+%|$)", html.unescape(t)): assert c in C, c; r[c] = int(p) / 100
    R[int(i)] = r | dict(zip(D, map(float, d.split(","))))
x = pd.DataFrame(R).T.infer_objects(); x.index.name = "brano"; x[C + D] = x[C + D].astype(float); assert len(x) == 1841 and x.file.is_unique
x.insert(1, "fonte", x.file.str.replace(r"(_\d+|&\d+)?(\.m4a)?\.mp3$", "", regex=True))
# sets: the 100 most representative clips; for the other emotions only among those with awe <= .10; ties broken at random with a fixed seed
caso = pd.Series(np.random.default_rng(SEME).permutation(len(x)), index=x.index); x["gruppo"] = ""
for n, c in EMO.items():
    q = x if n == "awe" else x[x[EMO["awe"]] <= .10]
    g = q.assign(caso=caso).sort_values([c, "caso"], ascending=[False, True]).head(N); assert (x.loc[g.index, "gruppo"] == "").all(), n; x.loc[g.index, "gruppo"] = n
a = {f: (BRANI / f).read_bytes() for f in x.file}
def decodifica(i):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"], input=a[x.file[i]], capture_output=True); y = np.frombuffer(r.stdout, "<i2")
    with wave.open(str(AUD / f"{i:04d}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(y.tobytes())
    z = y / 32768; return len(y) / 16000, float(20 * np.log10(np.sqrt((z**2).mean()) + 1e-9)), float(np.abs(z).max()), r.stderr.decode()[:80]
with ThreadPoolExecutor(6) as e: q = list(e.map(decodifica, x.index))
x["secondi"], x["dbfs"], x["picco"] = ([v[k] for v in q] for k in range(3)); print("messaggi di ffmpeg:", {v[3] for v in q} - {""})
x.to_csv(LOC / "brani.csv"); x[["gruppo"]].to_csv(P / "metadati/insiemi.csv")
print(x.secondi.describe().round(2).to_dict(), "| oltre 6 s:", int((x.secondi > 6).sum()), "| livello", x.dbfs.describe().round(1).to_dict(), "| muti:", int((x.dbfs < -60).sum()))
print(x.groupby("gruppo").agg(n=("file", "size"), fonti=("fonte", "nunique"), secondi=("secondi", "mean"), dbfs=("dbfs", "mean"), **{k: (c, "mean") for k, c in EMO.items()}, valenza=("Valence", "mean"), arousal=("Arousal", "mean")).round(2).to_string())
print({n: [round(x[x.gruppo == n][c].min(), 2), round(x[x.gruppo == n][c].mean(), 2)] for n, c in EMO.items()})


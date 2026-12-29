"""6b. Writes the configuration used by the tests and by the replies: the level chosen on the development situations by 06_compito_awe.py, strength 0.25. It does not overwrite.
Usage: python -B 06b_configurazione.py"""
import json
from pathlib import Path
import pandas as pd
P2 = Path(__file__).resolve().parents[1]; P = P2.parent; F = P2 / "controlli/configurazione.json"; assert not F.exists(), "esiste già"
s = json.load(open(P2 / "controlli/D_sviluppo.json"))["cella scelta"]; assert s, "nessuna cella ammessa"
L, DOSE = s["livello"], .25; t = pd.read_csv(P2 / "controlli/sviluppo_celle.csv"); r = t[(t.livello == L) & (t.dose == DOSE)].iloc[0]
norma = json.load(open(P / "locale.nosync/attivazioni/prove/scala_tutte.json"))["norma"]
c = dict(modello="Qwen/Qwen3-VL-4B-Instruct ebb281ec70b05090aa6165b016eac8ec08e71b17", livello=L, cella_di_sviluppo=s, dose=DOSE, dose_ammessa_sul_testo=bool(r.ammessa),
         posizioni="ultima del prompt e ogni token generato", lettura="media dei token visivi con norma entro 3 mediane", norma=norma, norma_residuo=norma[str(L)], vettori_180=["testo", "awe", "positiva", "perm_(i mod 40)"], vettori_60=["vanelk", "altre3"],
         messaggi=dict(pilot="split final_evaluation, 60", replica="120"), campionamento=dict(temperature=.7, top_p=.8, top_k=20, max_token=260), seme=20261228)
json.dump(c, open(F, "w"), indent=1, ensure_ascii=False); print(json.dumps(c, indent=1, ensure_ascii=False))

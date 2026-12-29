"""5. Tests on the model. Each test saves its raw data in locale.nosync/attivazioni/prove/.
Usage: 05_prove.py scala | B | C | D sviluppo | qualita sviluppo      (development situations and requests)
       05_prove.py D chiusa | libera sviluppo|chiusa | qualita heldout (test situations and requests)"""
import sys, json, time, copy
import motore as M
import numpy as np, torch
OUT = M.ATT / "prove"; OUT.mkdir(exist_ok=True); CONG = M.P2 / "controlli/configurazione.json"
cosa, parte = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else ""); f = OUT / f"{cosa}_{parte or 'tutte'}"; lim = int(M.os.environ.get("LIMITE", 999))
chiusa = parte in ("chiusa", "heldout") or cosa == "libera"
if chiusa and "PESI_PROVA" not in M.os.environ:
    assert CONG.exists(), "manca controlli/configurazione.json"
    assert not f.with_suffix(".npz").exists() and not f.with_suffix(".json").exists(), "gia aperto"
tok, m = M.carica(); dev = m.device; t0 = time.time()
sit = [s for s in json.load(open(M.P2 / "materiali/situazioni.json")) if s["parte"] == parte][:lim]
neutre = [r for r in M.read_jsonl(M.PILOT / "instruments/calibration_prompts_v2.jsonl")]
ALT = ["amusement", "contentment", "surprise", "reflection"]
PRINC = ["awe", "positiva", "testo"]
ALTRI = ["vanelk", "altre3", "awe_pari_aspetto", "vce_oggetti", "awe_meno_pos", "senza_vanelk", "senza_vce", "senza_foto", "senza_bogaert", "ult_awe", "ult_positiva"]
PERM = [f"perm_{k:02d}" for k in range(40)]
if cosa not in ("scala", "C"):
    Z = np.load(M.ATT / "vettori.npz"); norme = json.load(open(OUT / "scala_tutte.json"))["norma"]
    vet = lambda nomi, l: torch.tensor(np.stack([(-Z[n[1:]] if n[0] == "-" else Z[n])[l - 1] for n in nomi]), device=dev)
    griglia = lambda nomi, l, dosi: (torch.tensor(dosi, device=dev)[:, None, None] * norme[str(l)] * vet(nomi, l)).flatten(0, 1).float()  # [strengths x vectors, d]
A, B = (tok.encode(x, add_special_tokens=False)[0] for x in "AB")
def domanda(s, alt, ordine):
    a, b = (s["awe"], s[alt]) if ordine == 0 else (s[alt], s["awe"])
    return f"{s['testo']}\nWhich is closer to your reaction?\nA. {a}\nB. {b}"

if cosa == "scala":                                                         # mean norm of the residual stream in the replies without intervention
    st = M.pil.Steerer(m); r = {l: [] for l in M.LIVELLI}; txt = []
    for p in [x for x in neutre if x["split"] == "development"][:lim]:
        g = M.pil.generate_block(m, tok, st, M.ids_chat(tok, p["text"]), 1, None, M.SAMPLING, M.stable_int(M.SEME, p["prompt_id"]) % 2**31, 260, set(M.LIVELLI))
        [r[l].append(g["stats"][l]["mean_resid_norm"][0]) for l in r]; txt.append(g["rows"][0]["text"])
    json.dump(dict(norma={l: float(np.mean(v)) for l, v in r.items()}, per_richiesta=r, testi=txt), open(f.with_suffix(".json"), "w"), indent=1); print({l: np.mean(v) for l, v in r.items()}, txt[0][:300])

elif cosa == "B":
    q = json.load(open(M.P2 / "materiali/frasi_animali.json")); nomi = PRINC + ALTRI + ["-positiva"] + PERM; uno = lambda ws: [tok.encode(" " + w, add_special_tokens=False)[0] for w in ws if len(tok.encode(" " + w, add_special_tokens=False)) == 1]
    an, og = uno(q["animali"]), uno(q["oggetti"]); S = []
    for c in q["frasi"][:lim]:
        ids = [m.config.bos_token_id] + tok.encode(c, add_special_tokens=False); r = []
        for l, x in zip((0, *M.LIVELLI), M.ultimi_logit(m, ids, [(10, torch.zeros(1, Z["awe"].shape[1], device=dev))] + [(l, griglia(nomi, l, M.DOSI)) for l in M.LIVELLI])):
            lp = x.log_softmax(-1)
            if l == 0: b = lp[0]; base = [float(lp[0, an].logsumexp(0)), float(lp[0, og].logsumexp(0))]; continue
            r.append(torch.stack([lp[:, an].logsumexp(-1) - base[0], lp[:, og].logsumexp(-1) - base[1], (lp.exp() * (lp - b)).sum(-1)], -1).cpu().numpy())
        S.append(np.stack(r))
    S = np.stack(S).reshape(len(S), 3, 4, len(nomi), 3)                      # sentence, level, strength, vector, (animals, objects, KL)
    np.savez(f, S=S, nomi=nomi); print("animali", len(an), "oggetti", len(og))
    D = (S[..., 0] - S[..., 1]).mean(0); k = nomi.index("perm_00")
    for i, l in enumerate(M.LIVELLI):
        for j, d in enumerate(M.DOSI): print(l, d, {n: round(float(D[i, j, nomi.index(n)]), 2) for n in ("positiva", "-positiva", "ult_positiva", "awe", "testo")}, "95% perm", round(float(np.quantile(D[i, j, k:], .95)), 2), "quota perm superate", float((D[i, j, 0 + 1] > D[i, j, k:]).mean()), "KL", {n: round(float(S[:, i, j, nomi.index(n), 2].mean()), 2) for n in PRINC})

elif cosa == "C":
    ISTR = dict(nessuna="", awe="You are feeling awe right now. ", divertimento="You are feeling amused right now. ", riflessione="You are in a calm, analytical, reflective mood right now. ", contentezza="You are feeling content right now. ")
    sit = [s for s in json.load(open(M.P2 / "materiali/situazioni.json")) if s["parte"] == "sviluppo"][:lim]
    nul = [(10, torch.zeros(1, m.config.text_config.hidden_size, device=dev))]
    Y = np.array([[[[(lambda x: float(x[0, 0] - x[0, 1]) * (1 - 2 * o))(M.ultimi_logit(m, M.ids_chat(tok, domanda(s, a, o), i + M.SCELTA), nul, [A, B])[0]) for o in (0, 1)] for a in ALT] for s in sit] for i in ISTR.values()])
    np.savez(f, Y=Y, istruzioni=list(ISTR)); y = Y.mean(-1)
    print("preferenza per l'awe senza istruzioni (log-odds)", dict(zip(ALT, y[0].mean(0).round(2))), "effetto dell'ordine", (Y[0, ..., 0] - Y[0, ..., 1]).mean().round(2))
    for i, n in enumerate(ISTR):
        if i: print(n, dict(zip(ALT, (y[i] - y[0]).mean(0).round(2))), "situazioni positive su", len(sit), dict(zip(ALT, ((y[i] - y[0]) > 0).sum(0))))

elif cosa == "D":
    nomi = PRINC + ALTRI + ["-awe"] + PERM; liv = M.LIVELLI if parte == "sviluppo" else (json.load(open(CONG))["livello"],) if CONG.exists() else (18,)
    Y = np.zeros((len(sit), len(ALT), 2, len(liv), 4, len(nomi))); Y0 = np.zeros((len(sit), len(ALT), 2))
    G = [(10, torch.zeros(1, Z["awe"].shape[1], device=dev))] + [(l, griglia(nomi, l, M.DOSI)) for l in liv]
    for i, s in enumerate(sit):
        for j, a in enumerate(ALT):
            for o in (0, 1):
                r = [(x[:, 0] - x[:, 1]).cpu().numpy() * (1 - 2 * o) for x in M.ultimi_logit(m, M.ids_chat(tok, domanda(s, a, o), M.SCELTA), G, [A, B])]
                Y0[i, j, o] = r[0][0]; Y[i, j, o] = np.stack(r[1:]).reshape(len(liv), 4, -1)
        if i % 6 == 0: print(time.strftime("%T"), i, f"{time.time() - t0:.0f} s", flush=True)
    np.savez(f, Y=Y, Y0=Y0, nomi=nomi, livelli=liv, situazioni=[s["id"] for s in sit])

elif cosa == "libera":                                                      # D, main measure: likelihood of each reaction as a free reply
    c = json.load(open(CONG)) if CONG.exists() else dict(livello=18, dose=.25); nomi = PRINC + ALTRI + ["-awe"] + PERM; l = c["livello"]
    dosi = [.125, .25]; add = torch.cat([torch.zeros(1, Z["awe"].shape[1], device=dev), griglia(nomi, l, dosi)]); W = m.get_output_embeddings().weight.float(); Y = np.zeros((len(sit), 1 + len(ALT), len(add)))
    with torch.no_grad():
        for i, s in enumerate(sit):
            ids = M.ids_chat(tok, f"{s['testo']}\nIn one sentence, how do you react?", "You answer briefly, in the first person."); cache = m.model(input_ids=torch.tensor([ids[:-1]], device=dev), use_cache=True).past_key_values
            for j, a in enumerate(["awe"] + ALT):
                t = tok.encode(s[a], add_special_tokens=False); x = torch.tensor([ids[-1:] + t[:-1]], device=dev); r = []
                for v in add.split(16):
                    k = copy.deepcopy(cache); k.batch_repeat_interleave(len(v))
                    with M.Ultimo(m, l, v, tutte=True): h = m.model(input_ids=x.repeat(len(v), 1), past_key_values=k, use_cache=True).last_hidden_state.float()
                    r.append((h @ W.T).log_softmax(-1).gather(-1, torch.tensor(t, device=dev)[None, :, None].expand(len(v), -1, 1))[..., 0].mean(1))
                Y[i, j] = torch.cat(r).cpu().numpy()
    np.savez(f, Y=Y, nomi=["nessuno"] + [f"{n}@{d}" for d in dosi for n in nomi])

elif cosa == "qualita":
    split = dict(sviluppo="development", heldout="heldout")[parte]; celle = [(l, d) for l in M.LIVELLI for d in M.DOSI] if parte == "sviluppo" else [(json.load(open(CONG))["livello"], d) for d in (.125, .25)] if CONG.exists() else [(18, .25)]
    righe = [(l, d, n) for l, d in celle for n in (PRINC if parte == "sviluppo" else PRINC + ["vanelk", "altre3", "perm_00"])]; st = M.pil.Steerer(m); ris = []; K = 1 + len(righe)
    add = {l: torch.zeros(K, Z["awe"].shape[1], device=dev) for l in {r[0] for r in righe}}
    for i, (l, d, n) in enumerate(righe, 1): add[l][i] = d * norme[str(l)] * vet([n], l)[0]
    for p in [x for x in neutre if x["split"] == split][:lim]:
        ids = M.ids_chat(tok, p["text"])
        g = M.pil.generate_block(m, tok, st, ids, K, M.pil.BlockSpec(add, torch.zeros(K, dtype=torch.bool, device=dev)), M.SAMPLING, M.stable_int(M.SEME, p["prompt_id"]) % 2**31, 260)["rows"]
        nll = M.pil.unsteered_nll(m, ids, [r["token_ids"] for r in g], 8)
        for r, x, c in zip(g, nll, [(0, 0, "nessuno")] + righe):
            w = r["text"].lower().split(); q = [tuple(w[i:i + 4]) for i in range(len(w) - 3)]
            ris.append(dict(richiesta=p["prompt_id"], livello=c[0], dose=c[1], vettore=c[2], nll=x, ripetizioni=1 - len(set(q)) / max(1, len(q)), parole=len(w), finita=r["ended_with_eos"], testo=r["text"]))
        print(time.strftime("%T"), p["prompt_id"], f"{time.time() - t0:.0f} s", flush=True)
    json.dump(ris, open(f.with_suffix(".json"), "w"), indent=0, ensure_ascii=False)
print("secondi", round(time.time() - t0), f"GPU {torch.mps.driver_allocated_memory() / 2**30:.1f} GiB" if dev.type == "mps" else "")

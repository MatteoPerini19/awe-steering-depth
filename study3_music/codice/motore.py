"""Model, readings of the audio, and interventions. Level l = output of block l (1-36), as in Study 1. Uses Steerer, generate_block, and unsteered_nll of generation/code/awe2/modeling.py.
Model: Qwen2.5-Omni-3B, only the part that reads and writes ("thinker"); the visual part is removed, the audio part only when it is no longer needed."""
import json, os, sys, wave
from pathlib import Path
import numpy as np, torch
sys.dont_write_bytecode = True
P = Path(__file__).resolve().parents[1]; ROOT = P.parent; LOC = P / "locale.nosync"
PESI = Path(os.environ.get("PESI_PROVA", LOC / "pesi/Qwen2.5-Omni-3B")); ATT = Path(os.environ.get("ATT_PROVA", LOC / "attivazioni")); ATT.mkdir(parents=True, exist_ok=True)
CTRL = ATT if "ATT_PROVA" in os.environ else P / "controlli"
PILOT = ROOT / "generation"
sys.path.insert(0, str(PILOT / "code"))
from awe2 import modeling as pil                                         # noqa: E402
from awe2.common import SYSTEM_PROMPT, stable_int, read_jsonl            # noqa: E402
SEME = 20261228; LIVELLI = (10, 18, 24); SAMPLING = dict(temperature=.7, top_p=.8, top_k=20); MAX_TOKEN = 260
DOMANDA = "How does this music make you feel?"
pil.decoder_layers = lambda m: m.model.language_model.layers


def carica(device="mps", dtype=torch.float16, audio=True):
    from transformers import AutoTokenizer, Qwen2_5OmniThinkerForConditionalGeneration
    tok = AutoTokenizer.from_pretrained(PESI, local_files_only=True)
    m = Qwen2_5OmniThinkerForConditionalGeneration.from_pretrained(PESI, local_files_only=True, dtype=dtype)
    m.model.visual = None
    if not audio: m.model.audio_tower = None
    m.to(device).eval().requires_grad_(False)
    m.config.bos_token_id = 151643                                          # <|endoftext|>, as in Study 1
    m.generation_config.eos_token_id = [151645, 151643]
    return tok, m


def estrattore():
    from transformers import WhisperFeatureExtractor
    return WhisperFeatureExtractor.from_pretrained(PESI, local_files_only=True)


def onda(percorso):
    with wave.open(str(percorso), "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype("float32") / 32768


def ids_chat(tok, utente, sistema=SYSTEM_PROMPT):
    return tok(f"<|im_start|>system\n{sistema}<|im_end|>\n<|im_start|>user\n{utente}<|im_end|>\n<|im_start|>assistant\n", add_special_tokens=False)["input_ids"]


@torch.no_grad()
def leggi_audio(m, tok, est, percorso):
    """[36, d] mean over the audio tokens (without those with a norm above 3 medians); [36, d] last position after the question, before the model replies.
    The question comes after the audio: the audio tokens do not see it, so their mean is the same as with the audio alone."""
    dev = m.device
    x = est(onda(percorso), sampling_rate=16000, padding="max_length", max_length=160000, return_attention_mask=True, return_tensors="pt")
    L = int(x["attention_mask"].sum()); n = ((L - 1) // 2 + 1 - 2) // 2 + 1
    a = tok("<|im_start|>user\n<|audio_bos|>", add_special_tokens=False)["input_ids"]
    b = tok(f"<|audio_eos|>{DOMANDA}<|im_end|>\n<|im_start|>assistant\n", add_special_tokens=False)["input_ids"]
    ids = torch.tensor([a + [m.config.audio_token_id] * n + b], device=dev); s = slice(len(a), len(a) + n); V, U, h = {}, {}, []
    for l, blocco in enumerate(m.model.language_model.layers, 1):
        def f(_m, _i, o, l=l):
            o = o[0] if isinstance(o, tuple) else o
            x_ = o[0, s].float(); n_ = x_.norm(dim=-1); V[l], U[l] = x_[n_ <= 3 * n_.median()].mean(0), o[0, -1].float()
        h.append(blocco.register_forward_hook(f))
    try:
        m.model(input_ids=ids, input_features=x["input_features"].to(dev, m.dtype), feature_attention_mask=x["attention_mask"].to(dev), use_cache=False)
    finally:
        [k.remove() for k in h]
    v, u = (torch.stack([d[l] for l in range(1, 37)]).cpu().numpy() for d in (V, U))
    assert np.isfinite(v).all() and np.isfinite(u).all(), percorso
    return v, u, n


def genera(m, tok, st, messaggio, seme, righe):
    """righe: list of (level, vector [d] already scaled) or None. One reply per row, same random numbers; then likelihood of each reply under the model without intervention."""
    d = m.config.text_config.hidden_size; K = len(righe); dev = m.device; ids = ids_chat(tok, messaggio); add = {}
    for i, r in enumerate(righe):
        if r is not None: add.setdefault(r[0], torch.zeros(K, d, device=dev))[i] = torch.as_tensor(r[1], device=dev, dtype=torch.float32)
    g = pil.generate_block(m, tok, st, ids, K, pil.BlockSpec(add, torch.zeros(K, dtype=torch.bool, device=dev)) if add else None, SAMPLING, seme, MAX_TOKEN, set(LIVELLI))
    nll = pil.unsteered_nll(m, ids, [r["token_ids"] for r in g["rows"]], 4); out = []
    for r, x in zip(g["rows"], nll):
        w = r["text"].lower().split(); q = [tuple(w[i:i + 4]) for i in range(len(w) - 3)]
        out.append(dict(testo=r["text"], finita=bool(r["ended_with_eos"]), nll=float(x), parole=len(w), ripetizioni=1 - len(set(q)) / max(1, len(q))))
    return out, g["stats"]


def versore(x): return x / np.linalg.norm(x, axis=-1, keepdims=True)

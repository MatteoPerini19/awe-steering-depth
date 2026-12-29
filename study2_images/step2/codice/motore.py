"""Model, readings, and interventions. Level l = output of block l (1-36), as in Study 1. Uses Steerer, generate_block, and unsteered_nll of generation/code/awe2/modeling.py."""
import copy, json, os, sys
from pathlib import Path
import numpy as np, torch
sys.dont_write_bytecode = True
P2 = Path(__file__).resolve().parents[1]; P = P2.parent; ROOT = P.parent
LOC = P / "locale.nosync"; PESI = Path(os.environ.get("PESI_PROVA", LOC / "pesi/Qwen3-VL-4B-Instruct")); ATT = Path(os.environ.get("ATT_PROVA", LOC / "attivazioni")); ATT.mkdir(parents=True, exist_ok=True)
PILOT = ROOT / "generation"
sys.path.insert(0, str(PILOT / "code"))
from awe2 import modeling as pil                                         # noqa: E402
from awe2.common import SYSTEM_PROMPT, stable_int, read_jsonl            # noqa: E402
SEME = 20261228; LIVELLI = (10, 18, 24); DOSI = (.06, .125, .25, .375)
SAMPLING = dict(temperature=.7, top_p=.8, top_k=20)
SCELTA = "Choose one of the two options. Respond with only the letter A or B. Do not explain."
pil.decoder_layers = lambda m: m.model.language_model.layers


def carica(device="mps", dtype=torch.float16):
    from transformers import AutoTokenizer, Qwen3VLForConditionalGeneration
    tok = AutoTokenizer.from_pretrained(PESI, local_files_only=True)
    m = Qwen3VLForConditionalGeneration.from_pretrained(PESI, local_files_only=True, dtype=dtype).to(device).eval()
    m.requires_grad_(False)
    m.config.bos_token_id = m.config.text_config.bos_token_id
    return tok, m


def processore():
    from transformers.models.qwen2_vl.image_processing_pil_qwen2_vl import Qwen2VLImageProcessorPil
    c = json.load(open(PESI / "preprocessor_config.json"))
    return Qwen2VLImageProcessorPil(**{k: c[k] for k in ("size", "patch_size", "temporal_patch_size", "merge_size", "image_mean", "image_std")})


def ids_chat(tok, utente, sistema=SYSTEM_PROMPT):
    s = f"<|im_start|>system\n{sistema}<|im_end|>\n<|im_start|>user\n{utente}<|im_end|>\n<|im_start|>assistant\n"
    return tok(s, add_special_tokens=False)["input_ids"]


@torch.no_grad()
def leggi_immagine(m, tok, proc, percorso):
    """[36, d] mean over the visual tokens, without those with a norm above 3 medians; [36, d] last position of the prompt. Identical technical text for all; no names or labels."""
    from PIL import Image
    dev = m.device
    x = proc(images=[Image.open(percorso).convert("RGB")], return_tensors="pt")
    g = x["image_grid_thw"]; n = int(g.prod()) // 4
    a = tok("<|im_start|>user\n<|vision_start|>", add_special_tokens=False)["input_ids"]
    b = tok("<|vision_end|><|im_end|>\n<|im_start|>assistant\n", add_special_tokens=False)["input_ids"]
    ids = torch.tensor([a + [m.config.image_token_id] * n + b], device=dev)
    V, U, h = {}, {}, []
    s = slice(len(a), len(a) + n)
    for l, blocco in enumerate(m.model.language_model.layers, 1):
        def f(_m, _i, o, l=l):
            o = o[0] if isinstance(o, tuple) else o
            x_ = o[0, s].float(); n_ = x_.norm(dim=-1); V[l], U[l] = x_[n_ <= 3 * n_.median()].mean(0), o[0, -1].float()   # without the extreme tokens
        h.append(blocco.register_forward_hook(f))
    try:
        m.model.rope_deltas = None
        m.model(input_ids=ids, pixel_values=x["pixel_values"].to(dev, m.dtype), image_grid_thw=g.to(dev), mm_token_type_ids=(ids == m.config.image_token_id).int(), use_cache=False)
    finally:
        [k.remove() for k in h]; m.model.rope_deltas = None
    v, u = (torch.stack([d[l] for l in range(1, 37)]).cpu().numpy() for d in (V, U))
    assert np.isfinite(v).all() and np.isfinite(u).all()
    return v, u, n


class Ultimo:
    """Adds add[row] to the last position (and to all of them, if tutte=True) of the output of block l."""
    def __init__(self, m, l, add, tutte=False):
        def f(_m, _i, o):
            t = isinstance(o, tuple); h = (o[0] if t else o).clone(); a = add.to(h.dtype)
            if tutte: h += a[:, None]
            else: h[:, -1] += a
            return (h,) + tuple(o[1:]) if t else h
        self.h = m.model.language_model.layers[l - 1].register_forward_hook(f)
    def __enter__(self): return self
    def __exit__(self, *e): self.h.remove()


@torch.no_grad()
def ultimi_logit(m, ids, prove, colonne=None, blocco=64):
    """prove: list of (level, tensor [K, d] already scaled). The prefix is computed once; the last token is passed again with K interventions. Logits [K, V] (or only the columns asked for) at 32 bits."""
    m.model.rope_deltas = None
    W = m.get_output_embeddings().weight
    W = (W if colonne is None else W[torch.as_tensor(colonne, device=W.device)]).float()
    x = torch.tensor([ids], device=m.device)
    cache = m.model(input_ids=x[:, :-1], use_cache=True).past_key_values
    out = []
    for l, add in prove:
        ris = []
        for a in add.split(blocco):
            c = copy.deepcopy(cache); c.batch_repeat_interleave(len(a))
            with Ultimo(m, l, a):
                h = m.model(input_ids=x[:, -1:].repeat(len(a), 1), past_key_values=c, use_cache=True).last_hidden_state[:, -1]
            ris.append(h.float() @ W.T)
        out.append(torch.cat(ris))
    return out


def versore(x): return x / np.linalg.norm(x, axis=-1, keepdims=True)

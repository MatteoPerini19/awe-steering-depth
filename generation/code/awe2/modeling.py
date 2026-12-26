"""Model loading, residual-stream capture, additive steering, and coupled sampling.

Conventions
-----------
* "Layer l" (1..L) is the residual stream at the OUTPUT of decoder block l-1, i.e. `hidden_states[l]`
  as returned by transformers. Directions are extracted at that site and added back at the same
  site, by a forward hook on block l-1.
* Steering is additive: h' = h + alpha * v, with v a unit vector. Each row of a batch carries its own
  (possibly zero) vector, so all conditions for one prompt are generated together from identical
  prompt tokens with no padding.
* Position modes: "gen" adds the vector at the final prompt position (which predicts the first reply
  token) and at every generated position; "all" adds it at every position including the prompt.
* Sampling uses one uniform random number per generation step, shared by all rows of a prompt block
  (inverse-CDF over the token-id ordering after temperature / top-k / top-p filtering). Rows whose
  next-token distributions are identical therefore receive identical tokens, and a zero-strength row
  reproduces the unsteered reply exactly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

import torch

from .common import MODELS, SYSTEM_PROMPT


def pick_device() -> str:
    return "mps" if torch.backends.mps.is_available() else "cpu"


def load_model(model_key: str, device: Optional[str] = None, dtype: torch.dtype = torch.float16):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    cfg = MODELS[model_key]
    path = str(cfg["path"])
    device = device or pick_device()
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True, dtype=dtype)
    model.to(device).eval()
    for p in model.parameters():
        p.requires_grad_(False)
    return tok, model


def decoder_layers(model) -> torch.nn.ModuleList:
    return model.model.layers


def bos_id(model, tok) -> int:
    b = model.config.bos_token_id
    if b is None:
        b = tok.bos_token_id
    if b is None:
        raise RuntimeError("model has no BOS token id")
    return int(b)


def eos_ids(model) -> list[int]:
    e = model.generation_config.eos_token_id
    if e is None:
        e = model.config.eos_token_id
    return [int(x) for x in (e if isinstance(e, (list, tuple)) else [e])]


def render_chat(tok, model_key: str, user_text: str, system_text: str = SYSTEM_PROMPT) -> str:
    """Render one user turn with the checkpoint's own chat template, thinking disabled."""
    cfg = MODELS[model_key]
    msgs = [{"role": "system", "content": system_text}, {"role": "user", "content": user_text}]
    s = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **cfg["chat_kwargs"])
    if cfg.get("fixed_date_line"):
        s, n = re.subn(r"Today Date: [^\n]*", cfg["fixed_date_line"], s)
        if n != 1:
            raise RuntimeError("expected exactly one date line in the rendered chat template")
    return s


def encode_prompt(tok, rendered: str) -> list[int]:
    return tok(rendered, add_special_tokens=False)["input_ids"]


# --------------------------------------------------------------------------------------------------
# Narrative activations
# --------------------------------------------------------------------------------------------------


@torch.no_grad()
def narrative_activations(model, tok, text: str, opening: str) -> dict[str, Any]:
    """Residual-stream activations for one narrative, pooled three ways at every layer.

    The narrative is presented as plain text after a single BOS token, with no instruction, label,
    or chat wrapper. The BOS position is excluded from every pool.

    Returns float32 arrays of shape [L+1, d]:
      whole: mean over all narrative tokens
      post:  mean over narrative tokens that start at or after the end of the shared opening sentence
      last:  the final narrative token
    """
    if not text.startswith(opening):
        raise ValueError("narrative does not start with its shared opening sentence")
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    ids = enc["input_ids"]
    offsets = enc["offset_mapping"]
    cut = len(opening)
    post_mask = [start >= cut for (start, _end) in offsets]
    n_post = sum(post_mask)
    if n_post == 0 or n_post == len(ids):
        raise ValueError("opening sentence boundary did not split the narrative")
    device = next(model.parameters()).device
    input_ids = torch.tensor([[bos_id(model, tok)] + ids], device=device)
    out = model(input_ids, output_hidden_states=True)
    hs = torch.stack([h[0, 1:, :].float() for h in out.hidden_states])  # [L+1, T, d]
    if not torch.isfinite(hs).all():
        raise FloatingPointError("non-finite activation")
    pm = torch.tensor(post_mask, device=device)
    return {
        "whole": hs.mean(dim=1).cpu().numpy(),
        "post": hs[:, pm, :].mean(dim=1).cpu().numpy(),
        "last": hs[:, -1, :].cpu().numpy(),
        "n_tokens": len(ids),
        "n_post_tokens": n_post,
    }


# --------------------------------------------------------------------------------------------------
# Steering
# --------------------------------------------------------------------------------------------------


@dataclass
class BlockSpec:
    """Per-row additive vectors for one prompt block.

    add[layer] is a [B, d] tensor (already multiplied by alpha; zeros for unsteered rows).
    all_positions is a [B] bool tensor: True = also steer every prompt position.
    probe[layer] is an optional unit vector [d]; the hook records each row's mean projection on it
    (before the addition) over the positions that count as reply positions.
    """

    add: dict[int, torch.Tensor]
    all_positions: torch.Tensor
    probe: dict[int, torch.Tensor] = field(default_factory=dict)


class Steerer:
    """Forward hooks on decoder blocks that add per-row vectors and record what was realized."""

    def __init__(self, model):
        self.model = model
        self.layers = decoder_layers(model)
        self.n_layers = len(self.layers)
        self.spec: Optional[BlockSpec] = None
        self.prompt_pass = True
        self.active_rows: Optional[torch.Tensor] = None  # [B] bool, rows still generating
        self._handles = []
        self.stats: dict[int, dict[str, torch.Tensor]] = {}
        self.record_layers: set[int] = set()
        for l in range(1, self.n_layers + 1):
            self._handles.append(self.layers[l - 1].register_forward_hook(self._make_hook(l)))

    def close(self) -> None:
        for h in self._handles:
            h.remove()
        self._handles = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def begin_block(self, spec: Optional[BlockSpec], record_layers: Optional[set[int]] = None) -> None:
        self.spec = spec
        self.prompt_pass = True
        self.active_rows = None
        self.stats = {}
        self.record_layers = set(record_layers or [])
        if spec is not None:
            self.record_layers |= set(spec.add.keys()) | set(spec.probe.keys())

    def _make_hook(self, layer: int):
        def hook(_module, _inputs, output):
            spec = self.spec
            if layer not in self.record_layers and (spec is None or layer not in spec.add):
                return None
            is_tuple = isinstance(output, tuple)
            hs = output[0] if is_tuple else output
            last = hs[:, -1, :]
            # --- record pre-addition statistics at the reply position of this pass ---
            st = self.stats.setdefault(layer, {})
            lastf = last.float()
            norm = lastf.norm(dim=-1)
            w = torch.ones_like(norm) if self.active_rows is None else self.active_rows.float()
            st["norm_sum"] = st.get("norm_sum", torch.zeros_like(norm)) + norm * w
            st["count"] = st.get("count", torch.zeros_like(norm)) + w
            if spec is not None and layer in spec.probe:
                proj = lastf @ spec.probe[layer].float()
                st["proj_sum"] = st.get("proj_sum", torch.zeros_like(norm)) + proj * w
            if spec is None or layer not in spec.add:
                return None
            add = spec.add[layer].to(hs.dtype)  # [B, d]
            new = hs.clone()
            if self.prompt_pass and hs.shape[1] > 1:
                allpos = spec.all_positions.to(hs.dtype)[:, None, None]
                new[:, :-1, :] = new[:, :-1, :] + add[:, None, :] * allpos
            new[:, -1, :] = new[:, -1, :] + add
            st["add_norm"] = add.float().norm(dim=-1)
            if is_tuple:
                return (new,) + tuple(output[1:])
            return new

        return hook

    def block_stats(self) -> dict[int, dict[str, list[float]]]:
        out = {}
        for layer, st in self.stats.items():
            cnt = st["count"].clamp(min=1)
            d = {"mean_resid_norm": (st["norm_sum"] / cnt).cpu().tolist()}
            if "proj_sum" in st:
                d["mean_probe_projection"] = (st["proj_sum"] / cnt).cpu().tolist()
            if "add_norm" in st:
                d["add_norm"] = st["add_norm"].cpu().tolist()
            out[layer] = d
        return out


def filtered_probs(logits: torch.Tensor, temperature: float, top_k: int, top_p: float) -> torch.Tensor:
    """Temperature, top-k, then nucleus filtering; returns normalized probabilities [B, V]."""
    logits = logits.float() / temperature
    if top_k and top_k > 0:
        kth = torch.topk(logits, top_k, dim=-1).values[..., -1:]
        logits = torch.where(logits < kth, torch.full_like(logits, float("-inf")), logits)
    probs = torch.softmax(logits, dim=-1)
    if top_p is not None and top_p < 1.0:
        sp, si = torch.sort(probs, dim=-1, descending=True)
        cum = sp.cumsum(dim=-1)
        sp = torch.where(cum - sp > top_p, torch.zeros_like(sp), sp)
        probs = torch.zeros_like(probs).scatter(-1, si, sp)
    return probs / probs.sum(dim=-1, keepdim=True)


def coupled_sample(probs: torch.Tensor, u: float) -> torch.Tensor:
    """Inverse-CDF sampling in token-id order with one uniform shared by every row."""
    cdf = probs.cumsum(dim=-1)
    target = u * cdf[..., -1:]
    idx = (cdf < target).sum(dim=-1)
    return idx.clamp(max=probs.shape[-1] - 1)


@torch.no_grad()
def generate_block(
    model,
    tok,
    steerer: Steerer,
    prompt_ids: list[int],
    n_rows: int,
    spec: Optional[BlockSpec],
    sampling: dict[str, Any],
    seed: int,
    max_new_tokens: int,
    record_layers: Optional[set[int]] = None,
) -> dict[str, Any]:
    """Generate one reply per row for a single prompt; rows differ only in their steering vectors."""
    device = next(model.parameters()).device
    eos = set(eos_ids(model))
    eos_t = torch.tensor(sorted(eos), device=device)
    pad_token = sorted(eos)[0]
    ids = torch.tensor([prompt_ids], device=device).repeat(n_rows, 1)
    gen = torch.Generator(device="cpu").manual_seed(seed)

    steerer.begin_block(spec, record_layers)
    out = model(ids, use_cache=True)
    steerer.prompt_pass = False
    finished = torch.zeros(n_rows, dtype=torch.bool, device=device)
    tokens = []
    for _step in range(max_new_tokens):
        probs = filtered_probs(out.logits[:, -1, :], sampling["temperature"], sampling.get("top_k", 0), sampling.get("top_p", 1.0))
        u = float(torch.rand(1, generator=gen, dtype=torch.float64).item())
        nxt = coupled_sample(probs, u)
        nxt = torch.where(finished, torch.full_like(nxt, pad_token), nxt)
        tokens.append(nxt)
        finished = finished | torch.isin(nxt, eos_t)
        if bool(finished.all()):
            break
        steerer.active_rows = ~finished
        out = model(nxt[:, None], past_key_values=out.past_key_values, use_cache=True)
    stats = steerer.block_stats()
    steerer.begin_block(None)

    tok_mat = torch.stack(tokens, dim=1).cpu().tolist()  # [B, T]
    rows = []
    for b in range(n_rows):
        seq = tok_mat[b]
        ended = False
        cut = len(seq)
        for i, t in enumerate(seq):
            if t in eos:
                cut = i
                ended = True
                break
        seq = seq[:cut]
        rows.append({"token_ids": seq, "text": tok.decode(seq, skip_special_tokens=True), "n_new_tokens": len(seq), "ended_with_eos": ended})
    return {"rows": rows, "stats": stats}


@torch.no_grad()
def unsteered_nll(model, prompt_ids: list[int], continuations: list[list[int]], batch_size: int = 4) -> list[float]:
    """Mean negative log-likelihood (nats/token) of each continuation under the unmodified model.

    Computed as logsumexp(logits) - logit[target] on small batches so that the full
    [batch, time, vocabulary] log-probability tensor is never materialized.
    """
    device = next(model.parameters()).device
    out: list[float] = []
    P = len(prompt_ids)
    prompt = torch.tensor(prompt_ids, device=device)
    for start in range(0, len(continuations), batch_size):
        chunk = continuations[start : start + batch_size]
        max_len = max(len(c) for c in chunk)
        if max_len == 0:
            out.extend([float("nan")] * len(chunk))
            continue
        ids = torch.zeros((len(chunk), P + max_len), dtype=torch.long, device=device)
        mask = torch.zeros((len(chunk), max_len), dtype=torch.bool, device=device)
        for i, c in enumerate(chunk):
            ids[i, :P] = prompt
            if c:
                ids[i, P : P + len(c)] = torch.tensor(c, device=device)
                mask[i, : len(c)] = True
        logits = model(ids).logits[:, P - 1 : P + max_len - 1, :].float()
        tgt = ids[:, P:]
        nll = torch.logsumexp(logits, dim=-1) - logits.gather(-1, tgt[..., None])[..., 0]
        del logits
        nll = torch.where(mask, nll, torch.zeros_like(nll))
        per = nll.sum(dim=1) / mask.sum(dim=1).clamp(min=1)
        for i, c in enumerate(chunk):
            out.append(float(per[i].item()) if c else float("nan"))
        if device.type == "mps":
            torch.mps.empty_cache()
    return out

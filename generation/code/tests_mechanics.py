"""Mechanics checks for the steering implementation. Run once per model before calibration.

Usage:  python tests_mechanics.py --model qwen3_4b

Checks (results written to models/<model>/mechanics_checks.json; any failure exits non-zero):
  1. no_op          a block with hooks attached but no vectors gives the same tokens as a block
                    generated with every hook removed
  2. zero_strength  a row with alpha = 0 gives the same tokens as the unsteered row of the same block
  3. determinism    repeating a block with the same seed gives identical tokens
  4. realized_norm  the vector actually added has the requested norm, and the residual at the next
                    layer moves along the direction by a positive amount
  5. positions      in "gen" mode the prompt positions before the last are untouched; in "all" mode
                    they are shifted
  6. coupling       a steered row eventually diverges from baseline (the intervention is not inert)
  7. hook_cleanup   after closing the steerer no forward hooks remain on the decoder blocks
  8. nll_baseline   unsteered-model likelihood scoring runs with no steering active and is finite
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from awe2.common import MODEL_DIR, MODELS, read_json, CONFIG_DIR, write_json  # noqa: E402
from awe2.modeling import BlockSpec, Steerer, decoder_layers, encode_prompt, generate_block, load_model, render_chat, unsteered_nll  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(MODELS))
    ap.add_argument("--layer", type=int, default=16)
    args = ap.parse_args()
    tok, model = load_model(args.model)
    device = next(model.parameters()).device
    hidden = int(model.config.hidden_size)
    L = args.layer
    v = np.load(MODEL_DIR / args.model / "vectors" / "awe_v2__post__meandiff.npy")[L]
    vt = torch.tensor(v, device=device)
    R = float(read_json(CONFIG_DIR / args.model / "resid_norms.json")["R_by_layer"][str(L)])
    alpha = 0.6 * R
    sampling = MODELS[args.model]["sampling"]
    prompt_ids = encode_prompt(tok, render_chat(tok, args.model, "Describe a walk to the corner shop."))
    results: dict = {"model": args.model, "layer": L, "alpha": alpha}
    failures = []

    def run(steerer, add_rows, allpos_rows, n_rows, seed=7, max_new=40, probe=True):
        add = {L: torch.stack([a for a in add_rows])} if add_rows is not None else {}
        spec = BlockSpec(add=add, all_positions=torch.tensor(allpos_rows, device=device), probe={L: vt, L + 1: vt} if probe else {})
        return generate_block(model, tok, steerer, prompt_ids, n_rows, spec, sampling, seed, max_new, {L, L + 1})

    zero = torch.zeros(hidden, device=device)
    steer = alpha * vt

    # 1. no-op: hooks attached with nothing to add vs. no hooks at all
    with Steerer(model) as st:
        a = run(st, None, [False, False], 2, probe=False)
    class NoHooks:  # minimal stand-in so generate_block can run with no hooks registered
        def begin_block(self, *_a, **_k): pass
        def block_stats(self): return {}
        prompt_pass = True
        active_rows = None
    b = generate_block(model, tok, NoHooks(), prompt_ids, 2, None, sampling, 7, 40, None)
    ok = [r["token_ids"] for r in a["rows"]] == [r["token_ids"] for r in b["rows"]]
    results["no_op"] = ok
    if not ok: failures.append("no_op")

    with Steerer(model) as st:
        # 2. zero strength == baseline, within the same block
        out = run(st, [zero, zero, steer, steer], [False, False, False, True], 4)
        rows = out["rows"]
        ok = rows[0]["token_ids"] == rows[1]["token_ids"]
        results["zero_strength_same_block"] = ok
        if not ok: failures.append("zero_strength")
        results["baseline_equals_unhooked_run"] = rows[0]["token_ids"] == a["rows"][0]["token_ids"]
        if not results["baseline_equals_unhooked_run"]: failures.append("baseline_equals_unhooked_run")

        # 3. determinism
        out2 = run(st, [zero, zero, steer, steer], [False, False, False, True], 4)
        ok = [r["token_ids"] for r in out2["rows"]] == [r["token_ids"] for r in rows]
        results["determinism"] = ok
        if not ok: failures.append("determinism")

        # 4. realized norm and downstream shift
        s = out["stats"]
        add_norm = s[L]["add_norm"]
        results["requested_alpha"] = alpha
        results["realized_add_norm_rows"] = add_norm
        ok = abs(add_norm[2] - alpha) / alpha < 2e-3 and add_norm[0] == 0.0
        results["realized_norm_ok"] = ok
        if not ok: failures.append("realized_norm")
        proj_next = s[L + 1]["mean_probe_projection"]
        results["mean_projection_on_direction_next_layer_rows"] = proj_next
        results["downstream_shift_steered_minus_baseline"] = proj_next[2] - proj_next[0]
        results["relative_perturbation_at_site"] = alpha / s[L]["mean_resid_norm"][2]
        ok = (proj_next[2] - proj_next[0]) > 0.25 * alpha
        results["downstream_shift_ok"] = ok
        if not ok: failures.append("downstream_shift")

        # 6. coupling: steered rows diverge from baseline
        results["steered_differs_from_baseline"] = rows[2]["token_ids"] != rows[0]["token_ids"]
        results["gen_vs_all_positions_differ"] = rows[2]["token_ids"] != rows[3]["token_ids"]
        if not results["steered_differs_from_baseline"]: failures.append("steered_differs")
        results["sample_baseline"] = rows[0]["text"][:200]
        results["sample_steered_gen"] = rows[2]["text"][:200]
        results["sample_steered_all"] = rows[3]["text"][:200]

        # 5. positions: capture the residual at layer L for a prompt-only forward pass
        captured = {}
        def cap(_m, _i, o):
            captured["h"] = (o[0] if isinstance(o, tuple) else o).detach().float().clone()
        h = decoder_layers(model)[L - 1].register_forward_hook(cap)  # registered after the steering hook: sees its output
        ids = torch.tensor([prompt_ids], device=device).repeat(3, 1)
        st.begin_block(BlockSpec(add={L: torch.stack([zero, steer, steer])}, all_positions=torch.tensor([False, False, True], device=device)), None)
        with torch.no_grad():
            model(ids)
        st.begin_block(None)
        h.remove()
        H = captured["h"]
        d_gen = (H[1] - H[0])
        d_all = (H[2] - H[0])
        results["gen_mode_max_shift_before_last_position"] = float(d_gen[:-1].norm(dim=-1).max())
        results["gen_mode_shift_at_last_position"] = float(d_gen[-1].norm())
        results["all_mode_min_shift_over_positions"] = float(d_all.norm(dim=-1).min())
        tol = 0.02 * alpha
        ok = (results["gen_mode_max_shift_before_last_position"] < 1e-3 and abs(results["gen_mode_shift_at_last_position"] - alpha) < tol
              and abs(results["all_mode_min_shift_over_positions"] - alpha) < tol)
        results["positions_ok"] = ok
        if not ok: failures.append("positions")

        # 8. likelihood scoring with no steering active
        nll = unsteered_nll(model, prompt_ids, [rows[0]["token_ids"], rows[2]["token_ids"]])
        results["nll_baseline_text"] = nll[0]
        results["nll_steered_text"] = nll[1]
        ok = all(np.isfinite(nll)) and nll[1] > nll[0]
        results["nll_ok"] = ok
        if not ok: failures.append("nll")

    # 7. hook cleanup
    n_hooks = sum(len(layer._forward_hooks) for layer in decoder_layers(model))
    results["forward_hooks_remaining_after_close"] = n_hooks
    if n_hooks != 0: failures.append("hook_cleanup")

    results["failures"] = failures
    results["torch"] = torch.__version__
    write_json(MODEL_DIR / args.model / "mechanics_checks.json", results)
    for k, val in results.items():
        if not k.startswith("sample"):
            print(f"{k}: {val}")
    for k in ("sample_baseline", "sample_steered_gen", "sample_steered_all"):
        print(k, "=", repr(results[k]))
    if failures:
        raise SystemExit(f"MECHANICS CHECK FAILED: {failures}")
    print("ALL MECHANICS CHECKS PASSED")


if __name__ == "__main__":
    main()

# The local rater: Qwen3.5 9B through Ollama

The local rater received the same message as the other raters, byte for byte, and was subject to the same admission rule and the same rule for accepting an answer (`../ratings/PLAN.md`). It passed the probes and did not reach the required coverage of the replies, so it was not admitted; its ratings are reported on their own (`analysis/QWEN_RESULTS.md`). All ratings are automated evaluations.

| Path | Content |
|---|---|
| `code/rate_local.py` | The launcher. It imports the launcher of the other raters (`run_inputs/code/rate.py`) and changes only the call, which goes to the Ollama server on the same computer. |
| `code/qwen_results.py`, `code/qwen_vs_panel.py` | The analysis of the local rater's ratings. |
| `run_inputs/` | The inputs fixed at the start of the collection. |
| `judging/` | The kept answers and, for every attempt, the message, the request as sent, and the response as received. |
| `logs/` | One line per attempt, and the records of the model served (digest, version of Ollama). |
| `analysis/` | The results. |

The model was `qwen3.5:9b-mlx` (9.4 billion parameters, quantized to 4 bits), served by Ollama 0.40.16, with reasoning on and the model's own sampling settings.

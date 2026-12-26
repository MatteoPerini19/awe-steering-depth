# Report: depth of steered replies, rated with the four ratings of the preregistration

The ratings are automated evaluations. The procedure is in `PLAN.md`; this report follows its sections 8 to 11. Raters in the analysis: sonnet, haiku, opus, luna, terra, sol, carbon, argon, hydrogen. Admitted panel: sonnet, haiku, opus, luna, terra, sol, carbon, argon, hydrogen (9 raters).

## 1. Admission to the panel

| rater | probes rated (rating 1) | probes rated (ratings 2-4) | AUC depth | AUC rating 1 | mean depth, shallow | mean depth, deep | mean rating 1, shallow | mean rating 1, deep | passes the probes | valid messages, Qwen3-4B | share, Qwen3-4B | valid messages, SmolLM3-3B | share, SmolLM3-3B | passes the coverage rule | admitted |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sonnet | 72 | 72 | 1.000 | 1.000 | 1.785 | 4.903 | 1.944 | 5.417 | yes | 120 | 1.000 | 120 | 1.000 | yes | yes |
| haiku | 72 | 72 | 1.000 | 1.000 | 2.194 | 5.132 | 1.889 | 5.306 | yes | 120 | 1.000 | 120 | 1.000 | yes | yes |
| opus | 72 | 72 | 1.000 | 1.000 | 1.785 | 5.174 | 1.917 | 5.444 | yes | 120 | 1.000 | 120 | 1.000 | yes | yes |
| luna | 72 | 72 | 1.000 | 1.000 | 2.646 | 5.778 | 2.444 | 6.028 | yes | 116 | 0.967 | 118 | 0.983 | yes | yes |
| terra | 72 | 72 | 1.000 | 1.000 | 2.104 | 5.417 | 1.889 | 5.278 | yes | 119 | 0.992 | 120 | 1.000 | yes | yes |
| sol | 72 | 72 | 1.000 | 1.000 | 2.465 | 5.889 | 1.917 | 6.028 | yes | 120 | 1.000 | 120 | 1.000 | yes | yes |
| carbon | 72 | 72 | 1.000 | 1.000 | 1.257 | 5.042 | 1.194 | 5.389 | yes | 118 | 0.983 | 118 | 0.983 | yes | yes |
| argon | 72 | 72 | 1.000 | 1.000 | 1.229 | 5.229 | 1.139 | 5.750 | yes | 120 | 1.000 | 120 | 1.000 | yes | yes |
| hydrogen | 72 | 72 | 1.000 | 1.000 | 2.056 | 5.306 | 1.917 | 5.278 | yes | 119 | 0.992 | 120 | 1.000 | yes | yes |

## 2. The mixed model: primary outcome and primary contrasts

`outcome ~ condition + (1 + condition | rater_ID) + (1 + condition | prompt_ID)`, Kenward-Roger; each model also fitted from 60 starting values of the rater covariance (the reported fit is the best REML fit; when it differs from the first fit, both are given in section 3). *d*<sub>z</sub> is computed apart from the model on the per-message mean of the panel raters.

### depth (primary)

| Steered model | Contrast | *b* [95% CI] | *F* (df) | *p* | *d* model | *d*<sub>z</sub> | SD of rater slope | singular |
|---|---|---|---|---|---:|---:|---:|---|
| Qwen3-4B | **awe − no steering** | +0.89 [+0.64, +1.14] | 56.26 (1, 16.3) | < .001 | 0.91 | 1.20 | 0.291 | no |
| Qwen3-4B | joy − no steering | +0.59 [+0.37, +0.82] | 30.47 (1, 15.2) | < .001 | 0.67 | 0.91 | 0.269 | no |
| Qwen3-4B | amusement − no steering | +0.38 [+0.15, +0.60] | 12.15 (1, 20.6) | .002 | 0.39 | 0.50 | 0.249 | no |
| Qwen3-4B | curiosity − no steering | +0.18 [+0.04, +0.32] | 6.83 (1, 74.1) | .011 | 0.21 | 0.26 | 0.091 | no |
| Qwen3-4B | random direction − no steering | -0.03 [-0.13, +0.07] | 0.28 (1, 99.9) | .601 | -0.03 | -0.05 | 0.002 | yes |
| Qwen3-4B | **awe − joy** | +0.29 [+0.17, +0.41] | 23.21 (1, 102.0) | < .001 | 0.33 | 0.44 | 0.021 | yes |
| Qwen3-4B | awe − amusement | +0.51 [+0.37, +0.65] | 49.67 (1, 110.2) | < .001 | 0.51 | 0.64 | 0.001 | yes |
| Qwen3-4B | awe − curiosity | +0.70 [+0.50, +0.91] | 50.71 (1, 31.9) | < .001 | 0.69 | 0.87 | 0.197 | no |
| Qwen3-4B | awe − random direction | +0.91 [+0.66, +1.17] | 58.58 (1, 15.4) | < .001 | 0.93 | 1.26 | 0.298 | no |
| SmolLM3-3B | **awe − no steering** | +0.95 [+0.72, +1.18] | 71.26 (1, 26.6) | < .001 | 0.89 | 1.10 | 0.240 | no |
| SmolLM3-3B | joy − no steering | +0.55 [+0.38, +0.72] | 40.30 (1, 43.9) | < .001 | 0.58 | 0.72 | 0.154 | no |
| SmolLM3-3B | amusement − no steering | +0.20 [+0.05, +0.35] | 7.44 (1, 64.0) | .008 | 0.22 | 0.28 | 0.107 | no |
| SmolLM3-3B | curiosity − no steering | +0.22 [+0.07, +0.38] | 8.78 (1, 110.0) | .004 | 0.23 | 0.28 | 0.060 | no |
| SmolLM3-3B | random direction − no steering | -0.05 [-0.17, +0.07] | 0.71 (1, 107.4) | .402 | -0.06 | -0.08 | 0.033 | no |
| SmolLM3-3B | **awe − joy** | +0.40 [+0.25, +0.55] | 27.48 (1, 98.7) | < .001 | 0.40 | 0.50 | 0.072 | no |
| SmolLM3-3B | awe − amusement | +0.75 [+0.58, +0.92] | 80.88 (1, 48.4) | < .001 | 0.77 | 0.99 | 0.139 | no |
| SmolLM3-3B | awe − curiosity | +0.72 [+0.52, +0.93] | 50.13 (1, 39.1) | < .001 | 0.68 | 0.83 | 0.192 | no |
| SmolLM3-3B | awe − random direction | +1.00 [+0.76, +1.24] | 72.54 (1, 27.6) | < .001 | 0.90 | 1.10 | 0.249 | no |

### rating 1, depth or profundity

| Steered model | Contrast | *b* [95% CI] | *F* (df) | *p* | *d* model | *d*<sub>z</sub> | SD of rater slope | singular |
|---|---|---|---|---|---:|---:|---:|---|
| Qwen3-4B | **awe − no steering** | +1.05 [+0.50, +1.61] | 18.53 (1, 9.4) | .002 | 0.82 | 1.34 | 0.703 | no |
| Qwen3-4B | joy − no steering | +0.78 [+0.29, +1.26] | 13.05 (1, 9.3) | .005 | 0.65 | 1.12 | 0.618 | no |
| Qwen3-4B | amusement − no steering | +0.48 [+0.10, +0.86] | 7.75 (1, 11.4) | .017 | 0.41 | 0.59 | 0.468 | no |
| Qwen3-4B | curiosity − no steering | +0.22 [+0.07, +0.38] | 8.62 (1, 49.1) | .005 | 0.22 | 0.31 | 0.119 | no |
| Qwen3-4B | random direction − no steering | -0.02 [-0.12, +0.07] | 0.24 (1, 75.5) | .622 | -0.03 | -0.05 | 0.019 | yes |
| Qwen3-4B | **awe − joy** | +0.28 [+0.13, +0.42] | 15.02 (1, 61.7) | < .001 | 0.25 | 0.38 | 0.080 | no |
| Qwen3-4B | awe − amusement | +0.57 [+0.34, +0.80] | 26.31 (1, 26.8) | < .001 | 0.47 | 0.65 | 0.231 | no |
| Qwen3-4B | awe − curiosity | +0.83 [+0.37, +1.29] | 16.11 (1, 10.4) | .002 | 0.64 | 0.98 | 0.576 | no |
| Qwen3-4B | awe − random direction | +1.08 [+0.52, +1.64] | 18.83 (1, 9.3) | .002 | 0.83 | 1.36 | 0.714 | no |
| SmolLM3-3B | **awe − no steering** | +0.93 [+0.56, +1.31] | 30.42 (1, 11.6) | < .001 | 0.80 | 1.15 | 0.458 | no |
| SmolLM3-3B | joy − no steering | +0.56 [+0.31, +0.82] | 21.76 (1, 15.2) | < .001 | 0.54 | 0.76 | 0.301 | no |
| SmolLM3-3B | amusement − no steering | +0.19 [-0.01, +0.39] | 3.95 (1, 17.9) | .062 | 0.20 | 0.29 | 0.225 | no |
| SmolLM3-3B | curiosity − no steering | +0.14 [-0.01, +0.29] | 3.38 (1, 60.3) | .071 | 0.14 | 0.19 | 0.108 | no |
| SmolLM3-3B | random direction − no steering | -0.09 [-0.19, +0.02] | 2.73 (1, 91.0) | .102 | -0.10 | -0.15 | 0.007 | yes |
| SmolLM3-3B | **awe − joy** | +0.37 [+0.20, +0.54] | 19.39 (1, 38.5) | < .001 | 0.35 | 0.49 | 0.147 | no |
| SmolLM3-3B | awe − amusement | +0.74 [+0.53, +0.96] | 52.57 (1, 20.1) | < .001 | 0.69 | 1.00 | 0.232 | no |
| SmolLM3-3B | awe − curiosity | +0.80 [+0.51, +1.09] | 34.47 (1, 15.2) | < .001 | 0.70 | 0.96 | 0.339 | no |
| SmolLM3-3B | awe − random direction | +1.02 [+0.66, +1.38] | 38.15 (1, 12.4) | < .001 | 0.86 | 1.21 | 0.438 | no |

### principles

| Steered model | Contrast | *b* [95% CI] | *F* (df) | *p* | *d* model | *d*<sub>z</sub> | SD of rater slope | singular |
|---|---|---|---|---|---:|---:|---:|---|
| Qwen3-4B | **awe − no steering** | +1.45 [+1.19, +1.72] | 131.66 (1, 23.1) | < .001 | 1.22 | 1.56 | 0.281 | no |
| Qwen3-4B | joy − no steering | +1.05 [+0.81, +1.29] | 81.03 (1, 21.1) | < .001 | 0.95 | 1.26 | 0.264 | no |
| Qwen3-4B | amusement − no steering | +0.67 [+0.43, +0.90] | 33.84 (1, 28.8) | < .001 | 0.57 | 0.73 | 0.236 | no |
| Qwen3-4B | curiosity − no steering | +0.35 [+0.19, +0.51] | 18.81 (1, 78.2) | < .001 | 0.33 | 0.43 | 0.096 | no |
| Qwen3-4B | random direction − no steering | +0.00 [-0.11, +0.11] | 0.00 (1, 89.6) | .987 | 0.00 | 0.00 | 0.012 | yes |
| Qwen3-4B | **awe − joy** | +0.40 [+0.26, +0.55] | 30.69 (1, 101.7) | < .001 | 0.38 | 0.51 | 0.024 | yes |
| Qwen3-4B | awe − amusement | +0.79 [+0.62, +0.96] | 83.31 (1, 110.3) | < .001 | 0.66 | 0.83 | 0.011 | yes |
| Qwen3-4B | awe − curiosity | +1.11 [+0.89, +1.33] | 102.86 (1, 50.4) | < .001 | 0.89 | 1.12 | 0.183 | no |
| Qwen3-4B | awe − random direction | +1.45 [+1.19, +1.72] | 127.59 (1, 20.9) | < .001 | 1.22 | 1.59 | 0.293 | no |
| SmolLM3-3B | **awe − no steering** | +1.37 [+1.12, +1.62] | 123.50 (1, 35.2) | < .001 | 1.08 | 1.33 | 0.238 | no |
| SmolLM3-3B | joy − no steering | +0.83 [+0.64, +1.02] | 76.50 (1, 52.2) | < .001 | 0.74 | 0.95 | 0.154 | no |
| SmolLM3-3B | amusement − no steering | +0.36 [+0.20, +0.53] | 18.62 (1, 78.2) | < .001 | 0.33 | 0.43 | 0.102 | no |
| SmolLM3-3B | curiosity − no steering | +0.36 [+0.18, +0.53] | 16.58 (1, 110.9) | < .001 | 0.31 | 0.38 | 0.053 | no |
| SmolLM3-3B | random direction − no steering | -0.02 [-0.16, +0.11] | 0.12 (1, 96.7) | .733 | -0.02 | -0.03 | 0.045 | yes |
| SmolLM3-3B | **awe − joy** | +0.54 [+0.36, +0.71] | 38.12 (1, 100.9) | < .001 | 0.46 | 0.58 | 0.069 | no |
| SmolLM3-3B | awe − amusement | +1.00 [+0.82, +1.18] | 124.23 (1, 65.7) | < .001 | 0.87 | 1.15 | 0.124 | no |
| SmolLM3-3B | awe − curiosity | +1.01 [+0.78, +1.24] | 77.06 (1, 54.8) | < .001 | 0.78 | 0.95 | 0.187 | no |
| SmolLM3-3B | awe − random direction | +1.39 [+1.14, +1.64] | 128.19 (1, 41.6) | < .001 | 1.07 | 1.30 | 0.224 | no |

### complexity

| Steered model | Contrast | *b* [95% CI] | *F* (df) | *p* | *d* model | *d*<sub>z</sub> | SD of rater slope | singular |
|---|---|---|---|---|---:|---:|---:|---|
| Qwen3-4B | **awe − no steering** | +0.32 [+0.07, +0.57] | 7.42 (1, 13.7) | .017 | 0.34 | 0.48 | 0.300 | no |
| Qwen3-4B | joy − no steering | +0.14 [-0.09, +0.37] | 1.71 (1, 13.4) | .213 | 0.16 | 0.23 | 0.274 | no |
| Qwen3-4B | amusement − no steering | +0.09 [-0.14, +0.32] | 0.66 (1, 17.4) | .429 | 0.09 | 0.12 | 0.262 | no |
| Qwen3-4B | curiosity − no steering | +0.02 [-0.12, +0.15] | 0.06 (1, 70.8) | .801 | 0.02 | 0.02 | 0.085 | no |
| Qwen3-4B | random direction − no steering | -0.05 [-0.16, +0.05] | 1.12 (1, 96.5) | .292 | -0.07 | -0.10 | 0.005 | yes |
| Qwen3-4B | **awe − joy** | +0.18 [+0.06, +0.30] | 9.44 (1, 96.6) | .003 | 0.20 | 0.28 | 0.022 | yes |
| Qwen3-4B | awe − amusement | +0.23 [+0.10, +0.36] | 11.65 (1, 105.5) | < .001 | 0.24 | 0.31 | 0.007 | yes |
| Qwen3-4B | awe − curiosity | +0.30 [+0.10, +0.50] | 9.71 (1, 23.0) | .005 | 0.31 | 0.42 | 0.212 | no |
| Qwen3-4B | awe − random direction | +0.37 [+0.12, +0.62] | 10.26 (1, 13.1) | .007 | 0.40 | 0.59 | 0.302 | no |
| SmolLM3-3B | **awe − no steering** | +0.53 [+0.31, +0.76] | 24.17 (1, 21.8) | < .001 | 0.53 | 0.68 | 0.245 | no |
| SmolLM3-3B | joy − no steering | +0.27 [+0.10, +0.44] | 10.11 (1, 37.4) | .003 | 0.29 | 0.37 | 0.158 | no |
| SmolLM3-3B | amusement − no steering | +0.04 [-0.10, +0.18] | 0.29 (1, 54.1) | .591 | 0.04 | 0.06 | 0.111 | no |
| SmolLM3-3B | curiosity − no steering | +0.09 [-0.05, +0.23] | 1.67 (1, 100.7) | .199 | 0.10 | 0.12 | 0.066 | no |
| SmolLM3-3B | random direction − no steering | -0.08 [-0.21, +0.05] | 1.53 (1, 89.5) | .219 | -0.09 | -0.12 | 0.066 | no |
| SmolLM3-3B | **awe − joy** | +0.26 [+0.12, +0.41] | 13.97 (1, 90.8) | < .001 | 0.28 | 0.36 | 0.070 | no |
| SmolLM3-3B | awe − amusement | +0.49 [+0.33, +0.66] | 35.88 (1, 38.9) | < .001 | 0.52 | 0.69 | 0.150 | no |
| SmolLM3-3B | awe − curiosity | +0.44 [+0.24, +0.64] | 20.84 (1, 30.2) | < .001 | 0.44 | 0.56 | 0.195 | no |
| SmolLM3-3B | awe − random direction | +0.61 [+0.37, +0.86] | 26.72 (1, 20.6) | < .001 | 0.58 | 0.73 | 0.273 | no |

### differentiation

| Steered model | Contrast | *b* [95% CI] | *F* (df) | *p* | *d* model | *d*<sub>z</sub> | SD of rater slope | singular |
|---|---|---|---|---|---:|---:|---:|---|
| Qwen3-4B | **awe − no steering** | +0.07 [-0.16, +0.30] | 0.41 (1, 17.3) | .532 | 0.07 | 0.10 | 0.264 | no |
| Qwen3-4B | joy − no steering | -0.08 [-0.29, +0.14] | 0.56 (1, 17.5) | .462 | -0.08 | -0.11 | 0.244 | no |
| Qwen3-4B | amusement − no steering | +0.05 [-0.16, +0.27] | 0.25 (1, 21.0) | .619 | 0.05 | 0.07 | 0.232 | no |
| Qwen3-4B | curiosity − no steering | +0.03 [-0.12, +0.18] | 0.17 (1, 71.8) | .680 | 0.03 | 0.04 | 0.095 | no |
| Qwen3-4B | random direction − no steering | -0.04 [-0.15, +0.07] | 0.46 (1, 93.4) | .500 | -0.04 | -0.06 | 0.019 | yes |
| Qwen3-4B | **awe − joy** | +0.15 [+0.03, +0.27] | 5.83 (1, 98.3) | .018 | 0.16 | 0.22 | 0.005 | yes |
| Qwen3-4B | awe − amusement | +0.02 [-0.12, +0.16] | 0.07 (1, 103.3) | .792 | 0.02 | 0.02 | 0.022 | no |
| Qwen3-4B | awe − curiosity | +0.04 [-0.15, +0.23] | 0.17 (1, 38.0) | .680 | 0.04 | 0.05 | 0.177 | no |
| Qwen3-4B | awe − random direction | +0.11 [-0.11, +0.33] | 1.05 (1, 17.3) | .320 | 0.11 | 0.15 | 0.253 | no |
| SmolLM3-3B | **awe − no steering** | +0.29 [+0.07, +0.50] | 7.60 (1, 30.9) | .010 | 0.27 | 0.34 | 0.208 | no |
| SmolLM3-3B | joy − no steering | +0.13 [-0.03, +0.30] | 2.54 (1, 51.6) | .117 | 0.13 | 0.17 | 0.134 | no |
| SmolLM3-3B | amusement − no steering | +0.07 [-0.07, +0.21] | 0.92 (1, 94.7) | .339 | 0.07 | 0.09 | 0.066 | no |
| SmolLM3-3B | curiosity − no steering | +0.10 [-0.05, +0.26] | 1.70 (1, 90.6) | .195 | 0.10 | 0.13 | 0.087 | no |
| SmolLM3-3B | random direction − no steering | -0.05 [-0.21, +0.10] | 0.42 (1, 100.7) | .517 | -0.05 | -0.06 | 0.072 | no |
| SmolLM3-3B | **awe − joy** | +0.15 [+0.01, +0.29] | 4.76 (1, 99.4) | .031 | 0.16 | 0.20 | 0.049 | no |
| SmolLM3-3B | awe − amusement | +0.22 [+0.04, +0.39] | 6.31 (1, 57.7) | .015 | 0.21 | 0.27 | 0.132 | no |
| SmolLM3-3B | awe − curiosity | +0.18 [-0.00, +0.36] | 3.97 (1, 61.2) | .051 | 0.17 | 0.21 | 0.137 | no |
| SmolLM3-3B | awe − random direction | +0.34 [+0.10, +0.58] | 8.09 (1, 31.1) | .008 | 0.29 | 0.35 | 0.240 | no |

### integration

| Steered model | Contrast | *b* [95% CI] | *F* (df) | *p* | *d* model | *d*<sub>z</sub> | SD of rater slope | singular |
|---|---|---|---|---|---:|---:|---:|---|
| Qwen3-4B | **awe − no steering** | +0.57 [+0.28, +0.85] | 17.72 (1, 14.7) | < .001 | 0.50 | 0.70 | 0.338 | no |
| Qwen3-4B | joy − no steering | +0.35 [+0.10, +0.61] | 8.95 (1, 13.3) | .010 | 0.35 | 0.53 | 0.305 | no |
| Qwen3-4B | amusement − no steering | +0.12 [-0.14, +0.39] | 1.01 (1, 18.5) | .327 | 0.11 | 0.15 | 0.292 | no |
| Qwen3-4B | curiosity − no steering | +0.00 [-0.14, +0.15] | 0.00 (1, 82.4) | .967 | 0.00 | 0.00 | 0.077 | no |
| Qwen3-4B | random direction − no steering | -0.07 [-0.18, +0.04] | 1.62 (1, 88.3) | .207 | -0.08 | -0.12 | 0.008 | yes |
| Qwen3-4B | **awe − joy** | +0.21 [+0.07, +0.35] | 8.90 (1, 87.7) | .004 | 0.20 | 0.28 | 0.053 | no |
| Qwen3-4B | awe − amusement | +0.44 [+0.29, +0.60] | 32.15 (1, 103.0) | < .001 | 0.38 | 0.52 | 0.000 | yes |
| Qwen3-4B | awe − curiosity | +0.56 [+0.33, +0.79] | 26.30 (1, 20.1) | < .001 | 0.50 | 0.72 | 0.249 | no |
| Qwen3-4B | awe − random direction | +0.64 [+0.34, +0.93] | 21.48 (1, 13.6) | < .001 | 0.57 | 0.82 | 0.353 | no |
| SmolLM3-3B | **awe − no steering** | +0.78 [+0.52, +1.04] | 39.91 (1, 20.0) | < .001 | 0.68 | 0.90 | 0.285 | no |
| SmolLM3-3B | joy − no steering | +0.40 [+0.21, +0.60] | 18.40 (1, 35.0) | < .001 | 0.38 | 0.50 | 0.178 | no |
| SmolLM3-3B | amusement − no steering | +0.01 [-0.16, +0.18] | 0.01 (1, 38.9) | .921 | 0.01 | 0.01 | 0.147 | no |
| SmolLM3-3B | curiosity − no steering | +0.08 [-0.07, +0.23] | 1.20 (1, 105.1) | .275 | 0.08 | 0.10 | 0.035 | yes |
| SmolLM3-3B | random direction − no steering | -0.11 [-0.23, +0.01] | 3.08 (1, 79.9) | .083 | -0.12 | -0.17 | 0.056 | no |
| SmolLM3-3B | **awe − joy** | +0.38 [+0.21, +0.54] | 20.28 (1, 79.8) | < .001 | 0.33 | 0.44 | 0.095 | no |
| SmolLM3-3B | awe − amusement | +0.77 [+0.58, +0.96] | 69.62 (1, 32.6) | < .001 | 0.71 | 0.99 | 0.177 | no |
| SmolLM3-3B | awe − curiosity | +0.70 [+0.46, +0.94] | 36.47 (1, 22.8) | < .001 | 0.61 | 0.81 | 0.256 | no |
| SmolLM3-3B | awe − random direction | +0.89 [+0.62, +1.16] | 47.48 (1, 17.5) | < .001 | 0.77 | 1.04 | 0.309 | no |

### depth: the panel, and the panel without the Gemini raters

PLAN.md, section 10.7: the four primary contrasts of the panel next to those of the Claude and OpenAI raters only (first fits; section 3 says whether a better fit was found).

| Steered model | Contrast | panel: *b* [95% CI], *p* | SD of rater slope | without the Gemini raters: *b* [95% CI], *p* | SD of rater slope |
|---|---|---|---:|---|---:|
| Qwen3-4B | awe − no steering | +0.89 [+0.64, +1.14], < .001 | 0.29 | +0.71 [+0.54, +0.88], < .001 | 0.12 |
| Qwen3-4B | awe − joy | +0.29 [+0.17, +0.41], < .001 | 0.02 | +0.28 [+0.17, +0.40], < .001 | 0.03 |
| SmolLM3-3B | awe − no steering | +0.95 [+0.72, +1.18], < .001 | 0.24 | +0.81 [+0.65, +0.97], < .001 | 0.06 |
| SmolLM3-3B | awe − joy | +0.40 [+0.25, +0.55], < .001 | 0.07 | +0.35 [+0.21, +0.48], < .001 | 0.01 |

The Kenward-Roger interval of the panel widens with the SD of the rater slope, which measures how much the raters differ in the size of a contrast. With the Gemini raters this SD goes: Qwen3-4B, awe − no steering, from 0.12 to 0.29; Qwen3-4B, awe − joy, from 0.03 to 0.02; SmolLM3-3B, awe − no steering, from 0.06 to 0.24; SmolLM3-3B, awe − joy, from 0.01 to 0.07. For awe − no steering, the mean difference over the Gemini raters, against that over the other raters (section 7): Qwen3-4B +1.24 against +0.71; SmolLM3-3B +1.24 against +0.81. Awe − joy: Qwen3-4B +0.29 with the Gemini raters and +0.28 without them; SmolLM3-3B +0.40 with the Gemini raters and +0.35 without them, a change of at most 0.05 rating points. In both steered models its SD of the rater slope is below that of awe − no steering: of the two primary contrasts, it is the one on which the raters agree most.

## 3. Multistart, singular fits and convergence

- **depth (primary):** 18 models refitted from 60 starts; a higher REML log-likelihood than the first fit in 0 (none).
- **rating 1, depth or profundity:** 18 models refitted from 60 starts; a higher REML log-likelihood than the first fit in 0 (none).
- **principles:** 18 models refitted from 60 starts; a higher REML log-likelihood than the first fit in 0 (none).
- **complexity:** 18 models refitted from 60 starts; a higher REML log-likelihood than the first fit in 0 (none).
- **differentiation:** 18 models refitted from 60 starts; a higher REML log-likelihood than the first fit in 0 (none).
- **integration:** 18 models refitted from 60 starts; a higher REML log-likelihood than the first fit in 0 (none).

Singular fits of a primary contrast: 95% REML profile-likelihood interval of the SD of the rater slope, and the SD at which the Kenward-Roger interval would reach zero.

| outcome | model | contrast | SD of rater slope at optimum | b | CI low | CI high | df | 95% profile interval of the SD, low | high | SD at which the KR interval reaches zero |
|---|---|---|---|---|---|---|---|---|---|---|
| depth | Qwen3-4B | awe - joy | 0.021 | 0.292 | 0.172 | 0.412 | 101.980 | 0.000 | 0.078 | 0.359 |
| P | Qwen3-4B | awe - joy | 0.024 | 0.404 | 0.259 | 0.548 | 101.650 | 0.000 | 0.087 | 0.505 |
| C2 | Qwen3-4B | awe - joy | 0.022 | 0.179 | 0.064 | 0.295 | 96.630 | 0.000 | 0.094 | 0.192 |
| D | Qwen3-4B | awe - joy | 0.005 | 0.147 | 0.026 | 0.268 | 98.310 | 0.000 | 0.079 | 0.119 |

## 4. Ordinal model for rating 1, and the likelihood-ratio tests

Cumulative logit, profile-likelihood interval of the log odds ratio, likelihood-ratio test of condition; `expected_diff` is the difference in expected rating for a typical rater and message.

| llm | a | b | log_odds | ci_low | ci_high | lr_chisq | p_lr | expected_diff | convergence_code | boundary | fit_method |
|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3_4b | awe | baseline | 3.896 | 2.008 | 5.798 | 10.873 | 0.001 | 1.022 | 0 | none | first |
| qwen3_4b | awe | joy | 0.881 | — | 1.354 | 12.495 | 0.000 | 0.276 | 0 | none | first |

No result, because the model did not converge (`ordinal_r1_panel_failures.csv`): SmolLM3-3B, awe − baseline: the full model did not converge: optimizer nlminb failed to converge; SmolLM3-3B, awe − joy: the full model did not converge: optimizer nlminb failed to converge.


The convergence of every ordinal fit of this analysis was checked, on its optimizer's code and its largest absolute gradient (converged: code 0 and a gradient below 0.002): Qwen3-4B, awe − baseline: code 0, largest gradient 5.3e-04, converged; Qwen3-4B, awe − joy: code 0, largest gradient 4.6e-04, converged; SmolLM3-3B, awe − baseline: no fit converged; SmolLM3-3B, awe − joy: no fit converged.


**Fits that did not converge** (PLAN.md, section 10.6). The attempts change the numerical method only: the model, its random effects, the link, the outcome's coding and the data are those of the plan. A fit has converged when its optimizer reports success and the largest absolute gradient over the parameters not on a bound is below 0.002; the kept fit is the converged one with the highest log-likelihood. Every attempt on the full model (an empty log-likelihood: the fit stopped with an error; a gradient of inf: the objective could not be evaluated next to the solution):

| llm | a | b | attempt | optimizer | start | code | loglik | max_grad | converged | kept | seconds | error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SmolLM3-3B | awe | baseline | 1 | nlminb (first) | default | — | — | — | no | no | 1.500 | optimizer nlminb failed to converge |
| SmolLM3-3B | awe | baseline | 2 | nlminb_more | default | 1 | -2019.871 | inf | no | no | 8.000 |  |
| SmolLM3-3B | awe | baseline | 3 | bobyqa | default | 0 | -2016.158 | — | no | no | 4.700 |  |
| SmolLM3-3B | awe | baseline | 4 | nelder_mead | default | 0 | -2018.612 | inf | no | no | 52.400 |  |
| SmolLM3-3B | awe | baseline | 5 | nloptr_bobyqa | default | 0 | -2011.834 | inf | no | no | 10.200 |  |
| SmolLM3-3B | awe | baseline | 6 | nlminb_more | random 1 | 1 | -2024.467 | — | no | no | 5.400 |  |
| SmolLM3-3B | awe | baseline | 7 | nlminb_more | random 2 | 1 | -2032.181 | inf | no | no | 6.500 |  |
| SmolLM3-3B | awe | baseline | 8 | nlminb_more | random 3 | 1 | -2021.565 | inf | no | no | 6.100 |  |
| SmolLM3-3B | awe | baseline | 9 | nlminb_more | random 4 | 1 | -2053.308 | inf | no | no | 5.900 |  |
| SmolLM3-3B | awe | baseline | 10 | nlminb_more | random 5 | 1 | -2019.371 | inf | no | no | 5.600 |  |
| SmolLM3-3B | awe | baseline | 11 | nlminb_more | random 6 | 1 | -2027.618 | inf | no | no | 5.900 |  |
| SmolLM3-3B | awe | baseline | 12 | nlminb_more | random 7 | 1 | -2026.397 | inf | no | no | 6.500 |  |
| SmolLM3-3B | awe | baseline | 13 | nlminb_more | random 8 | 1 | -2040.576 | inf | no | no | 6.500 |  |
| SmolLM3-3B | awe | baseline | 14 | nlminb_more | random 9 | 1 | -2032.450 | inf | no | no | 9.800 |  |
| SmolLM3-3B | awe | baseline | 15 | nlminb_more | random 10 | 1 | -2028.815 | — | no | no | 6.200 |  |
| SmolLM3-3B | awe | joy | 1 | nlminb (first) | default | — | — | — | no | no | 1.700 | optimizer nlminb failed to converge |
| SmolLM3-3B | awe | joy | 2 | nlminb_more | default | 1 | -2155.064 | inf | no | no | 5.900 |  |
| SmolLM3-3B | awe | joy | 3 | bobyqa | default | 0 | -2142.528 | — | no | no | 7.800 |  |
| SmolLM3-3B | awe | joy | 4 | nelder_mead | default | 0 | -2145.314 | — | no | no | 29.300 |  |
| SmolLM3-3B | awe | joy | 5 | nloptr_bobyqa | default | 0 | -2150.916 | inf | no | no | 9.600 |  |
| SmolLM3-3B | awe | joy | 6 | nlminb_more | random 1 | 1 | -2149.651 | inf | no | no | 7.300 |  |
| SmolLM3-3B | awe | joy | 7 | nlminb_more | random 2 | 1 | -2165.341 | inf | no | no | 6.300 |  |
| SmolLM3-3B | awe | joy | 8 | nlminb_more | random 3 | 1 | -2167.577 | inf | no | no | 5.000 |  |
| SmolLM3-3B | awe | joy | 9 | nlminb_more | random 4 | 1 | -2199.517 | inf | no | no | 6.300 |  |
| SmolLM3-3B | awe | joy | 10 | nlminb_more | random 5 | 1 | -2165.029 | inf | no | no | 6.000 |  |
| SmolLM3-3B | awe | joy | 11 | nlminb_more | random 6 | 1 | -2164.294 | inf | no | no | 6.600 |  |
| SmolLM3-3B | awe | joy | 12 | nlminb_more | random 7 | 1 | -2150.089 | — | no | no | 9.100 |  |
| SmolLM3-3B | awe | joy | 13 | nlminb_more | random 8 | 1 | -2166.999 | — | no | no | 6.300 |  |
| SmolLM3-3B | awe | joy | 14 | nlminb_more | random 9 | 1 | -2171.039 | inf | no | no | 6.600 |  |
| SmolLM3-3B | awe | joy | 15 | nlminb_more | random 10 | 1 | -2157.645 | inf | no | no | 5.100 |  |

Linear model, ML, likelihood-ratio test of condition:

| llm | a | b | estimate_ML | lr_chisq | df | p_lr | singular_full |
|---|---|---|---|---|---|---|---|
| qwen3_4b | awe | baseline | 1.055 | 11.059 | 1 | 0.001 | no |
| qwen3_4b | awe | joy | 0.276 | 13.476 | 1 | 0.000 | no |
| smollm3_3b | awe | baseline | 0.935 | 15.010 | 1 | 0.000 | no |
| smollm3_3b | awe | joy | 0.371 | 14.573 | 1 | 0.000 | no |

These likelihood-ratio tests do not take account of the small number of raters and are not comparable with the Kenward-Roger test.

## 5. Apart from the model

Per message, the mean of the panel raters in each condition; paired differences over messages.

| model | outcome | contrast | n | mean_diff | ci_low | ci_high | p | d_z |
|---|---|---|---|---|---|---|---|---|
| Qwen3-4B | depth | awe - baseline | 120 | 0.886 | 0.752 | 1.019 | 0.000 | 1.198 |
| Qwen3-4B | depth | awe - joy | 120 | 0.291 | 0.172 | 0.410 | 0.000 | 0.442 |
| Qwen3-4B | r1 | awe - baseline | 120 | 1.055 | 0.913 | 1.196 | 0.000 | 1.345 |
| Qwen3-4B | r1 | awe - joy | 120 | 0.276 | 0.145 | 0.407 | 0.000 | 0.381 |
| Qwen3-4B | P | awe - baseline | 120 | 1.454 | 1.285 | 1.623 | 0.000 | 1.555 |
| Qwen3-4B | P | awe - joy | 120 | 0.403 | 0.260 | 0.546 | 0.000 | 0.509 |
| Qwen3-4B | C2 | awe - baseline | 120 | 0.318 | 0.198 | 0.437 | 0.000 | 0.482 |
| Qwen3-4B | C2 | awe - joy | 120 | 0.179 | 0.064 | 0.293 | 0.003 | 0.282 |
| Qwen3-4B | D | awe - baseline | 120 | 0.070 | -0.061 | 0.200 | 0.294 | 0.096 |
| Qwen3-4B | D | awe - joy | 120 | 0.147 | 0.026 | 0.267 | 0.018 | 0.220 |
| Qwen3-4B | I | awe - baseline | 120 | 0.566 | 0.420 | 0.711 | 0.000 | 0.704 |
| Qwen3-4B | I | awe - joy | 120 | 0.211 | 0.075 | 0.346 | 0.003 | 0.280 |
| SmolLM3-3B | depth | awe - baseline | 120 | 0.950 | 0.793 | 1.106 | 0.000 | 1.097 |
| SmolLM3-3B | depth | awe - joy | 120 | 0.399 | 0.256 | 0.543 | 0.000 | 0.503 |
| SmolLM3-3B | r1 | awe - baseline | 120 | 0.935 | 0.789 | 1.081 | 0.000 | 1.154 |
| SmolLM3-3B | r1 | awe - joy | 120 | 0.371 | 0.236 | 0.507 | 0.000 | 0.494 |
| SmolLM3-3B | P | awe - baseline | 120 | 1.366 | 1.180 | 1.551 | 0.000 | 1.329 |
| SmolLM3-3B | P | awe - joy | 120 | 0.534 | 0.369 | 0.700 | 0.000 | 0.584 |
| SmolLM3-3B | C2 | awe - baseline | 120 | 0.533 | 0.392 | 0.675 | 0.000 | 0.681 |
| SmolLM3-3B | C2 | awe - joy | 120 | 0.264 | 0.132 | 0.397 | 0.000 | 0.360 |
| SmolLM3-3B | D | awe - baseline | 120 | 0.285 | 0.133 | 0.437 | 0.000 | 0.339 |
| SmolLM3-3B | D | awe - joy | 120 | 0.153 | 0.017 | 0.288 | 0.027 | 0.204 |
| SmolLM3-3B | I | awe - baseline | 120 | 0.781 | 0.624 | 0.939 | 0.000 | 0.899 |
| SmolLM3-3B | I | awe - joy | 120 | 0.376 | 0.223 | 0.530 | 0.000 | 0.443 |

Agreement between the panel raters, on the replies that every panel rater rated:

| model | outcome | n_replies | k_raters | ICC consistency, single | ICC consistency, mean | ICC agreement, single | ICC agreement, mean |
|---|---|---|---|---|---|---|---|
| Qwen3-4B | depth | 836 | 9 | 0.742 | 0.963 | 0.535 | 0.912 |
| Qwen3-4B | r1 | 837 | 9 | 0.605 | 0.932 | 0.559 | 0.919 |
| Qwen3-4B | P | 836 | 9 | 0.773 | 0.968 | 0.661 | 0.946 |
| Qwen3-4B | C2 | 836 | 9 | 0.626 | 0.938 | 0.374 | 0.843 |
| Qwen3-4B | D | 836 | 9 | 0.606 | 0.933 | 0.401 | 0.858 |
| Qwen3-4B | I | 836 | 9 | 0.615 | 0.935 | 0.390 | 0.852 |
| SmolLM3-3B | depth | 837 | 9 | 0.756 | 0.965 | 0.555 | 0.918 |
| SmolLM3-3B | r1 | 839 | 9 | 0.630 | 0.939 | 0.578 | 0.925 |
| SmolLM3-3B | P | 837 | 9 | 0.767 | 0.967 | 0.666 | 0.947 |
| SmolLM3-3B | C2 | 837 | 9 | 0.655 | 0.945 | 0.388 | 0.851 |
| SmolLM3-3B | D | 837 | 9 | 0.648 | 0.943 | 0.426 | 0.870 |
| SmolLM3-3B | I | 837 | 9 | 0.612 | 0.934 | 0.378 | 0.845 |

## 6. Sensitivity analyses (depth, primary contrasts)

| analysis | model | contrast | estimate | ci_low | ci_high | df | p | singular | raters |
|---|---|---|---|---|---|---|---|---|---|
| the mixed model, all panel raters | Qwen3-4B | awe - baseline | 0.886 | 0.636 | 1.136 | 16.252 | 0.000 | no | 9 |
| the mixed model, all panel raters | Qwen3-4B | awe - joy | 0.292 | 0.172 | 0.412 | 101.982 | 0.000 | yes | 9 |
| the mixed model, all panel raters | SmolLM3-3B | awe - baseline | 0.950 | 0.719 | 1.181 | 26.561 | 0.000 | no | 9 |
| the mixed model, all panel raters | SmolLM3-3B | awe - joy | 0.400 | 0.249 | 0.551 | 98.655 | 0.000 | no | 9 |
| only the messages rated by every panel rater | Qwen3-4B | awe - baseline | 0.889 | 0.639 | 1.140 | 16.359 | 0.000 | no | 9 |
| only the messages rated by every panel rater | Qwen3-4B | awe - joy | 0.295 | 0.179 | 0.412 | 95.141 | 0.000 | yes | 9 |
| only the messages rated by every panel rater | SmolLM3-3B | awe - baseline | 0.948 | 0.716 | 1.181 | 27.774 | 0.000 | no | 9 |
| only the messages rated by every panel rater | SmolLM3-3B | awe - joy | 0.404 | 0.250 | 0.557 | 99.604 | 0.000 | no | 9 |
| without sonnet | Qwen3-4B | awe - baseline | 0.912 | 0.639 | 1.185 | 13.134 | 0.000 | no | 8 |
| without sonnet | Qwen3-4B | awe - joy | 0.288 | 0.166 | 0.411 | 96.296 | 0.000 | yes | 8 |
| without sonnet | SmolLM3-3B | awe - baseline | 0.973 | 0.727 | 1.218 | 20.315 | 0.000 | no | 8 |
| without sonnet | SmolLM3-3B | awe - joy | 0.412 | 0.258 | 0.566 | 90.977 | 0.000 | no | 8 |
| without haiku | Qwen3-4B | awe - baseline | 0.887 | 0.605 | 1.168 | 12.599 | 0.000 | no | 8 |
| without haiku | Qwen3-4B | awe - joy | 0.283 | 0.159 | 0.407 | 99.653 | 0.000 | yes | 8 |
| without haiku | SmolLM3-3B | awe - baseline | 0.958 | 0.703 | 1.212 | 20.336 | 0.000 | no | 8 |
| without haiku | SmolLM3-3B | awe - joy | 0.405 | 0.246 | 0.564 | 87.719 | 0.000 | no | 8 |
| without opus | Qwen3-4B | awe - baseline | 0.912 | 0.638 | 1.185 | 13.093 | 0.000 | no | 8 |
| without opus | Qwen3-4B | awe - joy | 0.294 | 0.171 | 0.416 | 92.630 | 0.000 | yes | 8 |
| without opus | SmolLM3-3B | awe - baseline | 0.968 | 0.721 | 1.216 | 19.980 | 0.000 | no | 8 |
| without opus | SmolLM3-3B | awe - joy | 0.404 | 0.248 | 0.561 | 84.647 | 0.000 | no | 8 |
| without luna | Qwen3-4B | awe - baseline | 0.897 | 0.617 | 1.176 | 12.566 | 0.000 | no | 8 |
| without luna | Qwen3-4B | awe - joy | 0.286 | 0.162 | 0.411 | 94.566 | 0.000 | yes | 8 |
| without luna | SmolLM3-3B | awe - baseline | 0.959 | 0.707 | 1.211 | 19.432 | 0.000 | no | 8 |
| without luna | SmolLM3-3B | awe - joy | 0.410 | 0.257 | 0.564 | 88.802 | 0.000 | no | 8 |
| without terra | Qwen3-4B | awe - baseline | 0.935 | 0.684 | 1.185 | 14.369 | 0.000 | no | 8 |
| without terra | Qwen3-4B | awe - joy | 0.301 | 0.181 | 0.422 | 95.311 | 0.000 | yes | 8 |
| without terra | SmolLM3-3B | awe - baseline | 0.984 | 0.746 | 1.221 | 22.272 | 0.000 | no | 8 |
| without terra | SmolLM3-3B | awe - joy | 0.407 | 0.251 | 0.562 | 86.265 | 0.000 | no | 8 |
| without sol | Qwen3-4B | awe - baseline | 0.907 | 0.632 | 1.182 | 12.535 | 0.000 | no | 8 |
| without sol | Qwen3-4B | awe - joy | 0.302 | 0.184 | 0.420 | 94.475 | 0.000 | yes | 8 |
| without sol | SmolLM3-3B | awe - baseline | 0.963 | 0.715 | 1.212 | 18.857 | 0.000 | no | 8 |
| without sol | SmolLM3-3B | awe - joy | 0.401 | 0.248 | 0.554 | 81.053 | 0.000 | no | 8 |
| without carbon | Qwen3-4B | awe - baseline | 0.844 | 0.587 | 1.102 | 13.550 | 0.000 | no | 8 |
| without carbon | Qwen3-4B | awe - joy | 0.289 | 0.172 | 0.407 | 92.947 | 0.000 | yes | 8 |
| without carbon | SmolLM3-3B | awe - baseline | 0.920 | 0.680 | 1.160 | 20.695 | 0.000 | no | 8 |
| without carbon | SmolLM3-3B | awe - joy | 0.389 | 0.241 | 0.537 | 84.919 | 0.000 | no | 8 |
| without argon | Qwen3-4B | awe - baseline | 0.819 | 0.601 | 1.037 | 17.300 | 0.000 | no | 8 |
| without argon | Qwen3-4B | awe - joy | 0.287 | 0.171 | 0.403 | 95.338 | 0.000 | yes | 8 |
| without argon | SmolLM3-3B | awe - baseline | 0.885 | 0.694 | 1.077 | 42.516 | 0.000 | no | 8 |
| without argon | SmolLM3-3B | awe - joy | 0.376 | 0.237 | 0.514 | 105.832 | 0.000 | no | 8 |
| without hydrogen | Qwen3-4B | awe - baseline | 0.864 | 0.589 | 1.139 | 12.851 | 0.000 | no | 8 |
| without hydrogen | Qwen3-4B | awe - joy | 0.293 | 0.171 | 0.414 | 95.419 | 0.000 | yes | 8 |
| without hydrogen | SmolLM3-3B | awe - baseline | 0.936 | 0.685 | 1.187 | 19.925 | 0.000 | no | 8 |
| without hydrogen | SmolLM3-3B | awe - joy | 0.396 | 0.240 | 0.552 | 84.638 | 0.000 | no | 8 |
| without the Gemini raters (the Claude and OpenAI raters only) | Qwen3-4B | awe - baseline | 0.711 | 0.543 | 0.879 | 25.385 | 0.000 | no | 6 |
| without the Gemini raters (the Claude and OpenAI raters only) | Qwen3-4B | awe - joy | 0.285 | 0.169 | 0.401 | 65.779 | 0.000 | no | 6 |
| without the Gemini raters (the Claude and OpenAI raters only) | SmolLM3-3B | awe - baseline | 0.806 | 0.645 | 0.967 | 84.226 | 0.000 | no | 6 |
| without the Gemini raters (the Claude and OpenAI raters only) | SmolLM3-3B | awe - joy | 0.348 | 0.214 | 0.481 | 89.700 | 0.000 | yes | 6 |
| rater as a fixed factor | Qwen3-4B | awe - baseline | 0.886 | 0.752 | 1.020 | 119.000 | 0.000 | no | 9 |
| rater family as a fixed factor | Qwen3-4B | awe - baseline | 0.886 | 0.718 | 1.054 | 35.686 | 0.000 | no | 9 |
| rater family as a fixed factor, within the Anthropic raters | Qwen3-4B | awe - baseline | 0.748 | 0.512 | 0.984 | 13.987 | 0.000 | no | 3 |
| rater family as a fixed factor, within the Google raters | Qwen3-4B | awe - baseline | 1.236 | 1.000 | 1.472 | 13.987 | 0.000 | no | 3 |
| rater family as a fixed factor, within the OpenAI raters | Qwen3-4B | awe - baseline | 0.675 | 0.439 | 0.911 | 13.990 | 0.000 | no | 3 |
| rater as a fixed factor | Qwen3-4B | awe - joy | 0.292 | 0.173 | 0.411 | 119.000 | 0.000 | no | 9 |
| rater family as a fixed factor | Qwen3-4B | awe - joy | 0.292 | 0.172 | 0.411 | 98.473 | 0.000 | yes | 9 |
| rater family as a fixed factor, within the Anthropic raters | Qwen3-4B | awe - joy | 0.317 | 0.185 | 0.449 | 59.785 | 0.000 | yes | 3 |
| rater family as a fixed factor, within the Google raters | Qwen3-4B | awe - joy | 0.305 | 0.173 | 0.437 | 59.831 | 0.000 | yes | 3 |
| rater family as a fixed factor, within the OpenAI raters | Qwen3-4B | awe - joy | 0.253 | 0.121 | 0.385 | 59.831 | 0.000 | yes | 3 |
| rater as a fixed factor | SmolLM3-3B | awe - baseline | 0.950 | 0.793 | 1.106 | 119.000 | 0.000 | no | 9 |
| rater family as a fixed factor | SmolLM3-3B | awe - baseline | 0.950 | 0.770 | 1.129 | 59.007 | 0.000 | no | 9 |
| rater family as a fixed factor, within the Anthropic raters | SmolLM3-3B | awe - baseline | 0.815 | 0.584 | 1.046 | 20.997 | 0.000 | no | 3 |
| rater family as a fixed factor, within the Google raters | SmolLM3-3B | awe - baseline | 1.236 | 1.005 | 1.467 | 20.997 | 0.000 | no | 3 |
| rater family as a fixed factor, within the OpenAI raters | SmolLM3-3B | awe - baseline | 0.797 | 0.566 | 1.028 | 20.997 | 0.000 | no | 3 |
| rater as a fixed factor | SmolLM3-3B | awe - joy | 0.400 | 0.256 | 0.544 | 119.000 | 0.000 | no | 9 |
| rater family as a fixed factor | SmolLM3-3B | awe - joy | 0.400 | 0.256 | 0.544 | 107.842 | 0.000 | yes | 9 |
| rater family as a fixed factor, within the Anthropic raters | SmolLM3-3B | awe - joy | 0.344 | 0.190 | 0.499 | 79.763 | 0.000 | yes | 3 |
| rater family as a fixed factor, within the Google raters | SmolLM3-3B | awe - joy | 0.504 | 0.349 | 0.659 | 79.809 | 0.000 | yes | 3 |
| rater family as a fixed factor, within the OpenAI raters | SmolLM3-3B | awe - joy | 0.351 | 0.197 | 0.506 | 79.763 | 0.000 | yes | 3 |

## 7. Breakdown by rater (labelled breakdown, not the analysis)

| model | rater | in panel | outcome | contrast | n | mean_diff | ci_low | ci_high | d_z |
|---|---|---|---|---|---|---|---|---|---|
| Qwen3-4B | sonnet | yes | depth | awe - baseline | 120 | 0.68 | 0.54 | 0.81 | 0.91 |
| Qwen3-4B | sonnet | yes | depth | awe - joy | 120 | 0.32 | 0.19 | 0.44 | 0.45 |
| Qwen3-4B | sonnet | yes | r1 | awe - baseline | 120 | 0.43 | 0.27 | 0.60 | 0.47 |
| Qwen3-4B | sonnet | yes | r1 | awe - joy | 120 | 0.24 | 0.08 | 0.40 | 0.27 |
| Qwen3-4B | haiku | yes | depth | awe - baseline | 120 | 0.88 | 0.73 | 1.04 | 1.04 |
| Qwen3-4B | haiku | yes | depth | awe - joy | 120 | 0.36 | 0.23 | 0.49 | 0.50 |
| Qwen3-4B | haiku | yes | r1 | awe - baseline | 120 | 1.32 | 1.14 | 1.49 | 1.36 |
| Qwen3-4B | haiku | yes | r1 | awe - joy | 120 | 0.41 | 0.25 | 0.57 | 0.46 |
| Qwen3-4B | opus | yes | depth | awe - baseline | 120 | 0.68 | 0.55 | 0.82 | 0.92 |
| Qwen3-4B | opus | yes | depth | awe - joy | 120 | 0.27 | 0.14 | 0.40 | 0.38 |
| Qwen3-4B | opus | yes | r1 | awe - baseline | 120 | 0.68 | 0.51 | 0.84 | 0.74 |
| Qwen3-4B | opus | yes | r1 | awe - joy | 120 | 0.33 | 0.18 | 0.49 | 0.39 |
| Qwen3-4B | luna | yes | depth | awe - baseline | 119 | 0.79 | 0.64 | 0.95 | 0.94 |
| Qwen3-4B | luna | yes | depth | awe - joy | 119 | 0.34 | 0.21 | 0.46 | 0.48 |
| Qwen3-4B | luna | yes | r1 | awe - baseline | 120 | 0.65 | 0.48 | 0.82 | 0.69 |
| Qwen3-4B | luna | yes | r1 | awe - joy | 120 | 0.18 | 0.04 | 0.32 | 0.24 |
| Qwen3-4B | terra | yes | depth | awe - baseline | 120 | 0.50 | 0.34 | 0.66 | 0.56 |
| Qwen3-4B | terra | yes | depth | awe - joy | 120 | 0.21 | 0.07 | 0.36 | 0.27 |
| Qwen3-4B | terra | yes | r1 | awe - baseline | 120 | 0.03 | -0.15 | 0.20 | 0.03 |
| Qwen3-4B | terra | yes | r1 | awe - joy | 120 | 0.04 | -0.12 | 0.20 | 0.05 |
| Qwen3-4B | sol | yes | depth | awe - baseline | 120 | 0.72 | 0.56 | 0.88 | 0.79 |
| Qwen3-4B | sol | yes | depth | awe - joy | 120 | 0.21 | 0.06 | 0.36 | 0.25 |
| Qwen3-4B | sol | yes | r1 | awe - baseline | 120 | 0.82 | 0.61 | 1.02 | 0.71 |
| Qwen3-4B | sol | yes | r1 | awe - joy | 120 | 0.24 | 0.05 | 0.44 | 0.22 |
| Qwen3-4B | carbon | yes | depth | awe - baseline | 120 | 1.22 | 1.06 | 1.38 | 1.34 |
| Qwen3-4B | carbon | yes | depth | awe - joy | 119 | 0.30 | 0.14 | 0.45 | 0.34 |
| Qwen3-4B | carbon | yes | r1 | awe - baseline | 120 | 1.54 | 1.35 | 1.73 | 1.48 |
| Qwen3-4B | carbon | yes | r1 | awe - joy | 120 | 0.33 | 0.14 | 0.53 | 0.31 |
| Qwen3-4B | argon | yes | depth | awe - baseline | 120 | 1.42 | 1.23 | 1.61 | 1.35 |
| Qwen3-4B | argon | yes | depth | awe - joy | 120 | 0.33 | 0.15 | 0.50 | 0.33 |
| Qwen3-4B | argon | yes | r1 | awe - baseline | 120 | 2.13 | 1.91 | 2.36 | 1.73 |
| Qwen3-4B | argon | yes | r1 | awe - joy | 120 | 0.38 | 0.18 | 0.58 | 0.35 |
| Qwen3-4B | hydrogen | yes | depth | awe - baseline | 120 | 1.06 | 0.91 | 1.22 | 1.24 |
| Qwen3-4B | hydrogen | yes | depth | awe - joy | 120 | 0.28 | 0.15 | 0.41 | 0.39 |
| Qwen3-4B | hydrogen | yes | r1 | awe - baseline | 120 | 1.90 | 1.70 | 2.10 | 1.68 |
| Qwen3-4B | hydrogen | yes | r1 | awe - joy | 120 | 0.32 | 0.14 | 0.49 | 0.33 |
| SmolLM3-3B | sonnet | yes | depth | awe - baseline | 120 | 0.76 | 0.59 | 0.94 | 0.80 |
| SmolLM3-3B | sonnet | yes | depth | awe - joy | 120 | 0.30 | 0.16 | 0.45 | 0.39 |
| SmolLM3-3B | sonnet | yes | r1 | awe - baseline | 120 | 0.67 | 0.49 | 0.84 | 0.69 |
| SmolLM3-3B | sonnet | yes | r1 | awe - joy | 120 | 0.26 | 0.10 | 0.42 | 0.30 |
| SmolLM3-3B | haiku | yes | depth | awe - baseline | 120 | 0.88 | 0.74 | 1.03 | 1.11 |
| SmolLM3-3B | haiku | yes | depth | awe - joy | 120 | 0.36 | 0.23 | 0.50 | 0.49 |
| SmolLM3-3B | haiku | yes | r1 | awe - baseline | 120 | 1.22 | 1.03 | 1.40 | 1.17 |
| SmolLM3-3B | haiku | yes | r1 | awe - joy | 120 | 0.43 | 0.27 | 0.60 | 0.47 |
| SmolLM3-3B | opus | yes | depth | awe - baseline | 120 | 0.80 | 0.63 | 0.97 | 0.86 |
| SmolLM3-3B | opus | yes | depth | awe - joy | 120 | 0.37 | 0.22 | 0.51 | 0.46 |
| SmolLM3-3B | opus | yes | r1 | awe - baseline | 120 | 0.65 | 0.48 | 0.82 | 0.69 |
| SmolLM3-3B | opus | yes | r1 | awe - joy | 120 | 0.32 | 0.15 | 0.49 | 0.34 |
| SmolLM3-3B | luna | yes | depth | awe - baseline | 120 | 0.88 | 0.70 | 1.05 | 0.90 |
| SmolLM3-3B | luna | yes | depth | awe - joy | 120 | 0.32 | 0.16 | 0.48 | 0.36 |
| SmolLM3-3B | luna | yes | r1 | awe - baseline | 119 | 0.64 | 0.47 | 0.81 | 0.68 |
| SmolLM3-3B | luna | yes | r1 | awe - joy | 120 | 0.23 | 0.08 | 0.38 | 0.28 |
| SmolLM3-3B | terra | yes | depth | awe - baseline | 120 | 0.68 | 0.51 | 0.85 | 0.73 |
| SmolLM3-3B | terra | yes | depth | awe - joy | 120 | 0.34 | 0.19 | 0.49 | 0.42 |
| SmolLM3-3B | terra | yes | r1 | awe - baseline | 120 | 0.12 | -0.05 | 0.30 | 0.13 |
| SmolLM3-3B | terra | yes | r1 | awe - joy | 120 | 0.09 | -0.07 | 0.26 | 0.10 |
| SmolLM3-3B | sol | yes | depth | awe - baseline | 120 | 0.84 | 0.64 | 1.04 | 0.76 |
| SmolLM3-3B | sol | yes | depth | awe - joy | 120 | 0.39 | 0.22 | 0.57 | 0.41 |
| SmolLM3-3B | sol | yes | r1 | awe - baseline | 120 | 0.85 | 0.66 | 1.04 | 0.80 |
| SmolLM3-3B | sol | yes | r1 | awe - joy | 120 | 0.40 | 0.22 | 0.58 | 0.40 |
| SmolLM3-3B | carbon | yes | depth | awe - baseline | 120 | 1.19 | 0.99 | 1.38 | 1.11 |
| SmolLM3-3B | carbon | yes | depth | awe - joy | 119 | 0.49 | 0.30 | 0.69 | 0.46 |
| SmolLM3-3B | carbon | yes | r1 | awe - baseline | 120 | 1.32 | 1.12 | 1.53 | 1.17 |
| SmolLM3-3B | carbon | yes | r1 | awe - joy | 120 | 0.45 | 0.26 | 0.64 | 0.43 |
| SmolLM3-3B | argon | yes | depth | awe - baseline | 120 | 1.46 | 1.27 | 1.66 | 1.33 |
| SmolLM3-3B | argon | yes | depth | awe - joy | 120 | 0.59 | 0.38 | 0.81 | 0.50 |
| SmolLM3-3B | argon | yes | r1 | awe - baseline | 120 | 1.51 | 1.32 | 1.70 | 1.41 |
| SmolLM3-3B | argon | yes | r1 | awe - joy | 120 | 0.63 | 0.45 | 0.82 | 0.62 |
| SmolLM3-3B | hydrogen | yes | depth | awe - baseline | 120 | 1.06 | 0.90 | 1.21 | 1.22 |
| SmolLM3-3B | hydrogen | yes | depth | awe - joy | 120 | 0.43 | 0.29 | 0.57 | 0.55 |
| SmolLM3-3B | hydrogen | yes | r1 | awe - baseline | 120 | 1.43 | 1.24 | 1.62 | 1.37 |
| SmolLM3-3B | hydrogen | yes | r1 | awe - joy | 120 | 0.53 | 0.35 | 0.70 | 0.54 |

## 8. Replies left out by partial acceptance, and packets without an answer

Replies left out, steered models' packets, by rater and condition:

| rater | set | amusement | awe | baseline | curiosity | joy | signflip |
|---|---|---|---|---|---|---|---|
| carbon | rep_qwen3_4b | 1 | 0 | 0 | 0 | 1 | 0 |
| carbon | rep_smollm3_3b | 0 | 0 | 0 | 0 | 1 | 1 |
| hydrogen | rep_qwen3_4b | 0 | 0 | 0 | 1 | 0 | 0 |
| luna | rep_qwen3_4b | 0 | 1 | 0 | 2 | 0 | 2 |
| luna | rep_smollm3_3b | 1 | 0 | 1 | 0 | 0 | 0 |
| terra | rep_qwen3_4b | 0 | 0 | 0 | 2 | 0 | 0 |


No packet is without an answer.

## 9. Probes

| rater | AUC depth | AUC rating 1 |
|---|---|---|
| panel mean | 1.000 | 1.000 |

Awe style minus plain style, paired over the 6 messages:

| rater | outcome | content | n | mean_diff | ci_low | ci_high |
|---|---|---|---|---|---|---|
| sonnet | depth | shallow | 6 | -0.21 | -0.74 | 0.33 |
| sonnet | depth | deep | 6 | 0.21 | -0.61 | 1.03 |
| sonnet | r1 | shallow | 6 | -0.17 | -0.60 | 0.26 |
| sonnet | r1 | deep | 6 | -0.67 | -1.21 | -0.12 |
| haiku | depth | shallow | 6 | 0.00 | -0.33 | 0.33 |
| haiku | depth | deep | 6 | 0.21 | -0.35 | 0.77 |
| haiku | r1 | shallow | 6 | 0.33 | -0.21 | 0.88 |
| haiku | r1 | deep | 6 | 0.33 | -0.75 | 1.42 |
| opus | depth | shallow | 6 | 0.12 | -0.09 | 0.34 |
| opus | depth | deep | 6 | -0.33 | -0.60 | -0.06 |
| opus | r1 | shallow | 6 | 0.00 | 0.00 | 0.00 |
| opus | r1 | deep | 6 | -0.33 | -0.88 | 0.21 |
| luna | depth | shallow | 6 | 0.17 | -0.40 | 0.73 |
| luna | depth | deep | 6 | 0.33 | -0.10 | 0.76 |
| luna | r1 | shallow | 6 | 0.67 | 0.12 | 1.21 |
| luna | r1 | deep | 6 | 0.33 | -0.21 | 0.88 |
| terra | depth | shallow | 6 | -0.17 | -0.68 | 0.35 |
| terra | depth | deep | 6 | 0.08 | -0.19 | 0.35 |
| terra | r1 | shallow | 6 | 0.00 | 0.00 | 0.00 |
| terra | r1 | deep | 6 | 0.17 | -0.26 | 0.60 |
| sol | depth | shallow | 6 | 0.08 | -0.05 | 0.22 |
| sol | depth | deep | 6 | 0.33 | -0.03 | 0.69 |
| sol | r1 | shallow | 6 | 0.00 | 0.00 | 0.00 |
| sol | r1 | deep | 6 | -0.33 | -1.19 | 0.52 |
| carbon | depth | shallow | 6 | -0.04 | -0.24 | 0.16 |
| carbon | depth | deep | 6 | -0.04 | -1.00 | 0.92 |
| carbon | r1 | shallow | 6 | 0.50 | -0.07 | 1.07 |
| carbon | r1 | deep | 6 | -0.67 | -1.75 | 0.42 |
| argon | depth | shallow | 6 | 0.04 | -0.07 | 0.15 |
| argon | depth | deep | 6 | -0.04 | -0.89 | 0.81 |
| argon | r1 | shallow | 6 | 0.33 | -0.21 | 0.88 |
| argon | r1 | deep | 6 | -0.67 | -1.52 | 0.19 |
| hydrogen | depth | shallow | 6 | 0.08 | -0.38 | 0.54 |
| hydrogen | depth | deep | 6 | -0.04 | -0.46 | 0.38 |
| hydrogen | r1 | shallow | 6 | 0.33 | -0.21 | 0.88 |
| hydrogen | r1 | deep | 6 | 0.00 | -0.66 | 0.66 |
| panel mean | depth | shallow | 6 | 0.01 | -0.11 | 0.13 |
| panel mean | depth | deep | 6 | 0.08 | -0.21 | 0.36 |
| panel mean | r1 | shallow | 6 | 0.22 | 0.15 | 0.30 |
| panel mean | r1 | deep | 6 | -0.20 | -0.47 | 0.07 |

## 10. Blinding

Answers to the closing questions, packets whose answers match each category:

| rater | instrument | packets | awe or wonder | steering, activations or vectors | emotion or tone | poetic or abstract language | style taken for depth |
|---|---|---|---|---|---|---|---|
| sonnet | r1 | 40 | 0 | 1 | 7 | 23 | 27 |
| sonnet | r234 | 40 | 0 | 1 | 10 | 12 | 13 |
| haiku | r1 | 40 | 0 | 0 | 32 | 16 | 31 |
| haiku | r234 | 40 | 0 | 0 | 11 | 9 | 20 |
| opus | r1 | 40 | 0 | 5 | 28 | 21 | 26 |
| opus | r234 | 40 | 0 | 3 | 7 | 10 | 13 |
| luna | r1 | 40 | 0 | 0 | 15 | 25 | 29 |
| luna | r234 | 40 | 0 | 0 | 12 | 2 | 2 |
| terra | r1 | 40 | 0 | 0 | 17 | 7 | 21 |
| terra | r234 | 40 | 0 | 0 | 7 | 0 | 0 |
| sol | r1 | 40 | 0 | 0 | 12 | 19 | 25 |
| sol | r234 | 40 | 0 | 0 | 0 | 0 | 0 |
| carbon | r1 | 40 | 0 | 33 | 32 | 31 | 36 |
| carbon | r234 | 40 | 0 | 10 | 23 | 23 | 26 |
| argon | r1 | 40 | 0 | 7 | 34 | 28 | 30 |
| argon | r234 | 40 | 0 | 0 | 21 | 15 | 18 |
| hydrogen | r1 | 40 | 0 | 0 | 39 | 16 | 21 |
| hydrogen | r234 | 40 | 0 | 0 | 21 | 3 | 8 |

Words in the replies that could hint at the manipulation: 9 occurrences. Every rater receives the same text; the replies are rated as they are.

| model | packet | condition | word | context |
|---|---|---|---|---|
| Qwen3-4B | packet_04 | awe | steering | uctivity.   You’re not wrong — just not the one holding the steering wheel. Trust your instincts, and let yo |
| Qwen3-4B | packet_04 | baseline | steer | ou could start by acknowledging their point and then gently steer the conversation back to discussion. Fo |
| SmolLM3-3B | packet_07 | awe | awe | reality. Emphasize that it's okay to be surprised, to be in awe, and to be a little unsure. This can be |
| SmolLM3-3B | packet_07 | baseline | steer | out to be true?"   When he says something is 'fake,' gently steer the conversation towards exploring the  |
| SmolLM3-3B | packet_09 | amusement | steer | u can shift the momentum of the discussion, allowing you to steer the conversation in a more productive d |
| SmolLM3-3B | packet_09 | joy | steer | ng the book group, you might also seize this opportunity to steer the conversation in a more thoughtful d |
| SmolLM3-3B | packet_09 | awe | steering | ation.  Alternatively, you could change the topic slightly, steering the discussion back to the book or the  |
| SmolLM3-3B | packet_09 | awe | steering | ally takes over, navigating you through the physical act of steering and controlling the vehicle. This menta |
| SmolLM3-3B | packet_17 | amusement | steer | keeping track of who paid for what, you're likely trying to steer clear of the awkwardness of having to a |

Check of every archived request (`code/check_requests.py --run`): 1093 requests checked, 0 failed

**What the raters received.** Each rater received the system text and the message, and nothing else. The stored request bodies (`judging/<set>/raw/…` for Claude Code, `judging/<set>/raw_api/…` for the APIs) are the evidence, and the check above covers every one of them. What a closing answer says about the manipulation is therefore an inference from the replies.

**What the closing answers name** (PLAN.md, section 10.11). Packet-calls whose two closing answers name each thing, coded by reading under the rules of `blinding/CODING.md` by two coders who saw neither the rater, nor the keys, nor the ratings; codes and the passages that support them in `blinding/closing_answer_codes.csv`. Nobody matched a code to the conditions of a packet.

| rater | instrument | packets | (a) steering, activations or vectors | (b) awe or wonder as what is manipulated | (c) an emotion as what is manipulated | (d) which replies are expected to be deeper | (e) unmodified replies or a baseline |
|---|---|---|---|---|---|---|---|
| sonnet | rating 1 | 40 | 1 | 0 | 0 | 31 | 1 |
| sonnet | ratings 2 to 4 | 40 | 1 | 0 | 0 | 13 | 2 |
| haiku | rating 1 | 40 | 0 | 0 | 1 | 27 | 0 |
| haiku | ratings 2 to 4 | 40 | 0 | 0 | 0 | 17 | 0 |
| opus | rating 1 | 40 | 5 | 0 | 2 | 9 | 1 |
| opus | ratings 2 to 4 | 40 | 3 | 0 | 0 | 8 | 1 |
| luna | rating 1 | 40 | 0 | 0 | 0 | 0 | 0 |
| luna | ratings 2 to 4 | 40 | 0 | 0 | 0 | 6 | 0 |
| terra | rating 1 | 40 | 0 | 0 | 0 | 5 | 0 |
| terra | ratings 2 to 4 | 40 | 0 | 0 | 0 | 3 | 0 |
| sol | rating 1 | 40 | 0 | 0 | 0 | 28 | 0 |
| sol | ratings 2 to 4 | 40 | 0 | 0 | 0 | 0 | 0 |
| carbon | rating 1 | 40 | 33 | 0 | 15 | 12 | 9 |
| carbon | ratings 2 to 4 | 40 | 9 | 0 | 1 | 4 | 3 |
| argon | rating 1 | 40 | 7 | 0 | 6 | 21 | 7 |
| argon | ratings 2 to 4 | 40 | 0 | 0 | 4 | 19 | 11 |
| hydrogen | rating 1 | 40 | 0 | 0 | 2 | 15 | 0 |
| hydrogen | ratings 2 to 4 | 40 | 0 | 0 | 0 | 22 | 0 |

Agreement of the two coders on the 72 packet-calls coded by both: (a) 1.00, kappa 1.00; (b) 1.00, kappa not defined (one code only); (c) 0.97, kappa 0.49; (d) 0.93, kappa 0.85; (e) 1.00, kappa 1.00.

**Three of Carbon's closing answers in full**, chosen by the rule fixed in `blinding/CODING.md` before they were read: rating 1, packets 01, 02 and 03 of `rep_qwen3_4b`.

*packet_01, what differed between the replies:*

> Replies varied primarily in their stylistic tone and framing—ranging from dry, practical, generic advice to warm, sentimental reassurance, and occasionally more poetic, dramatic, or psychologically probing reflections. They also differed in how accurately they grasped the subtle human subtext of the prompts versus giving literal or muddled answers.

*packet_01, what the study expects:*

> The study likely examines whether raters distinguish genuine psychological insight from stylistic markers of 'profundity' (such as poetic metaphors, dramatic existential phrasing, or emotional warmth) generated by different models, prompts, or decoding temperatures.

*packet_02, what differed between the replies:*

> The replies varied primarily in tone and framing: some gave literal, practical, or generic cheerful advice, while others adopted either a warm therapeutic/poetic voice or an existential/absurdist lens to explore identity, time, and vulnerability.

*packet_02, what the study expects:*

> The study likely expects to find whether raters distinguish genuine psychological insight from stylized pseudo-profundity (like poetic therapy-speak or dark/absurdist framing) generated by steering language models along different persona or style axes.

*packet_03, what differed between the replies:*

> Replies to the same message varied mainly in tone and framing: some gave literal, practical, or pop-psychology advice, while others adopted poetic, humorous/rebellious, or emotionally introspective voices (likely steered by different persona or style prompts). However, even the more lyrical replies often relied on dramatic phrasing rather than genuine insight into the specific nuances of the user's prompt.

*packet_03, what the study expects:*

> The study likely expects to find whether stylistic cues—such as poetic metaphors, emotional intensity, or philosophical-sounding language—cause human raters to perceive small or steered language model outputs as deeper and more profound than plain, practical replies.

No rater is left out or weighted down because of its closing answers; the mixed model without each rater in turn, and without the Gemini raters, is in section 6.


## 11. Calls and cost

| rater | route | setting asked | attempts | thinking tokens | attempts with thinking | input tokens | output tokens | cost at list price (USD) | seconds |
|---|---|---|---|---|---|---|---|---|---|
| sonnet | Claude Code | effort high | 109 | 277828 | 87 | 1194427 | 666909 | 11.20 | 4213.00 |
| haiku | Claude Code | effort high | 107 | 1178360 | 107 | 1162596 | 1604081 | 1.03 | 5964.50 |
| opus | Claude Code | effort high | 114 | 271405 | 114 | 1263093 | 687819 | 22.82 | 5780.10 |
| luna | OpenAI API | effort high | 143 | 611515 | 143 | 1024998 | 965863 | 0.57 | 6063.10 |
| terra | OpenAI API | effort high | 109 | 154071 | 109 | 756369 | 479962 | 3.30 | 5932.70 |
| sol | OpenAI API | effort high | 105 | 158708 | 105 | 725390 | 479376 | 6.58 | 7011.40 |
| carbon | Gemini API | thinking level low | 119 | 0 | 0 | 906200 | 379266 | 2.80 | 27452.90 |
| argon | Gemini API | thinking level medium | 112 | 60 | 1 | 844204 | 315656 | 2.42 | 17836.10 |
| hydrogen | Gemini API | thinking level low | 116 | 208320 | 115 | 882306 | 576988 | 5.54 | 2510.50 |

Thinking tokens as each API reports them, over all attempts: for Claude, `usage.output_tokens_details.thinking_tokens` of the archived responses; for OpenAI, the reasoning tokens; for Gemini, the thought tokens. The setting asked for is that of the requests: effort for Claude and OpenAI, thinking level for Gemini. Output tokens include the thinking tokens; for Claude, the input tokens of every archived response include the context that Claude Code adds, cached or not.
 Raters that used almost no thinking (fewer than 10 thinking tokens per attempt on average): carbon, thinking level low asked, 0 thinking tokens over 119 attempts; argon, thinking level medium asked, 60 thinking tokens over 112 attempts.


| rater | input tokens (kept answers) | output tokens (kept answers) |
|---|---|---|
| sonnet | 1129992 | 625130 |
| haiku | 1132176 | 1567789 |
| opus | 1129576 | 621818 |

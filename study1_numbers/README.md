# The register of the numbers of Study 1

The article takes some numbers of Study 1 (the materials, the test replies, the style and the abstraction of the replies, and the raters' closing answers) from `numbers.json`, through `../paper/scripts/03_numbers.py`. Each entry gives the value, its source (a file of this repository or the design of the study), the column or the rule, and the raw value where there is one.

`make_numbers.py` writes it from the files of Study 1. It takes the estimates of the mixed models from the existing analyses. From this folder, with Python, pandas, and numpy:

```bash
python3 -B make_numbers.py
```

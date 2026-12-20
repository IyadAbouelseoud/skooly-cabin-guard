# models/

Put the Edge Impulse `.eim` file(s) here on the board, then `chmod +x models/*.eim` and set
`"detector": "eim"` and `"eim_model": "<file>.eim"` in `config/policy.json`.

`.eim` files are not committed (`.gitignore`, CI hygiene check). Record each file's name and SHA-256 in
`docs/MODEL_CARD.md` and the benchmark in `results/benchmark.csv` (`scripts/benchmark.py`).

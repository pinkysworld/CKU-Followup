# CKU-Followup

Code, data and results for

> M. Nguyen, "Does Structural Opacity Measure Computational Knightian Uncertainty? An External Validation of File-Level Security Prediction," manuscript under review at the *International Journal of Research in Computing* (IJRC), 2026.

This repository is the follow-up to the Computational Knightian Uncertainty (CKU) paper and its toolkit, [CKU-Sim](https://github.com/pinkysworld/CKU-Sim). It re-evaluates the structural-opacity proxy introduced there against conventional size, history and structure baselines on an external file-level security-event holdout.

## What is here

| Path | Content |
|---|---|
| `data/processed/`, `data/results/` | Frozen historical panels and experiment outputs (e01–e26), unchanged from CKU-Sim |
| `experiments/` | The 26 historical experiment scripts, for inspection and inventory |
| `cku_sim/` | Helper modules required by the revision code (not the full CKU-Sim package) |
| `revision/` | Reanalysis scripts, tests, pinned requirements, results and figures reported in the manuscript |
| `stress_tests/` | Exploratory stress tests (manuscript Section 4.7, Supplement S7), with results and an independent rerun |

## Reproduce the reanalysis

Python 3.12:

```bash
python -m pip install -r revision/requirements.txt
python -m unittest discover -s revision -p 'test_*.py' -v
python revision/run_all.py --workers 4
```

Details and scope: `REPRODUCIBILITY.md`.

## Reproduce the stress tests

Python 3.11, from `stress_tests/`:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python code/task_a.py --task all --bootstrap 2000 --placebo-replicates 499 --noise-replicates 100 --seed 20261212
python code/task_a_checks.py
```

All data inputs are verified by SHA-256 before the analysis. Confidential peer-review documents (manuscript drafts, reviewer comments, review registers) that were part of the frozen review package are not published here; the verifier marks them as withheld. The document-audit scripts (`task_d_*`) need those documents and therefore cannot be rerun from this repository.

## Scope

The reanalysis uses an already inspected holdout. Snapshots were selected through mapped future security events, so prevalence, calibration and pooled discrimination describe that event-selected population. Numerical reproduction does not validate data collection or a causal interpretation. See the manuscript for limitations.

## Citation and licence

See `CITATION.cff`. Code is released under the MIT licence (`LICENSE`).

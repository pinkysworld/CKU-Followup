# Confidential reviewer reproduction supplement

This directory accompanies **Structural Opacity and Prediction Error in File-Level Security-Event Models: An External Validation Reanalysis**. Its local package identifier is `cku-revision-2026-12`; this is not a public release tag or DOI.

The copy supports the reported retrospective revision from frozen inputs. It contains unchanged historical processed tables and result directories, the revision calculations and tests, retained revision outputs, figures, and the exact-source compression archive. Historical experiments e01–e26 are supplied for inspection and inventory. Their full collection package, raw network caches and additional execution dependencies are not included here; running every historical script is outside this minimal copy's reproduction claim.

## Reproduce the revision

Use Python 3.12 and the pinned scientific dependencies in a writable extraction. From this directory:

```bash
python -m pip install -r revision/requirements.txt
python -m unittest discover -s revision -p 'test_*.py' -v
python revision/run_all.py --workers 4
```

Installing dependencies can require internet access. Once dependencies are installed, the default revision calculations use packaged inputs and do not query live advisory services or source repositories. The compression step reads `revision/results/measurement_source_archive.zip`; `--workers 1` reduces concurrent compressor memory use. Detailed commands and scientific scope are in `REPRODUCIBILITY.md`.

## Contents

- `data/processed/` and `data/results/`: frozen historical data and outputs, copied without content changes.
- `revision/`: scientific scripts, fourteen targeted tests, pinned requirements and an offline runner.
- `revision/results/`: delivered numerical outputs, manifests, resampling draws and the exact-source archive.
- `revision/figures/`: figure data and exported figures.
- `experiments/`: twenty-six historical experiment scripts and their supplied configurations, retained for inspection and inventory.
- `cku_sim/`: only the helper modules needed by the revision tests; this is not the full original software package.

## Review status and attribution

This is a confidential peer-review copy with explicit author identifiers and identifying provenance documents withheld. Numerical/source data and third-party source notices are unchanged. The full original repository, original licence, authorship and complete provenance are preserved in the separate master materials supplied to the author/editor. One historical experiment's opening attribution docstring is anonymized here; its executable code is unchanged. Read `REVIEW_USE_NOTICE.md` before distributing this copy.

The revision uses an already inspected holdout and cannot create independent human labels, a new evaluation cohort, a preregistration record or completed future observation windows. Numerical reproduction is distinct from validation of data collection or causal interpretation.

# Reproducing the confidential reviewer copy

## Environment and inputs

The delivered calculations used Python 3.12.16 with the pinned versions in `revision/requirements.txt`: NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, scikit-learn 1.8.0, zstandard 0.25.0 and matplotlib 3.10.8. Platform and native-library changes can produce small floating-point or compressed-size differences. Exact source-byte hashes are recorded separately.

Historical inputs reside in `data/processed/` and `data/results/`. Input hashes are in `revision/results/supporting_input_sha256.csv` and `prediction_summary.json`. The compression archive, source manifests and licence manifest are in the same results directory. The supplied archive contains 8,443 deduplicated source blobs with their original third-party notices and supports 9,263 held-out observations at sixteen source commits.

This minimal copy contains two original helper modules and neutral package initializers. It is intentionally not an installable replacement for the complete original package. Run commands from this directory; do not use `pip install -e .` here.

## Commands

```bash
python -m pip install -r revision/requirements.txt
python -m unittest discover -s revision -p 'test_*.py' -v
python revision/recompute_compressors.py --workers 4
python revision/reanalyze_prediction.py --bootstrap 2000 --band-bootstrap 1000
python revision/reanalyze_supporting.py --bootstrap 10000 --analysis-as-of 2026-12-12
python revision/prepare_exhibits.py
```

The convenience command `python revision/run_all.py --workers 4` executes the tests and the four scientific steps in that order. The runner records its steps in `revision/results/reproduction_run.json`. Its `--skip-compression` option uses the delivered compressor results and records that reduced scope. The optional source-fetch mode is unnecessary for offline reproduction.

Commands overwrite their corresponding revision result files and regenerated figures in the writable extraction. Keep the delivered archive or use another extraction if comparing original and regenerated output hashes. None of these commands should overwrite the frozen historical data directories.

## Scientific scope

Prediction inference uses 2,000 paired repository and linked file/advisory bootstrap draws, 1,000 draws for bands, the disclosed finite repository score exchanges and specified Holm families. Actual fitted model predictions remain fixed within resamples; the retrospective holdout-prevalence oracle re-estimates prevalence in each draw. Intervals omit training, model-selection and label uncertainty. The main revision seed is 20261212; derived choices are recorded in scripts and manifests.

Supporting analyses use 10,000 repository-bootstrap draws and four-repository sign-flip sensitivity for the intervention. The fixed date 2026-12-12 is an administrative maturity bound, not a verified historical advisory-extraction cutoff. The later-event selection, unmatched baseline characteristics, one pre-change observation and incomplete five-year windows preclude a causal interpretation. Both outcome horizons and the calendar-complete sensitivity remain available.

The exact-source recompression uses gzip level 9 with a zero timestamp, LZMA preset 9 and zstd level 22. Compression ratios are not clipped at one. File/source licences are preserved inside the source archive. Computational agreement does not validate an uncertainty construct.

Historical scripts e01–e26 are provided for inspection and to regenerate the inventory. They may import omitted collection modules or depend on external data and optional libraries. The current offline scripts reproduce and extend the supplied panels; this copy makes no claim to rerun all historical internet collection workflows.

The fourteen targeted tests were run from this minimal copy when preparing it. Expensive numerical analyses were not repeated merely to assemble the anonymized copy; scientific outputs were carried over unchanged and hash-compared with the revised master repository. Full run and independent arithmetic records are supplied elsewhere in the review materials.

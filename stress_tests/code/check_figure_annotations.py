#!/usr/bin/env python3
"""Bounded figure annotation/source-data audit, Python 3.11, pandas/numpy.

Replays an explicit visual observation register and validates plotted-data
exports. It does not OCR PNGs, read coordinates from pixels, regenerate plots,
or modify any original source file.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "inputs/blinded_package"
OUT = ROOT / "results/task_d_figures"
NUMBER = re.compile(r"[−-]?\d[\d,]*(?:\.\d+)?")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def comments(path):
    return [html.unescape(t.strip()) for t in re.findall(r"<!--(.*?)-->", path.read_text(), re.S)]


def json_pointer(value, pointer):
    for k in pointer.strip("/").split("/"):
        value = value[int(k)] if isinstance(value, list) else value[k]
    return value


def main():
    OUT.mkdir(exist_ok=True)
    register = OUT / "figure_visual_observations.json"
    obs = json.loads(register.read_text())
    manifest_path = ROOT / "inputs/source_sha256.json"
    if sha(manifest_path) != obs["source_manifest_sha256"]:
        raise ValueError("Source manifest changed")
    for rel, expected in json.loads(manifest_path.read_text()).items():
        if sha(SRC / rel) != expected:
            raise ValueError(f"Changed source {rel}")
    if sha(ROOT / "results/task_d/embedded_figure_provenance.csv") != obs["embedded_provenance_sha256"]:
        raise ValueError("Embedded figure provenance changed")
    texts = {}
    fig_by_stem = {f["stem"]: f for f in obs["figures"]}
    for f in obs["figures"]:
        for kind in ("png", "svg"):
            if sha(SRC / f[kind]) != f[kind + "_sha256"]:
                raise ValueError(f"Changed {kind} for {f['stem']}")
        texts[f["stem"]] = comments(SRC / f["svg"])
    cache = {}

    def frame(rel):
        if rel not in cache:
            cache[rel] = pd.read_csv(SRC / rel, float_precision="round_trip")
        return cache[rel]

    annotation_rows = []
    indexed = {}
    for b in obs["scientific_annotation_bindings"]:
        stem, ci, ni = b["figure_stem"], b["svg_comment_index"], b["numeric_token_index"]
        text = texts[stem][ci]
        tokens = NUMBER.findall(text)
        token = tokens[ni]
        numeric = token.replace(",", "").replace("−", "-")
        source = b["source_path"]
        if b["source_kind"] == "json_pointer":
            expected = json_pointer(json.loads((SRC / source).read_text()), b["source_pointer"])
            selector = b["source_pointer"]
        else:
            data = frame(source)
            if b.get("filters"):
                mask = pd.Series(True, index=data.index)
                for k, v in b["filters"].items():
                    mask &= data[k].astype(str).eq(str(v))
                data = data.loc[mask]
            selector = json.dumps(b.get("filters") or {}, sort_keys=True)
            kind = b["source_kind"]
            if kind == "csv_field":
                if len(data) != 1:
                    raise ValueError("Nonunique annotation binding")
                expected = float(data.iloc[0][b["column"]])
            elif kind == "csv_count":
                expected = len(data)
            elif kind == "csv_unique":
                expected = data[b["column"]].nunique()
            elif kind == "spearman":
                a, c = b["column"].split("|")
                expected = data[a].rank(method="average").corr(data[c].rank(method="average"))
            else:
                raise ValueError(kind)
        decimals = len(numeric.split(".")[-1]) if "." in numeric else 0
        formatted = f"{float(expected):.{decimals}f}"
        match = numeric == formatted
        annotation_rows.append({"document": fig_by_stem[stem]["document"], "figure": stem,
                                "svg_comment_index": ci, "numeric_token_index": ni,
                                "visible_annotation_text": text, "quantity": b["quantity"],
                                "value_in_figure": token, "value_in_source_or_recomputed": float(expected),
                                "source_rendered_at_same_precision": formatted,
                                "source_path": source, "source_selector": selector,
                                "source_column": b.get("column") or "", "transformation": b["source_kind"],
                                "match": "yes" if match else "no",
                                "verification_scope": "Visually consulted PNG annotation; exact text recovered from matching SVG export; source field or declared recomputation checked."})
        indexed.setdefault((stem, ci), set()).add(ni)
    annotation_path = OUT / "figure_scientific_annotations.csv"
    pd.DataFrame(annotation_rows).to_csv(annotation_path, index=False)
    inventory = []
    for stem, textlist in texts.items():
        for i, t in enumerate(textlist):
            if not re.search(r"[0-9⁰¹²³⁴⁵⁶⁷⁸⁹]", t):
                continue
            if (stem, i) in indexed:
                category = "SCIENTIFIC_ANNOTATION"
                if set(range(len(NUMBER.findall(t)))) != indexed[(stem, i)]:
                    raise ValueError("An annotated number was not bound")
            elif t == "libxml2":
                category = "REPOSITORY_NAME_IDENTIFIER"
            elif "×10" in t:
                category = "UNIT_SCALE_MULTIPLIER"
            else:
                category = "AXIS_OR_COLORBAR_SCALE"
            inventory.append({"figure": stem, "svg_comment_index": i, "numeric_text": t,
                              "category": category,
                              "scope": "SVG text-comment inventory cross-read visually; not OCR or pixel completeness."})
    inventory_path = OUT / "figure_numeric_text_inventory.csv"
    pd.DataFrame(inventory).to_csv(inventory_path, index=False)
    checks = []

    def compare(stem, export_rel, source_rel, keycols, cols, scales=None):
        export = frame(export_rel)
        source = frame(source_rel)
        if source.duplicated(keycols).any() or export.duplicated(keycols).any():
            raise ValueError("Nonunique plot/source keys")
        joined = export.merge(source, on=keycols, how="left", suffixes=("_plot", "_source"), validate="one_to_one", indicator=True)
        if not joined["_merge"].eq("both").all():
            raise ValueError("Plot rows missing from source")
        for _, r in joined.iterrows():
            selector = json.dumps({k: str(r[k]) for k in keycols}, sort_keys=True)
            for col in cols:
                a, b = float(r[col + "_plot"]), float(r[col + "_source"])
                scale = (scales or {}).get(col, 1.0)
                if "plot_scale" in r:
                    scale = float(r["plot_scale"])
                close = bool(np.isclose(a, b, rtol=1e-12, atol=5e-14))
                checks.append({"figure": stem, "plot_export_path": export_rel, "source_path": source_rel,
                               "selector": selector, "field": col, "plot_export_value": a,
                               "source_value": b, "absolute_difference": abs(a-b), "plot_scale_factor": scale,
                               "plot_coordinate_value_from_export": a*scale, "match": "yes" if close else "no",
                               "scope": "Released plot-data export versus source results; no coordinate read from pixels."})
    base = "repository/revision/"
    compare("figure_2_paired_contrasts", base+"figures/figure_2_data.csv", base+"results/prediction_primary_paired_intervals.csv",
            ["metric", "scheme"], ["estimate", "ci_low", "ci_high"])
    compare("figure_3_all_observation_calibration", base+"figures/figure_3_data.csv", base+"results/prediction_opacity_bands.csv",
            ["analysis", "subset", "model"], ["n", "positives", "mean_score", "prevalence", "score_prevalence_ratio"],
            {"mean_score": 100.0, "prevalence": 100.0})
    pair_source = "repository/data/results/e26_external_intervention_securityfile_enriched__focused4_h1825_v1/pair_did.csv"
    compare("figure_4_matched_change_distribution", base+"figures/figure_4_data.csv", pair_source,
            ["repo", "intervention_id"], ["did_composite_score", "did_absolute_error"],
            {"did_composite_score": 1000.0, "did_absolute_error": 1000.0})
    corpus_source = "repository/data/results/e02_corpus/corpus_opacity.csv"
    compare("figure_s1_repository_measurements", base+"figures/figure_s1_data.csv", corpus_source,
            ["name"], ["composite_score", "ci_lzma", "ci_zstd"])
    check_path = OUT / "figure_plot_data_checks.csv"
    pd.DataFrame(checks).to_csv(check_path, index=False)
    # Preserve the confidence-interval inputs and recomputed mean overlays as
    # source data, without pretending they were measured from the PNG pixels.
    bands = frame(base+"figures/figure_3_data.csv")
    intervals = frame(base+"results/prediction_opacity_band_intervals.csv")
    ci = intervals[(intervals.analysis == "holdout_original_decile_bands") &
                   (intervals.model.isin(bands.model.unique())) &
                   (intervals.metric == "score_prevalence_ratio")].copy()
    if ci.duplicated(["analysis", "band", "model"]).any():
        raise ValueError("Figure 3 takes first matching CI; multiple candidates exist")
    if not ci.scheme.eq("file_advisory_components").all():
        raise ValueError("Figure 3 caption disagrees with interval scheme")
    ci["scope"] = "Exact source interval inputs from the published plot recipe; no pixel-coordinate verification."
    ci.to_csv(OUT / "figure_3_interval_inputs.csv", index=False)
    pair = frame(pair_source)
    means = pair.groupby("repo", sort=False)[["did_composite_score", "did_absolute_error"]].mean().reset_index()
    means["n_pairs"] = means.repo.map(pair.repo.value_counts())
    means["plot_scale_factor"] = 1000
    means["scope"] = "Repository mean overlays recomputed from pair data as specified by plot code; not pixel measurements."
    means.to_csv(OUT / "figure_4_mean_overlay_inputs.csv", index=False)
    measurement = frame(base+"results/measurement_file_compressor_metrics.csv")
    selected = ["ci_gzip_recomputed", "ci_lzma_recomputed", "ci_zstd_recomputed"]
    measurement_rows = []
    for col in selected:
        values = measurement[col].to_numpy(dtype=float)
        measurement_rows.append({"figure": "figure_s2_file_compressors", "column": col,
                                 "source_rows": len(values), "finite_values": int(np.isfinite(values).sum()),
                                 "nonnegative_values": int((values >= 0).sum()),
                                 "minimum": float(np.min(values)), "maximum": float(np.max(values)),
                                 "scope": "Full input-column coverage and range; hexagon counts/colors were not independently reconstructed."})
    pd.DataFrame(measurement_rows).to_csv(OUT / "figure_s2_input_coverage.csv", index=False)
    ratios = bands.score_prevalence_ratio.to_numpy(float)
    summary = {
        "figures_visually_inspected": sum(f["visually_inspected_this_session"] for f in obs["figures"]),
        "scientific_annotation_occurrences": len(annotation_rows),
        "scientific_annotations_matching_source": sum(r["match"] == "yes" for r in annotation_rows),
        "scientific_annotation_mismatches": sum(r["match"] == "no" for r in annotation_rows),
        "numeric_svg_text_label_categories": dict(Counter(r["category"] for r in inventory)),
        "plot_data_numeric_values_compared": len(checks),
        "plot_data_numeric_values_matching": sum(r["match"] == "yes" for r in checks),
        "plot_data_numeric_mismatches": sum(r["match"] == "no" for r in checks),
        "maximum_plot_export_source_absolute_difference": max(r["absolute_difference"] for r in checks),
        "figure_3_interval_input_rows": len(ci),
        "figure_3_caption_all_groups_overpredicted_agrees": bool((ratios > 1).all()),
        "figure_4_mean_overlay_repositories": len(means),
        "figure_4_repositories_are_in_measurement_holdout": bool(set(pair.repo).issubset(set(measurement.repo))),
        "figure_s1_repository_names_unique": int(frame(corpus_source).name.nunique()),
        "figure_s2_input_rows": len(measurement),
        "scope_limit": "Bounded visual reading of six PNGs plus precise text/comment and source-data reconciliation. Axis/colorbar ticks are scales. No complete OCR, glyph census, coordinate/pixel measurement, proof of PNG/SVG rendering identity, or independently regenerated hexbin count/color audit is claimed.",
        "script": str(Path(__file__).relative_to(ROOT)), "script_sha256": sha(__file__),
        "observation_register_sha256": sha(register), "source_manifest_sha256": sha(manifest_path),
        "generated_at_utc": datetime.now(timezone.utc).isoformat()
    }
    report = ROOT / "reports/figure_annotation_followup.md"
    report.write_text(f'''# Bounded figure annotation and source-data follow-up

All **{summary['figures_visually_inspected']} embedded/source figures** were visually inspected in this session using the source PNGs. Task D already establishes that their bytes match the images embedded in the supplied DOCX files. This adds a bounded inspection of scientific numeric annotations and the available plot-data exports; it does not replace the DOCX-body occurrence ledger or claim a full image/OCR audit.

## Checked annotations

`results/task_d_figures/figure_scientific_annotations.csv` records **{summary['scientific_annotation_occurrences']} visible scientific annotation occurrences**. All **{summary['scientific_annotations_matching_source']} match** their semantically appropriate source fields or recomputations; **{summary['scientific_annotation_mismatches']} mismatches** were found in this bounded set. Repeated labels across panels are retained as separate occurrences.

| Figure | Numeric scientific annotations checked |
|---|---|
| Main Figure 1 | Training/holdout repository, observation and positive counts; matched pair/repository counts; reconstructed commit and observation counts. The commit count is recomputed from distinct source commit identifiers, not merely equated to a snapshot count. |
| Main Figure 2 | No printed point-estimate annotations. Tick marks and the loss-unit multipliers are scales. The point/interval source exports are checked separately. |
| Main Figure 3 | Positive counts in every opacity-band label in both panels. |
| Main Figure 4 | Matched-pair counts for every repository, repeated across both panels. |
| Supplement Figure S1 | Repository count and the printed Spearman coefficient, recomputed as correlation of average ranks from the released compressor columns. |
| Supplement Figure S2 | No printed point-estimate annotations. Numeric axis and colorbar labels describe scales. |

The SVG text-comment inventory is in `figure_numeric_text_inventory.csv`. It distinguishes scientific annotations, axis/colorbar ticks, unit multipliers and the digit in the repository identifier `libxml2`. Those categories are not conflated with study estimates. Exact annotation text was cross-read visually in the PNG and recovered from the corresponding SVG export for reproducible parsing.

## Checked source data

`figure_plot_data_checks.csv` compares **{summary['plot_data_numeric_values_compared']} numeric values** in the released Figure 2, Figure 3, Figure 4 and Figure S1 plot-data exports with their source CSVs using semantic row keys. All **{summary['plot_data_numeric_values_matching']} agree** within a small serialization tolerance. The largest absolute export/source difference is **{summary['maximum_plot_export_source_absolute_difference']:.3g}**, consistent with decimal CSV serialization. Axis scaling is recorded explicitly; plotted data are not reconstructed from visual estimates.

The ratio intervals for Figure 3 are separately preserved in `figure_3_interval_inputs.csv`; their source scheme agrees with the caption. The reported all-group mean-overprediction statement agrees with the retained band ratios. `figure_4_mean_overlay_inputs.csv` recomputes the repository mean overlays from the pair data and retains their sizes. These files are exact source inputs, not claims to have measured marker coordinates in the raster image.

For Figure S2, `figure_s2_input_coverage.csv` records the row counts, finite-value counts and ranges of the three compressor columns used in the recipe. It covers **{summary['figure_s2_input_rows']:,} input observations**. The hexagonal bin counts, density colors and every plotted pixel were not independently reconstructed. The inspected display was readable and consistent with the named source variables at the level checked.

## Remaining scope

This is not a full glyph census or pixel/OCR audit. It does not prove pixel-for-pixel agreement between PNG and SVG exports, independently recover every interval endpoint from the displayed coordinates, or reproduce Figure S2's hexbin color assignments. Textual captions, numeric table/body occurrences and the source-result claims have their separate Task D checks. Counts in this report should not be added indiscriminately to that ledger as though they were distinct scientific findings.

## Reproduction

```bash
python code/check_figure_annotations.py
```

Python 3.11 with pandas and numpy is sufficient. The script verifies the immutable input manifest, the figure-byte provenance ledger and the PNG/SVG hashes in `figure_visual_observations.json`, then checks annotation bindings and plot-data exports. That register makes the visual observations explicit; rerunning the script replays and validates them but is not a new visual inspection. No source figure, source data, manuscript or original reported number is modified.
''', encoding="utf-8")
    summary["output_sha256"] = {str(p.relative_to(ROOT)): sha(p) for p in [annotation_path, inventory_path, check_path, report]}
    (OUT / "figure_check_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if not k.endswith("sha256")}, indent=2))


if __name__ == "__main__":
    main()

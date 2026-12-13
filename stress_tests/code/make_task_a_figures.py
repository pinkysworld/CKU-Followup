#!/usr/bin/env python3
"""Publication-ready exploratory figures; reads completed Task A outputs only.

No source manuscript or result CSV is modified. Python >=3.11; matplotlib.
"""
from __future__ import annotations
import json
import platform
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, FuncFormatter
import task_a as a

ROOT = a.PACKAGE
R = ROOT / "results/task_a"
OUT = ROOT / "figures"
SEED = 20261212
BLUE = "#2166AC"
ORANGE = "#D95F02"
GREEN = "#20854E"
GREY = "#666666"


def read_csv(relative):
    path = ROOT / relative
    receipt = json.loads((path.parent / "run_receipt.json").read_text())
    if a.sha256(path) != receipt["output_sha256"][path.name]:
        raise ValueError(f"Figure source no longer matches its analysis-run receipt: {relative}")
    return pd.read_csv(path)


def style(ax, zero=False):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#E5E5E5", linewidth=.6, zorder=0)
    ax.set_axisbelow(True)
    if zero: ax.axvline(0, color="#444444", linewidth=.8, linestyle="--", zorder=1)


def save(fig, name):
    paths = []
    for extension in ("svg", "pdf", "png"):
        path = OUT / f"{name}.{extension}"
        fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
        paths.append(path)
    plt.close(fig)
    return paths


def main():
    OUT.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.titlesize": 11, "axes.labelsize": 10, "xtick.labelsize": 9,
                         "ytick.labelsize": 9, "legend.fontsize": 9,
                         "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"})
    lineage, outputs = [], []
    def source(figure, relative, columns, operation):
        lineage.append({"figure": figure, "script": "code/make_task_a_figures.py", "source_file": relative,
                        "sha256": a.sha256(ROOT / relative), "fields": columns, "operation": operation,
                        "analysis_class": a.ANALYSIS_CLASS})

    versions_path = "results/task_a/a3/holdout_versions.csv"
    subsets_path = "results/task_a/a3/all_repository_subsets_min20positives.csv"
    versions, subsets = read_csv(versions_path), read_csv(subsets_path)
    if subsets.repositories.duplicated().any() or (subsets.positives < 20).any():
        raise ValueError("Invalid complete-subset figure input")
    fig, axes = plt.subplots(2, 2, figsize=(11.6, 8.3), constrained_layout=True)
    fig.suptitle("Evaluation-population sensitivity of the archived frozen-score contrast", fontsize=14)
    x = np.arange(len(versions))
    labels = [f"Version {i+1}\n{int(row.n_repositories)} repos; {int(row.positives)} positives"
              for i, row in enumerate(versions.itertuples())]
    metrics = [("roc_auc", "ROC AUC"), ("average_precision", "Average precision")]
    plot_rows = []
    for j, (metric, display) in enumerate(metrics):
        ax = axes[0, j]
        delta = versions[f"delta_{metric}"].to_numpy()
        ax.axhline(0, color="#444444", linewidth=.8, linestyle="--")
        ax.plot(x, delta, color=BLUE, linewidth=1.1, alpha=.7, zorder=2)
        ax.scatter(x, delta, c=BLUE, s=48, zorder=3)
        width = max(delta.max()-delta.min(), .004)
        ax.set_ylim(min(delta.min(), 0)-.16*width, max(delta.max(), 0)+.32*width)
        for i, value in enumerate(delta):
            ax.annotate(f"{value:+.4f}", (i, value), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=10)
            plot_rows.append({"panel": "historical_versions", "metric": metric, "version": versions.iloc[i].version,
                              "delta": value, "n": int(versions.iloc[i].n), "positives": int(versions.iloc[i].positives)})
        ax.set_xticks(x, labels)
        ax.set_ylabel(f"Composite − conventional {display}")
        ax.set_title(f"{'AB'[j]}. Retained holdout versions", loc="left", fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#E5E5E5", linewidth=.6)
        ax.set_xlim(-.35, len(versions)-.65)
        ax = axes[1, j]
        rng = np.random.default_rng(SEED)
        jitter = rng.uniform(-.13, .13, len(subsets))
        y = subsets.n_repositories.to_numpy()+jitter
        ax.scatter(subsets[f"delta_{metric}"], y, color=BLUE, alpha=.58, s=25, edgecolors="none", zorder=3)
        full = subsets.n_repositories.eq(subsets.n_repositories.max())
        ax.scatter(subsets.loc[full, f"delta_{metric}"], subsets.loc[full, "n_repositories"],
                   marker="D", s=55, color=ORANGE, zorder=4, label="Complete reported pool")
        style(ax, zero=True)
        ax.set_title(f"{'CD'[j]}. All eligible overlapping subsets (n = {len(subsets)})", loc="left", fontweight="bold")
        ax.set_xlabel(f"Composite − conventional {display}")
        ax.set_ylabel("Repositories in subset")
        ax.set_yticks(range(1, int(subsets.n_repositories.max())+1))
        ax.set_ylim(.6, subsets.n_repositories.max()+1.15)
        ax.legend(loc="lower right", frameon=False)
        ax.text(.01, .98, "At least 20 positive observations per subset\nPoints describe sensitivity, not confidence intervals",
                transform=ax.transAxes, ha="left", va="top", fontsize=8.5, color=GREY)
        for i, row in enumerate(subsets.itertuples()):
            plot_rows.append({"panel": "eligible_subsets", "metric": metric, "repositories": row.repositories,
                              "delta": getattr(row, f"delta_{metric}"), "n_repositories": row.n_repositories,
                              "positives": row.positives, "display_jitter": jitter[i]})
    outputs += save(fig, "task_a1_holdout_selection")
    pd.DataFrame(plot_rows).to_csv(OUT / "task_a1_plot_data.csv", index=False)
    source("task_a1_holdout_selection", versions_path, "version,n,positives,n_repositories,delta_roc_auc,delta_average_precision",
           "Show every retained version in file order; connecting lines indicate order only")
    source("task_a1_holdout_selection", subsets_path, "repositories,n_repositories,positives,delta_roc_auc,delta_average_precision",
           "Show every eligible subset once; vertical display-only jitter with recorded fixed seed")

    placebo_path = "results/task_a/a1/placebo_comparison.csv"
    band_path = "results/task_a/a5/all_observation_calibration_bands.csv"
    interval_path = "results/task_a/a5/paired_recalibration_intervals.csv"
    placebo, band, intervals = read_csv(placebo_path), read_csv(band_path), read_csv(interval_path)
    fig, axes = plt.subplots(2, 2, figsize=(12, 9.3), constrained_layout=True)
    fig.suptitle("Exploratory placebos and recalibration of newly fitted models", fontsize=14)
    ordered = [("within_repository_loc_decile", "replacement", "Within repo × LOC; replacement"),
               ("marginal_permutation", "replacement", "Marginal; replacement"),
               ("within_repository_loc_decile", "additive", "Within repo × LOC; additive"),
               ("marginal_permutation", "additive", "Marginal; additive")]
    plot_rows = []
    for j, (metric, display) in enumerate(metrics):
        ax = axes[0, j]
        for i, (kind, parameterization, label) in enumerate(ordered):
            row = placebo.loc[placebo.placebo.eq(kind) & placebo.parameterization.eq(parameterization) & placebo.metric.eq(metric)].iloc[0]
            y = len(ordered)-1-i
            ax.hlines(y, row.placebo_q025, row.placebo_q975, color=BLUE, linewidth=3, alpha=.6)
            ax.scatter(row.placebo_median, y, color=BLUE, s=30, zorder=3)
            ax.scatter(row.observed_delta, y, color=ORANGE, marker="D", s=42, zorder=4)
            plot_rows.append({"panel": "placebo", "metric": metric, "scheme": kind, "parameterization": parameterization,
                              "actual_delta": row.observed_delta, "placebo_q025": row.placebo_q025,
                              "placebo_median": row.placebo_median, "placebo_q975": row.placebo_q975})
        ax.set_yticks(range(4), [r[2] for r in ordered[::-1]], fontsize=8.4)
        ax.set_ylim(-.9, 3.65)
        ax.set_xlabel(f"Increment in {display}")
        ax.set_title(f"{'AB'[j]}. Placebo envelopes ({int(placebo.n_replicates.iloc[0])} draws per scheme)", loc="left", fontweight="bold")
        style(ax, zero=True)
        handles = [Line2D([0], [0], color=BLUE, marker="o", linewidth=3, markersize=4, label="Central 95% placebo envelope / median"),
                   Line2D([0], [0], color=ORANGE, marker="D", linestyle="none", markersize=5, label="Observed omega increment")]
        ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=7.6)
    ax = axes[1, 0]
    ordered_bands = [("low_Q1_Q4", "Low"), ("middle_Q5_Q6", "Middle"), ("high_Q7_Q10", "High")]
    models = [("composite_raw", "Raw fitted score", BLUE), ("composite_platt", "Training-only Platt", ORANGE),
              ("composite_isotonic", "Training-only isotonic", GREEN)]
    for offset, (model, label, colour) in zip([-.07, 0, .07], models):
        yy = []
        for key, _ in ordered_bands:
            row = band.loc[band.definition.eq("legacy_holdout_deciles") & band.band.eq(key) & band.model.eq(model)].iloc[0]
            yy.append(row.score_prevalence_ratio)
            plot_rows.append({"panel": "band_calibration", "model": model, "band": key, "n": row.n,
                              "positives": row.positives, "mean_score": row.mean_score, "prevalence": row.observed_prevalence,
                              "score_prevalence_ratio": row.score_prevalence_ratio})
        ax.plot(np.arange(3)+offset, yy, marker="o", linewidth=1.3, label=label, color=colour)
    ax.axhline(1, color="#444444", linestyle="--", linewidth=.8)
    ax.text(2.28, 1.04, "Mean prediction = prevalence", ha="right", va="bottom", color=GREY, fontsize=8.3)
    ax.set_xticks(range(3), [x[1] for x in ordered_bands])
    ax.set_xlim(-.35, 2.35)
    ax.set_ylim(.85, max(band.loc[band.model.str.startswith("composite") & band.definition.eq("legacy_holdout_deciles"), "score_prevalence_ratio"])*1.13)
    ax.set_ylabel("Mean score / observed prevalence")
    ax.set_xlabel("Legacy opacity band; all observations included")
    ax.set_title("C. Composite-model calibration in the large", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E5E5E5", linewidth=.6)
    ax.legend(loc="upper left", frameon=False, fontsize=8.2)
    ax = axes[1, 1]
    for i, (metric, display) in enumerate([("brier_score", "Brier score"), ("log_loss", "Log loss")]):
        for offset, (model, label, colour) in zip([-.12, .12], models[1:]):
            row = intervals.loc[intervals.comparator.eq(model) & intervals.metric.eq(metric)].iloc[0]
            y = 1-i+offset
            ax.hlines(y, row.ci_low, row.ci_high, color=colour, linewidth=2)
            ax.scatter(row.estimate, y, color=colour, s=42, zorder=3)
            plot_rows.append({"panel": "recalibration_scoring_difference", "model": model, "metric": metric,
                              "estimate": row.estimate, "ci_low": row.ci_low, "ci_high": row.ci_high,
                              "bootstrap_draws": row.n_draws})
    style(ax, zero=True)
    ax.set_yticks([1, 0], ["Brier score", "Log loss"])
    ax.set_ylim(-.7, 1.65)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x*1000:.1f}"))
    ax.set_xlabel("Recalibrated − raw score difference (×10⁻³)\nNegative values favor recalibration")
    ax.set_title("D. Composite proper-score differences", loc="left", fontweight="bold")
    ax.text(.01, .98, f"95% paired repository-bootstrap intervals\n{int(intervals.n_draws.iloc[0])} draws; fitted models held fixed",
            transform=ax.transAxes, ha="left", va="top", fontsize=8.3, color=GREY)
    ax.legend(handles=[Line2D([0], [0], color=ORANGE, marker="o", label="Platt"),
                       Line2D([0], [0], color=GREEN, marker="o", label="Isotonic")],
              loc="lower left", frameon=False)
    outputs += save(fig, "task_a2_placebo_recalibration")
    pd.DataFrame(plot_rows).to_csv(OUT / "task_a2_plot_data.csv", index=False)
    source("task_a2_placebo_recalibration", placebo_path,
           "placebo,parameterization,metric,observed_delta,placebo_q025,placebo_median,placebo_q975,n_replicates",
           "Every placebo comparison displayed; envelopes are feature-randomization quantiles, not confidence intervals")
    source("task_a2_placebo_recalibration", band_path,
           "definition,band,model,n,positives,mean_score,observed_prevalence,score_prevalence_ratio",
           "Select legacy bands and all composite calibration methods; show all-observation mean calibration")
    source("task_a2_placebo_recalibration", interval_path,
           "comparator,baseline,metric,estimate,ci_low,ci_high,n_draws",
           "Select composite Platt/isotonic Brier and log-loss changes; draw fixed-model paired repository intervals")
    pd.DataFrame(lineage).to_csv(OUT / "task_a_figure_lineage.csv", index=False)
    timings = {p.parent.name: json.loads(p.read_text())["elapsed_seconds"] for p in R.glob("a*/run_receipt.json")}
    a.write_json(OUT / "task_a_figure_lineage.json", {"script": "code/make_task_a_figures.py", "script_sha256": a.sha256(__file__),
        "python": platform.python_version(), "matplotlib": matplotlib.__version__, "seed": SEED,
        "sources": lineage, "outputs": {str(p.relative_to(ROOT)): a.sha256(p) for p in outputs},
        "task_a_runtime_seconds_by_task": timings, "task_a_reference_runtime_seconds_total": sum(timings.values()),
        "task_a_reference_runtime_minutes_total": sum(timings.values())/60,
        "runtime_scope": "Sum of the supplied Task A task receipts, including a brief status-only A6 routine; excludes input validation/startup, report generation and figures"})
    caption = f"""# Additional exploratory figures

These are new follow-up figures. They are not inserted into or substituted for any figure in the supplied manuscript. Source values, fields, transformations and SHA-256 digests are recorded in `figures/task_a_figure_lineage.csv` and `.json`; plotted values are retained in the two `task_a*_plot_data.csv` files. The generating script is `code/make_task_a_figures.py`.

## Figure A1 — evaluation-population sensitivity

`task_a1_holdout_selection.svg` / `.pdf` / `.png`. Upper panels show the composite-minus-conventional AUC and AP differences recomputed from every retained historical e20 holdout score file. Connecting lines show the order of the retained versions, not an estimated time trend. Lower panels show all {len(subsets)} overlapping subsets of the final repository pool meeting the stipulated minimum-positive criterion; vertical jitter only separates displayed points. The complete reported pool is marked by a diamond. These points are a finite sensitivity enumeration, not independent samples or confidence intervals. Historical versions can differ in fitted models and observations as well as repository composition; AP additionally depends on prevalence. All values use **archived frozen scores** and are exploratory.

## Figure A2 — feature placebos and recalibration

`task_a2_placebo_recalibration.svg` / `.pdf` / `.png`. Upper panels compare tightly optimized, freshly fitted omega increments with central placebo envelopes from {int(placebo.n_replicates.iloc[0])} repetitions of each randomization scheme. The intervals in these upper panels are **placebo distribution quantiles, not confidence intervals**; row-level feature shuffling does not preserve all repeated-file dependence. The lower-left panel includes negative observations and displays score/prevalence ratios for the same fitted composite model before and after training-only calibration. All legacy bands overpredict on average in these runs. The lower-right panel displays proper-score changes with **95% paired repository-bootstrap intervals**, using {int(intervals.n_draws.iloc[0])} draws and fixed fitted models and calibrators. A smaller Brier score can coexist with a larger log loss or a worse band mean-calibration ratio. These are exploratory **fresh-fit** analyses; they are not substituted for the frozen numerical results in the manuscript.

## Runtime provenance

The reference Task A task routines took a summed {sum(timings.values()):.6f} seconds on this execution environment. This sum is computed from `results/task_a/a*/run_receipt.json`; it excludes startup, initial digest validation, figure generation and reporting. It includes the status-only A6 routine, whose requested ordinary-bugfix experiment is NOT RUN. Runtime on the author's machine may differ, and missing-data collection/review is not part of this timing.
"""
    (ROOT / "reports/task_a_figure_captions.md").write_text(caption)


if __name__ == "__main__": main()

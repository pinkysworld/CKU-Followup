# Internal methodological review, round 2

## Scope and conclusion

The entire revised manuscript template was read, followed by checks against the prediction and supporting output tables. The prediction reanalysis source was also reviewed. This was an AI-assisted review by a separate internal reviewer, not external human peer review.

The draft now distinguishes file–snapshot observations from distinct files, discloses the rare-event sample, treats the historical holdout as already inspected, includes conventional and size baselines, withdraws the CKU identification claim, and correctly interprets the matched changes as score changes against fixed later-event labels. Headline numerical claims checked against the saved outputs agree. The draft's main remaining presentation obligations are insertion and verification of tables, figures, equations, references and exact response locators.

## Corrections found in this round

1. **ECE definition.** The draft incorrectly said equal-width bins. The saved code uses approximately equal-frequency score-rank bins with input-order tie breaking. The root agent corrected the text, and the changed passage was reread.
2. **Negative-control null wording.** “Failure to reject separation” was replaced with “failure to detect a difference.” This avoids reversing the null.
3. **Timing of analysis choices.** “Prespecified-in-code” was replaced with “historical programmatic sample gate.” Code presence does not establish prospective choice timing.
4. **Audit denominator.** The 381 path-complete records contain 191 identifiers. The legacy 386 accepted records contain 194. The corrected manuscript now states the clean subset's 191 identifiers.
5. **Dependency precision.** The final diagram/text must distinguish exact e20 score reuse by e24 from the same training/specifications applied to new e26 anchors. Insurance uses e02 repository opacity, not e20 file scores. The root agent was asked to make this distinction explicit.
6. **Intervention denominator.** The original underprediction and positive-log-loss columns include zeros for negative roles and are averaged over all 30 pairs. The new manuscript defines this correctly; final captions should not call these conditional means among positives. Baseline means must correspond to the same estimand.
7. **Calendar censoring.** The prediction analyst's independent cross-review identified 42 five-year anchor windows extending beyond the revision date, including 20 observed-record negatives. This is now reported in the manuscript and observation-window audit. The 18-pair elapsed-calendar sensitivity is explicitly distinct from evidence of complete ascertainment.
8. **Resolved measurement deficiency.** The original release omitted per-file LZMA/zstd columns, but the revision now reconstructs all 9,263 holdout observations from 16 exact commits (8,443 unique source blobs). Stale claims of unavailable file-level agreement were removed from the supporting summary and first-round report. Recomputed gzip/mean values agree with the archived values to less than 4.5e-16; this validates computation, not CKU.
9. **Historical inventory count.** The exact computed inventory contains 53 result directories, not the 52 stated in an earlier internal note. All 26 scripts exist; e18 has no matching result directory. The report was corrected.

The structured issue/status log is `methods_round2.json`.

## Independent numerical checks of the prediction reanalysis

The independent script `crosscheck_prediction.py` does not import the analyzed implementation. It uses scikit-learn metrics and SciPy graph components directly. It confirms 178 finite point estimates to at most 2.23e-16 absolute discrepancy, independently enumerates all 128 repository score swaps, checks paired-bootstrap interval quantiles against the released draw arrays to at most 9.88e-17, and recovers the same 4,920 file/advisory connected components with a separate graph implementation. Every recorded positive event timestamp in both primary panels falls within the specified open-left, closed-right 730-day window. The stored date can be an advisory publication timestamp or a fixing-commit fallback; these checks do not independently verify the date source or establish completeness of unobserved events.

The independently obtained primary p-values are AUC .453125, AP .593750, Brier .203125, log loss .343750, ECE .359375, recall@10 1.000, recall@100 .093750, and recall@500 .546875. These agree with the saved reanalysis. The permutation null is joint blockwise score exchangeability, stronger than equality of mean performance alone; its conditional sensitivity interpretation is appropriately disclosed. Seven repositories remain a small inferential sample.

The bootstrap estimator resamples complete repositories with identical weights for paired models. File/advisory resampling joins repeated paths and shared identifiers transitively. Neither resampling scheme supplies missing training variability or label-validation uncertainty. The main draft's caveats now reflect those distinctions.

## Limits that remain after revision

An independent human label audit, another untouched external cohort, future five-year observations and multiple pre-change measurements remain unavailable. Those are evidential limits, not numerical errors. The revised response should identify the associated claim restrictions and should not represent these missing studies as completed. File-level compressor reconstruction is complete for the holdout and should no longer appear in this outstanding-evidence list.

# File-level source and compressor reconstruction

## Purpose and design

The original panel retained gzip ratios and a mean-of-three composite but did not retain individual file-level LZMA and zstd measurements. The original compressor agreement table concerned only 15 repository aggregates. To address the reviewer request at the experimental unit, the revision recovered the exact public source revisions recorded in every heldout observation and recomputed the three algorithms on the same bytes. This is post-review measurement verification of the existing cohort, not a new independent validation sample, label audit, or model refit.

## Source recovery and integrity

All 9,263 file-snapshot rows were recovered from 16 immutable Git commits in seven upstream repositories: Django, FastAPI, Gitea, Prometheus, Requests, Scrapy and Traefik. They correspond to 8,443 distinct raw source blobs. The source manifest records the original row index, repository, tag, full commit SHA-1, path, Git blob SHA-1, raw SHA-256, byte count and source URL. Git's blob-object SHA-1 was recomputed from each byte sequence and checked. An offline archive stores unmodified blobs by SHA-256 and includes 579 original license, copyright and notice files discovered in the corresponding trees. No repository author identity is inferred from these third-party notices.

The stored source files are decoded as UTF-8 with replacement and re-encoded as UTF-8, matching the original panel extractor. In this cohort, no retrieved file changes under that operation. Every reconstructed byte count equals the original `size_bytes` field. Source-file contents were read, never executed.

The 18,611,247-byte archive is `measurement_source_archive.zip`, SHA-256 `bf9d7f60015faf978f8b3949765b65a923b6a38bc5d3d925ec8f2e81b03946ad`. Its manifest and every raw blob hash were independently reopened and checked after writing. The archive is an analysis input for offline reruns; it is not a new version of any upstream repository.

## Compression settings

For source bytes b and compressor a, the ratio is c_a(b)=length(compress_a(b))/length(b). The settings match the original implementation: gzip compression level 9, LZMA preset 9 with the default XZ container, and zstd level 22. Gzip modification time is fixed to zero for deterministic output; metadata has no effect on the ratio's byte count. The runtime used Python 3.12.16, zlib 1.3.2 and Python zstandard 0.25.0 with zstd 1.5.7. Ratios were not clipped to [0,1]; container overhead may produce values above one.

All gzip ratios match stored gzip values within 2.3e-16. The recomputed arithmetic mean of gzip, LZMA and zstd ratios matches the mean recovered from the original composite within 4.5e-16. There are zero discrepancies above 1e-12 across 9,263 rows. This independently supports the numerical integrity of the compression component in the saved holdout panel.

## Agreement results

| Unit | n | gzip–LZMA Spearman rho | gzip–zstd rho | LZMA–zstd rho |
|---|---:|---:|---:|---:|
| All file-snapshot rows | 9,263 | 0.995061 | 0.999171 | 0.995231 |
| Distinct raw source blobs | 8,443 | 0.994911 | 0.999254 | 0.995626 |

The all-row mean absolute ratio differences are 0.055072 for gzip–LZMA, 0.008727 for gzip–zstd and 0.060618 for LZMA–zstd. Thus very similar rankings do not imply numerically identical compression ratios. The largest absolute LZMA–zstd difference is 0.589744, reflecting the effects of fixed overhead on small inputs. Results by repository, by LOC bands [5,20), [20,50), [50,100), [100,500) and [500,infinity), and for one earliest snapshot per repository/path are released in `measurement_file_compressor_agreement.csv`.

These are descriptive agreement statistics for a fully enumerated, already selected holdout cohort. Repeated snapshots and common source blobs are disclosed. No independent-row significance p-value is presented. High agreement establishes algorithmic rank consistency on these bytes; it does not validate the composite as a distinct latent construct, show vulnerability specificity, or separate Knightian uncertainty from model misspecification and ordinary risk.

## Reproducibility and software correction

Run `python revision/recompute_compressors.py` to recompute the analysis offline from the supplied source archive. To independently recover the public source commits, use `--fetch --source-dir PATH`. Source paths are looked up at fixed commits; no moving branch or current version is substituted. Four processes were used for compression, with no stochastic operations.

The library's compression documentation now states that ratios can exceed one and do not measure Kolmogorov complexity or Knightian uncertainty. The previous missing-zstandard branch silently substituted gzip under the name “zstd.” It now raises a clear ImportError, so a failed dependency cannot masquerade as another algorithm's measurement. Two targeted tests verify retained overhead on tiny inputs and the absence of silent substitution. The separate `StructuralOpacity` documentation was corrected to describe the actual ratios, normalized entropy, unequal default weights and unconstrained composite scale; these documentation repairs do not change saved feature values.

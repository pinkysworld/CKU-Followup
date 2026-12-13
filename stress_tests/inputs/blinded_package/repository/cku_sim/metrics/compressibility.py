"""Empirical compressed-to-input byte ratio for a specified compressor.

CI = compressed_size / raw_size

Higher ratios indicate less compression under that algorithm and its settings.
Container overhead can make the ratio exceed one, particularly for short files.
This statistic does not measure Kolmogorov complexity or Knightian uncertainty.
"""

from __future__ import annotations

import gzip
import lzma
import logging

logger = logging.getLogger(__name__)


def compressibility_index(data: bytes, method: str = "gzip") -> float:
    """Compute compressibility index for a byte stream.

    Returns the ratio compressed_size / raw_size.
    Higher values indicate less compressible data for the specified algorithm.

    Args:
        data: Raw bytes (typically a tar archive of source files).
        method: Compression algorithm — "gzip", "lzma", or "zstd".

    Returns:
        A nonnegative ratio, which can exceed one. Empty input returns zero by
        convention; it is not an empirically measured compression ratio.
    """
    if not data:
        return 0.0

    raw_size = len(data)

    if method == "gzip":
        compressed = gzip.compress(data, compresslevel=9, mtime=0)
    elif method == "lzma":
        compressed = lzma.compress(data, preset=9)
    elif method == "zstd":
        try:
            import zstandard as zstd
            compressor = zstd.ZstdCompressor(level=22)
            compressed = compressor.compress(data)
        except ImportError as exc:
            raise ImportError(
                "zstandard is required for method='zstd'; a different compressor "
                "cannot be substituted under the zstd label."
            ) from exc
    else:
        raise ValueError(f"Unknown compression method: {method}")

    compressed_size = len(compressed)
    ci = compressed_size / raw_size

    logger.debug(
        f"CI({method}): {raw_size} -> {compressed_size} bytes, "
        f"ratio={ci:.4f}"
    )

    return ci

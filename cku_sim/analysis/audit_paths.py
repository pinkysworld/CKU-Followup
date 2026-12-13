"""Validate file-path fields in the released source-file audit CSV schema.

Exact textual missing sentinels occur when upstream tables stringify NaN.
They are not source files in this pipeline, which selects source extensions.
Names such as ``nan.py``, ``null.c``, or ``src/nan.go`` remain valid. This
validation checks only whether a usable path was supplied; it cannot establish
that the file exists in a particular source snapshot or contains a vulnerability.
"""
from __future__ import annotations

import pandas as pd

MISSING_PATH_TEXT = frozenset({"nan", "null", "none", "<na>", "nat"})


def file_path_issue(value: object) -> str:
    """Return a reason for a missing/sentinel path, or an empty string."""
    if value is None:
        return "missing_value"
    if not isinstance(value, str):
        try:
            if bool(pd.isna(value)):
                return "missing_value"
        except (TypeError, ValueError):
            raise TypeError("Audit file path must be a scalar value") from None
    text = str(value).strip()
    if not text:
        return "empty_text"
    if text.casefold() in MISSING_PATH_TEXT:
        return "text_missing_sentinel"
    return ""


def normalise_audit_file_path(value: object) -> str:
    """Normalize a source-file audit path without turning missing values into names."""
    return "" if file_path_issue(value) else str(value).strip()


def validated_file_path_rows(frame: pd.DataFrame, column: str = "file_path") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return usable rows and a quarantine copy with explicit reason codes.

    The input frame is unchanged. The quarantine preserves the original field.
    This does not constitute a human label audit or independent verification.
    """
    reasons = frame[column].map(file_path_issue)
    invalid = frame.loc[reasons.ne("")].copy()
    invalid["file_path_issue"] = reasons.loc[invalid.index]
    valid = frame.loc[reasons.eq("")].copy()
    valid[column] = valid[column].map(normalise_audit_file_path)
    return valid, invalid

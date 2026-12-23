"""Pure, offline statistics for the CH4 five-dimensional audit.

Inputs are preselected records, paired in the same order for agreement. All
rates are fractions and undefined values are None (JSON null). No labels are
imputed. The caller is responsible for evidence, provenance and sample design.
"""

from collections import Counter
from math import sqrt


JUDGES = [
    "judge_reference",
    "judge_span",
    "judge_type",
    "judge_entity",
    "judge_target_repo",
]
CODES = ["Y", "NA", "P", "N", "U"]
_ALLOWED = {
    JUDGES[0]: {"Y", "N", "U"},
    JUDGES[1]: {"Y", "N", "U", "NA"},
    **{field: set(CODES) for field in JUDGES[2:]},
}


def _check_rows(rows):
    for i, row in enumerate(rows):
        for field in JUDGES:
            if row.get(field) not in _ALLOWED[field]:
                raise ValueError(f"Invalid {field} at row {i + 1}")
        if row[JUDGES[0]] == "N" and any(row[k] != "NA" for k in JUDGES[1:]):
            raise ValueError(f"Nonreference must short-circuit at row {i + 1}")


def kappa_pairs(a, b):
    """Unweighted Cohen's kappa. Rows of the matrix are A and columns are B."""
    if len(a) != len(b):
        raise ValueError("Rating sequences have different lengths")
    n = len(a)
    matrix = {x: dict.fromkeys(CODES, 0) for x in CODES}
    for x, y in zip(a, b):
        if x not in matrix or y not in matrix:
            raise ValueError(f"Unknown rating pair {x!r}, {y!r}")
        matrix[x][y] += 1
    matches = sum(matrix[x][x] for x in CODES)
    totals_a = Counter(a)
    totals_b = Counter(b)
    # Compare integer numerators to detect exactly degenerate marginals.
    chance = sum(totals_a[x] * totals_b[x] for x in CODES)
    denominator = n * n - chance
    return {
        "n": n,
        "matches": matches,
        "po": matches / n if n else None,
        "pe": chance / (n * n) if n else None,
        "kappa": (matches * n - chance) / denominator if denominator else None,
        "matrix": matrix,
    }


def _metric(pairs):
    return kappa_pairs([x for x, _ in pairs], [y for _, y in pairs])


def agreement(rows_a, rows_b):
    """Measure pre-adjudication agreement independently for each dimension.

    Full-sample diagnostics count mismatches in NA and P membership, the
    union/intersection of U, and the number of joint nonreferences. Secondary
    views are nested. The initial reference gate applies only downstream.
    """
    if len(rows_a) != len(rows_b):
        raise ValueError("Annotator row counts differ")
    _check_rows(rows_a)
    _check_rows(rows_b)
    pairs = list(zip(rows_a, rows_b))
    for i, (a, b) in enumerate(pairs):
        if a.get("sample_id") != b.get("sample_id"):
            raise ValueError(f"Unpaired sample IDs at row {i + 1}")
    n = len(pairs)
    exact = sum(all(a[k] == b[k] for k in JUDGES) for a, b in pairs)
    ref = JUDGES[0]
    confirmed = [(a, b) for a, b in pairs if a[ref] == b[ref] == "Y"]
    both_ref_n = sum(a[ref] == b[ref] == "N" for a, b in pairs)
    dimensions = {}
    for field in JUDGES:
        full = [(a[field], b[field]) for a, b in pairs]
        gated = full if field == ref else [(a[field], b[field]) for a, b in confirmed]
        applicable = [pair for pair in gated if "NA" not in pair]
        resolved = [pair for pair in applicable if "U" not in pair]
        asserted = [pair for pair in resolved if "P" not in pair]
        dimensions[field] = {
            "full": _metric(full),
            "both_reference_y": _metric(gated),
            "both_applicable": _metric(applicable),
            "both_resolved": _metric(resolved),
            "both_asserted": _metric(asserted),
            "na_mismatch": sum((x == "NA") != (y == "NA") for x, y in full),
            "u_any": sum("U" in pair for pair in full),
            "u_both": sum(x == y == "U" for x, y in full),
            "p_mismatch": sum((x == "P") != (y == "P") for x, y in full),
            "both_ref_n": both_ref_n,
        }
    return {
        "n": n,
        "exact": exact,
        "exact_rate": exact / n if n else None,
        "dimensions": dimensions,
    }


def wilson_ci_95(k, n):
    """Two-sided 95% Wilson score interval for a binomial proportion."""
    if not 0 <= k <= n:
        raise ValueError("Wilson interval requires 0 <= k <= n")
    if n == 0:
        return None
    z = 1.959963984540054
    z2 = z * z
    centre = (k + z2 / 2) / (n + z2)
    half = z * sqrt(k * (n - k) / n + z2 / 4) / (n + z2)
    return [0.0 if k == 0 else centre - half, 1.0 if k == n else centre + half]


def consensus(rows):
    """Summarize adjudicated records using the frozen Table 7 denominators."""
    _check_rows(rows)
    dimensions = {}
    for field in JUDGES:
        counts = Counter(row[field] for row in rows)
        y, p = counts["Y"], counts["P"]
        assert_n = y + counts["N"]
        resolved_n = assert_n + p
        supports_p = field in JUDGES[2:]
        dimensions[field] = {
            "counts": {c: counts[c] for c in CODES},
            "assert_n": assert_n,
            "resolved_n": resolved_n,
            "precision": y / assert_n if assert_n else None,
            "precision_ci": wilson_ci_95(y, assert_n),
            "abstention": p / resolved_n if supports_p and resolved_n else None,
            "abstention_ci": wilson_ci_95(p, resolved_n) if supports_p else None,
        }
    return {"n": len(rows), "dimensions": dimensions}

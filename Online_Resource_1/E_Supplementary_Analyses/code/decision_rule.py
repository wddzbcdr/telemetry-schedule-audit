"""Algorithm 1, steps 4 and 5: classify a prespecified set of paired comparisons between schedules A and B.

Usage: python decision_rule.py COMPARISONS.csv [MARGIN]
Columns: contrast, representation, supported (true/false), lower, upper. Rows that share `contrast` are identical except for representation,
so each (contrast, representation) pair must occur once.
lower and upper bound the paired difference A minus B in percentage points. Positive values favor A.

The default margin, 0.05 in AC@1, is a stated operational judgment: one extra correctly localized incident in 20 on average.
It is not estimated from any data, and operators may set their own. Fix the margin and the rows before computing the intervals.
The margin here is 5.0 percentage points, the same threshold as 0.05 on the proportion scale used in the article.
A descriptive bootstrap interval is not by itself a formal equivalence test.
"""
import csv
import math
import sys
from collections import defaultdict

DEFAULT_MARGIN = 5.0


def classify(rows, margin=DEFAULT_MARGIN):
    """rows: list of (contrast, representation, supported, lower, upper), one per (contrast, representation)."""
    if margin < 0 or not rows:
        raise ValueError("the margin must be nonnegative and the comparison set nonempty")
    names = [(c.strip(), r.strip()) for c, r, *_ in rows]
    if len(set(names)) != len(names) or not all(r for _, r in names):
        raise ValueError("each contrast needs distinct, nonempty representation labels")
    rows = [(c, *row[2:]) for (c, _), row in zip(names, rows)]
    if not all(supported for _, supported, _, _ in rows):
        return "UNSUPPORTED"
    if any(not (math.isfinite(lo) and math.isfinite(hi) and lo <= hi) for _, _, lo, hi in rows):
        raise ValueError("a supported comparison needs a finite interval with lower <= upper")
    if all(lo > margin for _, _, lo, _ in rows):
        return "CONDITIONAL ADVANTAGE: A"
    if all(hi < -margin for _, _, _, hi in rows):
        return "CONDITIONAL ADVANTAGE: B"
    if all(-margin <= lo and hi <= margin for _, _, lo, hi in rows):
        return "NO PRACTICAL DIFFERENCE"
    groups = defaultdict(list)
    for contrast, _, lo, hi in rows:
        groups[contrast].append((lo, hi))
    for arms in groups.values():
        a_shown, a_excluded = any(lo > margin for lo, _ in arms), any(hi <= margin for _, hi in arms)
        b_shown, b_excluded = any(hi < -margin for _, hi in arms), any(lo >= -margin for lo, _ in arms)
        if (a_shown and a_excluded) or (b_shown and b_excluded):
            return "REPRESENTATION-CONDITIONED"
    return "INCONCLUSIVE"


if __name__ == "__main__":
    margin = float(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_MARGIN
    with open(sys.argv[1], newline="") as f:
        rows = [(r["contrast"], r["representation"], r["supported"].strip().lower() == "true", float(r["lower"] or "nan"), float(r["upper"] or "nan"))
                for r in csv.DictReader(f)]
    print(f"margin {margin:g} percentage points, {len(rows)} comparisons: {classify(rows, margin)}")

"""Synthetic intervals only. Run: python test_decision_rule.py"""
from decision_rule import classify as classify_rows


def classify(rows):
    """Label the arms of the shorthand below r0, r1, ... so that representations are distinct."""
    return classify_rows([(c, f"r{i}", *rest) for i, (c, *rest) in enumerate(rows)])


CASES = [
    ("all favor A", [("x", True, 6, 12), ("x", True, 5.1, 9)], "CONDITIONAL ADVANTAGE: A"),
    ("all favor B", [("x", True, -12, -6), ("y", True, -9, -5.1)], "CONDITIONAL ADVANTAGE: B"),
    ("bound equal to the margin is not enough", [("x", True, 5, 12)], "INCONCLUSIVE"),
    ("all inside the margin", [("x", True, -5, 5), ("x", True, -1, 2)], "NO PRACTICAL DIFFERENCE"),
    ("advantage in one representation, excluded in another", [("x", True, 6, 12), ("x", True, -2, 5)], "REPRESENTATION-CONDITIONED"),
    ("reversal", [("x", True, 6, 12), ("x", True, -12, -6)], "REPRESENTATION-CONDITIONED"),
    ("advantage in one representation, other too wide", [("x", True, 6, 12), ("x", True, -2, 8)], "INCONCLUSIVE"),
    ("difference lies between contrasts, not representations", [("x", True, 6, 12), ("y", True, -2, 3)], "INCONCLUSIVE"),
    ("unsupported arm", [("x", True, 6, 12), ("x", False, float("nan"), float("nan"))], "UNSUPPORTED"),
]
for name, rows, want in CASES:
    got = classify(rows)
    assert got == want, (name, got)
    swapped = classify([(c, s, -hi, -lo) for c, s, lo, hi in rows])  # swapping A and B must only swap the label
    assert swapped == want.replace(": A", ": #").replace(": B", ": A").replace(": #", ": B"), (name, swapped)
for bad in ([], [("x", True, 2, 1)]):
    try:
        classify(bad)
    except ValueError:
        continue
    raise AssertionError(bad)
for names in (("zero", "zero"), ("zero", " zero "), ("zero", "")):  # a repeated or missing representation is not a second representation
    try:
        classify_rows([("x", names[0], True, 6, 12), ("x", names[1], True, -2, 5)])
    except ValueError:
        continue
    raise AssertionError(names)

# every pair of intervals on a grid: the written conditions never overlap, and the code returns the one that holds
GRID = (-10, -7.5, -5, -2.5, 0, 2.5, 5, 7.5, 10)
INTERVALS = [(lo, hi) for lo in GRID for hi in GRID if lo <= hi]
for first in INTERVALS:
    for second in INTERVALS:
        (l1, u1), (l2, u2) = first, second
        holds = {
            "CONDITIONAL ADVANTAGE: A": l1 > 5 and l2 > 5,
            "CONDITIONAL ADVANTAGE: B": u1 < -5 and u2 < -5,
            "REPRESENTATION-CONDITIONED": (l1 > 5 and u2 <= 5) or (l2 > 5 and u1 <= 5) or (u1 < -5 and l2 >= -5) or (u2 < -5 and l1 >= -5),
            "NO PRACTICAL DIFFERENCE": min(l1, l2) >= -5 and max(u1, u2) <= 5,
        }
        true = [k for k, v in holds.items() if v] or ["INCONCLUSIVE"]
        assert len(true) == 1 and classify([("x", True, *first), ("x", True, *second)]) == true[0], (first, second, true)
print(len(INTERVALS) ** 2, "interval pairs, one outcome each")
print(len(CASES), "cases pass, also with A and B swapped")

"""Checks for normalize.py. Run from the repo root:  python eval/test_normalize.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalize import normalize_eps, normalize_revenue  # noqa: E402

REVENUE_CASES = [
    ("25.18 billion", 25180.0, "ok"),
    ("$25.18 billion", 25180.0, "ok"),
    ("$2.75B", 2750.0, "ok"),
    ("3.05bn", 3050.0, "ok"),
    ("$1,090 million", 1090.0, "ok"),
    ("739 million", 739.0, "ok"),
    ("$287M", 287.0, "ok"),
    ("640.5 million USD", 640.5, "ok"),
    ("USD 4.2 billion", 4200.0, "ok"),
    ("approximately $5.6 billion", 5600.0, "ok"),
    ("one point four billion dollars", 1400.0, "ok"),
    ("one point three five billion", 1350.0, "ok"),
    ("1.2 trillion", 1_200_000.0, "ok"),
    ("25.18", None, "no_unit"),
    ("$918", None, "no_unit"),
    (None, None, "empty"),
    ("", None, "empty"),
    ("null", None, "empty"),
    ("N/A", None, "empty"),
    ("not stated", None, "empty"),
    ("unknown", None, "unparseable"),
]

EPS_CASES = [
    ("72 cents", 0.72, "ok"),
    ("58 cents", 0.58, "ok"),
    ("$0.58", 0.58, "ok"),
    ("0.72 dollars", 0.72, "ok"),
    ("$1.35 per share", 1.35, "ok"),
    ("1.35", 1.35, "ok"),
    ("-$0.12", -0.12, "ok"),
    ("$-0.12", -0.12, "ok"),
    ("−0.12", -0.12, "ok"),
    ("(0.12)", -0.12, "ok"),
    ("loss of 12 cents", -0.12, "ok"),
    ("-15 cents", -0.15, "ok"),
    ("thirty-one cents", 0.31, "ok"),
    ("30¢", 0.30, "ok"),
    ("breakeven", 0.0, "ok"),
    ("break-even", 0.0, "ok"),
    ("0", 0.0, "ok"),
    ("$0.00", 0.0, "ok"),
    (None, None, "empty"),
    ("null", None, "empty"),
    ("not reported", None, "empty"),
    ("see article", None, "unparseable"),
]


def run(name, fn, cases):
    failures = 0
    for text, want_value, want_status in cases:
        value, status = fn(text)
        ok = status == want_status and (
            value == want_value if want_value is None or value is None else abs(value - want_value) < 1e-9
        )
        if not ok:
            failures += 1
            print(f"FAIL {name}({text!r}) -> {value}, {status}; expected {want_value}, {want_status}")
    print(f"{name}: {len(cases) - failures}/{len(cases)} passed")
    return failures


if __name__ == "__main__":
    bad = run("normalize_revenue", normalize_revenue, REVENUE_CASES)
    bad += run("normalize_eps", normalize_eps, EPS_CASES)
    sys.exit(1 if bad else 0)

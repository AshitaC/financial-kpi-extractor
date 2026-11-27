"""
baseline.py - a simple regex extractor for the same four fields, with no AI.


The rules:
  revenue actual   = first amount with a million/billion unit after "revenue", "sales" or "rev"
  revenue expected = first other such amount with an expectation word close by
  EPS actual       = first per-share-sized amount ($0.72, 72 cents) in the text
  EPS expected     = first other such amount with an expectation word close by
  a loss word ("loss") just before an EPS amount makes it negative
"""
import re

EXPECT = re.compile(r"expect|estimate|\best\.|consensus|forecast|projected|predicted|looking for|anticipated", re.I)
REVENUE_WORD = re.compile(r"\b(revenue|sales|rev)\b", re.I)
SCALE = {"billion": 1000, "bn": 1000, "b": 1000, "million": 1, "mn": 1, "m": 1}

# $2.41 billion, $1,090 million, $2.75B, 287M
MONEY = re.compile(r"\$?\s?(\d[\d,]*(?:\.\d+)?)\s*(billion|bn|million|mn|b|m)\b", re.I)
# $0.72, $-0.12, 72 cents, 15-cent (but not $918 million)
PER_SHARE = re.compile(
    r"(?:\$\s?(-?\d+\.\d+)(?!\d|[.,]\d)|(\d+)(?!\d|[.,]\d)\s?-?\s?cents?\b)(?!\s*(?:billion|bn|million|mn|b\b|m\b))", re.I)


def _near_expectation(text, start, end, before=40, after=30):
    return bool(EXPECT.search(text[max(0, start - before):start]) or EXPECT.search(text[end:end + after]))


def _revenue(text):
    kw = REVENUE_WORD.search(text)
    amounts = [(m.start(), m.end(), float(m.group(1).replace(",", "")) * SCALE[m.group(2).lower()])
               for m in MONEY.finditer(text)]
    actual = None
    if kw:
        after_kw = [a for a in amounts if a[0] >= kw.end()]
        if after_kw:
            actual = after_kw[0]
    expected = next((a for a in amounts if a is not actual and _near_expectation(text, a[0], a[1])), None)
    return (actual[2] if actual else None), (expected[2] if expected else None)


def _eps(text):
    found = []
    for m in PER_SHARE.finditer(text):
        value = float(m.group(1)) if m.group(1) else int(m.group(2)) / 100
        if re.search(r"\bloss\b", text[max(0, m.start() - 20):m.start()], re.I):
            value = -abs(value)
        found.append((m.start(), m.end(), round(value, 4)))
    actual = found[0] if found else None
    expected = next((f for f in found if f is not actual and _near_expectation(text, f[0], f[1])), None)
    return (actual[2] if actual else None), (expected[2] if expected else None)


def regex_extract(text):
    rev_actual, rev_expected = _revenue(text)
    eps_actual, eps_expected = _eps(text)
    return {
        "revenue_actual_usd_m": rev_actual,
        "revenue_expected_usd_m": rev_expected,
        "eps_actual_usd": eps_actual,
        "eps_expected_usd": eps_expected,
    }


if __name__ == "__main__":
    import csv
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "snippets.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            print(row["doc_id"], regex_extract(row["text"]))

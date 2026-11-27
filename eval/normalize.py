"""
normalize.py - turn the app's text answers into numbers the answer key can be compared with.

The app (data_extractor.extract) returns values as text with units, e.g.
    "25.18 billion", "$1,090 million", "72 cents", "-$0.12", "0.58 dollars"
The answer key (gold_labels.csv) stores
    revenue in $ millions  ->  25180.0
    EPS in $ per share      ->  0.72

Each function returns (value, status):
    status "ok"           value parsed
    status "empty"        the app returned nothing (None / "" / "null"); value is None
    status "no_unit"      revenue with no million/billion unit, so its scale is unknown; value is None
    status "unparseable"  no number could be read; value is None
An "empty" answer is correct only when the key is also empty. "no_unit" and
"unparseable" always count as wrong, because the app was told to include units.
"""
import re

SCALE_TO_MILLIONS = {
    "trillion": 1_000_000, "tn": 1_000_000, "t": 1_000_000,
    "billion": 1_000, "bn": 1_000, "b": 1_000,
    "million": 1, "mn": 1, "mm": 1, "m": 1,
    "thousand": 0.001, "k": 0.001,
}
EMPTY = {"", "null", "none", "n/a", "na", "-", "not stated", "not available",
         "not reported", "not provided", "not given", "not disclosed"}

_ONES = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
         "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
         "seventeen": 17, "eighteen": 18, "nineteen": 19}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
         "seventy": 70, "eighty": 80, "ninety": 90}
_NUM_WORD = re.compile(r"\b(?:" + "|".join(list(_ONES) + list(_TENS) + ["hundred", "point", "a penny"]) + r")\b")


def _words_to_number(text):
    """Small parser for spelled-out numbers: 'one point four', 'thirty-one', 'one point three five'.
    Returns (number, rest_of_text) or (None, text)."""
    tokens = re.findall(r"[a-z]+", text.replace("-", " "))
    total, seen, decimals, in_decimals, used = 0, False, "", False, 0
    for tok in tokens:
        if tok in ("and",) and seen:
            used += 1
            continue
        if tok == "point" and seen:
            in_decimals, used = True, used + 1
            continue
        if in_decimals and tok in _ONES and _ONES[tok] < 10:
            decimals += str(_ONES[tok]); used += 1
            continue
        if not in_decimals and tok in _ONES:
            total += _ONES[tok]; seen = True; used += 1
            continue
        if not in_decimals and tok in _TENS:
            total += _TENS[tok]; seen = True; used += 1
            continue
        if not in_decimals and tok == "hundred" and seen:
            total *= 100; used += 1
            continue
        if seen:
            break
    if not seen:
        return None, text
    value = float(f"{total}.{decimals}") if decimals else float(total)
    rest = " ".join(tokens[used:]) if used else text
    return value, rest


def _parse(text):
    """Return (number, sign, unit_text) or (None, 1, '')."""
    s = str(text).strip().lower()
    s = s.replace("−", "-").replace("–", "-").replace(",", "")
    sign = 1
    if re.match(r"^\(.*\)$", s):            # accounting style (0.12)
        sign, s = -1, s[1:-1]
    if re.search(r"\b(loss|negative|deficit)\b", s) or re.match(r"^-\s*\$?\s*\d", s) or re.match(r"^\$\s*-\s*\d", s):
        sign = -1
    if re.search(r"\bbreak\s*-?\s*even\b", s):
        return 0.0, 1, ""
    if re.search(r"\ba penny\b", s):
        return 1.0, sign, "cents"
    m = re.search(r"(\d+(?:\.\d+)?|\.\d+)\s*([a-z]*)", s)
    if m:
        return float(m.group(1)), sign, (m.group(2) + " " + s[m.end():]).strip()
    if _NUM_WORD.search(s):
        value, rest = _words_to_number(s)
        if value is not None:
            return value, sign, rest
    return None, 1, ""


def _unit_word(unit_text):
    first = unit_text.split()[0] if unit_text.split() else ""
    return first.strip(".")


def normalize_revenue(text):
    """'25.18 billion' -> (25180.0, 'ok'), '$739M' -> (739.0, 'ok')."""
    if text is None or str(text).strip().lower() in EMPTY:
        return None, "empty"
    number, sign, unit_text = _parse(text)
    if number is None:
        return None, "unparseable"
    unit = _unit_word(unit_text)
    if unit not in SCALE_TO_MILLIONS:
        return None, "no_unit"
    return round(sign * number * SCALE_TO_MILLIONS[unit], 4), "ok"


def normalize_eps(text):
    """'72 cents' -> (0.72, 'ok'), '-$0.12' -> (-0.12, 'ok'), '$1.35 per share' -> (1.35, 'ok')."""
    if text is None or str(text).strip().lower() in EMPTY:
        return None, "empty"
    number, sign, unit_text = _parse(text)
    if number is None:
        return None, "unparseable"
    unit = _unit_word(unit_text)
    if unit in ("cent", "cents", "c", "¢"):
        number = number / 100
    elif "¢" in str(text):
        number = number / 100
    return round(sign * number, 4), "ok"


def normalize_output(extracted):
    """Normalize the app's whole dict. Returns {field: (value, status)} in the answer key's units."""
    extracted = extracted or {}
    return {
        "revenue_actual_usd_m": normalize_revenue(extracted.get("revenue_actual")),
        "revenue_expected_usd_m": normalize_revenue(extracted.get("revenue_expected")),
        "eps_actual_usd": normalize_eps(extracted.get("eps_actual")),
        "eps_expected_usd": normalize_eps(extracted.get("eps_expected")),
    }

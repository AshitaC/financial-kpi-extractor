"""
run_eval.py - score the app's LLM extractor and the regex baseline against the answer keys.

Run from the repo root (the folder that holds data_extractor.py):

    python eval/run_eval.py                  # both sets, regex + LLM
    python eval/run_eval.py --set heldout    # one set only (dev | heldout | both)
    python eval/run_eval.py --no-llm         # regex only, no API key needed
    python eval/run_eval.py --refresh        # call the model again instead of reusing saved answers


"""
import argparse
import csv
import json
import os
import sys
import time
from datetime import date

EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(EVAL_DIR)
RESULTS_DIR = os.path.join(EVAL_DIR, "results")
sys.path.insert(0, EVAL_DIR)

from baseline import regex_extract  # noqa: E402
from normalize import normalize_output  # noqa: E402

FIELDS = ["revenue_actual_usd_m", "revenue_expected_usd_m", "eps_actual_usd", "eps_expected_usd"]
LABELS = {"revenue_actual_usd_m": "Revenue actual", "revenue_expected_usd_m": "Revenue expected",
          "eps_actual_usd": "EPS actual", "eps_expected_usd": "EPS expected"}
SETS = {
    "dev": ("snippets.csv", "gold_labels.csv"),
    "heldout": ("heldout_snippets.csv", "heldout_gold_labels.csv"),
}


# ---------- loading ----------
def load_set(name):
    snip_file, gold_file = SETS[name]
    with open(os.path.join(EVAL_DIR, snip_file), encoding="utf-8") as f:
        articles = list(csv.DictReader(f))
    with open(os.path.join(EVAL_DIR, gold_file), encoding="utf-8") as f:
        gold = {}
        for row in csv.DictReader(f):
            gold[row["doc_id"]] = {k: (None if row[k] == "" else float(row[k])) for k in FIELDS}
    return articles, gold


# ---------- scoring ----------
def is_correct(pred, truth):
    if truth is None:
        return pred is None
    if pred is None:
        return False
    return abs(pred - truth) <= max(0.01, 0.01 * abs(truth))


def sanity_flags(values):
    """Checks that need no answer key, like a production validator. Returns {field: [reasons]}."""
    flags = {f: [] for f in FIELDS}
    for f in ("revenue_actual_usd_m", "revenue_expected_usd_m"):
        v = values.get(f)
        if v is not None and v < 10:
            flags[f].append("revenue under $10M: likely left in billions")
        if v is not None and v > 1_000_000:
            flags[f].append("revenue over $1T: unit error?")
    for f in ("eps_actual_usd", "eps_expected_usd"):
        v = values.get(f)
        if v is not None and abs(v) > 50:
            flags[f].append("EPS over $50: likely cents not converted")
    ra, re_ = values.get("revenue_actual_usd_m"), values.get("revenue_expected_usd_m")
    if ra and re_ and not (0.5 <= re_ / ra <= 1.5):
        flags["revenue_expected_usd_m"].append("expected far from actual revenue")
    ea, ee = values.get("eps_actual_usd"), values.get("eps_expected_usd")
    if ea is not None and ee is not None and abs(ea - ee) > max(1.0, abs(ee)):
        flags["eps_expected_usd"].append("expected far from actual EPS")
    return flags


# ---------- running the two methods ----------
def run_regex(articles):
    return {a["doc_id"]: {"values": regex_extract(a["text"]), "status": {f: "ok" for f in FIELDS}, "raw": None}
            for a in articles}


def get_llm_raw(articles, set_name, refresh, pause):
    """Return {doc_id: raw app output or {'_error': msg}}, reusing saved answers unless refresh."""
    cache_path = os.path.join(RESULTS_DIR, f"llm_outputs_{set_name}.json")
    cache = {}
    if os.path.exists(cache_path) and not refresh:
        with open(cache_path, encoding="utf-8") as f:
            cache = json.load(f)
    todo = [a for a in articles if a["doc_id"] not in cache.get("outputs", {})]
    model = cache.get("model")
    if todo:
        sys.path.insert(0, REPO_DIR)
        import data_extractor  # needs GROQ_API_KEY; imported only when the model is actually called
        model = data_extractor.MODEL_NAME
        outputs = cache.get("outputs", {})
        for i, a in enumerate(todo, 1):
            print(f"  calling {model} on {set_name} #{a['doc_id']} ({i}/{len(todo)})")
            try:
                outputs[a["doc_id"]] = data_extractor.extract(a["text"])
            except ValueError as e:  # the app's "no figures found" / schema errors
                outputs[a["doc_id"]] = {"_error": str(e)}
            except Exception as e:  # parse failures, API errors
                outputs[a["doc_id"]] = {"_error": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"}
            time.sleep(pause)
        cache = {"model": model, "run_date": str(date.today()), "outputs": outputs}
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=1)
    return cache["outputs"], model


def run_llm(articles, set_name, refresh, pause):
    raw, model = get_llm_raw(articles, set_name, refresh, pause)
    results = {}
    for a in articles:
        out = raw.get(a["doc_id"], {"_error": "missing"})
        if "_error" in out:
            # "No revenue or EPS figures were found" means the app answered "all empty".
            empty = "No revenue or EPS figures" in out["_error"]
            results[a["doc_id"]] = {"values": {f: None for f in FIELDS},
                                    "status": {f: ("empty" if empty else "error") for f in FIELDS},
                                    "raw": out}
            continue
        norm = normalize_output(out)
        results[a["doc_id"]] = {"values": {f: norm[f][0] for f in FIELDS},
                                "status": {f: norm[f][1] for f in FIELDS}, "raw": out}
    return results, model


# ---------- report ----------
def score(set_name, articles, gold, methods):
    rows = []
    for method, results in methods.items():
        for a in articles:
            r = results[a["doc_id"]]
            flags = sanity_flags(r["values"])
            for f in FIELDS:
                pred, truth, status = r["values"][f], gold[a["doc_id"]][f], r["status"][f]
                ok = is_correct(pred, truth) and status not in ("no_unit", "unparseable", "error")
                raw = r["raw"].get(f.replace("_usd_m", "").replace("_usd", "")) if r["raw"] and "_error" not in r["raw"] else (r["raw"] or {}).get("_error")
                rows.append({"set": set_name, "method": method, "doc_id": a["doc_id"], "trap": a["trap"],
                             "field": f, "raw_answer": raw, "prediction": pred, "truth": truth,
                             "status": status, "correct": ok, "flags": "; ".join(flags[f])})
    return rows


def scorecard_md(rows, set_name, methods, model):
    lines = [f"### {set_name} set ({len({r['doc_id'] for r in rows})} articles)", ""]
    header = "| Field | " + " | ".join(methods) + " |"
    lines += [header, "|---" * (len(methods) + 1) + "|"]
    for f in FIELDS + ["ALL"]:
        cells = []
        for m in methods:
            sel = [r for r in rows if r["method"] == m and (f == "ALL" or r["field"] == f)]
            n_ok = sum(r["correct"] for r in sel)
            cells.append(f"{n_ok}/{len(sel)} ({n_ok / len(sel):.0%})" if sel else "-")
        name = "**All fields**" if f == "ALL" else LABELS[f]
        lines.append(f"| {name} | " + " | ".join(f"**{c}**" if f == "ALL" else c for c in cells) + " |")
    if "LLM" in methods:
        llm_errors = [r for r in rows if r["method"] == "LLM" and not r["correct"]]
        kinds = {k: sum(error_kind(r) == k for r in llm_errors) for k in ("missed", "flagged", "plausible")}
        lines += ["", f"LLM ({model}): {len(llm_errors)} wrong values. Missed (left empty): {kinds['missed']}. "
                      f"Caught by sanity checks or parsing: {kinds['flagged']}. "
                      f"Plausible but wrong (no check caught it): {kinds['plausible']}."]
    return "\n".join(lines)


def error_kind(r):
    """missed = left empty when the key has a value; flagged = a check or the parser caught it;
    plausible = a believable wrong number that nothing caught (the dangerous kind)."""
    if r["status"] in ("no_unit", "unparseable", "error") or r["flags"]:
        return "flagged"
    if r["prediction"] is None:
        return "missed"
    return "plausible"


def print_errors(rows):
    wrong = [r for r in rows if not r["correct"]]
    if not wrong:
        print("  no errors")
        return
    print(f"  {'method':6} {'doc':4} {'field':23} {'got':>10} {'truth':>10}  what kind of error   (trap)")
    for r in wrong:
        got = "-" if r["prediction"] is None else f"{r['prediction']:g}"
        truth = "-" if r["truth"] is None else f"{r['truth']:g}"
        kind = error_kind(r)
        detail = "; ".join(x for x in (r["status"] if r["status"] not in ("ok", "empty") else "", r["flags"]) if x)
        note = {"missed": "missed", "plausible": "PLAUSIBLE BUT WRONG"}.get(kind, f"flagged: {detail}")
        print(f"  {r['method']:6} {r['doc_id']:4} {r['field']:23} {got:>10} {truth:>10}  {note}   ({r['trap']})")


def main():
    p = argparse.ArgumentParser(description="Score the KPI extractor against the answer keys.")
    p.add_argument("--set", choices=["dev", "heldout", "both"], default="both")
    p.add_argument("--no-llm", action="store_true", help="regex baseline only (no API key needed)")
    p.add_argument("--refresh", action="store_true", help="call the model again instead of reusing saved answers")
    p.add_argument("--pause", type=float, default=1.0, help="seconds between model calls (rate limits)")
    args = p.parse_args()

    os.makedirs(RESULTS_DIR, exist_ok=True)
    set_names = ["heldout", "dev"] if args.set == "both" else [args.set]
    md = ["# KPI extractor evaluation", "",
          f"Run {date.today()}. Correct = within 1% (EPS: $0.01); empty is correct only when the key is empty.",
          "The held-out set is the headline number: the regex rules were frozen before it was written.", ""]
    for s in set_names:
        articles, gold = load_set(s)
        methods = {"Regex": run_regex(articles)}
        model = None
        if not args.no_llm:
            methods["LLM"], model = run_llm(articles, s, args.refresh, args.pause)
        rows = score(s, articles, gold, methods)
        with open(os.path.join(RESULTS_DIR, f"scores_{s}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        table = scorecard_md(rows, s, list(methods), model)
        md += [table, ""]
        print("\n" + table + "\n")
        print_errors(rows)
    with open(os.path.join(RESULTS_DIR, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"\nSaved: eval/results/summary.md and scores_<set>.csv")


if __name__ == "__main__":
    main()

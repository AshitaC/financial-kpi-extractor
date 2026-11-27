# Evaluation

```mermaid
flowchart LR
    Sets["24 labeled snippets<br/>dev + held-out"] --> App["The app's extract()<br/>gpt-oss-120b"]
    Sets --> Regex["Regex baseline<br/>frozen rules"]
    App --> Norm["normalize.py<br/>text to numbers"]
    Norm --> Score["run_eval.py<br/>answer key + sanity checks"]
    Regex --> Score
    Score --> Out["summary.md and scores CSVs"]
```

Scores the app's LLM extractor (`data_extractor.extract`) and a regex baseline against hand-labeled answer keys.

| File | What it is |
|---|---|
| `snippets.csv`, `gold_labels.csv` | Dev set: 14 invented earnings snippets with traps, and their answers |
| `heldout_snippets.csv`, `heldout_gold_labels.csv` | Held-out set: 10 snippets written after the regex rules were frozen |
| `LABELING_RULES.md` | How each correct answer is decided |
| `normalize.py` | Turns the app's text answers ("25.18 billion", "72 cents") into numbers |
| `baseline.py` | The regex baseline (frozen) |
| `run_eval.py` | Runs both methods, scores them, writes `results/` |

## Run it

From the repo root, with `GROQ_API_KEY` set (in `.env`, as for the app):

```
python eval/test_normalize.py     # check the normalizer (no key needed)
python eval/run_eval.py --no-llm  # regex baseline only (no key needed)
python eval/run_eval.py           # regex + LLM on both sets
```

The model's answers are saved to `results/llm_outputs_<set>.json` and reused, so re-scoring is free.
Add `--refresh` after changing the prompt or model.

## How errors are counted

- **Correct:** within 1% of the answer (EPS: within $0.01). Empty is correct only when the answer is empty.
- **Missed:** left empty when there was a value.
- **Flagged:** a sanity check (revenue under $10M, EPS over $50, expected far from actual) or the parser caught it.
- **Plausible but wrong:** a believable number that nothing caught. This is the kind that needs human review.

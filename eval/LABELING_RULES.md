# Answer-key rules (eval/gold_labels.csv)

All companies and figures are invented for testing.

| Field | Unit | Rule |
|---|---|---|
| revenue_actual_usd_m | $ millions | Current-quarter revenue only. Ignore prior-year, prior-quarter and guidance figures. |
| revenue_expected_usd_m | $ millions | Analyst consensus or estimate for the same quarter. |
| eps_actual_usd | $ per share | Convert cents to dollars. A loss is negative. If both GAAP and adjusted are given, use adjusted. |
| eps_expected_usd | $ per share | Consensus for the same EPS basis. "Breakeven" = 0. |

- Blank = the article does not state the value; the correct answer is empty (null), not 0.
- A value stated relative to another ("a penny above estimates") counts as stated and is worked out exactly.
- Next-quarter guidance is never an actual or expected figure.

## Dev set vs held-out set

| Set | Files | Use |
|---|---|---|
| Dev | snippets.csv, gold_labels.csv (14 articles) | Seen while the regex baseline was written. Use for debugging, not for headline numbers. |
| Held-out | heldout_snippets.csv, heldout_gold_labels.csv (10 articles) | Written after baseline.py was frozen (Nov 27, 2026), in more varied newswire phrasing. Report this score first. |



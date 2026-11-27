# KPI extractor evaluation



### heldout set (10 articles)

| Field | Regex | LLM |
|---|---|---|
| Revenue actual | 9/10 (90%) | 10/10 (100%) |
| Revenue expected | 6/10 (60%) | 10/10 (100%) |
| EPS actual | 8/10 (80%) | 8/10 (80%) |
| EPS expected | 9/10 (90%) | 9/10 (90%) |
| **All fields** | **32/40 (80%)** | **37/40 (92%)** |

LLM (openai/gpt-oss-120b): 3 wrong values. Missed (left empty): 0. Caught by sanity checks or parsing: 0. Plausible but wrong (no check caught it): 3.

### dev set (14 articles)

| Field | Regex | LLM |
|---|---|---|
| Revenue actual | 13/14 (93%) | 14/14 (100%) |
| Revenue expected | 13/14 (93%) | 14/14 (100%) |
| EPS actual | 10/14 (71%) | 12/14 (86%) |
| EPS expected | 11/14 (79%) | 13/14 (93%) |
| **All fields** | **47/56 (84%)** | **53/56 (95%)** |

LLM (openai/gpt-oss-120b): 3 wrong values. Missed (left empty): 0. Caught by sanity checks or parsing: 0. Plausible but wrong (no check caught it): 3.

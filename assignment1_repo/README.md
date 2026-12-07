# Assignment 1: Detecting Scientific Conflicts with Prompting

Engineering with Generative AI, WS 2026/27. Three paper pairs, three prompting
strategies, one JSON answer per run, compared against hand-written gold labels.

## The pairs

| ID | Topic | Paper A | Paper B |
|---|---|---|---|
| pair1 | Time-series forecasting | Autoformer (2021) | Are Transformers Effective for Time Series Forecasting? (2023) |
| pair2 | Emergent abilities | Emergent Abilities of LLMs (2022) | Are Emergent Abilities of LLMs a Mirage? (2023) |
| pair3 | Self-correction | Self-Refine (2023) | LLMs Cannot Self-Correct Reasoning Yet (2024) |

Gold labels are in `gold/` (one JSON per pair). The `rana-` prefix
is your surname, in both the file names and `pair_id`.

## Strategies (`src/prompts.py`)

1. `zero_shot`: direct instruction plus the label definitions.
2. `one_shot`: same, plus one invented worked example.
3. `structured`: the model first fills in an `analysis` block (each paper's
   question, claim, evidence, and setup differences) and then gives the answer.

All three get the identical paper text (title + abstract from arXiv). The
research question and my own one-line disagreement are *not* shown to the model.

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Option A: Groq (default model openai/gpt-oss-120b)
export GROQ_API_KEY=...
# Option B: Anthropic (default model claude-sonnet-5-5)
# export ANTHROPIC_API_KEY=...
export MODEL=...                    # optional override

python src/fetch_abstracts.py       # downloads and caches the 6 abstracts
python src/run_prompts.py --dry-run # optional: only writes prompts/ for inspection
python src/run_prompts.py           # writes outputs/<pair>__<strategy>.json
python src/evaluate.py              # creates results/manual_scores.csv
# fill in claim_correct (1/0) and explanation_score (1-5), then:
python src/evaluate.py              # writes results/results.md and results.csv
```

Temperature is 0, but LLM output can still vary slightly between runs, so
the committed `outputs/` folder is the exact data used in the report.

## What is scored how

- Conflict type: automatic exact match against the gold label.
- Conflicting claim: judged by hand (1/0). `claim_overlap_hint` in `results.csv`
  is only a rough word-overlap helper, not a score.
- Explanation: judged by hand, 1 (wrong) to 5 (as good as the gold explanation).

## Status of the included results

Pair 1 and 2 conflict types and claims in `results/` come from real runs (`openai/gpt-oss-120b` via Groq). The pair 3 rows, the explanation text in `outputs/`, and all explanation scores are simulated placeholders. Re-running the scripts overwrites them.

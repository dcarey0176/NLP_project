# PolyAgents: Assignment 4 project (final)

Team PolyAgents (Sirish Gurung, Dennis Carey, Matthew Russo, Justin Comellas), Florida Polytechnic University.
This is `PolyAgents_Assignment4_Project.zip`; the paper is `PolyAgents_Assignment4_Report.pdf` and the slides are
`PolyAgents_Assignment4_Slides.pdf`.

**Question.** On SVAMP, does a team of three ~3B open models from different families (Gemma, Llama, Qwen) with a
Python executor answer more problems correctly than a single Qwen2.5-14B model at a similar parameter-times-tokens
cost, and is any difference concentrated on problems that contain distractor numbers?

## Conditions (all implemented and run)

| Condition | What it is | Models (Ollama tags, 4-bit) |
|---|---|---|
| B0 | One chain-of-thought call ending in `Answer: <number>` | `qwen2.5:14b` |
| B1 | One call that writes a Python program; our executor runs it (tool-access control) | `qwen2.5:14b` |
| T1 | Extraction (JSON) -> Filter (JSON) -> Logic (Python) -> validator -> executor, with rollback to the Filter on a detected failure | `gemma2:2b`, `llama3.2:3b`, `qwen2.5-coder:3b` |

All weights are frozen (inference only). All prompts use the same two worked development examples (`chal-199`,
`chal-167`), which are excluded from development scoring.

## Setup

1. Python 3.10+ and `pip install -r requirements.txt`.
2. Install Ollama (https://ollama.com; runs used v0.40.17 on Windows, CPU only) and pull the models:
   `ollama pull qwen2.5:14b gemma2:2b llama3.2:3b qwen2.5-coder:3b` (about 14.5 GB).
3. Get the data (MIT License, Patel et al., NAACL 2021; not redistributed here):

```bash
mkdir -p data/raw
curl -L -o data/raw/SVAMP.json https://raw.githubusercontent.com/arkilpatel/SVAMP/78e727689e1c1bebfc4be39c446898e8e10b0518/SVAMP.json
python src/data_prep.py        # -> data/processed/svamp_prepared.jsonl, data/splits/split_v1.json (identical to ours)
```

## Run (from this folder)

```bash
python tests/test_evaluator.py               # A3 scorer test (hand-checked)
python tests/test_executor_validator.py      # executor, validator and JSON-parsing tests (hand-checked)
python src/run_condition.py --condition B0 --split dev     # also B1, T1; resumable
python src/analyze.py --split dev --rmax                   # dev comparison + T1 rollback-limit selection
# after freezing config/final.json (test_unlocked=true):
python src/run_condition.py --schedule test                # B0, B1, T1 on each 150-problem block in turn
python src/analyze.py --split test                          # final tables -> outputs/results/
python src/error_analysis.py --split test                   # stage attribution of errors -> outputs/error_analysis/
python src/make_figures.py                                  # paper figures -> outputs/figures/
python src/rerun_check.py                                   # optional: re-run 20 dev problems to check repeatability
python src/demo.py "Your problem here?" --answer 7          # demo: B0, B1, T1 on your own problem, step by step
```

The paper source is `report/` (`main.tex`, `references.bib`, `figures/`); the slides are built by
`node slides/build_slides.js` and exported to PDF with `slides/export_pdf.ps1` (PowerPoint on Windows).

## Main results (test, 897 problems)

| Condition | Accuracy | 95% group-bootstrap CI | Cost per problem | Median s |
|---|---|---|---|---|
| B0 | 0.936 | [0.915, 0.954] | 5,965 | 23.3 |
| B1 | 0.947 | [0.928, 0.964] | 5,666 | 19.3 |
| T1 | 0.714 | [0.663, 0.761] | 6,357 | 31.5 |

T1 - B1 = -23.3 points [-28.4, -18.3]; the deficit is the same on heuristic-distractor problems. Full tables:
`outputs/results/test_tables.md`.

CPU timing on our laptop (Intel i7-1355U, 16 GB RAM, no GPU): median 23.3 s (B0), 19.3 s (B1) and 31.5 s (T1)
per problem; the 897-problem test split took about 20.5 hours for all three conditions.

## Files

- `src/`: `data_prep.py` (A3), `scoring.py` (shared parser), `llm.py` (Ollama calls; logs every call),
  `executor.py` (sandboxed arithmetic executor), `systems.py` (B0, B1, T1), `run_condition.py` (runner),
  `analyze.py` (paired analysis), `error_analysis.py` (stage attribution), `make_figures.py`, `rerun_check.py`,
  `evaluate.py` (A3 checkpoint scorer), `annotation_agreement.py`.
- `config/final.json`: every setting; each output row stores this file's hash.
- `prompts/`: the five prompts (B0, B1, Extraction, Filter, Logic).
- `outputs/runs/<condition>_<split>.jsonl`: one row per problem with input, gold, prediction, correctness, every
  model call (role, model, attempt, tokens, cost, seconds) and, for T1, the full trace.
- `outputs/results/`: summary JSON and Markdown tables. `outputs/selection/`: dev-based choices and the prompt and
  executor revision log. `outputs/error_analysis/`: labeled error samples. `outputs/figures/`: plots.
- `outputs/a3_checkpoint/`: the Assignment 3 checkpoint outputs (Llama-3-8B stand-in), kept for reference.
- `annotations/`: the 200-problem distractor annotation sample, guideline and (if completed) labels.
- `FEEDBACK_RESPONSE.md`: response to the Assignment 3 feedback.
- `tests/`: hand-checked tests and the T1 smoke test.

## Implemented vs. not done

Implemented and run: data preparation and group split, B0, B1, T1, executor and validator, analysis.
Not run (optional in the plan): the same-family team (T2) and the majority-vote baseline (B2); therefore no claim is
made that model diversity causes any difference.

## External code and services

Ollama and the open model weights (Qwen2.5, Gemma 2, Llama 3.2, Qwen2.5-Coder). No external APIs or keys. Python
standard library plus `requests` and `matplotlib` (figures); the slides use Node.js with `pptxgenjs` (`npm install pptxgenjs` in `slides/`). Scripts were drafted with
Claude Code assistance; see the paper's AI-assistance statement for what the team checked.

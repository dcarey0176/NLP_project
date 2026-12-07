# PolyAgents: Assignment 4 project (final)

Team PolyAgents (Sirish Gurung, Dennis Carey, Matthew Russo, Justin Comellas), Florida Polytechnic University.
This is `PolyAgents_Assignment4_Project.zip`; the paper is `report/PolyAgents_Assignment4_Report.pdf` and the slides
are `slides/PolyAgents_Assignment4_Slides.pdf`. The response to the Assignment 3 feedback is `FEEDBACK_RESPONSE.md`.

**Question.** On SVAMP, does a team of three ~3B open models from different families (Gemma, Llama, Qwen) with a
Python executor answer more problems correctly than a single Qwen2.5-14B model at a similar parameter-times-tokens
cost, and is any difference concentrated on problems that contain distractor numbers?

## Conditions (all implemented and run)

| Condition | What it is | Models (Ollama tag, model ID, 4-bit) |
|---|---|---|
| B0 | One chain-of-thought call ending in `Answer: <number>` | `qwen2.5:14b` (`7cdf5a0187d5`) |
| B1 | One call that writes a Python program; our executor runs it (tool-access control) | `qwen2.5:14b` (`7cdf5a0187d5`) |
| T1 | Extraction (JSON) -> Filter (JSON) -> Logic (Python) -> validator -> executor, with rollback to the Filter on a detected failure | `gemma2:2b` (`8ccf136fdd52`), `llama3.2:3b` (`a80c4f17acd5`), `qwen2.5-coder:3b` (`f72c60cabf62`) |

All weights are frozen (inference only, no training). Every setting is in `config/final.json`: temperature 0,
seed 42, context 2,048 tokens, executor time limit 5 s, rollback limit 1, test order seed and block size. All prompts
(`prompts/`) use the same two worked development examples (`chal-199`, `chal-167`), which are excluded from
development scoring. `outputs/selection/frozen_hashes.txt` records the hash of the frozen config and prompts; every
row in `outputs/runs/` stores the config hash.

## Two ways to check the results

| | What it does | Needs models? | Time |
|---|---|---|---|
| **A. Re-score the saved outputs** | Recomputes every number in the paper from the saved predictions in `outputs/runs/`. No model is called. | No | about 1 minute |
| **B. Fresh inference** | Calls the models again through Ollama and writes new predictions. | Yes (Ollama + 14.5 GB of models) | demo: 1-2 min per system; full test split: about 20 h on our CPU |

Re-scoring (A) checks the scoring and analysis, not the model outputs; fresh inference (B) checks the model outputs.

## Setup

1. Python 3.10 (we used 3.10.11) and `pip install -r requirements.txt` (`requests` 2.33.1, `matplotlib` 3.10.8).
2. Data (needed for `error_analysis.py` and for fresh inference; MIT License, Patel et al., NAACL 2021; not
   redistributed here). This downloads the exact version we used (authors' repository, commit `78e7276`):

```bash
mkdir -p data/raw
curl -L -o data/raw/SVAMP.json https://raw.githubusercontent.com/arkilpatel/SVAMP/78e727689e1c1bebfc4be39c446898e8e10b0518/SVAMP.json
python src/data_prep.py        # -> data/processed/svamp_prepared.jsonl and data/splits/split_v1.json
```

   `data/splits/split_v1.json` (included) lists the dev and test problem IDs and their variation groups; `data_prep.py`
   regenerates it identically.
3. Only for fresh inference (B): install Ollama (https://ollama.com; we used v0.40.17 on Windows, CPU only), then
   `ollama pull qwen2.5:14b`, `ollama pull gemma2:2b`, `ollama pull llama3.2:3b`, `ollama pull qwen2.5-coder:3b`.

## A. Re-score saved outputs (no models)

Run from this folder. We ran these from a clean unzipped copy; every regenerated file was byte-identical to the
saved one.

```bash
python tests/test_evaluator.py              # hand-checked scorer test: prints "-> PASS"
python tests/test_executor_validator.py     # hand-checked executor/validator/JSON tests: prints "ALL PASS"
python src/analyze.py --split test          # -> outputs/results/test_summary.json, test_tables.md (no data needed)
python src/error_analysis.py --split test   # -> outputs/error_analysis/ (needs step 2 of Setup)
python src/make_figures.py                  # -> outputs/figures/ (no data needed)
```

Expected: `analyze.py` reports accuracy 0.936 (B0), 0.947 (B1), 0.714 (T1) on 897 problems and T1 - B1 = -23.3
points [-28.4, -18.3]; `error_analysis.py` attributes T1's 257 errors (104 Filter dropped a needed number, 65 Filter
kept an extra number, ...). `test_executor_validator.py` also covers the implementation issues corrected during
development (validator allowing the constants 0 and 1, conditional expressions in the sandbox, malformed JSON).

## B. Fresh inference (needs Ollama and the models)

```bash
python src/demo.py "Tom had 12 apples. He gave 5 to Ann and bought 3 pears. How many apples does Tom have now?" --answer 7
```

Small demonstration: runs B0, B1 and T1 on one problem you type and prints each step (B0's reasoning, B1's program,
T1's extracted quantities, Filter choice, program and validator result). Uses the frozen config; writes nothing.
`--only T1` runs one system. The first run loads the models (about 1.5 min each).

Full experiment (writes to `outputs/runs/`, resumable; move the saved run files away first, or they are skipped):

```bash
python src/run_condition.py --condition B0 --split dev     # also B1, T1: development runs
python src/analyze.py --split dev --rmax                   # dev comparison and T1 rollback-limit selection
python src/run_condition.py --schedule test                # B0, B1, T1 on each 150-problem test block in turn
python src/analyze.py --split test                          # then error_analysis.py and make_figures.py as in A
python src/rerun_check.py                                   # optional: re-run 20 dev problems per system
```

The test split is refused unless `test_unlocked` is true in `config/final.json` (set when the config was frozen).
`rerun_check.py` found all 60 re-run predictions identical to the saved ones (`outputs/results/rerun_check.json`).

## Resource requirements

- CPU is enough; we used an Intel i7-1355U laptop with 16 GB RAM and no GPU.
- 16 GB RAM for the 14B model (about 9 GB loaded); the team's three models together need about 5.5 GB.
- About 15 GB of disk for the models. Re-scoring (A) needs only Python and a few MB.
- Median time per problem on our laptop: 23.3 s (B0), 19.3 s (B1), 31.5 s (T1); the 897-problem test split took
  about 20.5 hours for all three systems. A GPU or Apple Silicon machine is much faster.

## Main results (test, 897 problems)

| Condition | Accuracy | 95% group-bootstrap CI | Cost per problem | Median s |
|---|---|---|---|---|
| B0 | 0.936 | [0.915, 0.954] | 5,965 | 23.3 |
| B1 | 0.947 | [0.928, 0.964] | 5,666 | 19.3 |
| T1 | 0.714 | [0.663, 0.761] | 6,357 | 31.5 |

T1 - B1 = -23.3 points [-28.4, -18.3]; the deficit is the same on heuristic-distractor problems. Full tables:
`outputs/results/test_tables.md`. Cost = billions of parameters x (input + output tokens), summed over every call.

## Known limitations

- The distractor flag is a heuristic (a number the reference equation does not use); the planned human annotation
  of 200 problems was not completed (`annotations/` has the sample and guideline, with empty label files).
- The same-family team (T2) and the majority-vote baseline (B2) were not run, so no claim is made about model
  diversity.
- Only the team's prompts were revised on development data (12 variation groups); B0 and B1 used their first
  prompts.
- One CPU host and one run per condition; Ollama updated from v0.40.11 to v0.40.17 during development.
- SVAMP has been public since 2021 and may be in the models' training data; some reference answers are ill-posed.
- Re-running inference on other hardware or Ollama versions may change a few outputs even at temperature 0.

## Files

- `src/`: `data_prep.py` (preprocessing and group split), `scoring.py` (shared answer parser), `llm.py` (Ollama
  calls; logs every call), `executor.py` (sandboxed executor), `systems.py` (B0, B1, T1), `run_condition.py`
  (runner), `analyze.py` (paired analysis), `error_analysis.py` (stage attribution), `make_figures.py`,
  `rerun_check.py`, `demo.py`, `evaluate.py` (A3 checkpoint scorer), `annotation_agreement.py`.
- `config/final.json`: every setting. `prompts/`: the prompts, including earlier revisions.
- `data/splits/split_v1.json`: dev/test IDs and groups. The SVAMP files themselves are not included.
- `outputs/runs/<condition>_<split>.jsonl`: one row per problem with input, reference answer, prediction,
  correctness, every model call (role, model, attempt, tokens, cost, seconds) and, for T1, the full trace.
- `outputs/results/`: summary JSON and Markdown tables. `outputs/selection/`: development-based choices, the prompt
  and executor revision log, and the frozen hashes. `outputs/error_analysis/`: labeled errors for every system.
  `outputs/figures/`: plots. `outputs/logs/`: run logs. `outputs/a3_checkpoint/`: Assignment 3 checkpoint outputs.
- `annotations/`: the 200-problem distractor annotation sample and guideline.
- `tests/`: hand-checked tests and the T1 smoke test.
- `report/`: paper PDF, LaTeX source and figures. `slides/`: deck (`.pptx`, `.pdf`) and the script that builds it
  (`node build_slides.js` with `pptxgenjs` 3.12.0; `export_pdf.ps1` exports to PDF with PowerPoint).

## External code and services

Ollama and the open model weights (Qwen2.5, Gemma 2, Llama 3.2, Qwen2.5-Coder). No external APIs, keys or
credentials. Python standard library plus `requests` and `matplotlib`. Scripts were drafted with Claude Code
assistance; see the paper's AI-assistance statement.

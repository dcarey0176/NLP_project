# Response to Assignment 3 feedback

Team PolyAgents. Each row summarizes one instructor comment, what we changed, where it is documented, and its
status. "Paper" means `PolyAgents_Assignment4_Report.pdf`; paths are relative to this folder. The paper has a short
version of this table (Table XIII).

| # | Feedback | Change and location | Status |
|---|---|---|---|
| 1 | Run B0, B1 and T1 as specified, with equivalent interpreter access for B1 and T1. | All three conditions are implemented in `src/systems.py` and run on the same 897 test problems. B1 and T1 call the same sandboxed executor (`src/executor.py`) with the same time limit; B0 has no interpreter by design and is compared only as a complete system. Paper Sec. IV-A, Table II. | Done. Test accuracy: B0 0.936, B1 0.947, T1 0.714 (paper Tables VI and VII). |
| 2 | Keep complete-system and diversity-specific conclusions separate; the same-family control is optional when no causal diversity claim is made. | The same-family team (T2) was not run, so the paper makes no claim that model diversity causes any difference; T1 vs. B0/B1 is reported as a complete-system comparison. Paper Sec. I, VIII and VIII-A. | Done (no diversity claim). |
| 3 | Count all work: accumulate time and tokens over intermediate, failed and successful calls, not only the final successful call. | Every model call is logged per problem (`calls` field in `outputs/runs/*.jsonl`): role, model, rollback attempt, tokens, cost and wall time. Cost and latency sum all calls, including malformed-JSON retries and rollback attempts; time spent in failed HTTP attempts is added to the call's wall time (`failed_s`). Failed requests return no token counts, so they add time but no tokens. One-time costs (model download and loading) are reported separately. `src/llm.py`, `src/systems.py`; paper Sec. IV-C and VI-B, Table XI. | Done. |
| 4 | Freeze prompts and settings before final evaluation; use development data only. | Prompts and settings were selected on the 101 scored development problems (`outputs/selection/`). `config/final.json` was then frozen and `test_unlocked` set to true; every output row stores the config hash, so any change after freezing is visible. The test split was run once per condition. Paper Sec. IV-E. | Done (frozen 2026-11-24 15:26; all 2,691 test rows carry the frozen hash). |
| 5 | Preserve evaluation independence: keep related problem variants together. | The A3 group-level split (105 variation groups; 103 dev / 897 test) is unchanged; confidence intervals resample whole groups. The two few-shot examples are dev items and are excluded from dev scoring. Paper Sec. III and IV-D. | Done. |
| 6 | Qualify distractor labels appropriately; report the annotation sampling scheme. | Distractor results use the heuristic flag ("a number in the text is unused by the reference equation") and are labeled heuristic throughout. The sampling scheme is stated; the annotation was not completed (see note). Paper Sec. III and VIII. | Partly: annotation not completed. |
| 7 | Report remaining benchmark and grouping limitations. | Paper Sec. VIII lists them: SVAMP is public since 2021 (possible pretraining exposure), the token-overlap grouping is approximate, some reference answers are ill-posed, and all runs used one CPU host. | Done. |
| 8 | Required contribution content extended beyond the page limit. | The A4 paper is within 8–15 pages excluding references, with the contributions table (Table XIV) inside the page count. | Done. |
| 9 | Clarify the N/A contribution entry with the instructor separately. | Handled by the team outside the paper. | Open. |

**Note on row 6.** The A3 plan had two members double-label 200 test problems (100 heuristic-positive, 100
heuristic-negative, seed 42) and report Cohen's kappa and the heuristic's precision and recall. The sample and
guideline are in `annotations/`, but both label files are unfilled, so the paper states that only the heuristic flag
was used and that it is unvalidated.

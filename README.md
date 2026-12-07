# PolyAgents: small model teams vs. one mid-sized model on math word problems

Team PolyAgents (Sirish Gurung, Dennis Carey, Matthew Russo, Justin Comellas), NLP course project, Florida
Polytechnic University.

**Question.** On SVAMP, does a team of three ~3B open models from different families (Gemma, Llama, Qwen) with a
Python executor answer more problems correctly than a single Qwen2.5-14B model at a similar cost, and is any
difference concentrated on problems with distractor numbers?

**Answer.** No. On 897 held-out test problems the single model scored 93.6% (chain-of-thought) and 94.7% (writing a
program), the team 71.4%, at 1.12 times the cost. The gap is the same with and without distractors.

## Contents

| Folder | What it is |
|---|---|
| [`PolyAgents_Assignment4/`](PolyAgents_Assignment4/) | Final project: code, frozen configuration, prompts, tests, all saved runs and analysis, report PDF, slides. Start with its [README](PolyAgents_Assignment4/README.md). |
| [`PolyAgents_Assignment4/FEEDBACK_RESPONSE.md`](PolyAgents_Assignment4/FEEDBACK_RESPONSE.md) | Response to the Assignment 3 feedback. |
| [`PolyAgents_Assignment3/`](PolyAgents_Assignment3/) | Assignment 3 checkpoint code, kept for reference. |

The report is `PolyAgents_Assignment4/report/PolyAgents_Assignment4_Report.pdf` and the slides are
`PolyAgents_Assignment4/slides/PolyAgents_Assignment4_Slides.pdf`. The LaTeX source is not in this repository.
The SVAMP data is not redistributed; the Assignment 4 README gives the download command.

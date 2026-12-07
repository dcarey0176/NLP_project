# Distractor annotation guideline (two annotators, independent)

**Who:** Annotator A = S. Gurung, Annotator B = M. Russo (A3 plan). Fill in your own CSV only; do not discuss labels
until both files are complete.

**Sample:** 200 problems from the test split, 100 with the heuristic flag and 100 without (seed 42, see
`sample_manifest.json`). The rows are shuffled and the flag is hidden, so you cannot tell which stratum a row is from.

**Question to answer for each problem:** *Does the problem contain an irrelevant numeric quantity?*

- **yes**: at least one number in the text is not needed to compute the answer to the question. A quantity is
  irrelevant if the correct answer can be computed without it. Optionally list those numbers.
- **no**: every number in the text is needed.
- **ill-posed**: the question is ambiguous or cannot be answered as written (for example, the "correct" reading
  requires ignoring a quantity a careful reader would use). Add a short note.

Do not look at the reference equation or answer while labeling. Work through the file once; about 10 seconds per item.

**After both files are done:** compute Cohen's kappa and the heuristic's precision/recall with
`python src/annotation_agreement.py`; disagreements are then resolved by discussion with a third member and the
adjudicated label is written to `annotations/adjudicated.csv`.

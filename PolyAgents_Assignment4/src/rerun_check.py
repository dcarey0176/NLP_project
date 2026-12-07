"""Nondeterminism check (A3 plan): re-run 20 seeded development problems per condition and compare the new
predictions and outputs with the saved development rows. Writes outputs/results/rerun_check.json.
T1 is re-run with R_max=3, the setting of the saved development run (the frozen R_max=1 is its truncation)."""
import json, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from run_condition import load, ids_for
from systems import solve_b0, solve_b1, solve_t1
from llm import keep_system_awake

cfg, recs, questions, split, prompts = load("config/final.json")
keep_system_awake()
ids = sorted(random.Random(7).sample(ids_for(cfg, split, "dev"), 20))
res = {"ids": ids}
for c in ("B0", "B1", "T1"):
    saved = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / f"outputs/runs/{c}_dev.jsonl")}
    same_pred = same_text = 0; diffs = []
    for pid in ids:
        rec = recs[pid]
        out = (solve_b0(rec, cfg, prompts) if c == "B0" else solve_b1(rec, cfg, prompts) if c == "B1"
               else solve_t1(rec, questions[pid], cfg, prompts, r_max=3))
        old = saved[pid]
        sp = (out["pred"] == old["pred"]) or (out["pred"] is not None and old["pred"] is not None and abs(out["pred"] - old["pred"]) < 1e-4)
        st = out["output"] == old["output"]
        same_pred += sp; same_text += st
        if not (sp and st):
            diffs.append({"id": pid, "old_pred": old["pred"], "new_pred": out["pred"], "same_output_text": st})
        print(c, pid, "same_pred", sp, "same_text", st, flush=True)
    res[c] = {"same_pred": same_pred, "same_output_text": same_text, "n": len(ids), "diffs": diffs}
json.dump(res, open(ROOT / "outputs/results/rerun_check.json", "w"), indent=1)
print(json.dumps({c: {k: res[c][k] for k in ("same_pred", "same_output_text", "n")} for c in ("B0", "B1", "T1")}))

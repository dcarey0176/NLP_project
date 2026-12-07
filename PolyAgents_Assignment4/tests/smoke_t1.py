"""Smoke test of the full T1 team on a few dev problems; prints the trace and saves nothing to outputs/runs.

Run:  python tests/smoke_t1.py chal-30 chal-65 chal-21
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from run_condition import load  # noqa: E402
from systems import solve_t1  # noqa: E402

cfg, recs, qs, split, prompts = load("config/final.json")
for pid in sys.argv[1:] or ["chal-30", "chal-65", "chal-21"]:
    out = solve_t1(recs[pid], qs[pid], cfg, prompts)
    tr = out["trace"]
    print(f"== {pid} gold={recs[pid]['answer']} pred={out['pred']} status={tr['status']} calls={len(out['calls'])} "
          f"cost={round(sum(c['cost'] for c in out['calls']))} secs={round(sum(c['wall_s'] for c in out['calls']))}",
          flush=True)
    print("   quantities:", [(q["name"], q["value"]) for q in (tr["quantities"] or [])], flush=True)
    for a in tr["attempts"]:
        code = (a.get("code") or "").replace("\n", " ; ")
        print(f"   attempt {a['attempt']} {a.get('outcome')} kept={a.get('kept')} | {code[:200]} | {a.get('error', '')[:150]}",
              flush=True)

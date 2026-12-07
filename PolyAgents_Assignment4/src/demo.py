"""Run B0, B1 and T1 on one problem you write and print each step, for recording a demo.

  python src/demo.py "Tom had 12 apples. He gave 5 to Ann and bought 3 pears. How many apples does Tom have now?" --answer 7
  python src/demo.py "..." --only T1

Uses the frozen config and prompts; writes nothing to outputs/. Ollama must be running.
"""
import argparse
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_condition import load  # noqa: E402
from scoring import is_correct  # noqa: E402
from systems import solve_b0, solve_b1, solve_t1  # noqa: E402


def banner(text):
    print("\n" + "=" * 70 + f"\n{text}\n" + "=" * 70, flush=True)


def footer(out, gold, t0):
    calls = out["calls"]
    verdict = "" if gold is None else ("  CORRECT" if is_correct(out["pred"], gold) else f"  WRONG (expected {gold})")
    print(f"\nANSWER: {out['pred']}{verdict}")
    print(f"{len(calls)} model call(s), {sum(c['prompt_tokens'] + c['gen_tokens'] for c in calls)} tokens, "
          f"cost {sum(c['cost'] for c in calls):,.0f}, {time.perf_counter() - t0:.1f} s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("problem", help="the math word problem, in quotes")
    ap.add_argument("--answer", type=float, help="the correct answer, to mark the result")
    ap.add_argument("--only", choices=["B0", "B1", "T1"], action="append", help="run only these systems")
    a = ap.parse_args()
    cfg, *_, prompts = load("config/final.json")
    rec = {"input": " ".join(a.problem.split())}
    question = re.split(r"(?<=[.!?])\s+", rec["input"])[-1]  # T1's Logic agent gets the last sentence as the question
    which = a.only or ["B0", "B1", "T1"]
    print(f"PROBLEM: {rec['input']}")

    if "B0" in which:
        banner("B0: qwen2.5:14b, chain of thought")
        t0 = time.perf_counter()
        out = solve_b0(rec, cfg, prompts)
        print(out["output"].strip())
        footer(out, a.answer, t0)

    if "B1" in which:
        banner("B1: qwen2.5:14b writes Python; our sandbox runs it")
        t0 = time.perf_counter()
        out = solve_b1(rec, cfg, prompts)
        print(out["output"].strip())
        if out.get("exec_error"):
            print(f"executor error: {out['exec_error']}")
        footer(out, a.answer, t0)

    if "T1" in which:
        banner("T1: gemma2:2b Extraction -> llama3.2:3b Filter -> qwen2.5-coder:3b Logic -> validator -> executor")
        t0 = time.perf_counter()
        out = solve_t1(rec, question, cfg, prompts)
        tr = out["trace"]
        print("\n[1] Extraction (gemma2:2b) found these quantities:")
        for q in tr["quantities"] or []:
            print(f"    {q['name']} = {q['value']}  ({q['unit']}: {q['entity']})")
        g = tr.get("grounding") or {}
        if g.get("dropped") or g.get("added"):
            print(f"    grounding check: dropped {g.get('dropped')}, added {g.get('added')}")
        for att in tr["attempts"]:
            print(f"\n--- attempt {att['attempt']}" + (f" (feedback: {att['feedback_in']})" if att["feedback_in"] else ""))
            if "kept" in att:
                print(f"[2] Filter (llama3.2:3b) kept {att['kept']}, discarded {att['discarded']}")
            if "code" in att:
                print("[3] Logic (qwen2.5-coder:3b) wrote:\n    " + att["code"].strip().replace("\n", "\n    "))
            outcome = {"ok": f"[4] validator passed; executor returned {att.get('value')}",
                       "validator_mismatch": f"[4] validator REJECTED: {att.get('error')} -> roll back to Filter",
                       "exec_error": f"[4] executor error: {att.get('error')} -> roll back to Filter"}
            print(outcome.get(att["outcome"], f"[!] {att['outcome']}"))
        footer(out, a.answer, t0)


if __name__ == "__main__":
    main()

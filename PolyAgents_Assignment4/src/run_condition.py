"""Run one condition (B0, B1 or T1) on the dev or test split and append one JSON line per problem.

Examples:
  python src/run_condition.py --condition B0 --split dev
  python src/run_condition.py --condition T1 --split dev --limit 5
  python src/run_condition.py --schedule test          # all three conditions, chunk by chunk (paired coverage)

Outputs: outputs/runs/<condition>_<split>.jsonl  (resumable: problems already in the file are skipped)
The test split is refused unless config 'test_unlocked' is true; it is set only after the dev-based selection
is frozen (see outputs/selection/).
"""
import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from llm import keep_system_awake  # noqa: E402
from scoring import is_correct  # noqa: E402
from systems import solve_b0, solve_b1, solve_t1  # noqa: E402

CONDITIONS = ("B0", "B1", "T1")


def load(cfg_path):
    cfg = json.loads((ROOT / cfg_path).read_text(encoding="utf-8"))
    cfg["_hash"] = hashlib.sha256((ROOT / cfg_path).read_bytes()).hexdigest()[:12]
    recs = {}
    for line in open(ROOT / cfg["prepared_file"], encoding="utf-8"):
        r = json.loads(line)
        recs[r["id"]] = r
    questions = {d["ID"]: " ".join(d["Question"].split())
                 for d in json.loads((ROOT / cfg["raw_file"]).read_text(encoding="utf-8"))}
    split = json.loads((ROOT / cfg["split_file"]).read_text(encoding="utf-8"))
    c = cfg["conditions"]
    prompts = {"B0": c["B0"]["prompt"], "B1": c["B1"]["prompt"], "T1_extract": c["T1"]["agents"]["extract"]["prompt"],
               "T1_filter": c["T1"]["agents"]["filter"]["prompt"], "T1_logic": c["T1"]["agents"]["logic"]["prompt"]}
    prompts = {k: (ROOT / v).read_text(encoding="utf-8") for k, v in prompts.items()}
    return cfg, recs, questions, split, prompts


def ids_for(cfg, split, which):
    if which == "dev":
        return [i for i in split["dev_ids"] if i not in set(cfg["fewshot_ids"])]
    if not cfg["test_unlocked"]:
        sys.exit("Refusing to run the test split: settings are not frozen (config 'test_unlocked' is false).")
    ids = list(split["test_ids"])
    random.Random(cfg["test_order_seed"]).shuffle(ids)  # fixed random order -> each chunk is a random sample
    return ids


def out_path(cond, which):
    return ROOT / "outputs" / "runs" / f"{cond}_{which}.jsonl"


def done_ids(path):
    if not path.exists():
        return set()
    return {json.loads(l)["id"] for l in open(path, encoding="utf-8") if l.strip()}


def run(cond, which, ids, cfg, recs, questions, prompts, tag=""):
    path = out_path(cond, which)
    path.parent.mkdir(parents=True, exist_ok=True)
    done = done_ids(path)
    todo = [i for i in ids if i not in done]
    with open(path, "a", encoding="utf-8") as f:
        for k, pid in enumerate(todo, 1):
            rec = recs[pid]
            t0 = time.perf_counter()
            if cond == "B0":
                out = solve_b0(rec, cfg, prompts)
            elif cond == "B1":
                out = solve_b1(rec, cfg, prompts)
            else:
                out = solve_t1(rec, questions[pid], cfg, prompts)
            calls = out["calls"]
            row = {"id": pid, "group": rec["group"], "condition": cond, "split": which, "config": cfg["version"],
                   "config_hash": cfg["_hash"], "input": rec["input"], "gold": rec["answer"], "pred": out["pred"],
                   "correct": is_correct(out["pred"], rec["answer"]), "parse_failed": out["parse_failed"],
                   "call_failed": out["call_failed"], "heuristic_distractor": rec["heuristic_distractor"],
                   "unused_numbers": rec["unused_numbers"], "type": rec["type"], "n_ops": rec["n_ops"],
                   "n_calls": len(calls), "prompt_tokens": sum(c["prompt_tokens"] for c in calls),
                   "gen_tokens": sum(c["gen_tokens"] for c in calls), "cost": round(sum(c["cost"] for c in calls), 1),
                   "model_wall_s": round(sum(c["wall_s"] for c in calls), 3),
                   "load_s": round(sum(c.get("load_s", 0) for c in calls), 3),
                   "wall_s": round(time.perf_counter() - t0, 3),
                   "truncated_calls": sum(1 for c in calls if c.get("done_reason") == "length"),
                   "exec_error": out.get("exec_error"), "output": out["output"],
                   "calls": [{k2: v for k2, v in c.items()} for c in calls]}
            if "trace" in out:
                row["trace"] = out["trace"]
            f.write(json.dumps(row) + "\n")
            f.flush()
            print(f"{tag}[{cond} {which} {k}/{len(todo)}] {pid} gold={rec['answer']} pred={out['pred']} "
                  f"ok={row['correct']} calls={row['n_calls']} cost={row['cost']} t={row['wall_s']}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/final.json")
    ap.add_argument("--condition", choices=CONDITIONS)
    ap.add_argument("--split", choices=("dev", "test"), default="dev")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--schedule", choices=("dev", "test"),
                    help="run B0, B1 and T1 chunk by chunk so every finished chunk is covered by all conditions")
    args = ap.parse_args()
    keep_system_awake()
    cfg, recs, questions, split, prompts = load(args.config)
    if args.schedule:
        ids = ids_for(cfg, split, args.schedule)
        size = cfg["test_chunk_size"]
        chunks = [ids[i:i + size] for i in range(0, len(ids), size)]
        for n, chunk in enumerate(chunks, 1):
            for cond in CONDITIONS:
                run(cond, args.schedule, chunk, cfg, recs, questions, prompts, tag=f"(chunk {n}/{len(chunks)}) ")
        return
    if not args.condition:
        sys.exit("Give --condition or --schedule.")
    ids = ids_for(cfg, split, args.split)
    run(args.condition, args.split, ids[:args.limit] if args.limit else ids, cfg, recs, questions, prompts)


if __name__ == "__main__":
    main()

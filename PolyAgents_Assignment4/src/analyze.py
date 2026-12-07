"""Paired comparison of B0, B1 and T1 on the problems every condition has finished.

Run:  python src/analyze.py --split test          (or --split dev)
      python src/analyze.py --split dev --rmax     (T1 rollback-limit selection from the dev traces)
Writes: outputs/results/<split>_summary.json, outputs/results/<split>_tables.md and figures in outputs/figures/

Statistics: the resampling unit is the variation group (items in a group are near-duplicates and not independent).
95% intervals are percentile intervals from 2,000 group-bootstrap resamples, for each accuracy and for paired
differences. McNemar's exact test on item pairs is reported as a secondary check (it assumes independent items).
"""
import argparse
import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from scoring import is_correct  # noqa: E402

CONDS = ("B0", "B1", "T1")
N_BOOT = 2000


def load_rows(cond, split):
    p = ROOT / "outputs" / "runs" / f"{cond}_{split}.jsonl"
    if not p.exists():
        return {}
    rows = {}
    for line in open(p, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            r["correct"] = is_correct(r["pred"], r["gold"])  # the evaluator, not the runner, is authoritative
            rows[r["id"]] = r
    return rows


def boot(groups_to_vals, stat, seed=0):
    keys = list(groups_to_vals)
    rng = random.Random(seed)
    out = []
    for _ in range(N_BOOT):
        sample = [groups_to_vals[rng.choice(keys)] for _ in keys]
        out.append(stat([v for g in sample for v in g]))
    out.sort()
    return [round(out[int(0.025 * N_BOOT)], 4), round(out[int(0.975 * N_BOOT) - 1], 4)]


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value; b, c = discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return round(min(1.0, 2 * p), 4)


def cond_summary(rows, ids):
    rs = [rows[i] for i in ids]
    by_g = defaultdict(list)
    for r in rs:
        by_g[r["group"]].append(1.0 if r["correct"] else 0.0)
    acc = sum(r["correct"] for r in rs) / len(rs)
    sub = lambda f: [r for r in rs if f(r)]  # noqa: E731
    acc_of = lambda xs: {"acc": round(sum(r["correct"] for r in xs) / len(xs), 4), "n": len(xs)} if xs else None  # noqa
    walls = [r["wall_s"] for r in rs]
    return {
        "n": len(rs), "n_groups": len(by_g), "correct": sum(r["correct"] for r in rs),
        "acc": round(acc, 4), "acc_ci95": boot(by_g, lambda v: sum(v) / len(v)),
        "acc_distractor": acc_of(sub(lambda r: r["heuristic_distractor"])),
        "acc_no_distractor": acc_of(sub(lambda r: not r["heuristic_distractor"])),
        "acc_one_op": acc_of(sub(lambda r: r["n_ops"] == 1)), "acc_two_ops": acc_of(sub(lambda r: r["n_ops"] >= 2)),
        "n_call_failed": sum(r["call_failed"] for r in rs), "n_parse_or_exec_failed": sum(r["parse_failed"] for r in rs),
        "n_truncated_calls": sum(r.get("truncated_calls", 0) for r in rs),
        "calls_per_problem": round(statistics.mean(r["n_calls"] for r in rs), 3),
        "tokens_in_per_problem": round(statistics.mean(r["prompt_tokens"] for r in rs), 1),
        "tokens_out_per_problem": round(statistics.mean(r["gen_tokens"] for r in rs), 1),
        "cost_per_problem": round(statistics.mean(r["cost"] for r in rs), 1),
        "latency_median_s": round(statistics.median(walls), 2),
        "latency_mean_s": round(statistics.mean(walls), 2),
        "latency_p90_s": round(sorted(walls)[int(0.9 * (len(walls) - 1))], 2),
        "model_load_s_total": round(sum(r.get("load_s", 0) for r in rs), 1),
    }


def paired(a_rows, b_rows, ids):
    """Difference b - a in accuracy, group-bootstrap CI, and exact McNemar."""
    by_g = defaultdict(list)
    b_only = a_only = 0
    for i in ids:
        ca, cb = a_rows[i]["correct"], b_rows[i]["correct"]
        by_g[a_rows[i]["group"]].append((ca, cb))
        b_only += cb and not ca
        a_only += ca and not cb
    diff = lambda v: (sum(cb for _, cb in v) - sum(ca for ca, _ in v)) / len(v)  # noqa: E731
    flat = [p for g in by_g.values() for p in g]
    return {"diff": round(diff(flat), 4), "diff_ci95": boot(by_g, diff), "second_only_correct": b_only,
            "first_only_correct": a_only, "mcnemar_p": mcnemar_exact(b_only, a_only)}


def t1_breakdown(rows, ids):
    """Where T1 problems end: success on attempt r, validator/executor/JSON failures, filter behaviour."""
    out = defaultdict(int)
    kept_distractor = n_dis = 0
    for i in ids:
        tr = rows[i].get("trace") or {}
        out["status_" + str(tr.get("status"))] += 1
        atts = tr.get("attempts", [])
        out["attempts_used_" + str(len(atts))] += 1
        for a in atts:
            out["outcome_" + a.get("outcome", "?")] += 1
        # distractor retention (heuristic): final kept quantities include a number the reference equation does not use
        unused = rows[i].get("unused_numbers") or []
        if unused and atts and "kept" in atts[-1]:
            qs = {q["name"]: q["value"] for q in (tr.get("quantities") or [])}
            n_dis += 1
            kept_vals = [qs[n] for n in atts[-1]["kept"] if n in qs]
            kept_distractor += any(abs(v - u) < 1e-9 for v in kept_vals for u in unused)
    res = dict(sorted(out.items()))
    res["distractor_retention"] = {"items": n_dis, "kept_an_unused_number": kept_distractor,
                                   "rate": round(kept_distractor / n_dis, 4) if n_dis else None}
    return res


def b1_retention(rows, ids):
    n = k = 0
    sys.path.insert(0, str(ROOT / "src"))
    from executor import numeric_literals
    for i in ids:
        unused = rows[i].get("unused_numbers") or []
        if not unused:
            continue
        n += 1
        try:
            lits = numeric_literals(rows[i]["output"])
        except SyntaxError:
            continue
        k += any(abs(x - u) < 1e-9 for x in lits for u in unused)
    return {"items": n, "used_an_unused_number": k, "rate": round(k / n, 4) if n else None}


def rmax_selection(rows, ids):
    """Offline rollback-limit curve from T1 traces run with the largest candidate R_max.

    With limit r the system returns the value of the first successful attempt with index <= r (later attempts are
    only reached after failures, so truncating the trace reproduces a run with limit r exactly); cost counts the
    extraction call(s) plus every call made in attempts 0..r.
    """
    curve = []
    for r in range(0, 4):
        corr, costs = 0, []
        for i in ids:
            row = rows[i]
            tr = row.get("trace") or {}
            val = None
            for a in tr.get("attempts", []):
                if a["attempt"] <= r and a.get("outcome") == "ok":
                    val = a["value"]
                    break
            corr += is_correct(val, row["gold"])
            costs.append(sum(c["cost"] for c in row["calls"] if c["attempt"] <= r))
        curve.append({"r_max": r, "correct": corr, "acc": round(corr / len(ids), 4),
                      "cost_per_problem": round(statistics.mean(costs), 1)})
    # A3 rule: smallest r after which the dev gain from the next value is below 3 problems
    chosen = curve[-1]["r_max"]
    for k in range(len(curve) - 1):
        if all(curve[j + 1]["correct"] - curve[k]["correct"] < 3 for j in range(k, len(curve) - 1)):
            chosen = curve[k]["r_max"]
            break
    return {"curve": curve, "chosen_r_max": chosen, "rule": "smallest R_max after which no larger value adds >= 3 correct dev problems"}


def fmt_ci(ci):
    return f"[{ci[0]:.3f}, {ci[1]:.3f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test", choices=("dev", "test"))
    ap.add_argument("--rmax", action="store_true")
    args = ap.parse_args()
    rows = {c: load_rows(c, args.split) for c in CONDS}
    present = [c for c in CONDS if rows[c]]
    common = sorted(set.intersection(*(set(rows[c]) for c in present))) if present else []
    if not common:
        sys.exit("No problems finished by all available conditions yet.")
    res = {"split": args.split, "conditions": present, "n_common": len(common),
           "summary": {c: cond_summary(rows[c], common) for c in present}, "paired": {}}
    for a, b in (("B0", "T1"), ("B1", "T1"), ("B0", "B1")):
        if a in present and b in present:
            res["paired"][f"{b}-{a}"] = paired(rows[a], rows[b], common)
            for lab, f in (("distractor", lambda r: r["heuristic_distractor"]),
                           ("no_distractor", lambda r: not r["heuristic_distractor"])):
                sub_ids = [i for i in common if f(rows[a][i])]
                if sub_ids:
                    res["paired"][f"{b}-{a}_{lab}"] = paired(rows[a], rows[b], sub_ids)
    if "T1" in present:
        res["t1_breakdown"] = t1_breakdown(rows["T1"], common)
        if args.rmax:
            res["rmax_selection"] = rmax_selection(rows["T1"], common)
    if "B1" in present:
        res["b1_distractor_retention"] = b1_retention(rows["B1"], common)
    for x, y in (("T1", "B1"), ("T1", "B0")):
        if x in present and y in present:
            res[f"cost_ratio_{x}_over_{y}"] = round(res["summary"][x]["cost_per_problem"] /
                                                    res["summary"][y]["cost_per_problem"], 3)

    outdir = ROOT / "outputs" / "results"
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / f"{args.split}_summary.json").write_text(json.dumps(res, indent=1), encoding="utf-8")

    s = res["summary"]
    lines = [f"# {args.split} results on {len(common)} problems finished by {', '.join(present)}\n",
             "| Condition | Correct | Acc_EM | 95% group-bootstrap CI | Distractor acc (n) | Other acc (n) | Fail (call/parse-exec) |",
             "|---|---|---|---|---|---|---|"]
    for c in present:
        d, o = s[c]["acc_distractor"], s[c]["acc_no_distractor"]
        lines.append(f"| {c} | {s[c]['correct']}/{s[c]['n']} | {s[c]['acc']:.3f} | {fmt_ci(s[c]['acc_ci95'])} | "
                     f"{d['acc']:.3f} ({d['n']}) | {o['acc']:.3f} ({o['n']}) | {s[c]['n_call_failed']}/{s[c]['n_parse_or_exec_failed']} |")
    lines += ["\n| Paired difference | Diff | 95% CI | Only 2nd correct | Only 1st correct | McNemar p |", "|---|---|---|---|---|---|"]
    for k, v in res["paired"].items():
        lines.append(f"| {k} | {v['diff']:+.3f} | {fmt_ci(v['diff_ci95'])} | {v['second_only_correct']} | "
                     f"{v['first_only_correct']} | {v['mcnemar_p']} |")
    lines += ["\n| Condition | Calls/problem | Tokens in | Tokens out | Cost (B*tok) | Median s | Mean s | p90 s |",
              "|---|---|---|---|---|---|---|---|"]
    for c in present:
        x = s[c]
        lines.append(f"| {c} | {x['calls_per_problem']} | {x['tokens_in_per_problem']} | {x['tokens_out_per_problem']} | "
                     f"{x['cost_per_problem']} | {x['latency_median_s']} | {x['latency_mean_s']} | {x['latency_p90_s']} |")
    if "rmax_selection" in res:
        lines += ["\n| R_max | Correct | Acc | Cost/problem |", "|---|---|---|---|"]
        for p in res["rmax_selection"]["curve"]:
            lines.append(f"| {p['r_max']} | {p['correct']} | {p['acc']:.3f} | {p['cost_per_problem']} |")
        lines.append(f"\nChosen R_max = {res['rmax_selection']['chosen_r_max']} ({res['rmax_selection']['rule']})")
    (outdir / f"{args.split}_tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

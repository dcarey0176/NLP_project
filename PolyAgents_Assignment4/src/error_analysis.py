"""Automatic stage attribution of errors on a split (used for the paper's error analysis).

For each wrong answer we compare the numbers the system used with the numbers in SVAMP's gold equation
(a multiset). T1 errors are attributed to the first pipeline stage whose output is already inconsistent with the
gold equation: extraction (a needed number is not among the quantities), filter (a needed number was discarded,
or a number outside the gold equation was kept), logic (the kept numbers are exactly the gold numbers but the
program is wrong, rejected by the validator, or crashes). B1 errors are labelled the same way from the numeric
literals of its program. B0 errors have no structured intermediate output and are only listed.
These labels are heuristic (a gold equation is one of several valid equations) and are spot-checked by hand.
Usage: python src/error_analysis.py --split test
"""
import argparse, csv, json, re, collections
from pathlib import Path
from executor import numeric_literals, run_code

ROOT = Path(__file__).resolve().parent.parent
NUM = re.compile(r"\d+(?:\.\d+)?")


def gold_nums(eq):
    return sorted(float(x) for x in NUM.findall(eq))


def multiset_diff(a, b):
    """elements of a not matched in b (tolerance 1e-9)"""
    b = list(b); out = []
    for x in a:
        hit = next((y for y in b if abs(x - y) < 1e-9), None)
        if hit is None:
            out.append(x)
        else:
            b.remove(hit)
    return out


def t1_label(r, gold):
    t = r["trace"]
    q = t.get("quantities") or []
    if not t["attempts"]:
        return "format_extract_json", "", ""
    gold = sorted(set(gold))  # a number used twice in the gold equation only has to be present once
    if multiset_diff(gold, [x["value"] for x in q]):
        return "extraction_missing_number", "", ""
    att = [a for a in t["attempts"] if "kept" in a]
    if not att:
        return "format_filter_json", "", ""
    a = att[-1]
    byname = {x["name"]: x["value"] for x in q}
    kept = [byname[n] for n in a["kept"] if n in byname]
    missing = multiset_diff(gold, kept); extra = [x for x in kept if not any(abs(x - y) < 1e-9 for y in gold)]
    last = t["attempts"][-1]["outcome"]
    if missing:
        return "filter_dropped_needed", missing, extra
    if extra:
        return "filter_kept_extra", missing, extra
    if last == "exec_error" and "answer' was not set" in str(t["attempts"][-1].get("error", "")):
        return "logic_no_answer_variable", missing, extra
    return {"ok": "logic_wrong_program", "validator_mismatch": "logic_validator_reject",
            "exec_error": "logic_exec_error"}.get(last, "logic_" + last), missing, extra


def b1_label(r, gold):
    if r.get("exec_error") or r["pred"] is None:
        return "exec_error", "", ""
    try:
        lits = [x for x in numeric_literals(r["output"]) if x not in (0.0, 1.0)]
    except SyntaxError:
        return "exec_error", "", ""
    gs = sorted(set(gold))
    missing = multiset_diff(gs, lits); extra = [x for x in lits if not any(abs(x - y) < 1e-9 for y in gs)]
    if extra and not missing:
        return "used_extra_number", missing, extra
    if missing:
        return "missing_or_changed_number", missing, extra
    return "wrong_operation", missing, extra


_STEP = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*([*x×/+\-])\s*(\d[\d,]*(?:\.\d+)?)\s*=\s*\$?(-?\d[\d,]*(?:\.\d+)?)")


def b0_label(r):
    """B0 has only free text: flag an arithmetic slip if any written 'a op b = c' step is wrong."""
    if r["pred"] is None:
        return "format_no_answer", "", ""
    for a, op, b, c in _STEP.findall(r.get("output") or ""):
        a, b, c = (float(v.replace(",", "")) for v in (a, b, c))
        v = {"*": a * b, "x": a * b, "×": a * b, "+": a + b, "-": a - b, "/": a / b if b else None}[op]
        if v is not None and abs(v - c) > 1e-4 * max(1, abs(v)) and abs(round(v) - c) > 0.5:
            return "arithmetic_slip", "", ""
    return "reasoning_or_reference", "", ""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--split", default="test"); a = ap.parse_args()
    prep = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "data/processed/svamp_prepared.jsonl")}
    runs = {c: {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / f"outputs/runs/{c}_{a.split}.jsonl")}
            for c in ("B0", "B1", "T1")}
    out = ROOT / "outputs/error_analysis"; out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for c in ("B0", "B1", "T1"):
        rows = []
        for pid, r in runs[c].items():
            if r["correct"]:
                continue
            g = gold_nums(prep[pid]["equation"])
            lab, miss, extra = (t1_label(r, g) if c == "T1" else b1_label(r, g) if c == "B1" else b0_label(r))
            rows.append({"id": pid, "distractor": r["heuristic_distractor"], "gold": r["gold"], "pred": r["pred"],
                         "auto_label": lab, "gold_numbers_missing": miss, "extra_numbers_used": extra,
                         "equation": prep[pid]["equation"], "problem": r["input"],
                         "output": (r.get("output") or "")[-400:].replace("\n", " | "), "manual_label": ""})
        with open(out / f"{c}_{a.split}_errors.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
        summary[c] = {"errors": len(rows), "by_label": dict(collections.Counter(x["auto_label"] for x in rows).most_common()),
                      "by_label_distractor": dict(collections.Counter(x["auto_label"] for x in rows if x["distractor"]).most_common())}
    # would a program the validator rejected have been right if it had been executed?
    vr = {"rejected_programs": 0, "would_be_correct": 0, "problems_lost": []}
    for pid, r in runs["T1"].items():
        good = False
        for att in r["trace"]["attempts"]:
            if att["outcome"] == "validator_mismatch":
                vr["rejected_programs"] += 1
                v = run_code(att["code"])["value"]
                if v is not None and abs(v - r["gold"]) < 1e-4:
                    vr["would_be_correct"] += 1; good = True
        if good and not r["correct"]:
            vr["problems_lost"].append(pid)
    vr["n_problems_lost"] = len(vr["problems_lost"])
    summary["validator_counterfactual"] = vr
    # disagreements T1 vs B1
    dis = []
    for pid in runs["T1"]:
        t, b = runs["T1"][pid], runs["B1"][pid]
        if t["correct"] != b["correct"]:
            dis.append({"id": pid, "winner": "T1" if t["correct"] else "B1", "distractor": t["heuristic_distractor"],
                        "gold": t["gold"], "T1_pred": t["pred"], "B1_pred": b["pred"], "problem": t["input"],
                        "T1_code": (t.get("output") or "").replace("\n", " | "), "B1_code": (b.get("output") or "").replace("\n", " | ")})
    with open(out / f"T1_vs_B1_{a.split}_disagreements.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dis[0].keys())); w.writeheader(); w.writerows(dis)
    summary["T1_vs_B1_disagreements"] = dict(collections.Counter(d["winner"] for d in dis))
    # errors common to all three (likely ill-posed / label issues)
    allwrong = [pid for pid in runs["T1"] if not any(runs[c][pid]["correct"] for c in runs)]
    summary["wrong_in_all_three"] = allwrong
    json.dump(summary, open(out / f"{a.split}_error_summary.json", "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

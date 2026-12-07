"""Agreement between the two distractor annotators and validity of the heuristic flag.

Run:  python src/annotation_agreement.py
Reads annotations/annotator_A.csv and annotator_B.csv (labels: yes / no / ill-posed) and, if present,
annotations/adjudicated.csv. Writes outputs/results/annotation_agreement.json.
Cohen's kappa is computed on the three-way label; heuristic precision/recall use 'yes' as the positive class on
items both annotators (or the adjudicated file) did not mark ill-posed.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "annotations"
LABELS = ("yes", "no", "ill-posed")


def read(path):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.reader(f))
    return {r[0]: r[2].strip().lower() for r in rows[1:] if len(r) > 2 and r[2].strip()}


def kappa(a, b, ids):
    n = len(ids)
    po = sum(a[i] == b[i] for i in ids) / n
    ca, cb = Counter(a[i] for i in ids), Counter(b[i] for i in ids)
    pe = sum(ca[l] * cb[l] for l in LABELS) / n ** 2
    return (po - pe) / (1 - pe) if pe < 1 else 1.0, po


def main():
    la, lb = read(A / "annotator_A.csv"), read(A / "annotator_B.csv")
    bad = {i: l for d in (la, lb) for i, l in d.items() if l not in LABELS}
    if bad:
        raise SystemExit(f"Unknown labels (use yes / no / ill-posed): {dict(list(bad.items())[:5])}")
    both = sorted(set(la) & set(lb))
    if not both:
        raise SystemExit("No item has been labeled by both annotators yet.")
    k, po = kappa(la, lb, both)
    res = {"n_labeled_by_both": len(both), "raw_agreement": round(po, 4), "cohen_kappa": round(k, 4),
           "label_counts_A": Counter(la[i] for i in both), "label_counts_B": Counter(lb[i] for i in both)}
    recs = {}
    for line in open(ROOT / "data" / "processed" / "svamp_prepared.jsonl", encoding="utf-8"):
        r = json.loads(line)
        recs[r["id"]] = r
    adj_path = A / "adjudicated.csv"
    gold = read(adj_path) if adj_path.exists() else {i: la[i] for i in both if la[i] == lb[i]}
    res["reference_for_heuristic"] = "adjudicated.csv" if adj_path.exists() else "items where A and B agree"
    ids = [i for i in gold if gold[i] in ("yes", "no")]
    tp = sum(recs[i]["heuristic_distractor"] and gold[i] == "yes" for i in ids)
    fp = sum(recs[i]["heuristic_distractor"] and gold[i] == "no" for i in ids)
    fn = sum((not recs[i]["heuristic_distractor"]) and gold[i] == "yes" for i in ids)
    res.update({"heuristic_items": len(ids), "heuristic_precision": round(tp / (tp + fp), 4) if tp + fp else None,
                "heuristic_recall": round(tp / (tp + fn), 4) if tp + fn else None,
                "n_ill_posed_reference": sum(gold[i] == "ill-posed" for i in gold)})
    out = ROOT / "outputs" / "results" / "annotation_agreement.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=dict), encoding="utf-8")
    print(json.dumps(res, indent=1, default=dict))


if __name__ == "__main__":
    main()

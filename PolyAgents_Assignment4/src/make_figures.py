"""Paper figures from the saved run files and summaries -> outputs/figures/*.pdf and *.png."""
import json, random, collections
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs/figures"; OUT.mkdir(parents=True, exist_ok=True)
COL = {"B0": "#2a78d6", "B1": "#eb6834", "T1": "#1baf7a"}   # validated categorical slots 1-3
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.size": 8, "font.family": "serif", "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})


def load(c, split):
    return [json.loads(l) for l in open(ROOT / f"outputs/runs/{c}_{split}.jsonl")]


def group_ci(rows, n_boot=2000, seed=42):
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r["correct"])
    keys = list(groups); rng = random.Random(seed); accs = []
    for _ in range(n_boot):
        s = [rng.choice(keys) for _ in keys]
        tot = sum(len(groups[k]) for k in s); accs.append(sum(sum(groups[k]) for k in s) / tot)
    accs.sort()
    return accs[int(0.025 * n_boot)], accs[int(0.975 * n_boot) - 1]


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight"); fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


# ---- Fig 1: test accuracy by subset with group-bootstrap 95% CIs
runs = {c: load(c, "test") for c in COL}
subsets = [("All\n(897)", lambda r: True), ("Distr.\n(405)", lambda r: r["heuristic_distractor"]),
           ("No distr.\n(492)", lambda r: not r["heuristic_distractor"]),
           ("1 op\n(684)", lambda r: r["n_ops"] == 1), ("2 ops\n(212)", lambda r: r["n_ops"] == 2)]
fig, ax = plt.subplots(figsize=(3.45, 2.1)); w = 0.26
for j, c in enumerate(COL):
    for i, (lab, f) in enumerate(subsets):
        rows = [r for r in runs[c] if f(r)]
        acc = sum(r["correct"] for r in rows) / len(rows); lo, hi = group_ci(rows)
        x = i + (j - 1) * (w + 0.02)
        ax.bar(x, acc, w, color=COL[c], label=c if i == 0 else None, zorder=2)
        ax.errorbar(x, acc, yerr=[[acc - lo], [hi - acc]], color=INK, lw=0.8, capsize=1.5, zorder=3)
ax.set_xticks(range(len(subsets))); ax.set_xticklabels([s[0] for s in subsets], fontsize=6.5)
ax.set_ylim(0, 1); ax.set_ylabel("Exact-match accuracy"); ax.yaxis.grid(True, color=GRID, lw=0.6, zorder=0)
ax.legend(ncol=3, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.16), fontsize=7)
save(fig, "fig_accuracy_test")

# ---- Fig 2: T1 test error attribution by first failing stage
es = json.load(open(ROOT / "outputs/error_analysis/test_error_summary.json"))["T1"]
names = {"filter_dropped_needed": "Filter: dropped a needed number", "filter_kept_extra": "Filter: kept an extra number",
         "logic_wrong_program": "Logic: wrong program", "logic_no_answer_variable": "Logic: no `answer` variable",
         "logic_validator_reject": "Logic: rejected by validator", "logic_exec_error": "Logic: other execution error",
         "extraction_missing_number": "Extraction: number missing", "format_extract_json": "Extraction: bad JSON"}
labs = [k for k in names if k in es["by_label"]][::-1]
d = [es["by_label_distractor"].get(k, 0) for k in labs]; n = [es["by_label"][k] - x for k, x in zip(labs, d)]
fig, ax = plt.subplots(figsize=(3.45, 2.0))
ax.barh(range(len(labs)), d, 0.62, color=COL["B0"], label="distractor problems", zorder=2)
ax.barh(range(len(labs)), n, 0.62, left=d, color=COL["B1"], label="other problems", zorder=2, edgecolor="white", lw=0.8)
for i, k in enumerate(labs):
    ax.text(es["by_label"][k] + 2, i, str(es["by_label"][k]), va="center", fontsize=6.5, color=INK)
ax.set_yticks(range(len(labs))); ax.set_yticklabels([names[k] for k in labs], fontsize=6.5)
ax.set_xlabel(f"T1 wrong answers on test (total {es['errors']})"); ax.xaxis.grid(True, color=GRID, lw=0.6, zorder=0)
ax.legend(frameon=False, fontsize=6.5, loc="lower right")
save(fig, "fig_t1_errors_test")

# ---- Fig 3: dev accuracy vs cost, including the T1 rollback curve used to choose R_max
dev = json.load(open(ROOT / "outputs/results/dev_summary.json"))
curve = dev["rmax_selection"]["curve"]
fig, ax = plt.subplots(figsize=(3.45, 2.0))
ax.plot([p["cost_per_problem"] for p in curve], [p["acc"] for p in curve], "-o", color=COL["T1"], lw=1.5, ms=4,
        markeredgecolor="white", label="T1, R_max = 0..3", zorder=3)
for p in curve:
    ax.annotate(f"R={p['r_max']}", (p["cost_per_problem"], p["acc"]), textcoords="offset points", xytext=(0, -10),
                ha="center", fontsize=6, color=INK2)
for c in ("B0", "B1"):
    s = dev["summary"][c]
    ax.plot(s["cost_per_problem"], s["acc"], "o", color=COL[c], ms=5, markeredgecolor="white", label=c, zorder=3)
ax.set_xlabel("Cost per problem (billion params x tokens)"); ax.set_ylabel("Dev accuracy (101)")
ax.set_ylim(0.75, 1.0); ax.yaxis.grid(True, color=GRID, lw=0.6, zorder=0)
ax.legend(frameon=False, fontsize=6.5, loc="lower right")
save(fig, "fig_dev_cost_accuracy")
print("figures ->", OUT)

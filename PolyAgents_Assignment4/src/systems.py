"""The three compared systems.

B0  single Qwen2.5-14B call, chain-of-thought text ending in 'Answer: <number>'  (parsed by scoring.parse_answer)
B1  single Qwen2.5-14B call that writes a Python program, run by the sandboxed executor (tool-access control)
T1  PolyAgents team: Extraction (Gemma-2-2B, JSON) -> Filter (Llama-3.2-3B, JSON) -> Logic (Qwen2.5-Coder-3B,
    Python) -> validator -> executor, with rollback to the Filter on a detected failure (Algorithm 1 in the paper)

Each solve_* function returns a dict with the prediction, a list of every model call (role, model, tokens, cost,
latency) and, for T1, the full per-attempt trace. Cost of one call = P_m (billions of parameters) x (input + output
tokens); retries and malformed-output retries are separate calls and are always counted.
"""
import json
import re
import math

from executor import extract_code, numeric_literals, run_code
from llm import chat_with_retry
from scoring import parse_answer


class Caller:
    """Makes model calls and keeps the per-problem call log used for cost and latency accounting."""

    def __init__(self, cfg):
        self.cfg, self.calls = cfg, []

    def __call__(self, role, model, params_b, prompt, num_predict, fmt=None, attempt=0):
        opts = {"temperature": self.cfg["temperature"], "seed": self.cfg["seed"], "num_ctx": self.cfg["num_ctx"],
                "num_predict": num_predict}
        res, err, tries, failed_s = chat_with_retry(model, prompt, opts, fmt=fmt, timeout=self.cfg["call_timeout_s"],
                                                    retries=self.cfg["call_retries"])
        # 'error' keeps the last HTTP error even when a retry then succeeded; failed time is always added
        rec = {"role": role, "model": model, "attempt": attempt, "http_tries": tries, "error": err,
               "failed_s": failed_s, "ok": res is not None}
        if res:
            rec.update({k: res[k] for k in ("prompt_tokens", "gen_tokens", "done_reason", "load_s")})
            rec["wall_s"] = round(res["wall_s"] + failed_s, 3)
            rec["cost"] = round(params_b * (res["prompt_tokens"] + res["gen_tokens"]), 1)
            rec["text"] = res["text"]
        else:
            rec.update({"prompt_tokens": 0, "gen_tokens": 0, "wall_s": failed_s, "load_s": 0.0, "cost": 0.0, "text": ""})
        self.calls.append(rec)
        return res


def _fill(template, **kw):
    for k, v in kw.items():
        template = template.replace("{" + k + "}", v)
    return template


# ---------------------------------------------------------------- B0 / B1
def solve_b0(rec, cfg, prompts):
    c = cfg["conditions"]["B0"]
    call = Caller(cfg)
    res = call("solver", c["model"], c["params_b"], _fill(prompts["B0"], problem=rec["input"]), c["num_predict"])
    pred = parse_answer(res["text"]) if res else None
    return {"pred": pred, "call_failed": res is None, "parse_failed": res is not None and pred is None,
            "output": res["text"] if res else "", "calls": call.calls}


def solve_b1(rec, cfg, prompts):
    c = cfg["conditions"]["B1"]
    call = Caller(cfg)
    res = call("solver", c["model"], c["params_b"], _fill(prompts["B1"], problem=rec["input"]), c["num_predict"])
    if res is None:
        return {"pred": None, "call_failed": True, "parse_failed": False, "output": "", "calls": call.calls}
    code = extract_code(res["text"])
    ex = run_code(code, timeout=cfg["exec_timeout_s"])
    return {"pred": ex["value"], "call_failed": False, "parse_failed": ex["value"] is None,
            "exec_error": ex["error"], "output": code, "calls": call.calls}


# ---------------------------------------------------------------- T1
def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    if isinstance(v, str):
        try:
            return float(v.replace(",", "").replace("$", "").strip())
        except ValueError:
            return None
    return None


def _clean_name(s, i):
    s = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in str(s or "").strip().lower()).strip("_")
    if not s or s[0].isdigit():
        s = f"q{i}_{s}" if s else f"q{i}"
    return s


def parse_quantities(text):
    """Extraction output -> list of {name, value, unit, entity}; None if the JSON is unusable."""
    try:
        d = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    items = d.get("quantities") if isinstance(d, dict) else d
    if not isinstance(items, list):
        return None
    out, seen = [], set()
    for i, q in enumerate(items, 1):
        if not isinstance(q, dict):
            continue
        val = _num(q.get("value"))
        if val is None:
            continue
        name = _clean_name(q.get("name"), i)
        base, k = name, 2
        while name in seen:
            name, k = f"{base}_{k}", k + 1
        seen.add(name)
        out.append({"name": name, "value": val, "unit": str(q.get("unit") or ""), "entity": str(q.get("entity") or "")})
    return out if out else None


_TEXT_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def ground_quantities(quantities, text):
    """Deterministic extraction check (T1 revision 2, from dev evidence).

    Drops quantities whose value does not occur as a number in the problem text (the small extractor sometimes
    computed new numbers, e.g. a total or the answer itself) and appends any number in the text the extractor
    missed, named number_<k> with the surrounding words as its description. Returns (quantities, dropped, added).
    """
    occ = []
    for m in _TEXT_NUM.finditer(text):
        try:
            occ.append((float(m.group().replace(",", "")), m.start(), m.end()))
        except ValueError:
            pass
    remaining = list(occ)
    kept, dropped = [], []
    for q in quantities:
        hit = next((o for o in remaining if abs(o[0] - q["value"]) < 1e-9), None)
        if hit is None:
            dropped.append(q)
        else:
            remaining.remove(hit)
            kept.append(q)
    added = []
    names = {q["name"] for q in kept}
    for k, (v, s, e) in enumerate(remaining, 1):
        name = f"number_{k}"
        while name in names:
            name += "_x"
        names.add(name)
        ctx = " ".join((text[max(0, s - 40):s] + "<" + text[s:e] + ">" + text[e:e + 40]).split())
        added.append({"name": name, "value": v, "unit": "", "entity": f"number in the text: ...{ctx}..."})
    return kept + added, dropped, added


def parse_filter(text, quantities):
    """Filter output -> (kept quantities, discarded list, target); None if the JSON is unusable."""
    try:
        d = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("keep"), list):
        return None
    by_name = {q["name"]: q for q in quantities}
    keep_names = [str(n) for n in d["keep"] if str(n) in by_name]
    kept = [by_name[n] for n in dict.fromkeys(keep_names)]
    disc = d.get("discard") if isinstance(d.get("discard"), list) else []
    return kept, disc, str(d.get("target", ""))


def _fmt_value(v):
    return str(int(v)) if float(v).is_integer() else repr(float(v))


def validate(code, kept):
    """A2/A3 'variable mismatch' check: every numeric literal must be a kept value and every kept value must appear."""
    try:
        lits = numeric_literals(code)
    except SyntaxError as e:
        return f"SyntaxError: {e.msg}"
    kept_vals = [q["value"] for q in kept]
    # 0 and 1 are structural constants (e.g. rounding up with (x + y - 1) // y), allowed since T1 revision 2
    extra = [x for x in lits if x not in (0.0, 1.0) and not any(abs(x - v) < 1e-9 for v in kept_vals)]
    missing = [q["name"] for q in kept if not any(abs(x - q["value"]) < 1e-9 for x in lits)]
    if extra or missing:
        parts = []
        if extra:
            parts.append("the program uses numbers that are not kept quantities: " + ", ".join(_fmt_value(x) for x in extra))
        if missing:
            parts.append("the program does not use kept quantities: " + ", ".join(missing))
        return "Mismatch: " + "; ".join(parts)
    return None


def solve_t1(rec, question, cfg, prompts, r_max=None):
    c = cfg["conditions"]["T1"]
    ag = c["agents"]
    r_max = c["r_max"] if r_max is None else r_max
    call = Caller(cfg)
    trace = {"quantities": None, "attempts": [], "status": None}

    def json_call(role, prompt, parser, attempt):
        a = ag[role]
        for _ in range(1 + c["json_retries"]):
            res = call(role, a["model"], a["params_b"], prompt, a["num_predict"], fmt="json", attempt=attempt)
            if res is None:
                return None, "call_failed"
            parsed = parser(res["text"])
            if parsed is not None:
                return parsed, None
        return None, "malformed_json"

    quantities, why = json_call("extract", _fill(prompts["T1_extract"], problem=rec["input"]), parse_quantities, 0)
    if quantities is not None and c.get("ground_quantities", False):
        quantities, dropped, added = ground_quantities(quantities, rec["input"])
        trace["grounding"] = {"dropped": dropped, "added": added}
    trace["quantities"] = quantities
    if quantities is None:
        trace["status"] = f"extract_{why}"
        return {"pred": None, "call_failed": why == "call_failed", "parse_failed": why != "call_failed",
                "output": "", "calls": call.calls, "trace": trace}

    feedback, final = "", None
    for r in range(r_max + 1):
        att = {"attempt": r, "feedback_in": feedback}
        fp = _fill(prompts["T1_filter"], problem=rec["input"], quantities=json.dumps(quantities),
                   feedback=(f"Note: a previous attempt with your choice failed: {feedback} "
                             "Reconsider which quantities are needed.\n") if feedback else "")
        filt, why = json_call("filter", fp, lambda t: parse_filter(t, quantities), r)
        if filt is None:
            att.update({"outcome": f"filter_{why}"})
            trace["attempts"].append(att)
            feedback = "your previous answer was not valid JSON in the required format."
            if why == "call_failed":
                break
            continue
        kept, disc, target = filt
        att.update({"kept": [q["name"] for q in kept], "discarded": disc, "target": target})
        qlines = "\n".join(f"{q['name']} = {_fmt_value(q['value'])}  # {q['unit']}: {q['entity']}" for q in kept)
        lg = ag["logic"]
        res = call("logic", lg["model"], lg["params_b"], _fill(prompts["T1_logic"], question=question, problem=rec["input"],
                                                               quantities=qlines or "(none)"), lg["num_predict"],
                   attempt=r)
        if res is None:
            att.update({"outcome": "logic_call_failed"})
            trace["attempts"].append(att)
            break
        code = extract_code(res["text"])
        att["code"] = code
        mismatch = validate(code, kept)
        if mismatch:
            att.update({"outcome": "validator_mismatch", "error": mismatch})
            trace["attempts"].append(att)
            feedback = mismatch
            continue
        ex = run_code(code, timeout=cfg["exec_timeout_s"])
        if ex["error"] is None:
            att.update({"outcome": "ok", "value": ex["value"]})
            trace["attempts"].append(att)
            final = ex["value"]
            break
        att.update({"outcome": "exec_error", "error": ex["error"]})
        trace["attempts"].append(att)
        feedback = ex["error"]

    trace["status"] = "ok" if final is not None else "fail"
    any_call_failed = any(not c_["ok"] for c_ in call.calls)
    return {"pred": final, "call_failed": final is None and any_call_failed,
            "parse_failed": final is None and not any_call_failed,
            "output": trace["attempts"][-1].get("code", "") if trace["attempts"] else "",
            "calls": call.calls, "trace": trace}

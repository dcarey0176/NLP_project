"""Sandboxed execution of model-written arithmetic programs (used identically by B1 and T1).

Safety: the code is parsed first and rejected unless it uses only assignments, numbers, names, arithmetic
operators and the calls round/abs/int/float/min/max (no imports, attributes, loops, strings or I/O).
Accepted code then runs in a separate, isolated Python process (`python -I`) with empty builtins apart from
those six functions, and is killed after `timeout` seconds. The program must set a variable named `answer`.
"""
import ast
import json
import math
import re
import subprocess
import sys

ALLOWED_CALLS = {"round", "abs", "int", "float", "min", "max"}
ALLOWED_NODES = (ast.Module, ast.Assign, ast.AugAssign, ast.Expr, ast.Name, ast.Load, ast.Store, ast.Constant,
                 ast.BinOp, ast.UnaryOp, ast.Call, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod,
                 ast.Pow, ast.USub, ast.UAdd,
                 # added after dev run (B1, chal-156): conditional expressions such as rounding up with
                 # `x // y + (1 if x % y else 0)` are ordinary arithmetic and were wrongly rejected
                 ast.IfExp, ast.Compare, ast.Gt, ast.GtE, ast.Lt, ast.LtE, ast.Eq, ast.NotEq,
                 ast.BoolOp, ast.And, ast.Or, ast.Not)

_RUNNER = r'''
import json, sys
code = sys.stdin.read()
safe = {"round": round, "abs": abs, "int": int, "float": float, "min": min, "max": max}
g = {"__builtins__": safe}
try:
    exec(compile(code, "<agent>", "exec"), g)
    if "answer" not in g:
        print(json.dumps({"error": "NameError: variable 'answer' was not set"}))
    else:
        print(json.dumps({"value": float(g["answer"])}))
except Exception as e:
    print(json.dumps({"error": type(e).__name__ + ": " + str(e)}))
'''

_CODE_BLOCK = re.compile(r"```(?:python|py)?[ \t]*\n(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_code(text):
    """Take the first fenced code block; if there is none, use the whole reply."""
    m = _CODE_BLOCK.search(text or "")
    return (m.group(1) if m else (text or "")).strip()


def check_code(code):
    """Raise ValueError if the program uses anything outside the allowed arithmetic subset."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise ValueError(f"SyntaxError: {e.msg} (line {e.lineno})")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise ValueError(f"disallowed syntax: {type(node).__name__}")
        if isinstance(node, ast.Call):
            if not (isinstance(node.func, ast.Name) and node.func.id in ALLOWED_CALLS) or node.keywords:
                raise ValueError("disallowed call (only round/abs/int/float/min/max are allowed)")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise ValueError("disallowed name")
        if isinstance(node, ast.Constant) and isinstance(node.value, (bytes, complex)):
            raise ValueError("disallowed constant")
    return tree


def numeric_literals(code):
    """All int/float literals in the program (bools excluded). A leading minus is treated as part of the number."""
    tree = ast.parse(code)
    vals, negated = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant):
            negated.add(id(node.operand))
            if isinstance(node.operand.value, (int, float)) and not isinstance(node.operand.value, bool):
                vals.append(-float(node.operand.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and id(node) not in negated:
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                vals.append(float(node.value))
    return vals


def run_code(code, timeout=5.0):
    """Check and execute. Returns {'value': float or None, 'error': str or None}."""
    try:
        check_code(code)
    except ValueError as e:
        return {"value": None, "error": f"rejected: {e}"}
    try:
        p = subprocess.run([sys.executable, "-I", "-c", _RUNNER], input=code, capture_output=True,
                           text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"value": None, "error": f"TimeoutError: execution exceeded {timeout} s"}
    lines = [l for l in p.stdout.strip().splitlines() if l.strip()]
    if not lines:
        return {"value": None, "error": f"no output (exit code {p.returncode}) {p.stderr.strip()[-200:]}"}
    out = json.loads(lines[-1])
    if "error" in out:
        return {"value": None, "error": out["error"]}
    v = out["value"]
    if not math.isfinite(v):
        return {"value": None, "error": "ValueError: answer is not a finite number"}
    return {"value": v, "error": None}

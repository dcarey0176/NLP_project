"""Hand-checked tests for the sandboxed executor, the code extractor and the T1 validator (constructed inputs).

Run:  python tests/test_executor_validator.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from executor import extract_code, numeric_literals, run_code  # noqa: E402
from systems import parse_filter, parse_quantities, validate  # noqa: E402


def check(name, got, expected):
    assert got == expected, f"{name}: got {got!r}, expected {expected!r}"
    print(f"ok  {name}")


def main():
    # executor: correct programs
    check("simple program", run_code("a = 5\nb = 4\nanswer = a + b")["value"], 9.0)
    check("division gives float", run_code("answer = 7 / 2")["value"], 3.5)
    check("allowed call", run_code("answer = round(10 / 3, 2)")["value"], 3.33)
    # executor: errors are reported, never raised
    check("missing answer", run_code("x = 3")["error"], "NameError: variable 'answer' was not set")
    check("zero division", run_code("answer = 1 / 0")["error"].split(":")[0], "ZeroDivisionError")
    check("import rejected", run_code("import os\nanswer = 1")["error"], "rejected: disallowed syntax: Import")
    check("attribute rejected", run_code("answer = (1).real")["error"], "rejected: disallowed syntax: Attribute")
    check("print rejected", run_code("print(1)\nanswer = 1")["error"],
          "rejected: disallowed call (only round/abs/int/float/min/max are allowed)")
    check("loop rejected", run_code("for i in range(3):\n    pass\nanswer = 1")["error"],
          "rejected: disallowed syntax: For")
    check("timeout", run_code("answer = 9 ** 9 ** 9", timeout=2)["error"], "TimeoutError: execution exceeded 2 s")
    # code extraction
    check("fenced block", extract_code("Here:\n```python\nanswer = 1\n```\nDone"), "answer = 1")
    check("no fence", extract_code("answer = 2"), "answer = 2")
    # literals (negative numbers count once, as negative)
    check("literals", sorted(numeric_literals("a = 5\nb = -3\nanswer = a * b + 2.5")), [-3.0, 2.5, 5.0])
    # validator: the A2/A3 'variable mismatch' rule
    kept = [{"name": "a", "value": 5.0}, {"name": "b", "value": 4.0}]
    check("validator ok", validate("a = 5\nb = 4\nanswer = a + b", kept), None)
    check("validator extra number", validate("a = 5\nb = 4\nanswer = a + b + 3", kept),
          "Mismatch: the program uses numbers that are not kept quantities: 3")
    check("validator missing kept", validate("a = 5\nanswer = a", kept),
          "Mismatch: the program does not use kept quantities: b")
    # corrected during development: the constants 0 and 1 are allowed, and conditional expressions run
    check("validator allows 0 and 1", validate("a = 5\nb = 4\nanswer = (a + b) * 1 - 0", kept), None)
    check("conditional expression", run_code("a = 5\nb = 4\nanswer = a - b if a > b else b - a")["value"], 1.0)
    # JSON parsing of agent outputs
    q = parse_quantities('{"quantities": [{"name": "Small Seats", "value": "2"}, {"name": "x", "value": 14}, '
                         '{"name": "x", "value": 23}, {"name": "bad", "value": "two"}]}')
    check("quantities parsed", [(d["name"], d["value"]) for d in q], [("small_seats", 2.0), ("x", 14.0), ("x_2", 23.0)])
    check("quantities malformed", parse_quantities("not json"), None)
    kept2, disc, target = parse_filter('{"target": "t", "keep": ["x", "nope", "x"], "discard": []}', q)
    check("filter keeps known names once", [d["name"] for d in kept2], ["x"])
    check("filter malformed", parse_filter('{"keep": "x"}', q), None)
    print("ALL PASS")


if __name__ == "__main__":
    main()

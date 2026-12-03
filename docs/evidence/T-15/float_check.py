#!/usr/bin/env python3
"""T-15 A7 (R351; R354 item 2, option (a)): the model uses integers only, but in its two test-input generators.

    python3 -I -B docs/evidence/T-15/float_check.py [PATH]
    python3 -I -B docs/evidence/T-15/float_check.py --planted

Reads PATH (default tests/host/sim_model.py, the working tree's) and walks its syntax tree. Float literals and
rng.random() are allowed only inside the bodies of random_case and random_log_writes, which must stay byte for byte as
at 2ac2596 (read from git's objects). Each of these is a finding (FAIL), printed with its line:
  float      a float literal outside the two bodies;      complex    a complex literal anywhere;
  div        a `/` (true division) anywhere;               divassign  a `/=` anywhere;
  float-call a call of float( anywhere;                    math       `import math` or `from math import ...`;
  random     a call of .random() outside the two bodies;  generator  a call of random_case or random_log_writes
                                                                      anywhere in the model;
  body       random_case or random_log_writes missing, repeated, or not byte for byte its text at 2ac2596.
Each allowed literal and .random() call is printed as ALLOWED with its line. Last line: A7=PASS findings=0 allowed=N,
or A7=FAIL findings=N. Exit 0 PASS, 1 FAIL, 2 the input could not be read or parsed. Writes nothing.
check_source(text, old_text) is the same check on two texts. --planted runs it on planted copies of the working tree's
model, one per kind (PLANTS: a text appended, and BODY: a literal changed inside random_case), against the model's own
text, and on the model unplanted: each planted kind must be found and the model must give none; last line
PLANTED=PASS or PLANTED=FAIL. The host test tests/host/test_t15_float_check.py runs both modes."""

import ast
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import a2_ruled  # noqa: E402  (git through host/src_stamp.py's pinned git, GIT_* refused)

OLD_AT = a2_ruled.OLD_AT
MODEL = "tests/host/sim_model.py"
ALLOWED = ("random_case", "random_log_writes")
# (kind, text appended to the model): one planted copy per kind of finding
PLANTS = (
    ("float", "\nX_T15 = 0.5\n"),
    ("complex", "\nX_T15 = 2j\n"),
    ("div", "\n\ndef _t15(a, b):\n    return a / b\n"),
    ("divassign", "\n\ndef _t15(a):\n    a /= 2\n    return a\n"),
    ("float-call", "\nX_T15 = float(3)\n"),
    ("math", "\nimport math\n"),
    ("math", "\nfrom math import floor\n"),
    ("random", "\n\ndef _t15(rng):\n    return rng.random()\n"),
    ("generator", "\n\ndef _t15(rng):\n    return random_case(rng)\n"),
    ("generator", "\n\ndef _t15(rng):\n    return random_log_writes(rng)\n"),
)
BODY = ("if rng.random() < 0.3:", "if rng.random() < 0.31:")   # inside random_case: the body kind


def bodies(tree, text):
    """{name: [source text of each top-level def of that name]} for the two allowed functions."""
    out = {n: [] for n in ALLOWED}
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in ALLOWED:
            out[n.name].append((n, ast.get_source_segment(text, n)))
    return out


def check_source(text, old_text):
    """(findings, allowed): each a list of (line, kind, what)."""
    tree = ast.parse(text)
    old = bodies(ast.parse(old_text), old_text)
    mine = bodies(tree, text)
    findings, allowed = [], []
    spans = []
    for name in ALLOWED:
        if len(mine[name]) != 1:
            findings.append((0, "body", "%s defined %d times" % (name, len(mine[name]))))
            continue
        node, seg = mine[name][0]
        spans.append((node.lineno, node.end_lineno, name))
        if len(old[name]) != 1 or seg != old[name][0][1]:
            findings.append((node.lineno, "body", "%s is not byte for byte its text at %s" % (name, OLD_AT[:12])))

    def inside(line):
        return next((s[2] for s in spans if s[0] <= line <= s[1]), None)

    for n in ast.walk(tree):
        line = getattr(n, "lineno", 0)
        if isinstance(n, ast.Constant) and isinstance(n.value, complex):
            findings.append((line, "complex", repr(n.value)))
        elif isinstance(n, ast.Constant) and isinstance(n.value, float):
            if inside(line):
                allowed.append((line, "float", "%r in %s" % (n.value, inside(line))))
            else:
                findings.append((line, "float", repr(n.value)))
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            findings.append((line, "div", "a / b"))
        elif isinstance(n, ast.AugAssign) and isinstance(n.op, ast.Div):
            findings.append((line, "divassign", "a /= b"))
        elif isinstance(n, ast.Import):
            for a in n.names:
                if a.name == "math" or a.name.startswith("math."):
                    findings.append((line, "math", "import %s" % a.name))
        elif isinstance(n, ast.ImportFrom) and (n.module == "math" or (n.module or "").startswith("math.")):
            findings.append((line, "math", "from %s import ..." % n.module))
        elif isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name) and f.id == "float":
                findings.append((line, "float-call", "float(...)"))
            elif isinstance(f, ast.Name) and f.id in ALLOWED:
                findings.append((line, "generator", "%s(...) called" % f.id))
            elif isinstance(f, ast.Attribute) and f.attr == "random":
                if inside(line):
                    allowed.append((line, "random", ".random() in %s" % inside(line)))
                else:
                    findings.append((line, "random", ".random() called"))
    return sorted(findings), sorted(allowed)


def planted_results(model):
    """[(name, expected kind, the kinds found, as expected)] for the model unplanted and each planted copy."""
    out = []
    found, allowed = check_source(model, model)
    out.append(("unplanted", "none", sorted({k for _, k, _ in found}), not found and bool(allowed)))
    for kind, text in PLANTS:
        found, _ = check_source(model + text, model)
        kinds = sorted({k for _, k, _ in found})
        out.append(("appended %r" % text.strip().replace("\n", "; "), kind, kinds, kind in kinds))
    if model.count(BODY[0]) != 1:
        out.append(("body %r -> %r" % BODY, "body", ["(the text is not in the model once)"], False))
    else:
        found, _ = check_source(model.replace(BODY[0], BODY[1]), model)
        kinds = sorted({k for _, k, _ in found})
        out.append(("body %r -> %r" % BODY, "body", kinds, kinds == ["body"]))
    return out


def main(argv):
    if argv == ["--planted"]:
        path = os.path.join(a2_ruled.REPO, MODEL)
        with open(path, "rb") as f:
            data = f.read()
        print("A7 planted: %s, %d bytes, sha256 %s" % (MODEL, len(data), a2_ruled.sha(data)))
        res = planted_results(data.decode("utf-8"))
        for name, kind, kinds, ok in res:
            print("PLANTED %s: expected %s; found %s; %s" % (name, kind, ",".join(kinds) or "none",
                                                            "AS-EXPECTED" if ok else "UNEXPECTED"))
        ok = all(r[3] for r in res)
        print("PLANTED=%s copies=%d" % ("PASS" if ok else "FAIL", len(res)))
        return 0 if ok else 1
    if len(argv) > 1 or argv[:1] == ["--planted"]:
        print(__doc__, file=sys.stderr)
        return 2
    path = argv[0] if argv else os.path.join(a2_ruled.REPO, MODEL)
    try:
        with open(path, "rb") as f:
            data = f.read()
        old = a2_ruled.show(OLD_AT, MODEL)
        text, old_text = data.decode("utf-8"), old.decode("utf-8")
        findings, allowed = check_source(text, old_text)
    except (OSError, UnicodeDecodeError, SyntaxError, a2_ruled.Bad) as e:
        print("A7: refusing: %s" % e)
        return 2
    label = os.path.relpath(os.path.realpath(path), a2_ruled.REPO)
    print("A7: %s, %d bytes, sha256 %s; the allowed bodies compared with %s at %s (sha256 %s)" % (
        label, len(data), a2_ruled.sha(data), MODEL, OLD_AT[:12], a2_ruled.sha(old)))
    for line, kind, what in allowed:
        print("A7 ALLOWED line %d: %s %s" % (line, kind, what))
    for line, kind, what in findings:
        print("A7 FAIL line %d: %s: %s" % (line, kind, what))
    if findings:
        print("A7=FAIL findings=%d allowed=%d" % (len(findings), len(allowed)))
        return 1
    print("A7=PASS findings=0 allowed=%d" % len(allowed))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

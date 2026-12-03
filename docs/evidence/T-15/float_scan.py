#!/usr/bin/env python3
"""T-15 plan, section 0: what today's tests/host/sim_model.py holds that A7 ("no float literal, no / division, no
float( call, no math import") would refuse. Plan evidence, not A7's script (float_check.py comes after the ruling).

    python3 -I -B docs/evidence/T-15/float_scan.py [FILE]

FILE defaults to tests/host/sim_model.py. Parses it (never runs it) and prints one line per float or complex literal,
`/` or `/=`, `float(` or `round(` call, `.random()` call and import, with its line, then a count. Writes nothing.
Exit 0."""

import ast
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))


def main(argv):
    path = argv[0] if argv else os.path.join(REPO, "tests", "host", "sim_model.py")
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    found = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, (float, complex)):
            found.append((n.lineno, "float literal %r" % (n.value,)))
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div):
            found.append((n.lineno, "division /"))
        elif isinstance(n, ast.AugAssign) and isinstance(n.op, ast.Div):
            found.append((n.lineno, "division /="))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("float", "round"):
            found.append((n.lineno, "call %s(" % n.func.id))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "random":
            found.append((n.lineno, "call .random()"))
        elif isinstance(n, ast.Import):
            found.append((n.lineno, "import %s" % ", ".join(a.name for a in n.names)))
        elif isinstance(n, ast.ImportFrom):
            found.append((n.lineno, "from %s import ..." % n.module))
    funcs = [(n.lineno, n.end_lineno, n.name) for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    for line, what in sorted(found):
        inside = [name for lo, hi, name in funcs if lo <= line <= hi]
        print("line %d: %s (in %s)" % (line, what, inside[-1] if inside else "module level"))
    print("float literals: %d; divisions: %d" % (sum(1 for _, w in found if w.startswith("float literal")),
                                                 sum(1 for _, w in found if w.startswith("division"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

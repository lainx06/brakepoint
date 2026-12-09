#!/usr/bin/env python3
"""a7_scenario_check.py: throwaway, not product code (T-12 step 7, A7's second part; R384 item 7, R383; plan section
6, "Cross-checks"): no checker, reader or card script decides a file's admission with the host model's scenario check
(tests/host/sim_model.py). Walks every Python file of checker8/, host/evidence8.py, host/a6_forms8.py and the card's
evidence scripts (docs/evidence/T-12/*.py), as git lists them, with `ast`, and prints every use of the name: a Name or
an Attribute of that name, an import of it (or an alias to it), a function or class defined with it, and a string
constant equal to it (a getattr's argument). The name is made at run time, so this file's own text never spells it.
Prints `R384_ITEM7 uses=<n> files=<m>`; exit 0 when n is 0, 1 when it is not, 2 when a file cannot be parsed.
Usage (repository root): python3 -I -B docs/evidence/T-12/a7_scenario_check.py [--root DIR]
  --root DIR: read the same repository-relative files under DIR instead (the planted copy of step 7's red).
"""
import ast
import hashlib
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
NAME = "_".join(("scenario", "check"))
SCOPE = ("checker8/*.py", "host/evidence8.py", "host/a6_forms8.py", "docs/evidence/T-12/*.py")


def files():
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "ls-files", "-z", "--"] + list(SCOPE),
                       capture_output=True, timeout=120, env={"PATH": "/usr/bin:/bin"})
    if p.returncode != 0:
        raise SystemExit("a7_scenario_check: git ls-files failed (%d)" % p.returncode)
    return sorted(f for f in p.stdout.decode().split("\0") if f)


def uses(tree):
    out = []
    for node in ast.walk(tree):
        kind = None
        if isinstance(node, ast.Name) and node.id == NAME:
            kind = "name"
        elif isinstance(node, ast.Attribute) and node.attr == NAME:
            kind = "attribute"
        elif isinstance(node, ast.alias) and NAME in (node.name.split(".")[-1], node.asname):
            kind = "import"
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == NAME:
            kind = "definition"
        elif isinstance(node, ast.Constant) and node.value == NAME:
            kind = "string"
        if kind:
            out.append((getattr(node, "lineno", 0), kind))
    return sorted(out)


def main(argv):
    root = REPO
    if len(argv) == 3 and argv[1] == "--root":
        root = os.path.abspath(argv[2])
    elif len(argv) != 1:
        print(__doc__.split("Usage")[1].strip(), file=sys.stderr)
        return 2
    paths = files()
    print("# T-12 A7 (R384 item 7): uses of the host model's scenario check by name, ast walk; checker-v8-pre "
          "(working name; not a tag, not frozen)")
    print("# script sha256 %s" % hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest())
    print("# root: %s; scope: %s" % ("this repository" if root == REPO else "--root (a planted copy)",
                                     " ".join(SCOPE)))
    total, bad = 0, 0
    for path in paths:
        full = os.path.join(root, path)
        try:
            with open(full, "rb") as f:
                data = f.read()
            tree = ast.parse(data, filename=path)
        except (OSError, SyntaxError, ValueError) as e:
            print("UNREADABLE %s (%s)" % (path, type(e).__name__))
            bad += 1
            continue
        found = uses(tree)
        print("FILE %s sha256 %s uses=%d" % (path, hashlib.sha256(data).hexdigest(), len(found)))
        for line, kind in found:
            print("USE %s:%d %s" % (path, line, kind))
        total += len(found)
    print("R384_ITEM7 uses=%d files=%d unreadable=%d" % (total, len(paths), bad))
    return 2 if bad else (1 if total else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

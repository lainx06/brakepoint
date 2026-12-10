#!/usr/bin/env python3
"""step8_plant.py: throwaway, not product code (T-12b plan step 8; R394 item 10, Q-W2 (b)). Writes checker8/plant.py,
the witness's plant model, as a frozen copy of the host model's plant and generator:

    python3 -I -B docs/evidence/T-12b/step8_plant.py [--check]

The host model is tests/host/sim_model.py (T-02, T-03a, T-07, T-15, T-11b; written in Python from the ruled documents,
apart from simd's C: its own docstring). The copy holds the definitions that its Run class and run() need, and the
allowance generator's (is_allow, ages, log_delay, age_max, delay_max), found by following the names each definition
uses (ast), each copied word for word (ast.get_source_segment) in the host model's order, under a header that names
where they come from without naming the host model's file (checker8's independence test refuses that name in any
checker8 file, R53). It refuses (exit 1, nothing written) if the copied text holds a name that test refuses, a
floating-point literal, or an import. With --check it writes nothing and exits 0 only when checker8/plant.py equals
what it would write. stdlib only."""

import ast
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MODEL = os.path.join(REPO, "tests", "host", "sim_model.py")
OUT = os.path.join(REPO, "checker8", "plant.py")
ROOTS = ("Run", "run", "is_allow", "ages", "log_delay", "age_max", "delay_max")
# tests/host/test_t12_independence.py's FORBIDDEN_NAMES, and what a frozen integer plant must not hold
REFUSED = ("sim_core", "sim_model", "sim_scenario", "sim_trace_read", "sim_replay", "sim_host", "lab_judge",
           "ctrl_core", "ctrl_model", "target/include", "tests/host", "ctrl_rule", "plain_unit", "import ", "float")

HEADER = '''"""checker-v8-pre's plant model for the feasibility witness (docs/spec-v1.md D2.9 (a), ruled by
R255; D6.7 (c), ruled by R253; R394 item 10, Q-W2 (b); docs/checker-rules-v8.md, "The feasibility witness").

A frozen copy, made by docs/evidence/T-12b/step8_plant.py, of the host model's plant and generator: the Python model
of simd's per-tick rules that T-02 wrote from docs/scenario-format.md, docs/device-contract.md and
docs/trace-format.md, T-15 extended to the 2D plant and T-11b (R373 item 3) to the allowance generator, from the
ruled text and not from simd's code (R53). Every definition below is that model's own, word for word and in its
order: the ones its Run class and run() use, and the generator's. T-12b's witness test holds the copy equal to the
original, definition by definition, and shows that it reproduces the committed live sections checker-v8-pre reads,
field for field without wall_ns; a section it does not reproduce is listed there. Integers only; no imports; it
opens no file. The witness's plant is the host model's copy: it is not independent of that model (R394 item 10).
"""
'''


def closure(src):
    tree = ast.parse(src)
    defs, order = {}, []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            names = [n.name]
        elif isinstance(n, ast.Assign):
            names = [t.id for t in n.targets if isinstance(t, ast.Name)]
        else:
            continue
        for name in names:
            if name in defs:
                sys.exit("step8_plant: %s is defined twice in the host model" % name)
            defs[name] = n
            order.append(n)
    need, todo = set(ROOTS), list(ROOTS)
    while todo:
        for x in ast.walk(defs[todo.pop()]):
            if isinstance(x, ast.Name) and x.id in defs and x.id not in need:
                need.add(x.id)
                todo.append(x.id)
    keep = []
    for n in order:
        names = [n.name] if not isinstance(n, ast.Assign) else [t.id for t in n.targets]
        if any(name in need for name in names) and n not in keep:
            keep.append(n)
    return keep


def text(src):
    parts, prev = [], None
    for n in closure(src):
        seg = ast.get_source_segment(src, n)
        if prev is not None:
            parts.append("\n" if isinstance(n, ast.Assign) and isinstance(prev, ast.Assign) and
                         n.lineno == prev.end_lineno + 1 else "\n\n\n")
        parts.append(seg)
        prev = n
    body = "".join(parts) + "\n"
    for bad in REFUSED:
        if bad in body:
            sys.exit("step8_plant: the copied text holds %r" % bad)
    for x in ast.walk(ast.parse(body)):
        if isinstance(x, ast.Constant) and isinstance(x.value, float):
            sys.exit("step8_plant: the copied text holds a floating-point literal")
        if isinstance(x, (ast.Import, ast.ImportFrom)):
            sys.exit("step8_plant: the copied text holds an import")
    return HEADER + "\n" + body


def main(argv):
    if argv not in ([], ["--check"]):
        print("usage: step8_plant.py [--check]", file=sys.stderr)
        return 2
    with open(MODEL, encoding="utf-8") as f:
        want = text(f.read())
    if argv == ["--check"]:
        try:
            with open(OUT, encoding="utf-8") as f:
                have = f.read()
        except OSError:
            have = None
        print("PLANT_COPY=%s" % ("SAME" if have == want else "DIFFERS"))
        return 0 if have == want else 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(want)
    print("step8_plant: wrote checker8/plant.py, %d definitions, %d lines" % (len(closure(open(MODEL).read())),
                                                                          want.count("\n")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

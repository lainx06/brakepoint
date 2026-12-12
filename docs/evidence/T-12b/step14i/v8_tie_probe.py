#!/usr/bin/env python3
"""throwaway evidence script, not product code, not a checker option (T-12b step 14i, NEXT 130): information for the
lead only, never a verdict of record. checker-v8-pre's tie to its run gate (checker8/evidence_in.py gate_run(), from
T-12 step 2) takes the gate's line after "A6 PASS run=<run> (acceptance)" only when it starts "  rule 9: replay driver "
(host/a6_check.py's line, printed for committed-form sections). host/a6_forms8.py prints "rule 9 (<labels>): replay
driver ..." for T-07-form and 2D sections (a6_forms8.py replay_new(); tests/host/test_t12_rule9.py pins it), so a run
whose simd sections are all in the new form, as block L's two runs are, is refused by the tie and every cell is
INCONCLUSIVE. This script runs checker8/check.py's own main() in this process with one change: gate_run()'s source,
read with inspect, has that one condition widened to accept either line, and is executed in evidence_in's namespace;
nothing under checker8/ is written. It prints each row's eight cells, then the same run without
the change (checker8 as committed), so the two can be read side by side.
Usage (repository root): python3 -I -B docs/evidence/T-12b/step14i/v8_tie_probe.py RUN_DIR ROWS
(ROWS comma-separated). stdlib only; no network; writes only a temporary folder under build/t12b/ (removed).
"""
import contextlib
import hashlib
import inspect
import io
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
OLD = 'if not after or not after[0].startswith("  rule 9: replay driver "):'
NEW = ('if not after or not (after[0].startswith("  rule 9: replay driver ") or '
       're.match(r"  rule 9 \\([^)]*\\): replay driver ", after[0])):')
RULES = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]


def judge(run_dir, rows, widened):
    sys.path.insert(0, os.path.join(REPO, "checker8"))
    for n in [n for n in sys.modules if n in ("check", "evidence_in", "rules", "geometry", "report", "gates",
                                               "doubts", "compliance", "witness", "plant")]:
        del sys.modules[n]
    import evidence_in
    import check
    if widened:
        src = inspect.getsource(evidence_in.gate_run)
        if src.count(OLD) != 1:
            raise SystemExit("v8_tie_probe: the condition is not in gate_run() once: refused")
        exec(compile(src.replace(OLD, NEW), evidence_in.__file__, "exec"), evidence_in.__dict__)
    tmp = tempfile.mkdtemp(prefix="v8-tie-probe-", dir=os.path.join(REPO, "build", "t12b"))
    try:
        with contextlib.redirect_stdout(io.StringIO()):   # its report text names the temporary folder: not kept
            rc = check.main(["matrix", os.path.abspath(run_dir), "--rows", rows, "--out", os.path.join(tmp, "out")])
        with open(os.path.join(tmp, "out", "matrix.json"), encoding="utf-8") as f:
            matrix = json.load(f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        sys.path.remove(os.path.join(REPO, "checker8"))
    return rc, matrix


def show(tag, rc, matrix):
    gate = matrix.get("evidence", {}).get("run_gate", [])
    print("%s exit=%s run=%s run_gate_problems=%d%s" % (tag, rc, matrix.get("run"), len(gate),
                                                        (" (%s)" % "; ".join(str(g)[:160] for g in gate[:2]))
                                                        if gate else ""))
    for r in matrix.get("rows", []):
        cells = r.get("rules", {})
        print("%s %s %s" % (tag, r.get("row"), " ".join("%s=%s" % (k, cells.get(k, {}).get("verdict") or "-")
                                                       for k in RULES)))


def main(argv):
    if len(argv) != 2:
        print("usage: v8_tie_probe.py RUN_DIR ROWS")
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("v8_tie_probe: GIT_* variables are set: refused (R43)")
        return 2
    with open(os.path.abspath(__file__), "rb") as f:
        print("# v8_tie_probe sha256 %s; information only, not a verdict of record" % hashlib.sha256(f.read()).hexdigest())
    print("# widened condition: %s" % NEW)
    rc, m = judge(argv[0], argv[1], True)
    show("WIDENED", rc, m)
    rc, m = judge(argv[0], argv[1], False)
    show("AS_COMMITTED", rc, m)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

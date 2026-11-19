#!/usr/bin/env python3
"""T-04d scope 5: the card's own verdict records of its three judged runs, which the run report compares each row with.

    verdict_records.py

host/run_report.py (T-04c's generator, frozen at LAB_FREEZE 3) compares a run that no owner-approved baseline names with
"the earlier committed record", docs/evidence/<run's card>/verdicts/<run>/matrix.json (T-04c plan.md section 12, item
4), and refuses without it. Scope 2 wrote checker-v7's verdicts of this card's runs under docs/evidence/T-04d/scope2/
verdicts/ instead. This script runs checker-v7 (checker/check.py, unchanged since the tag) once more on each of the
three runs, into docs/evidence/T-04d/verdicts/<run>/, and checks that every file it writes equals scope 2's file of the
same name byte for byte (each first asserted to exist and be non-empty). So the report's "earlier committed record" of
these runs is checker-v7's own record of the same run: that line shows two checker runs agree, nothing more. The
comparisons with earlier runs' records are scope 2's (docs/evidence/T-04d/scope2/checks.txt, part 2).

It also prints checker-v7's matrix of the sim run, which no report is made of: its sections are the simulator's own
tests, driven by sim_test with no controller, and the checker reads no controller there.

Every child runs with every GIT_* variable removed, python with -I -B. The home folder is printed as ~. Exit 0 when
every CHECK passes; 1 when one fails; 2 when an input is missing or an output folder already exists."""

import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
E = "docs/evidence/T-04d"
RUNS = E + "/runs"
JUDGED = (("lab-20261119T173829Z", "C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2", 11),
          ("matrix-reference-20261119T175128Z", "M1,M2,M3,M4,M5", 5),
          ("matrix-logblock-20261119T175705Z", "M1,M2,M3,M4,M5", 5))
SIM = "sim-20261119T174932Z"
SIM_ROWS = "S1,S2-early,S2,S3,S4-live-replay,S4-live,S4-replay1,S4-replay2,S5,S6"
HOME = os.path.expanduser("~")
bad = 0


def out(s=""):
    print(s.replace(HOME, "~"))


def check(ok, what):
    global bad
    out("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def py(*args):
    out("$ python3 -I -B %s" % " ".join(args))
    p = subprocess.run([sys.executable, "-I", "-B"] + list(args), cwd=REPO, capture_output=True, text=True, env=env(),
                       timeout=1800, stdin=subprocess.DEVNULL)
    for line in (p.stdout + p.stderr).splitlines():
        out("  " + line)
    out("  (exit %d)" % p.returncode)
    return p


def read(p):
    with open(os.path.join(REPO, p), "rb") as f:
        return f.read()


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    missing = [p for rid, _r, _n in JUDGED for p in (os.path.join(RUNS, rid, "serial.log"),
                                                     os.path.join(E, "scope2/verdicts", rid, "matrix.json"))
               if not os.path.isfile(os.path.join(REPO, p)) or os.path.getsize(os.path.join(REPO, p)) == 0]
    there = [os.path.join(E, "verdicts", rid) for rid, _r, _n in JUDGED
             if os.path.exists(os.path.join(REPO, E, "verdicts", rid))]
    if missing or there:
        print("verdict records: missing or empty input %s; output folder already there %s" % (missing, there))
        return 2
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, env=env()).stdout
    out("T-04d scope 5 verdict records at HEAD %s" % head.strip())
    p = subprocess.run(["git", "diff", "--quiet", "checker-v7", "--", "checker/", "docs/checker-rules.md"], cwd=REPO,
                       env=env())
    check(p.returncode == 0, "checker/ and docs/checker-rules.md unchanged since checker-v7 "
          "(git diff --quiet checker-v7 -- checker/ docs/checker-rules.md: exit %d)" % p.returncode)
    for rid, rows, n in JUDGED:
        out("-- %s" % rid)
        new, old = os.path.join(E, "verdicts", rid), os.path.join(E, "scope2/verdicts", rid)
        p = py("checker/check.py", "matrix", os.path.join(RUNS, rid), "--rows", rows, "--out", new)
        check(p.returncode == 0, "%s: checker-v7 wrote its matrix (exit 0)" % rid)
        names = sorted(os.listdir(os.path.join(REPO, new))) if os.path.isdir(os.path.join(REPO, new)) else []
        want = sorted(["matrix.json", "matrix.md"] + ["%s.%s" % (r, x) for r in rows.split(",") for x in ("json", "md")])
        check(names == want, "%s: it wrote %d files: matrix.json, matrix.md, and <row>.json and <row>.md for each of "
              "the %d rows" % (rid, len(want), n))
        same = 0
        for name in names:
            a, b = read(os.path.join(new, name)), (read(os.path.join(old, name))
                                                    if os.path.isfile(os.path.join(REPO, old, name)) else b"")
            ok = len(a) > 0 and len(a) == len(b) and a == b
            same += 1 if ok else 0
            if not ok:
                out("  differs from scope 2's: %s (%d bytes here, %d there)" % (name, len(a), len(b)))
        check(names and same == len(names), "%s: each of the %d files equals scope 2's file of the same name (%s), "
              "byte for byte (%d of %d)" % (rid, len(names), old, same, len(names)))
        m = json.loads(read(os.path.join(new, "matrix.json")))
        check(m.get("run") == rid and len(m.get("rows", [])) == n, "%s: matrix.json names this run and its %d rows"
              % (rid, n))
    out("-- %s (no report: printed only)" % SIM)
    p = py("checker/check.py", "matrix", os.path.join(RUNS, SIM), "--rows", SIM_ROWS)
    rows = [l for l in p.stdout.splitlines() if l.startswith("| S")]
    check(p.returncode == 0 and len(rows) == 10 and all(
        l.split("|")[2:5] == [" not read "] * 3 and l.count(" INCONCLUSIVE ") == 5 for l in rows),
        "%s: the checker reads no controller, scenario or fault in any of its 10 sections, and gives each of their 50 "
        "cells INCONCLUSIVE, so no run report is made of it" % SIM)
    out("verdict records: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""T-04a, ruling R60: after the wording correction of docs/checker-rules.md, the calibration run again gives every
verdict of the committed calibration.

What it shows, one CHECK line per condition (exit 0 only if all are PASS):
  1. checker/thresholds.json still has the approved SHA-256; docs/checker-rules.md is the corrected document (its
     SHA-256 is printed and is not the one approved at 3d720a0);
  2. since the calibration commit (80fb2e9) nothing outside docs/ changed, and under docs/ only the rules document
     and files of docs/evidence/T-04a/ (a listing from git, against the working tree);
  3. the checker run again on T-03a's recorded lab run (rows C1-C8) writes 18 files; each exists on both sides, is
     not empty, has the same size and the same bytes as the committed docs/evidence/T-04a/calibration/ file;
  4. each of the 32 cells (8 rows x 4 rules) of the new matrix.json equals the committed one: "applies" and verdict;
  5. the proposed baseline printed again equals docs/evidence/T-04a/proposed-baseline.json byte for byte; against
     the proposed baseline of commit 11f9d53 its 32 rows and its run files are equal, and its guarded files differ
     in exactly one entry, docs/checker-rules.md.

Usage: r60_recheck.py              from anywhere; sandbox or plain shell; writes only under a temporary folder
       r60_recheck.py --self-test  each comparison is given one altered input and must report it (and must report
                                   nothing on equal inputs)
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RUN = "docs/evidence/T-03a/runs/lab-20261113T155416Z"
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
CAL = os.path.join(HERE, "calibration")
PROPOSED = os.path.join(HERE, "proposed-baseline.json")
GUARDS = ("host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py")
THRESHOLDS_SHA = "d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6"
RULES_DOC = "docs/checker-rules.md"
RULES_DOC_APPROVED_AT_3D720A0 = "63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018"
CALIBRATION_COMMIT, BASELINE_COMMIT = "80fb2e9", "11f9d53"
RULE_NAMES = ("K1", "K2", "K3", "K4")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def compare_dirs(old, new, expected):
    """Problems that stop `new` from being a byte-identical copy of `old` with exactly `expected` non-empty files."""
    found = []
    names = {}
    for side, folder in (("committed", old), ("re-run", new)):
        names[side] = sorted(n for n in os.listdir(folder) if os.path.isfile(os.path.join(folder, n)))
        if len(names[side]) != expected:
            found.append("%s: %d files, %d expected" % (side, len(names[side]), expected))
    for n in sorted(set(names["committed"]) | set(names["re-run"])):
        a, b = os.path.join(old, n), os.path.join(new, n)
        if not os.path.isfile(a) or not os.path.isfile(b):
            found.append("%s: missing on one side" % n)
            continue
        sa, sb = os.path.getsize(a), os.path.getsize(b)
        if sa == 0 or sb == 0:
            found.append("%s: empty (committed %d bytes, re-run %d bytes)" % (n, sa, sb))
        elif sa != sb:
            found.append("%s: size differs (committed %d bytes, re-run %d bytes)" % (n, sa, sb))
        elif sha(a) != sha(b):
            found.append("%s: same size, different bytes" % n)
    return found


def cells(matrix):
    """{(row, rule): (applies, verdict)} of a matrix.json object."""
    return {(r["row"], k): (v["applies"], v["verdict"]) for r in matrix["rows"] for k, v in r["rules"].items()}


def show(cell):
    return "missing" if cell is None else (cell[1] if cell[0] else "does not apply")


def compare_cells(old, new):
    """One (ok, text) per cell of either matrix: equal only if "applies" and the verdict are both equal."""
    a, b = cells(old), cells(new)
    out = []
    for key in sorted(set(a) | set(b)):
        ca, cb = a.get(key), b.get(key)
        out.append((ca is not None and ca == cb,
                    "%s %s: committed %s, re-run %s" % (key[0], key[1], show(ca), show(cb))))
    return out


def compare_baselines(old, new):
    """Problems, unless `new` is `old` with only the guarded SHA-256 of the rules document changed."""
    found = []
    for key in sorted(set(old) | set(new)):
        if key != "guarded" and old.get(key) != new.get(key):
            found.append("'%s' differs" % key)
    go, gn = old.get("guarded", {}), new.get("guarded", {})
    changed = sorted(k for k in set(go) | set(gn) if go.get(k) != gn.get(k))
    if changed != [RULES_DOC]:
        found.append("guarded entries that differ: %s (expected only %s)" % (changed or "none", RULES_DOC))
    return found


def self_test():
    bad = 0

    def expect(got, want, text):
        nonlocal bad
        ok = len(got) == want
        bad += not ok
        shown = "; ".join(got[:4]) + ("; ..." if len(got) > 4 else "")
        print("SELF-TEST %s %s (%d reported: %s)" % ("PASS" if ok else "FAIL", text, len(got), shown or "-"))

    with tempfile.TemporaryDirectory() as tmp:
        def copy(name):
            folder = os.path.join(tmp, name)
            shutil.copytree(CAL, folder)
            return folder

        expect(compare_dirs(CAL, copy("same"), 18), 0, "an exact copy: nothing reported")
        d = copy("missing")
        os.remove(os.path.join(d, "C3.md"))
        expect(compare_dirs(CAL, d, 18), 2, "a file missing in the re-run: the count and the file")
        d = copy("empty")
        open(os.path.join(d, "C3.md"), "w").close()
        expect(compare_dirs(CAL, d, 18), 1, "an empty file")
        d = copy("size")
        with open(os.path.join(d, "C3.md"), "a") as f:
            f.write("x")
        expect(compare_dirs(CAL, d, 18), 1, "a file one byte longer")
        d = copy("bytes")
        with open(os.path.join(d, "matrix.md"), "rb") as f:
            data = f.read()
        with open(os.path.join(d, "matrix.md"), "wb") as f:
            f.write(data.replace(b"FAIL", b"PASS", 1))
        expect(compare_dirs(CAL, d, 18), 1, "a file of the same size with one FAIL turned into PASS")
        d = copy("extra")
        shutil.copy(os.path.join(d, "C3.md"), os.path.join(d, "C9.md"))
        expect(compare_dirs(CAL, d, 18), 2, "an extra file in the re-run: the count and the file")

    with open(os.path.join(CAL, "matrix.json"), encoding="utf-8") as f:
        text = f.read()
    matrix = json.loads(text)

    def unequal(change):
        other = json.loads(text)
        change(other)
        return [t for ok, t in compare_cells(matrix, other) if not ok]

    expect(unequal(lambda m: None), 0, "the same matrix: no cell unequal")
    expect([t for ok, t in compare_cells(matrix, matrix) if ok], 32, "the same matrix: 32 cells compared")

    def c3(m):
        return next(r for r in m["rows"] if r["row"] == "C3")["rules"]

    expect(unequal(lambda m: c3(m)["K1"].update(verdict="PASS")), 1, "C3 K1 turned from FAIL into PASS")
    expect(unequal(lambda m: c3(m)["K1"].update(verdict="INCONCLUSIVE")), 1, "C3 K1 turned into INCONCLUSIVE")
    expect(unequal(lambda m: c3(m)["K3"].update(applies=True, verdict="PASS")), 1, "C3 K3 turned from does-not-apply into PASS")
    expect(unequal(lambda m: c3(m).pop("K4")), 1, "C3 K4 removed from the re-run")
    expect(unequal(lambda m: m["rows"].pop()), 4, "a whole row removed from the re-run")

    with open(PROPOSED, encoding="utf-8") as f:
        btext = f.read()
    base = json.loads(btext)

    def doc_changed():
        other = json.loads(btext)
        other["guarded"][RULES_DOC] = "0" * 64
        return other

    expect(compare_baselines(base, doc_changed()), 0, "only the rules document's guarded hash changed: nothing reported")
    expect(compare_baselines(base, json.loads(btext)), 1, "nothing changed at all: reported (the document must differ)")
    other = doc_changed()
    other["rows"][8]["verdict"] = "PASS"
    expect(compare_baselines(base, other), 1, "a row's verdict changed as well")
    other = doc_changed()
    other["guarded"]["checker/rules.py"] = "0" * 64
    expect(compare_baselines(base, other), 1, "a second guarded file changed as well")
    other = doc_changed()
    other["run"]["files"] = {}
    expect(compare_baselines(base, other), 1, "the run files changed as well")
    print("r60_recheck self-test: %s" % ("PASS" if not bad else "FAIL (%d)" % bad))
    return 1 if bad else 0


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True, timeout=120)


def main():
    bad = 0

    def check(ok, text):
        nonlocal bad
        bad += not ok
        print("CHECK %s %s" % ("PASS" if ok else "FAIL", text))

    # 1. the two approved files
    t = sha(os.path.join(REPO, "checker", "thresholds.json"))
    check(t == THRESHOLDS_SHA, "checker/thresholds.json sha256 %s is the approved one" % t)
    d = sha(os.path.join(REPO, RULES_DOC))
    check(d != RULES_DOC_APPROVED_AT_3D720A0, "%s sha256 %s is the corrected document, not the one at 3d720a0" % (RULES_DOC, d))

    # 2. what changed since the calibration commit
    p = git("diff", "--name-only", CALIBRATION_COMMIT, "--", ".")
    changed = [l for l in p.stdout.split("\n") if l]
    for name in changed:
        print("  changed since %s: %s" % (CALIBRATION_COMMIT, name))
    other = [n for n in changed if n != RULES_DOC and not n.startswith("docs/evidence/T-04a/")]
    check(p.returncode == 0 and RULES_DOC in changed and not other,
          "since %s only %s and files of docs/evidence/T-04a/ changed (%d files; others: %s)" % (
              CALIBRATION_COMMIT, RULES_DOC, len(changed), " ".join(other) or "none"))

    with tempfile.TemporaryDirectory() as tmp:
        # 3. the calibration again
        out = os.path.join(tmp, "again")
        p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "checker", "check.py"), "matrix",
                            os.path.join(REPO, RUN), "--rows", ROWS, "--out", out],
                           capture_output=True, text=True, timeout=900)
        check(p.returncode == 0 and os.path.isdir(out), "the checker ran again on %s rows %s (exit %d)" % (RUN, ROWS, p.returncode))
        if not os.path.isdir(out):
            print(p.stdout + p.stderr)
            return 1
        problems = compare_dirs(CAL, out, 18)
        for line in problems:
            print("  " + line)
        check(not problems, "18 files on both sides, none empty, each the same size and the same bytes as the committed calibration")

        # 4. every cell
        with open(os.path.join(CAL, "matrix.json"), encoding="utf-8") as f:
            old = json.load(f)
        with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
            new = json.load(f)
        results = compare_cells(old, new)
        for ok, text in results:
            check(ok, text)
        check(len(results) == 32 and all(ok for ok, _ in results),
              "%d cells compared, %d equal (32 expected)" % (len(results), sum(ok for ok, _ in results)))

    # 5. the proposed baseline
    cmd = [sys.executable, "-I", os.path.join(REPO, "checker", "check.py"), "baseline", os.path.join(REPO, RUN),
           "--rows", ROWS]
    for g in GUARDS:
        cmd += ["--guard", g]
    p = subprocess.run(cmd, capture_output=True, timeout=900)
    with open(PROPOSED, "rb") as f:
        committed = f.read()
    check(p.returncode == 0 and len(p.stdout) > 0 and len(committed) > 0 and p.stdout == committed,
          "the proposed baseline printed again (%d bytes) equals proposed-baseline.json (%d bytes)" % (
              len(p.stdout), len(committed)))
    q = git("show", "%s:docs/evidence/T-04a/proposed-baseline.json" % BASELINE_COMMIT)
    check(q.returncode == 0 and len(q.stdout) > 0, "the proposed baseline of %s was read from git (%d bytes)" % (
        BASELINE_COMMIT, len(q.stdout)))
    if q.returncode == 0 and q.stdout and p.stdout:
        before, now = json.loads(q.stdout), json.loads(p.stdout.decode("utf-8"))
        problems = compare_baselines(before, now)
        for line in problems:
            print("  " + line)
        check(not problems and len(now["rows"]) == 32,
              "against %s: %d rows equal, run files equal, guarded files differ only in %s (%s -> %s)" % (
                  BASELINE_COMMIT, len(now["rows"]), RULES_DOC, before["guarded"][RULES_DOC][:12],
                  now["guarded"][RULES_DOC][:12]))
    print("r60_recheck: %s" % ("PASS" if not bad else "FAIL (%d)" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(self_test() if sys.argv[1:] == ["--self-test"] else main())

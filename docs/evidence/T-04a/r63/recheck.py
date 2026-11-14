#!/usr/bin/env python3
"""T-04a, ruling R63: after the fixes of the Codex round, the calibration run again gives every verdict of the
committed calibration, and the proposed baseline changes only where the fixes changed guarded files.

What it shows, one CHECK line per condition (exit 0 only if all are PASS):
  1. checker/thresholds.json still has the approved SHA-256; docs/checker-rules.md's SHA-256 is printed (not the R60
     one: R63 changed its text);
  2. since the calibration commit (80fb2e9) the only checker file that changed is checker/evidence_in.py (a listing
     from git against the working tree; host/baseline_gate.py is not the checker);
  3. the checker run again on T-03a's recorded lab run (rows C1-C8) writes 18 files; each exists on both sides, is not
     empty and has the size of the committed docs/evidence/T-04a/calibration/ file; the committed file with
     evidence_in.py's old SHA-256 replaced by its new one is the re-run's file byte for byte; and the old SHA-256 was
     in 17 of the 18 files (all but matrix.md, report deviation 3);
  4. each of the 32 cells (8 rows x 4 rules) of the new matrix.json equals the committed one: "applies" and verdict;
  5. the proposed baseline printed again equals docs/evidence/T-04a/proposed-baseline.json byte for byte; against the
     proposed baseline of the fix commit's parent tree (the R60 one, as the owner committed it at eb9ece6) its 32 rows
     and its run files are equal, and its guarded files differ in exactly checker/evidence_in.py,
     docs/checker-rules.md and host/baseline_gate.py.

Usage: recheck.py BEFORE_COMMIT        the commit whose proposed-baseline.json is the R60 one (55e52ba)
       recheck.py --self-test          each comparison is given one altered input and must report it (and must report
                                       nothing on equal inputs)
From the repository root or anywhere; sandbox or plain shell; writes only under a temporary folder.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
T04A = os.path.dirname(HERE)
RUN = "docs/evidence/T-03a/runs/lab-20261113T155416Z"
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
CAL = os.path.join(T04A, "calibration")
PROPOSED = os.path.join(T04A, "proposed-baseline.json")
GUARDS = ("host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py")
THRESHOLDS_SHA = "d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6"
RULES_DOC = "docs/checker-rules.md"
RULES_DOC_R60 = "fda71af244a7c18d3ec8e439440775471d590fa51efe18fd43643edd338e5a3a"
CALIBRATION_COMMIT = "80fb2e9"
CHANGED = "checker/evidence_in.py"
EXPECTED_GUARDED = [CHANGED, RULES_DOC, "host/baseline_gate.py"]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def compare_dirs(old, new, expected, old_hash, new_hash):
    """Problems that stop `new` from being `old` with old_hash replaced by new_hash; and the files holding old_hash."""
    found, holding = [], []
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
        with open(a, "rb") as f:
            da = f.read()
        with open(b, "rb") as f:
            db = f.read()
        if not da or not db:
            found.append("%s: empty (committed %d bytes, re-run %d bytes)" % (n, len(da), len(db)))
        elif len(da) != len(db):
            found.append("%s: size differs (committed %d bytes, re-run %d bytes)" % (n, len(da), len(db)))
        elif da.replace(old_hash.encode(), new_hash.encode()) != db:
            found.append("%s: not the committed file with the one hash replaced" % n)
        if old_hash.encode() in da:
            holding.append(n)
    return found, holding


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
    """Problems, unless `new` is `old` with only the guarded SHA-256 of EXPECTED_GUARDED changed."""
    found = []
    for key in sorted(set(old) | set(new)):
        if key != "guarded" and old.get(key) != new.get(key):
            found.append("'%s' differs" % key)
    go, gn = old.get("guarded", {}), new.get("guarded", {})
    changed = sorted(k for k in set(go) | set(gn) if go.get(k) != gn.get(k))
    if changed != sorted(EXPECTED_GUARDED):
        found.append("guarded entries that differ: %s (expected exactly %s)" % (changed or "none",
                                                                                " ".join(sorted(EXPECTED_GUARDED))))
    return found


def self_test():
    bad = 0

    def expect(got, want, text):
        nonlocal bad
        ok = len(got) == want
        bad += not ok
        shown = "; ".join(got[:4]) + ("; ..." if len(got) > 4 else "")
        print("SELF-TEST %s %s (%d reported: %s)" % ("PASS" if ok else "FAIL", text, len(got), shown or "-"))

    old_hash = "1" * 64
    new_hash = "2" * 64
    with tempfile.TemporaryDirectory() as tmp:
        def copy(name, replace=True):
            folder = os.path.join(tmp, name)
            shutil.copytree(CAL, folder)
            for n in os.listdir(folder):
                p = os.path.join(folder, n)
                with open(p, "rb") as f:
                    data = f.read()
                with open(p, "wb") as f:
                    f.write(data.replace(b"12f027f4ad401f4ea2ca65a25e90633b52a4e10ef22bc21fa384b69555f77893",
                                         (new_hash if replace else old_hash).encode()))
            return folder

        base = copy("base", replace=False)       # the committed calibration with a made-up old hash
        got, holding = compare_dirs(base, copy("same"), 18, old_hash, new_hash)
        expect(got, 0, "the hash replaced and nothing else: nothing reported")
        expect(holding, 17, "the old hash is in 17 files")
        got, _ = compare_dirs(base, copy("not-replaced", replace=False), 18, old_hash, new_hash)
        expect(got, 17, "a re-run that kept the old hash: each of the 17 files")
        d = copy("missing")
        os.remove(os.path.join(d, "C3.md"))
        expect(compare_dirs(base, d, 18, old_hash, new_hash)[0], 2, "a file missing in the re-run: the count and the file")
        d = copy("empty")
        open(os.path.join(d, "C3.md"), "w").close()
        expect(compare_dirs(base, d, 18, old_hash, new_hash)[0], 1, "an empty file")
        d = copy("size")
        with open(os.path.join(d, "C3.md"), "a") as f:
            f.write("x")
        expect(compare_dirs(base, d, 18, old_hash, new_hash)[0], 1, "a file one byte longer")
        d = copy("bytes")
        with open(os.path.join(d, "matrix.md"), "rb") as f:
            data = f.read()
        with open(os.path.join(d, "matrix.md"), "wb") as f:
            f.write(data.replace(b"FAIL", b"PASS", 1))
        expect(compare_dirs(base, d, 18, old_hash, new_hash)[0], 1, "a file of the same size with one FAIL turned into PASS")
        d = copy("other-hash")
        with open(os.path.join(d, "C2.md"), "rb") as f:
            data = f.read()
        with open(os.path.join(d, "C2.md"), "wb") as f:
            f.write(data.replace(THRESHOLDS_SHA.encode(), b"3" * 64, 1))
        expect(compare_dirs(base, d, 18, old_hash, new_hash)[0], 1, "another hash changed as well")
        d = copy("extra")
        shutil.copy(os.path.join(d, "C3.md"), os.path.join(d, "C9.md"))
        expect(compare_dirs(base, d, 18, old_hash, new_hash)[0], 2, "an extra file in the re-run: the count and the file")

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
    expect(unequal(lambda m: c3(m)["K3"].update(applies=True, verdict="PASS")), 1,
           "C3 K3 turned from does-not-apply into PASS")
    expect(unequal(lambda m: c3(m).pop("K4")), 1, "C3 K4 removed from the re-run")
    expect(unequal(lambda m: m["rows"].pop()), 4, "a whole row removed from the re-run")

    with open(PROPOSED, encoding="utf-8") as f:
        btext = f.read()
    base = json.loads(btext)

    def fixed():
        other = json.loads(btext)
        for path in EXPECTED_GUARDED:
            other["guarded"][path] = "0" * 64
        return other

    expect(compare_baselines(base, fixed()), 0, "exactly the three guarded hashes changed: nothing reported")
    expect(compare_baselines(base, json.loads(btext)), 1, "nothing changed at all: reported (the three must differ)")
    other = json.loads(btext)
    other["guarded"][RULES_DOC] = "0" * 64
    expect(compare_baselines(base, other), 1, "only one of the three changed")
    other = fixed()
    other["rows"][8]["verdict"] = "PASS"
    expect(compare_baselines(base, other), 1, "a row's verdict changed as well")
    other = fixed()
    other["guarded"]["checker/rules.py"] = "0" * 64
    expect(compare_baselines(base, other), 1, "a fourth guarded file changed as well")
    other = fixed()
    other["run"]["files"] = {}
    expect(compare_baselines(base, other), 1, "the run files changed as well")
    print("r63 recheck self-test: %s" % ("PASS" if not bad else "FAIL (%d)" % bad))
    return 1 if bad else 0


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True, timeout=120)


def main(before):
    bad = 0

    def check(ok, text):
        nonlocal bad
        bad += not ok
        print("CHECK %s %s" % ("PASS" if ok else "FAIL", text))

    # 1. the thresholds and the rules document
    t = sha(os.path.join(REPO, "checker", "thresholds.json"))
    check(t == THRESHOLDS_SHA, "checker/thresholds.json sha256 %s is the approved one" % t)
    d = sha(os.path.join(REPO, RULES_DOC))
    check(d != RULES_DOC_R60, "%s sha256 %s (R63; it was %s... after R60)" % (RULES_DOC, d, RULES_DOC_R60[:12]))

    # 2. the checker's files since the calibration
    p = git("diff", "--name-only", CALIBRATION_COMMIT, "--", "checker")
    changed = [l for l in p.stdout.split("\n") if l]
    check(p.returncode == 0 and changed == [CHANGED],
          "since %s the only checker file that changed is %s (git diff --name-only: %s)" % (
              CALIBRATION_COMMIT, CHANGED, " ".join(changed) or "none"))
    q = git("show", "%s:%s" % (CALIBRATION_COMMIT, CHANGED))
    old_hash = hashlib.sha256(q.stdout.encode("utf-8")).hexdigest() if q.returncode == 0 else ""
    new_hash = sha(os.path.join(REPO, CHANGED))
    check(q.returncode == 0 and old_hash != new_hash, "%s sha256 at %s %s, now %s" % (
        CHANGED, CALIBRATION_COMMIT, old_hash[:12], new_hash[:12]))

    with tempfile.TemporaryDirectory() as tmp:
        # 3. the calibration again
        out = os.path.join(tmp, "again")
        p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "checker", "check.py"), "matrix",
                            os.path.join(REPO, RUN), "--rows", ROWS, "--out", out],
                           capture_output=True, text=True, timeout=900)
        check(p.returncode == 0 and os.path.isdir(out), "the checker ran again on %s rows %s (exit %d)" % (
            RUN, ROWS, p.returncode))
        if not os.path.isdir(out):
            print(p.stdout + p.stderr)
            return 1
        problems, holding = compare_dirs(CAL, out, 18, old_hash, new_hash)
        for line in problems:
            print("  " + line)
        check(not problems, "18 files on both sides, none empty, each the committed file's size, and each the committed "
                            "file with %s's old sha256 replaced by its new one, byte for byte" % CHANGED)
        names = sorted(os.listdir(CAL))
        check(holding == [n for n in names if n != "matrix.md"] and len(holding) == 17,
              "the old sha256 was in %d of the 18 committed files: all but %s" % (
                  len(holding), " ".join(n for n in names if n not in holding) or "none"))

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
    q = git("show", "%s:docs/evidence/T-04a/proposed-baseline.json" % before)
    o = git("show", "eb9ece6:tests/baseline/verdicts.json")
    check(q.returncode == 0 and len(q.stdout) > 0 and q.stdout == o.stdout,
          "the proposed baseline of %s was read from git (%d bytes), and it is the owner's baseline of eb9ece6" % (
              before, len(q.stdout)))
    if q.returncode == 0 and q.stdout and p.stdout:
        old_base, now = json.loads(q.stdout), json.loads(p.stdout.decode("utf-8"))
        problems = compare_baselines(old_base, now)
        for line in problems:
            print("  " + line)
        check(not problems and len(now["rows"]) == 32,
              "against %s: %d rows equal, run files equal, guarded files differ only in %s" % (
                  before, len(now["rows"]), ", ".join("%s (%s -> %s)" % (k, old_base["guarded"][k][:12],
                                                                         now["guarded"][k][:12])
                                                      for k in EXPECTED_GUARDED)))
    print("r63 recheck: %s" % ("PASS" if not bad else "FAIL (%d)" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))

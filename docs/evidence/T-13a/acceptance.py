#!/usr/bin/env python3
"""throwaway, not product code (T-13a acceptance A1-A3, and A5's path check): runs `./brakepoint` (the shell entry)
as the card names, and checks each result against the checker run directly (`checker/check.py matrix`, with its own
-B wrapper here, not the command's), so the comparison does not rest on the code under test.
  A1 grade on block L's L1 copy (docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z, rows C1-C9, I1, I2): exit 1;
     junit.xml parses with xml.etree; its failures are exactly the FAIL cells of the checker's matrix.json, and its
     cells (failure FAIL, error INCONCLUSIVE, skipped does not apply, else PASS) equal the matrix.json cells; and the
     FAIL rows are C3, C7, I1, I2.
  A2 grade on the planted edit copy: exit 3; on the planted cut copy: exit 2, every cell INCONCLUSIVE. The copies are
     docs/verify-planted.txt's two rows, made here in build/t13a/acc/ from
     docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z; when host/verify_planted.py exists, each is made a
     second time by its `plant` command and the two serial.log files must have one sha256.
  A3 diff on matrix-ai-patch-1-20261117T224649Z and -2-20261117T225154Z, rows M1-M5: exit 0; the log device's
     "opened" fact is no (A) and yes (B) in every row; every cell shown is each run's own checker cell.
  A5 (given BASE..HEAD pairs): `git diff --name-only BASE..HEAD` names nothing under host/freeze_check.py's
     LAB_PATHS (read from that file's text).
Usage (repository root; build/t13a/acc must not exist):
    python3 -I -B docs/evidence/T-13a/acceptance.py [BASE..HEAD ...]
Prints each command, its exit and output, then `A<n>=PASS|FAIL <why>` lines; the repository's path is written
<repo>. Writes only build/t13a/acc/. Exit 0 when every item run is PASS, 1 otherwise, 2 misuse.
"""
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ACC = os.path.join(REPO, "build", "t13a", "acc")
L1 = "docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z"
L1_ROWS = "C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2"
REF = "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z"
M_ROWS = "M1,M2,M3,M4,M5"
AI1 = "docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z"
AI2 = "docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z"
LOG_FACT = "log device opened by the controller (a CLIENT device=log line of its pid)"
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}
RESULTS = []


def say(text=""):
    print(str(text).replace(REPO, "<repo>"))


def verdict(item, ok, why):
    RESULTS.append(ok)
    say("%s=%s %s" % (item, "PASS" if ok else "FAIL", why))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def brakepoint(*args):
    argv = ["./brakepoint"] + list(args)
    say("$ " + " ".join(argv))
    p = subprocess.run(argv, cwd=REPO, env=dict(ENV, TMPDIR=os.path.join(ACC, "tmp")), capture_output=True,
                       text=True, timeout=3600, stdin=subprocess.DEVNULL)
    say(p.stdout.rstrip("\n"))
    if p.stderr:
        say("stderr: " + p.stderr.rstrip("\n"))
    say("exit=%d" % p.returncode)
    return p.returncode, p.stdout


def direct(run_dir, rows, out):
    """The checker's matrix.json for run_dir, run directly here: (exit, cells {(row, rule): cell})."""
    w = os.path.join(ACC, "bin", "python3")
    if not os.path.exists(w):
        os.makedirs(os.path.dirname(w))
        with open(w, "w") as f:
            f.write('#!/bin/bash\nexec -a "$0" %s -B "$@"\n' % sys.executable)
        os.chmod(w, 0o755)
    p = subprocess.run([w, "-I", "-B", "checker/check.py", "matrix", run_dir, "--rows", rows, "--out", out], cwd=REPO,
                       env=dict(ENV, TMPDIR=os.path.join(ACC, "tmp")), capture_output=True, timeout=3600,
                       stdin=subprocess.DEVNULL)
    with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
        m = json.load(f)
    return p.returncode, {(r["row"], k): ("does not apply" if v["verdict"] is None else v["verdict"])
                          for r in m["rows"] for k, v in r["rules"].items()}


def junit(path):
    root = ET.parse(path).getroot()
    cells, failures = {}, set()
    for case in root.iter("testcase"):
        if case.get("name") == "brakepoint.gate":
            continue
        row, rule = case.get("name").split(" ")[:2]
        kinds = [c.tag for c in case if c.tag in ("failure", "error", "skipped")]
        cells[(row, rule)] = {"failure": "FAIL", "error": "INCONCLUSIVE", "skipped": "does not apply"}.get(
            kinds[0] if kinds else None, "PASS")
        if "failure" in kinds:
            failures.add((row, rule))
    return cells, failures


def remade(src, dest_parent):
    dest = os.path.join(dest_parent, os.path.basename(src))
    shutil.copytree(os.path.join(REPO, src), dest)
    if not os.path.exists(os.path.join(dest, "serial.log")):
        os.rename(os.path.join(dest, "serial-log.txt"), os.path.join(dest, "serial.log"))
    return dest


def plant(kind, run_dir):
    p = os.path.join(run_dir, "serial.log")
    with open(p, "rb") as f:
        data = f.read()
    if kind == "edit":
        assert data[1283:1284] == b"\x32", "byte 1283 is not 0x32"
        data = data[:1283] + b"\x30" + data[1284:]
    else:
        lines = data.split(b"\n")
        w = [l.rstrip(b"\r").split(b" ") for l in lines]
        beg = [i for i, x in enumerate(w) if x[:4] == [b"===", b"CRASHLAB", b"BEGIN", b"simd.M3"]]
        end = [i for i, x in enumerate(w) if x[:4] == [b"===", b"CRASHLAB", b"END", b"simd.M3"]]
        first = [i for i in range(beg[0], end[0]) if w[i][:2] == [b"TRACE", b"350"]]
        summ = [i for i in range(beg[0], end[0]) if lines[i].startswith(b"SUMMARY ")]
        assert len(beg) == len(end) == len(first) == len(summ) == 1 and summ[0] > first[0], "simd.M3's form"
        data = b"\n".join(lines[:first[0]] + lines[summ[0] + 1:])
    with open(p, "wb") as f:
        f.write(data)


def a1():
    say("# A1")
    out = os.path.join(ACC, "a1")
    code, _ = brakepoint("grade", L1, "--rows", L1_ROWS, "--out", "build/t13a/acc/a1")
    cells, failures = junit(os.path.join(out, "junit.xml"))
    rc, want = direct(remade(L1, os.path.join(ACC, "a1-direct-run")), L1_ROWS, os.path.join(ACC, "a1-direct"))
    fails = {k for k, v in want.items() if v == "FAIL"}
    rows = sorted({r for r, _ in fails})
    say("A1 direct checker exit=%d cells=%d FAIL cells=%s" % (rc, len(want), sorted(fails)))
    verdict("A1", code == 1 and rc == 0 and failures == fails and cells == want and len(want) == 88 and
            rows == ["C3", "C7", "I1", "I2"],
            "(grade exit %d; junit cells %d, equal to matrix.json's: %s; junit failures = the FAIL cells: %s; FAIL "
            "rows %s)" % (code, len(cells), cells == want, failures == fails, ",".join(rows)))


def a2():
    say("# A2")
    ok, why = True, []
    for kind, want in (("edit", 3), ("cut", 2)):
        top = os.path.join(ACC, "a2-%s" % kind)
        run = remade(REF, os.path.join(top, "runs"))
        plant(kind, run)
        h = sha(os.path.join(run, "serial.log"))
        say("planted %s: serial.log sha256 %s" % (kind, h))
        vp = os.path.join(REPO, "host", "verify_planted.py")
        if os.path.isfile(vp):
            twin = remade(REF, os.path.join(top, "twin"))
            a = ["edit", top, os.path.join(twin, "serial.log"), "1283", "32", "30"] if kind == "edit" else \
                ["cut", top, os.path.join(twin, "serial.log"), "M3", "350", "SUMMARY"]
            p = subprocess.run([sys.executable, "-I", "-B", vp, "plant"] + a, cwd=REPO, capture_output=True,
                               text=True, timeout=600, stdin=subprocess.DEVNULL, env=ENV)
            h2 = sha(os.path.join(twin, "serial.log"))
            say("host/verify_planted.py plant %s: exit=%d %s%s; serial.log sha256 %s" % (
                kind, p.returncode, p.stdout.strip(), (" stderr: " + p.stderr.strip()) if p.stderr.strip() else "", h2))
            ok &= p.returncode == 0 and h2 == h
            why.append("%s copy = verify_planted.py's: %s" % (kind, h2 == h))
        else:
            say("host/verify_planted.py is not in this tree: the copy is made by this script only")
        code, _ = brakepoint("grade", os.path.relpath(run, REPO), "--rows", M_ROWS, "--out",
                             os.path.relpath(os.path.join(top, "out"), REPO))
        cells, _ = junit(os.path.join(top, "out", "junit.xml"))
        every = set(cells.values())
        ok &= code == want and every == {"INCONCLUSIVE"} and len(cells) == 40
        why.append("%s exit %d (want %d), cells %d all INCONCLUSIVE: %s" % (kind, code, want, len(cells),
                                                                             every == {"INCONCLUSIVE"}))
    verdict("A2", ok, "(%s)" % "; ".join(why))


def a3():
    say("# A3")
    code, text = brakepoint("diff", AI1, AI2, "--rows", M_ROWS)
    shown, facts, row, part = {}, {}, None, None
    for line in text.split("\n"):
        m = re.match(r"## Row (\S+)$", line)
        if m:
            row = m.group(1)
            continue
        if row is None or not line.startswith("| ") or line.startswith("|---"):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        part = {"Rule": "cells", "Device-use fact (from the records)": "facts"}.get(cols[0], part)
        if cols[0] in ("Rule", "Device-use fact (from the records)"):
            continue
        if part == "cells":
            shown[(row, cols[0])] = (cols[1], cols[2])
        elif cols[0] == LOG_FACT:
            facts[row] = (cols[1], cols[2])
    ok = code == 0 and facts == {r: ("no", "yes") for r in M_ROWS.split(",")}
    for i, run in enumerate((AI1, AI2)):
        rc, want = direct(os.path.join(REPO, run), M_ROWS, os.path.join(ACC, "a3-direct-%d" % i))
        mine = {k: v[i] for k, v in shown.items()}
        say("A3 direct checker on %s: exit=%d cells=%d equal to the shown column %s: %s" % (run, rc, len(want),
                                                                                         "AB"[i], mine == want))
        ok &= rc == 0 and mine == want and len(want) == 40
    verdict("A3", ok, "(diff exit %d; log opened (A, B) per row %s)" % (code, facts))


def lab_paths():
    with open(os.path.join(REPO, "host", "freeze_check.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and [t.id for t in node.targets if isinstance(t, ast.Name)] == ["LAB_PATHS"]:
            return ast.literal_eval(node.value)
    raise SystemExit("acceptance: no LAB_PATHS in host/freeze_check.py")


def a5(ranges):
    say("# A5 (paths)")
    paths, ok = lab_paths(), True
    say("LAB_PATHS %s" % ", ".join(paths))
    for r in ranges:
        p = subprocess.run(["git", "diff", "--name-only", r], cwd=REPO, capture_output=True, text=True, timeout=120,
                           env=ENV, stdin=subprocess.DEVNULL)
        names = [n for n in p.stdout.split("\n") if n]
        hits = [n for n in names if any(n == x or n.startswith(x + "/") for x in paths)]
        say("git diff --name-only %s: exit=%d, %d paths: %s" % (r, p.returncode, len(names), " ".join(names)))
        say("  under LAB_PATHS: %s" % (" ".join(hits) or "none"))
        ok &= p.returncode == 0 and not hits and bool(names)
    verdict("A5paths", ok, "(%d range(s))" % len(ranges))


def main(argv):
    if os.path.exists(ACC) or not all(re.fullmatch(r"[0-9a-f]{7,40}\.\.[0-9a-fA-Z]{4,40}", r) for r in argv):
        print("usage: acceptance.py [BASE..HEAD ...]; build/t13a/acc must not exist", file=sys.stderr)
        return 2
    os.makedirs(os.path.join(ACC, "tmp"))
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, env=ENV).stdout
    say("HEAD %s" % head.strip())
    for f in ("brakepoint", "cli/brakepoint.py", "checker/check.py", "checker/report.py", "checker/evidence_in.py",
              "checker/rules.py", "docs/evidence/T-13a/acceptance.py"):
        say("sha256 %s  %s" % (sha(os.path.join(REPO, f)) if os.path.isfile(os.path.join(REPO, f)) else "missing", f))
    a1()
    a2()
    a3()
    if argv:
        a5(argv)
    say("ACCEPTANCE=%s (%d items)" % ("PASS" if all(RESULTS) else "FAIL", len(RESULTS)))
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

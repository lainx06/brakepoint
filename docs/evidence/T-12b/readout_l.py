#!/usr/bin/env python3
"""readout_l.py: throwaway evidence script, not product code, not a checker option (T-12b step 14h; NEXT 129 item 1;
R402 item 1, R407 items 1-3; plan.md section 7, "Block L", the readout's lines; plan section 11, A6). Block L's
readout: block L1's lab run (lab_test's rows C1-C9, L1-L3, D1, I1, I2) and block L2's reference matrix run (M1-M5),
each a real run folder of the lab's own runner (host/qemu-run.sh), the lab's own trace rows (R402 item 1: C6 and C7,
locks/ktrace; M5, locks/ktrace-matrix) decoded in the block (R407 item 2). For each boot it prints:
  boot <l1|l2> serial=<run folder>/serial.log sha256=<hex> bytes=<n> lines=<n>, and the run's result.txt lines;
  RUNGATE <l1|l2> a6=<PASS|FAIL>: host/a6_forms8.py RUNS_DIR --only <run id> (checker-v8-pre's run gate, D2.1 step 1),
    its own lines after it;
  LABROW <row> lab_test=<verdict> committed=<run folder> <verdict> same=<0|1>, per row, the committed run being the
    latest committed lab run (C, L, D and I rows) or the latest committed reference matrix run (M1-M5) (R402 item 1);
  TESTS <l1|l2> total=<n> pass=<n> fail=<n> inconclusive=<n> (lab_test's own TESTS line) and the TEST lines counted;
  MALFORMED <l1|l2> <n>: the TEST lines whose reason names a trace_malformed reason (target/include/sim_trace_read.h);
  v8 <row> K1=.. K8=..: checker-v8-pre's verdicts (checker8/check.py matrix <run folder> --rows ...; "-" where a rule
    does not apply, decided by the verdict being null), and the run gate's problems as the checker saw them;
  DECODE <l1|l2>: the block's decode record (the Makefile's ktrace-decode lines), when given: each row, usable,
    second_pass=identical, the rows against the manifest's ktrace_rows; DECODE=NOT_GIVEN otherwise.
Then one line: A6=PASS malformed=0 inconclusive=0 differs=0 when, for both boots, result.txt says status=COMPLETE, the
run gate says A6 PASS for the run, every row has exactly one TEST line and lab_test's TESTS line counts them, no TEST
line names a trace_malformed reason, every lab_test INCONCLUSIVE is one the committed run also gave (named with its
reason, plan section 7), and every row's verdict is the committed run's (LABROW same=1: the same facts, now read from
the new form, plan section 5); else A6=FAIL with the reasons. The decode does not decide A6 (it is printed).
Usage (repository root):
  python3 -I -B docs/evidence/T-12b/readout_l.py --l1 RUNS/lab-<UTC> --l2 RUNS/matrix-reference-<UTC>
      [--decode-l1 FILE] [--decode-l2 FILE]
  python3 -I -B docs/evidence/T-12b/readout_l.py --selftest
Each run folder is read where it is (a run's own layout: serial.log, deploy-manifest.txt, result.txt, ktrace.txt);
both tools run under env -i with PATH, HOME and LANG. Nothing here is published (R187). stdlib only; no network; writes
only a temporary folder under build/t12b/ (checker-v8-pre's --out), removed at the end. Exit 0 on A6=PASS, 1 on A6=FAIL,
2 on misuse or a missing input.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MODES = {
    "l1": {"re": r"^lab-[0-9]{8}T[0-9]{6}Z$", "profile": "lab", "lock": "locks/ktrace",
           "rows": ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "L1", "L2", "L3", "D1", "I1", "I2"],
           "committed": "docs/evidence/T-04d/runs/lab-20261119T173829Z"},
    "l2": {"re": r"^matrix-reference-[0-9]{8}T[0-9]{6}Z$", "profile": "matrix", "lock": "locks/ktrace-matrix",
           "rows": ["M1", "M2", "M3", "M4", "M5"],
           "committed": "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z"},
}
RULES = ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"]
TEST_RE = re.compile(r"^TEST (\S+) (PASS|FAIL|INCONCLUSIVE)(?: (.*))?$")
TESTS_RE = re.compile(r"^TESTS total=(\d+) pass=(\d+) fail=(\d+) inconclusive=(\d+)$")
NEEDED = ("serial.log", "deploy-manifest.txt", "result.txt", "ktrace.txt")


def say(line):
    print(line, flush=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def env():
    return {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}


def lines_of(data):
    return [l[:-1] if l.endswith("\r") else l for l in data.decode("latin-1").split("\n")]


def tests(lines):
    """{row: [(verdict, reason)]} of the TEST lines, and the TESTS line's four counts (or None)."""
    got, total = {}, None
    for l in lines:
        m = TEST_RE.match(l)
        if m:
            got.setdefault(m.group(1), []).append((m.group(2), m.group(3) or ""))
        m = TESTS_RE.match(l)
        if m:
            total = tuple(int(x) for x in m.groups()) if total is None else "twice"
    return got, total


def kv(lines):
    out = {}
    for l in lines:
        if "=" in l:
            k, v = l.split("=", 1)
            out.setdefault(k, v)
    return out


def shown(path):
    rel = os.path.relpath(os.path.abspath(path), REPO)
    return rel if not rel.startswith("..") else "<run folder>/" + os.path.basename(path)


def run_gate(run_dir):
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "host", "a6_forms8.py"),
                        os.path.dirname(os.path.abspath(run_dir)), "--only", os.path.basename(run_dir)],
                       cwd=REPO, env=env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    text = p.stdout.decode("utf-8", "replace").rstrip("\n").split("\n")
    rid = os.path.basename(run_dir)
    ok = (p.returncode == 0 and any(l.startswith("A6 PASS run=%s " % rid) for l in text)
          and "A6 PASS (1 run(s) checked, 0 failed)" in text)
    return ok, p.returncode, text


def v8(run_dir, rows):
    tmp = tempfile.mkdtemp(prefix="readout-l-", dir=os.path.join(REPO, "build", "t12b"))
    try:
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "checker8", "check.py"), "matrix",
                            os.path.abspath(run_dir), "--rows", ",".join(rows), "--out", os.path.join(tmp, "out")],
                           cwd=REPO, env=env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL)
        try:
            with open(os.path.join(tmp, "out", "matrix.json"), encoding="utf-8") as f:
                matrix = json.load(f)
        except (OSError, ValueError):
            matrix = None
        return p.returncode, matrix, p.stdout.decode("utf-8", "replace")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def boot(mode, run_dir, decode_path):
    """Prints one boot's lines; returns (reasons, counts) for the A6 line."""
    cfg = MODES[mode]
    reasons = []
    rid = os.path.basename(os.path.normpath(run_dir))
    if not re.match(cfg["re"], rid):
        raise SystemExit("readout_l: --%s %s is not a %s run folder (%s)" % (mode, rid, cfg["profile"], cfg["re"]))
    data = {}
    for n in NEEDED:
        p = os.path.join(run_dir, n)
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            raise SystemExit("readout_l: %s's %s is missing or empty" % (mode, n))
        with open(p, "rb") as f:
            data[n] = f.read()
        say("# input %s %s sha256 %s bytes %d" % (mode, shown(p), sha(data[n]), len(data[n])))
    serial = lines_of(data["serial.log"])
    say("boot %s serial=%s sha256=%s bytes=%d lines=%d" % (
        mode, shown(os.path.join(run_dir, "serial.log")), sha(data["serial.log"]), len(data["serial.log"]),
        data["serial.log"].count(b"\n")))
    result = kv(lines_of(data["result.txt"]))
    say("RESULT %s status=%s stopped_by=%s dump_check_rc=%s image_check_after=%s" % (
        mode, result.get("status"), result.get("stopped_by"), result.get("dump_check_rc"),
        result.get("image_check_after")))
    if result.get("status") != "COMPLETE":
        reasons.append("%s result status=%s" % (mode, result.get("status")))
    man = kv(lines_of(data["deploy-manifest.txt"]))
    with open(os.path.join(REPO, cfg["lock"]), encoding="utf-8") as f:
        lock_rows = f.read().strip()
    say("MANIFEST %s profile=%s ktrace_rows=%s (%s: %s) git_commit=%s" % (
        mode, man.get("profile"), man.get("ktrace_rows"), cfg["lock"], lock_rows, man.get("git_commit")))
    if man.get("profile") != cfg["profile"]:
        reasons.append("%s manifest profile=%s" % (mode, man.get("profile")))

    # the run gate (D2.1 step 1)
    ok, rc, text = run_gate(run_dir)
    say("RUNGATE %s a6=%s (host/a6_forms8.py %s --only %s; exit %d)" % (
        mode, "PASS" if ok else "FAIL", shown(os.path.dirname(os.path.abspath(run_dir))), rid, rc))
    for l in text[:40]:
        say("  | " + l[:300])
    if len(text) > 40:
        say("  | ... %d more lines" % (len(text) - 40))
    if not ok:
        reasons.append("%s run gate a6=FAIL" % mode)

    # lab_test's TEST lines beside the committed run's
    got, total = tests(serial)
    cdir = os.path.join(REPO, cfg["committed"])
    with open(os.path.join(cdir, "serial.log"), "rb") as f:
        cgot, _ = tests(lines_of(f.read()))
    differs, inconc, malformed = [], [], []
    for row in cfg["rows"]:
        mine, theirs = got.get(row, []), cgot.get(row, [])
        v = mine[0][0] if len(mine) == 1 else ("missing" if not mine else "twice")
        cv = theirs[0][0] if len(theirs) == 1 else ("missing" if not theirs else "twice")
        same = int(v == cv and len(mine) == 1)
        say("LABROW %s lab_test=%s committed=%s %s same=%d" % (row, v, cfg["committed"], cv, same))
        if len(mine) != 1:
            reasons.append("%s row %s has %s TEST line" % (mode, row, "no" if not mine else "more than one"))
        if not same:
            differs.append(row)
        if mine and "trace_malformed" in " ".join(r for _, r in mine):
            malformed.append(row)
        if v == "INCONCLUSIVE":
            excused = cv == "INCONCLUSIVE"
            say("INCONCLUSIVE %s committed_also=%s reason=%s" % (row, "yes" if excused else "no", mine[0][1][:200]))
            if not excused:
                inconc.append(row)
    extra = sorted(r for r in got if r not in cfg["rows"])
    if extra:
        reasons.append("%s TEST lines for rows not listed: %s" % (mode, ",".join(extra)))
    counted = [sum(1 for r in cfg["rows"] for x in got.get(r, []) if x[0] == k) for k in ("PASS", "FAIL",
                                                                                          "INCONCLUSIVE")]
    if isinstance(total, tuple):
        say("TESTS %s total=%d pass=%d fail=%d inconclusive=%d (lab_test's TESTS line); counted from the TEST lines: "
            "total=%d pass=%d fail=%d inconclusive=%d" % ((mode,) + total + (sum(counted),) + tuple(counted)))
        if total != (sum(counted),) + tuple(counted):
            reasons.append("%s lab_test's TESTS line does not count its TEST lines" % mode)
    else:
        say("TESTS %s %s (lab_test's TESTS line)" % (mode, "missing" if total is None else "printed twice"))
        reasons.append("%s lab_test's TESTS line %s" % (mode, "missing" if total is None else "printed twice"))
    say("MALFORMED %s %d%s" % (mode, len(malformed), (" (%s)" % ",".join(malformed)) if malformed else ""))

    # checker-v8-pre's verdicts
    rc8, matrix, out8 = v8(run_dir, cfg["rows"])
    if matrix is None:
        say("V8 %s exit %d, no matrix.json: %s" % (mode, rc8, out8.strip().split("\n")[-1][:300]))
    else:
        gate = matrix.get("evidence", {}).get("run_gate", [])
        say("V8 %s exit %d run %s run_gate_problems=%d%s" % (mode, rc8, matrix.get("run"), len(gate),
                                                            (" (%s)" % "; ".join(str(g)[:120] for g in gate[:3]))
                                                            if gate else ""))
        by = {r.get("row"): r for r in matrix.get("rows", [])}
        for row in cfg["rows"]:
            r = by.get(row)
            if r is None:
                say("v8 %s not in the matrix" % row)
                continue
            say("v8 %s %s" % (row, " ".join("%s=%s" % (k, r["rules"].get(k, {}).get("verdict") or "-")
                                             for k in RULES)))

    # the block's decode record
    if decode_path:
        with open(decode_path, "rb") as f:
            dd = f.read()
        dl = lines_of(dd)
        say("# input %s %s sha256 %s bytes %d" % (mode, shown(decode_path), sha(dd), len(dd)))
        rows = [m.group(1) for m in (re.match(r"^row=(\S+) usable=(yes|no)$", l) for l in dl) if m]
        same2 = sum(1 for l in dl if re.search(r" second_pass=identical$", l))
        for l in dl:
            if l.startswith("row=") or l.startswith("text="):
                say("DECODE %s %s" % (mode, l[:300]))
        dok = " ".join(rows) == lock_rows == man.get("ktrace_rows") and same2 == len(rows) and kv(dl).get(
            "run") == rid
        say("DECODE=%s %s rows=%s second_pass_identical=%d manifest_ktrace_rows=%s run=%s" % (
            "PASS" if dok else "FAIL", mode, " ".join(rows) or "none", same2, man.get("ktrace_rows"),
            kv(dl).get("run")))
    else:
        say("DECODE=NOT_GIVEN %s" % mode)
    return reasons, (len(malformed), len(inconc), len(differs), differs)


def main(argv):
    args = {}
    it = iter(argv)
    for a in it:
        if a in ("--l1", "--l2", "--decode-l1", "--decode-l2"):
            v = next(it, None)
            if v is None or a in args:
                print("readout_l: %s needs one value" % a)
                return 2
            args[a] = v
        else:
            print("readout_l: unknown argument %s" % a)
            return 2
    if "--l1" not in args or "--l2" not in args:
        print("usage: readout_l.py --l1 RUN_DIR --l2 RUN_DIR [--decode-l1 FILE] [--decode-l2 FILE] | --selftest")
        return 2
    say("# T-12b block L readout, checker-v8-pre (working name; not a tag, not frozen); engineering output, not "
        "published (R187)")
    say("# the lab's own trace rows (R402 item 1): C6 and C7 (locks/ktrace) in block L1, M5 (locks/ktrace-matrix) in "
        "block L2, each run a real lab- or matrix- run of host/qemu-run.sh (R407 item 1), its traces decoded in the "
        "block (R407 item 2)")
    with open(os.path.abspath(__file__), "rb") as f:
        say("# script sha256 %s" % sha(f.read()))
    reasons, mal, inc, dif = [], 0, 0, 0
    for mode in ("l1", "l2"):
        r, (m, i, d, _) = boot(mode, args["--" + mode], args.get("--decode-" + mode))
        reasons += r
        mal, inc, dif = mal + m, inc + i, dif + d
    if mal:
        reasons.append("malformed=%d" % mal)
    if inc:
        reasons.append("inconclusive=%d (not given by the committed run)" % inc)
    if dif:
        reasons.append("differs=%d (a row's verdict is not the committed run's)" % dif)
    say("A6=%s malformed=%d inconclusive=%d differs=%d" % (
        "PASS" if not reasons else "FAIL (%s)" % "; ".join(reasons), mal, inc, dif))
    return 0 if not reasons else 1


def selftest():
    lines = ["noise", "TEST C1 PASS reference_cruise x=1", "TEST C2 INCONCLUSIVE c2_trace_malformed_line_3",
             "TEST C2 FAIL again", "TESTS total=3 pass=1 fail=1 inconclusive=1", "TEST X9 FAIL", "TEST bad"]
    got, total = tests(lines)
    cases = [
        ("tests", got, {"C1": [("PASS", "reference_cruise x=1")],
                        "C2": [("INCONCLUSIVE", "c2_trace_malformed_line_3"), ("FAIL", "again")],
                        "X9": [("FAIL", "")]}),
        ("total", total, (3, 1, 1, 1)),
        ("total-twice", tests(["TESTS total=0 pass=0 fail=0 inconclusive=0"] * 2)[1], "twice"),
        ("crlf", lines_of(b"a\r\nb\n"), ["a", "b", ""]),
        ("kv", kv(["status=COMPLETE", "x", "status=later", "a=b=c"]), {"status": "COMPLETE", "a": "b=c"}),
    ]
    bad = 0
    for name, g, w in cases:
        ok = g == w
        bad += not ok
        print("SELFTEST %s %s" % (name, "ok" if ok else "FAIL got %r want %r" % (g, w)))
    print("SELFTEST %d of %d as expected" % (len(cases) - bad, len(cases)))
    return 1 if bad else 0


if __name__ == "__main__":
    if any(k.startswith("GIT_") for k in os.environ):
        print("readout_l: GIT_* variables are set: refused (R43)")
        sys.exit(2)
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:]))

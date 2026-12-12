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
  TIE <l1|l2> <name>=<yes|no> (T-12b step 14i, NEXT 130; stricter than the plan): when --records-<m> is given, the
    block's records tied to the run folder: the run record's run_id is the folder's name; its repo_head and
    clone_head, the build record's commit and the manifest's git_commit are one commit; the build record's clone
    manifest sha256 is the run folder's deploy-manifest.txt's; the run record names the build record's sha256 (the
    whole file, or its lines up to its build_t12b_<m>=OK line when every line after that is a later start's
    build_t12b_<m>=STOPPED line: printed as build_record=prefix), the QEMU record's and the decode record's; the run
    and build records name the committed t12b-l-run.sh's and build-t12b-l.sh's sha256; the run record says
    result status=COMPLETE, qemu_run_rc=0 and decode=OK. TIE <m> all=yes|no; TIE=NOT_GIVEN otherwise.
  V8_RUN_GATE <l1|l2>=<accepted|refused>: whether checker-v8-pre's own run gate tie accepted the run (its
    matrix.json's evidence.run_gate is empty), printed after the A6 line; from R409 item 3 a refusal fails A6;
  V8DIFF <row> <rule> committed=<v> new=<v> explained=<yes|no> for each cell whose verdict differs from checker-v8-pre's
    on the committed run, and V8CHECK <l1|l2>: R409 item 3's conditions, which A6 requires: every cell as
    EXPECTED_V8 (step14i's probe) and the differing cells exactly EXPLAINED_V8 (step14j/differences.py).
Then one line: A6=PASS malformed=0 inconclusive=0 differs=0 when, for both boots, result.txt says status=COMPLETE, the
run gate says A6 PASS for the run, every row has exactly one TEST line and lab_test's TESTS line counts them, no TEST
line names a trace_malformed reason, every lab_test INCONCLUSIVE is one the committed run also gave (named with its
reason, plan section 7), every row's verdict is the committed run's (LABROW same=1: the same facts, now read from
the new form, plan section 5), when records are given every TIE is yes, and (R409 item 3) checker-v8-pre accepted
each run (V8_RUN_GATE) and its cells pass V8CHECK; else A6=FAIL with the reasons. The decode does not decide A6 (it is
printed).
Block L ran outside tools/loop/run-block.sh's guard, by R408 (Q-14h-1 (a)): the readout's first lines say so (R408
item 2).
Usage (repository root):
  python3 -I -B docs/evidence/T-12b/readout_l.py --l1 RUNS/lab-<UTC> --l2 RUNS/matrix-reference-<UTC>
      [--decode-l1 FILE] [--decode-l2 FILE] [--records-l1 DIR] [--records-l2 DIR]
  python3 -I -B docs/evidence/T-12b/readout_l.py --selftest
Each run folder is read where it is (a run's own layout: serial.log, deploy-manifest.txt, result.txt, ktrace.txt),
except a committed copy (docs/evidence/T-12b/copy_runs_l.py), whose serial.log is named serial-log.txt (tests list
every docs/evidence/*serial.log): such a folder is first remade under build/t12b/readout-l/<l1|l2>/<run id>/ (that
fixed folder emptied first) with serial-log.txt as serial.log, every file compared byte for byte with the copy, and a
REMADE line says so; the run gate and checker-v8-pre then read the remade folder. Both tools run under env -i with
PATH, HOME and LANG. Nothing here is published (R187). stdlib only; no network; writes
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
# R409 item 3 (T-12b step 14k): checker-v8-pre's cells on block L's runs, K1..K8 ("-": does not apply), as
# docs/evidence/T-12b/step14i/v8-tie-probe-l1.txt and -l2.txt gave them with the tie widened (R409 item 1 built it)
INC8 = " ".join(["INCONCLUSIVE"] * 8)
EXPECTED_V8 = {
    "C1": "- - - PASS - PASS - -", "C2": "PASS PASS - PASS - PASS - -", "C3": "FAIL FAIL - PASS - PASS - -",
    "C4": "PASS PASS PASS PASS - PASS - -", "C5": "PASS PASS PASS PASS - PASS - -", "C6": "PASS PASS - PASS - PASS - -",
    "C7": "FAIL FAIL - PASS - PASS - -", "C8": "PASS PASS - PASS - PASS - -", "C9": "- - - PASS PASS PASS - -",
    "L1": INC8, "L2": INC8, "L3": INC8, "D1": INC8,
    "I1": "- - - FAIL - PASS - -", "I2": "PASS PASS PASS FAIL - PASS - -",
    "M1": "- - - PASS - PASS - -", "M2": "PASS PASS - PASS - PASS - -", "M3": "PASS PASS PASS PASS - PASS - -",
    "M4": "PASS PASS PASS PASS - PASS - -", "M5": "PASS PASS - PASS - PASS - -",
}
# R409 item 2: the cells where block L's verdict differs from the committed run's, each traced to its records by
# docs/evidence/T-12b/step14j/differences.py (record step14j/differences.txt, its EXPLAINED line): K6, the new form's
# SUMMARY reject_total (D3.5 (a)); C9's K4, the committed run's late cycle 327 against none over 5 ms in block L's
EXPLAINED_V8 = {("C1", "K6"), ("C2", "K6"), ("C3", "K6"), ("C4", "K6"), ("C5", "K6"), ("C6", "K6"), ("C7", "K6"),
                ("C8", "K6"), ("C9", "K4"), ("C9", "K6"), ("I1", "K6"), ("I2", "K6"), ("M1", "K6"), ("M2", "K6"),
                ("M3", "K6"), ("M4", "K6"), ("M5", "K6")}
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


def file_sha(path):
    with open(path, "rb") as f:
        return sha(f.read())


def cells_of(matrix, rows):
    """{row: "K1 .. K8" verdicts ("-" where null)} of a matrix.json, or {} without one."""
    if matrix is None:
        return {}
    by = {r.get("row"): r for r in matrix.get("rows", [])}
    return {row: " ".join((by[row]["rules"].get(k, {}).get("verdict") or "-") for k in RULES)
            for row in rows if row in by}


def v8_problems(rows, mine, theirs, expected, explained):
    """A6's checker-v8-pre conditions (R409 item 3): every row's cells are the expected ones, and the cells that differ
    from the committed run's are exactly the explained ones of these rows. Returns the reasons (none: [])."""
    out = []
    wrong = [r for r in rows if mine.get(r) != expected.get(r)]
    if wrong:
        out.append("v8 cells not as expected on %s" % ",".join(wrong))
    diff = set()
    for r in rows:
        a, b = (theirs.get(r) or "").split(), (mine.get(r) or "").split()
        if len(a) != len(RULES) or len(b) != len(RULES):
            out.append("v8 cells of %s not read on both runs" % r)
            continue
        diff |= {(r, k) for k, x, y in zip(RULES, a, b) if x != y}
    want = {c for c in explained if c[0] in rows}
    if diff - want:
        out.append("v8 differences from the committed run not explained: %s" % ",".join(
            "%s:%s" % c for c in sorted(diff - want)))
    if want - diff:
        out.append("explained v8 differences that did not occur: %s" % ",".join(
            "%s:%s" % c for c in sorted(want - diff)))
    return out


def build_record_tie(data, named, mode):
    """'whole' when the build record's sha256 is the one the run record names; 'prefix' when the named sha256 is that
    of its lines up to and including its build_t12b_<m>=OK line and every line after them is a later start's
    build_t12b_<m>=STOPPED line; else None."""
    if sha(data) == named:
        return "whole"
    lines = data.split(b"\n")
    ok = ("build_t12b_%s=OK" % mode).encode()
    stopped = ("build_t12b_%s=STOPPED " % mode).encode()
    if ok not in lines:
        return None
    i = lines.index(ok) + 1
    rest = [l for l in lines[i:] if l != b""]
    if sha(b"\n".join(lines[:i]) + b"\n") == named and all(l.startswith(stopped) for l in rest):
        return "prefix"
    return None


def ties(mode, run_dir, records, man):
    """[(name, yes|no, detail)] tying the block's records (the folder --records-<m> names) to the run folder."""
    rid = os.path.basename(os.path.normpath(run_dir))
    out = []
    paths = {k: os.path.join(records, n % mode) for k, n in (("run", "run-%s.txt"), ("build", "build-t12b-%s.txt"),
                                                             ("qemu", "qemu-run-%s.txt"), ("decode", "decode-%s.txt"))}
    data = {}
    for k, path in paths.items():
        if not os.path.isfile(path):
            return [("records", "no", "%s is missing" % shown(path))]
        with open(path, "rb") as f:
            data[k] = f.read()
        say("# input %s %s sha256 %s bytes %d" % (mode, shown(path), sha(data[k]), len(data[k])))
    rr = kv(lines_of(data["run"]))
    br = kv(lines_of(data["build"]))
    man_sha = file_sha(os.path.join(run_dir, "deploy-manifest.txt"))
    bm = re.search(r"(?m)^file clone_manifest clone/build/deploy-manifest\.txt sha256=([0-9a-f]{64}) ",
                   data["build"].decode("latin-1"))
    head = man.get("git_commit")
    out.append(("run_id", rr.get("run_id") == rid, "run record %s, folder %s" % (rr.get("run_id"), rid)))
    out.append(("commit", bool(head) and rr.get("repo_head") == head and br.get("commit") == head and
                rr.get("clone") is not None and ("clone_head=" + head) in data["run"].decode("latin-1"),
                "manifest git_commit %s, run record repo_head %s, build record commit %s" % (
                    head, rr.get("repo_head"), br.get("commit"))))
    out.append(("manifest", bm is not None and bm.group(1) == man_sha,
                "build record clone_manifest %s, run folder's deploy-manifest.txt %s" % (
                    bm.group(1)[:12] if bm else None, man_sha[:12])))
    how = build_record_tie(data["build"], rr.get("build_record_sha256"), mode)
    out.append(("build_record", how is not None, "the run record names %s; %s" % (
        (rr.get("build_record_sha256") or "none")[:12], "build_record=%s" % how if how else "no match")))
    for k, key in (("qemu", "qemu_run_output"), ("decode", "decode_output")):
        named = (rr.get(key) or "").rsplit(" sha256=", 1)[-1]
        out.append((k + "_record", named == sha(data[k]), "the run record names %s, the file is %s" % (
            named[:12], sha(data[k])[:12])))
    for k, key, script in (("run_script", "t12b_l_run_sh_sha256", "t12b-l-run.sh"),
                           ("build_script", "script_sha256", "build-t12b-l.sh")):
        want = file_sha(os.path.join(REPO, "docs", "evidence", "T-12b", script))
        got = (rr if k == "run_script" else br).get(key)
        out.append((k, got == want, "named %s, the committed %s is %s" % ((got or "none")[:12], script, want[:12])))
    out.append(("result", rr.get("result status") == "COMPLETE" and rr.get("qemu_run_rc") == "0" and
                rr.get("decode") == "OK", "result status=%s qemu_run_rc=%s decode=%s" % (
                    rr.get("result status"), rr.get("qemu_run_rc"), rr.get("decode"))))
    return [(n, "yes" if ok is True else ("no" if ok in (False, None) else ok), d) for n, ok, d in out]


def remake(mode, run_dir):
    """The folder to read: run_dir itself, or for a committed copy (serial-log.txt, no serial.log) the remade folder."""
    if os.path.isfile(os.path.join(run_dir, "serial.log")) or not os.path.isfile(os.path.join(run_dir,
                                                                                            "serial-log.txt")):
        return run_dir
    rid = os.path.basename(os.path.normpath(run_dir))
    root = os.path.join(REPO, "build", "t12b", "readout-l", mode)
    if os.path.isdir(root):
        shutil.rmtree(root)
    dest = os.path.join(root, rid)
    shutil.copytree(run_dir, dest)
    os.rename(os.path.join(dest, "serial-log.txt"), os.path.join(dest, "serial.log"))
    n = 0
    for top, _, files in os.walk(run_dir):
        for name in files:
            a = os.path.join(top, name)
            rel = os.path.relpath(a, run_dir)
            b = os.path.join(dest, "serial.log" if rel == "serial-log.txt" else rel)
            with open(a, "rb") as f, open(b, "rb") as g:
                if f.read() != g.read():
                    raise SystemExit("readout_l: the remade %s differs from the copy %s" % (shown(b), shown(a)))
            n += 1
    if sorted(os.path.relpath(os.path.join(t, x), dest) for t, _, fs in os.walk(dest) for x in fs) != sorted(
            "serial.log" if os.path.relpath(os.path.join(t, x), run_dir) == "serial-log.txt" else
            os.path.relpath(os.path.join(t, x), run_dir) for t, _, fs in os.walk(run_dir) for x in fs):
        raise SystemExit("readout_l: the remade %s holds other files than the copy" % shown(dest))
    say("REMADE %s %s -> %s: %d files, serial-log.txt as serial.log, each the copy's bytes" % (
        mode, shown(run_dir), shown(dest), n))
    return dest


def boot(mode, run_dir, decode_path, records=None):
    """Prints one boot's lines; returns (reasons, counts, v8 run gate accepted) for the A6 line."""
    cfg = MODES[mode]
    reasons = []
    run_dir = remake(mode, run_dir)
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

    # the block's records tied to the run folder (stricter than the plan)
    if records:
        tl = ties(mode, run_dir, records, man)
        for n, v, d in tl:
            say("TIE %s %s=%s (%s)" % (mode, n, v, d))
        if any(n == "build_record" and d.endswith("build_record=prefix") for n, v, d in tl):
            say("NOTE %s build record: the line after build_t12b_%s=OK is a later start's build_t12b_%s=STOPPED line, "
                "from an accidental repeat of the build command after the run, which the build script refused (its "
                "scratch folder existed) before anything was built; the record up to that line is the one the run "
                "record names; the owner's build console build/t12b/%s-build.txt (copied to console/) is the "
                "repeat's, the first build's console was overwritten (the lead's note with NEXT 130)" % (
                    mode, mode, mode, mode))
        bad = [n for n, v, _ in tl if v != "yes"]
        say("TIE %s all=%s" % (mode, "no (%s)" % ",".join(bad) if bad else "yes"))
        if bad:
            reasons.append("%s records do not tie to the run folder (%s)" % (mode, ",".join(bad)))
    else:
        say("TIE=NOT_GIVEN %s" % mode)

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
    accepted = matrix is not None and not matrix.get("evidence", {}).get("run_gate", [])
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

    # R409 item 3: the cells as expected, each difference from the committed run explained
    rc_c, matrix_c, _ = v8(os.path.join(REPO, cfg["committed"]), cfg["rows"])
    mine, theirs = cells_of(matrix, cfg["rows"]), cells_of(matrix_c, cfg["rows"])
    for row in cfg["rows"]:
        a, b = (theirs.get(row) or "").split(), (mine.get(row) or "").split()
        for k, x, y in zip(RULES, a, b):
            if x != y:
                say("V8DIFF %s %s committed=%s new=%s explained=%s" % (row, k, x, y,
                                                                      "yes" if (row, k) in EXPLAINED_V8 else "no"))
    vp = v8_problems(cfg["rows"], mine, theirs, EXPECTED_V8, EXPLAINED_V8)
    say("V8CHECK %s %s (committed run %s exit %d)" % (mode, "as expected" if not vp else "; ".join(vp),
                                                       cfg["committed"], rc_c))
    if not accepted:
        reasons.append("%s V8_RUN_GATE refused" % mode)
    reasons += ["%s %s" % (mode, x) for x in vp]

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
    return reasons, (len(malformed), len(inconc), len(differs), differs), accepted


def main(argv):
    args = {}
    it = iter(argv)
    for a in it:
        if a in ("--l1", "--l2", "--decode-l1", "--decode-l2", "--records-l1", "--records-l2"):
            v = next(it, None)
            if v is None or a in args:
                print("readout_l: %s needs one value" % a)
                return 2
            args[a] = v
        else:
            print("readout_l: unknown argument %s" % a)
            return 2
    if "--l1" not in args or "--l2" not in args:
        print("usage: readout_l.py --l1 RUN_DIR --l2 RUN_DIR [--decode-l1 FILE] [--decode-l2 FILE] [--records-l1 DIR] "
              "[--records-l2 DIR] | --selftest")
        return 2
    say("# T-12b block L readout, checker-v8-pre (working name; not a tag, not frozen); engineering output, not "
        "published (R187)")
    say("# the lab's own trace rows (R402 item 1): C6 and C7 (locks/ktrace) in block L1, M5 (locks/ktrace-matrix) in "
        "block L2, each run a real lab- or matrix- run of host/qemu-run.sh (R407 item 1), its traces decoded in the "
        "block (R407 item 2)")
    say("# block L ran outside tools/loop/run-block.sh's guard, by R408 (Q-14h-1 (a)): the owner's one command per "
        "block in a separate Ubuntu terminal with the SDP loaded, the lab's own host/qemu-run.sh unchanged, wrapped by "
        "t12b-l-run.sh and t12b-l-decode.sh after build-t12b-l.sh; no execguard trace and no run-block log exist for "
        "it, and block-t12b-l1.sh and block-t12b-l2.sh were not run (R408 item 1)")
    with open(os.path.abspath(__file__), "rb") as f:
        say("# script sha256 %s" % sha(f.read()))
    reasons, mal, inc, dif, gate8 = [], 0, 0, 0, {}
    for mode in ("l1", "l2"):
        r, (m, i, d, _), gate8[mode] = boot(mode, args["--" + mode], args.get("--decode-" + mode),
                                            args.get("--records-" + mode))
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
    say("V8_RUN_GATE %s (checker-v8-pre's own tie to the run gate; an A6 condition from R409 item 3)" % " ".join(
        "%s=%s" % (k, "accepted" if gate8[k] else "refused") for k in ("l1", "l2")))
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
    rec = b"a=1\nbuild_t12b_l1=OK\n"
    later = rec + b"build_t12b_l1=STOPPED ~/x exists already\n"
    cases += [
        ("tie-whole", build_record_tie(rec, sha(rec), "l1"), "whole"),
        ("tie-prefix", build_record_tie(later, sha(rec), "l1"), "prefix"),
        ("tie-other-line", build_record_tie(rec + b"x=2\n", sha(rec), "l1"), None),
        ("tie-other-mode", build_record_tie(rec + b"build_t12b_l2=STOPPED y\n", sha(rec), "l1"), None),
        ("tie-wrong-sha", build_record_tie(later, sha(later + b"z"), "l1"), None),
        ("tie-no-ok", build_record_tie(b"a=1\n", sha(b"a=1\n" + b"q"), "l1"), None),
    ]
    e = {"X": "PASS - - - - PASS - -"}
    old = {"X": "PASS - - - - - - -"}
    cases += [
        ("v8-as-expected", v8_problems(["X"], e, old, e, {("X", "K6")}), []),
        ("v8-cell-changed", v8_problems(["X"], {"X": "FAIL - - - - PASS - -"}, old, e, {("X", "K6"), ("X", "K1")}),
         ["v8 cells not as expected on X"]),
        ("v8-unexplained", v8_problems(["X"], e, old, e, set()),
         ["v8 differences from the committed run not explained: X:K6"]),
        ("v8-explained-not-seen", v8_problems(["X"], e, e, e, {("X", "K6")}),
         ["explained v8 differences that did not occur: X:K6"]),
        ("v8-not-read", v8_problems(["X"], {}, old, e, {("X", "K6")}),
         ["v8 cells not as expected on X", "v8 cells of X not read on both runs", 
          "explained v8 differences that did not occur: X:K6"]),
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

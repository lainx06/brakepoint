#!/usr/bin/env python3
"""T-04d scope 2: the builder's checks after the owner's four runs at LAB_FREEZE 3 and their three decodes
(docs/evidence/T-04d/prerun-scope2.md, "Afterwards"). Host only; no QNX tool runs here.

    scope2_checks.py OUT_DIR

OUT_DIR is docs/evidence/T-04d/scope2. It writes OUT_DIR/verdicts/<run>/ (checker-v7's matrix of the lab run and of each
matrix run) and OUT_DIR/timeline/<run>/ (host/ktrace.py's filter and check of each traced row, and a copy of the owner's
decode record); it refuses when one of those folders already exists. Everything else it prints, every command first.

The parts, in the pre-run record's order, each as CHECK lines (a CHECK decides; a NOTE is information):
  0. the tree: freeze_check (LAB_FREEZE 3 and checker-v7, 0 changed each); tests/baseline/verdicts.json is d416d11's;
  1. each run: COMPLETE; its build commit and stamp; that commit's frozen paths are LAB_FREEZE 3's; the TESTS and DONE
     lines; a6 PASS (acceptance), rule 9 included; in each matrix run, the manifest's R165 and LAB_FREEZE 3 lines;
  2. every verdict against its earlier record (any difference is a finding): the lab's 55 cells against the checker-v7
     baseline and T-04c's lab run record; each matrix's 25 cells against its checker-v6 record (T-04c); each TEST line
     against the earlier run's (lab: T-04c's; sim: T-04c's; matrices: T-04b's LAB_FREEZE 2 runs, the runs those records
     judged); the checker files and thresholds of the new verdicts are the baseline's guarded hashes;
  3. the kernel traces (A2, R204): per traced row the hash chain .kev -> ktrace.txt -> the decode record -> the decoded
     text -> the filter record -> the filtered text -> the check; host/ktrace.py filter and check; each trace the
     decoder accepts must give markers AGREE and crosscheck AGREE; a refused trace is a NOTE "kernel facts:
     INCONCLUSIVE; marker check not run", counted;
  4. R198: B1 on each run; B2; B3 (reported only);
  5. A5's check on the four new .kev files (the home folder and the login name, read as bytes; counts only);
  6. the baseline gate of d416d11, a copy from that commit run from outside the tree, with every earlier record (the
     --previous list of docs/evidence/T-04d/owner-baseline.md step 3).
Every child runs with every GIT_* variable removed, python with -I -B. The home folder is printed as ~ and the login
name never. Exit 0 when the report was made (whatever it found); 2 when an input is missing or an output folder exists.
"""

import hashlib
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
RUNS = "docs/evidence/T-04d/runs"
LAB = "lab-20261119T173829Z"
SIM = "sim-20261119T174932Z"
REF = "matrix-reference-20261119T175128Z"
LOGB = "matrix-logblock-20261119T175705Z"
LAB_ROWS = "C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2"
MATRIX_ROWS = "M1,M2,M3,M4,M5"
LAB_FREEZE_3 = "f7d7ff4dcbd9d6e9c34cc50120bac5479ec6344b"
CHECKER_V7 = "d416d11eb5cc2b6a2f17625928207ded5acaa909"
T04C_LAB = "docs/evidence/T-04c/runs/lab-20261118T222336Z"
T04C_SIM = "docs/evidence/T-04c/runs/sim-20261118T223525Z"
T04C_LAB_RECORD = "docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json"
EARLIER = {   # run: (its kind, the expected TESTS line, the earlier run whose TEST lines it is compared with, its record)
    LAB: ("lab", "TESTS total=15 pass=15 fail=0 inconclusive=0", T04C_LAB, None),
    SIM: ("sim", "TESTS total=21 pass=21 fail=0 inconclusive=0", T04C_SIM, None),
    REF: ("matrix", "TESTS total=5 pass=5 fail=0 inconclusive=0",
          "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z",
          "docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json"),
    LOGB: ("matrix", "TESTS total=5 pass=4 fail=1 inconclusive=0",
           "docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z",
           "docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json"),
}
TRACED = ((LAB, "C6"), (LAB, "C7"), (REF, "M5"), (LOGB, "M5"))
B3_PAIRS = ((LAB, T04C_LAB), (SIM, T04C_SIM), (REF, EARLIER[REF][2]), (LOGB, EARLIER[LOGB][2]))
HOME = os.path.expanduser("~")
LOGIN = pwd.getpwuid(os.getuid()).pw_name
bad, notes, findings = 0, [], []


def scrub(s):
    s = s.replace(HOME, "~")
    return re.sub(r"\b%s\b" % re.escape(LOGIN), "<login>", s) if LOGIN else s


def out(s=""):
    print(scrub(s))


def check(ok, what):
    global bad
    out("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad += 1
        findings.append(what)
    return ok


def note(what):
    out("NOTE %s" % what)
    notes.append(what)


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def run(args, timeout=1800, show=True):
    p = subprocess.run(args, cwd=REPO, capture_output=True, text=True, env=env(), timeout=timeout,
                       stdin=subprocess.DEVNULL)
    if show:
        out("$ %s   (exit %d)" % (" ".join(a if a != sys.executable else "python3" for a in args), p.returncode))
    return p


def py(*args, timeout=1800):
    return run([sys.executable, "-I", "-B"] + list(args), timeout=timeout)


def indent(text, keep=None, limit=None):
    lines = [l for l in text.splitlines() if keep is None or keep(l)]
    for l in lines[:limit]:
        out("  " + l)
    if limit is not None and len(lines) > limit:
        out("  ... (%d more lines)" % (len(lines) - limit))


def path(p):
    return os.path.join(REPO, p)


def read(p, binary=False):
    with open(path(p), "rb") as f:
        data = f.read()
    return data if binary else data.decode("latin-1")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def kv_line(text, prefix):
    line = next((l for l in text.splitlines() if l.startswith(prefix)), None)
    return None if line is None else dict(t.split("=", 1) for t in line.split() if "=" in t)


def cells_of(d):
    """{(row, rule): (applies, verdict)} of a baseline record (one entry per cell) or a matrix record."""
    if d.get("rows") and "rule" in d["rows"][0]:
        return {(r["row"], r["rule"]): (r["applies"], r["verdict"]) for r in d["rows"]}
    return {(r["row"], k): (v["applies"], v["verdict"]) for r in d["rows"] for k, v in r["rules"].items()}


def row_ids(d):
    """{row: (controller, scenario, fault)} of either record form."""
    return {r["row"]: (r["controller"], r["scenario"], r["fault"]) for r in d["rows"]}


def tests_of(serial):
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^TEST (\S+) (PASS|FAIL|INCONCLUSIVE) ",
                                                       serial.replace("\r", ""))}


def compare_cells(new, old, name, want):
    a, b = cells_of(new), cells_of(old)
    diff = sorted(c for c in set(a) | set(b) if a.get(c) != b.get(c))
    check(len(b) == want and len(a) == want and not diff, "%d of %d cells equal to %s%s" % (
        len([c for c in b if c in a and a[c] == b[c]]), len(b), name, ("; differ: %s" % diff) if diff else ""))
    ia, ib = row_ids(new), row_ids(old)
    check(ia == ib, "the same rows, controllers, scenarios and faults as %s (%s)" % (name, " ".join(sorted(ib))))


def compare_tests(serial, earlier_dir, want):
    t_new, t_old = tests_of(serial), tests_of(read(os.path.join(earlier_dir, "serial.log")))
    diff = sorted(k for k in set(t_new) | set(t_old) if t_new.get(k) != t_old.get(k))
    check(len(t_new) == want and len(t_old) == want and not diff,
          "%d TEST lines; each verdict equals %s's (%d TEST lines)%s" % (
              len(t_new), os.path.basename(earlier_dir), len(t_old), ("; differ: %s" % diff) if diff else ""))


def part0():
    out("== 0. the tree")
    p = py("host/freeze_check.py", ".", "T-04d")
    indent(p.stdout + p.stderr)
    check(p.returncode == 0 and ("lab_freeze=%s" % LAB_FREEZE_3) in p.stdout.splitlines()
          and "lab_freeze_changed_files=0" in p.stdout.splitlines()
          and ("checker_v7=%s" % CHECKER_V7) in p.stdout.splitlines()
          and "checker_v7_changed_files=0" in p.stdout.splitlines(),
          "freeze_check: LAB_FREEZE 3 (f7d7ff4) and checker-v7 (d416d11), 0 changed files each")
    p = run(["git", "rev-parse", "checker-v7^{commit}", "%s:tests/baseline/verdicts.json" % CHECKER_V7,
             "HEAD:tests/baseline/verdicts.json"])
    r = p.stdout.split()
    indent(p.stdout)
    check(p.returncode == 0 and len(r) == 3 and r[0] == CHECKER_V7 and r[1] == r[2],
          "the tag checker-v7 is d416d11, and tests/baseline/verdicts.json at HEAD is d416d11's blob")


def part1():
    out("== 1. the runs")
    for rid, (kind, tests_line, _e, _r) in EARLIER.items():
        d = os.path.join(RUNS, rid)
        out("-- %s" % rid)
        result = read(os.path.join(d, "result.txt")).splitlines()
        check("status=COMPLETE" in result, "%s: result.txt says status=COMPLETE" % rid)
        man = read(os.path.join(d, "deploy-manifest.txt")).splitlines()
        commit = next((l.split("=", 1)[1] for l in man if l.startswith("git_commit=")), None)
        out("  manifest: %s" % " ".join(l for l in man if l.startswith(("profile=", "mutant=", "git_commit=",
                                                                           "git_modified_tracked_files=",
                                                                           "git_untracked_target_files="))))
        check(commit is not None and "git_modified_tracked_files=0" in man and "git_untracked_target_files=0" in man
              and "mutant=none" in man, "%s: built from commit %s, no tracked file modified, no untracked target "
              "file, no mutant" % (rid, (commit or "?")[:7]))
        p = run(["git", "diff", "--quiet", LAB_FREEZE_3, commit or "none", "--"] + list(FREEZE_PATHS))
        check(p.returncode == 0, "%s: its commit's frozen paths are LAB_FREEZE 3's (git diff --quiet f7d7ff4 %s -- "
              "<freeze_check's LAB_PATHS>)" % (rid, (commit or "?")[:7]))
        serial = read(os.path.join(d, "serial.log")).replace("\r", "")
        check(re.search(r"(?m)^%s$" % re.escape(tests_line), serial) is not None
              and re.search(r"(?m)^=== CRASHLAB DONE rc=0$", serial) is not None,
              "%s: `%s` and `=== CRASHLAB DONE rc=0`" % (rid, tests_line))
        if kind == "matrix":
            lines = [l for l in man if l.startswith(("lab_freeze", "checker_v"))]
            out("  manifest freeze lines: %s" % " ".join(lines))
            check(lines == ["lab_freeze=%s" % LAB_FREEZE_3, "lab_freeze_changed_files=0",
                            "checker_v7=%s" % CHECKER_V7, "checker_v7_changed_files=0"],
                  "%s: the manifest's R165 lines name checker-v7, and LAB_FREEZE 3's, 0 changed files each" % rid)
        p = py("host/a6_check.py", RUNS, "--only", rid)
        indent(p.stdout + p.stderr, limit=12)
        check(p.returncode == 0 and ("A6 PASS run=%s (acceptance)" % rid) in p.stdout.splitlines()
              and re.search(r"(?m)^  rule 9: ", p.stdout) is not None,
              "%s: a6 PASS (acceptance), with its rule 9 line" % rid)


def part2(outdir):
    out("== 2. every verdict against its earlier record")
    base = json.loads(read("tests/baseline/verdicts.json"))
    for rid, (kind, _t, earlier, record) in EARLIER.items():
        d = os.path.join(RUNS, rid)
        out("-- %s" % rid)
        serial = read(os.path.join(d, "serial.log"))
        if kind == "sim":
            compare_tests(serial, earlier, 21)
            continue
        vout = os.path.join(outdir, "verdicts", rid)
        p = py("checker/check.py", "matrix", d, "--rows", LAB_ROWS if kind == "lab" else MATRIX_ROWS, "--out", vout)
        os.makedirs(path(vout), exist_ok=True)
        with open(path(os.path.join(vout, "console.txt")), "w", encoding="utf-8", newline="") as fh:
            fh.write(scrub(p.stdout + p.stderr))
        indent(p.stdout + p.stderr, keep=lambda l: l.startswith("|") or l.startswith(("wrote", "Sections")))
        if not check(p.returncode == 0 and os.path.isfile(path(os.path.join(vout, "matrix.json"))),
                     "%s: checker-v7 wrote its matrix (exit 0)" % rid):
            continue
        new = json.loads(read(os.path.join(vout, "matrix.json")))
        g = base["guarded"]
        check(new["checker_sha256"] == {k: g[k] for k in new["checker_sha256"]} and len(new["checker_sha256"]) == 5
              and new["thresholds_sha256"] == g["checker/thresholds.json"],
              "%s: the verdicts' checker files and thresholds are the checker-v7 baseline's guarded hashes" % rid)
        if kind == "lab":
            compare_cells(new, base, "the checker-v7 baseline (tests/baseline/verdicts.json, d416d11)", 55)
            compare_cells(new, json.loads(read(T04C_LAB_RECORD)), "T-04c's lab run record (%s)" % T04C_LAB_RECORD, 55)
            compare_tests(serial, earlier, 15)
        else:
            compare_cells(new, json.loads(read(record)), "its checker-v6 record (%s)" % record, 25)
            m5 = {k: v for (r, k), v in cells_of(new).items() if r == "M5"}
            out("  M5 cells (applies, verdict): %s" % m5)
            compare_tests(serial, earlier, 5)
        old_rec = json.loads(read(record)) if record else base
        nb = {r["row"]: (r["controller"], r["controller_sha256"]) for r in new["rows"]}
        ob = {r["row"]: (r["controller"], r["controller_sha256"]) for r in old_rec["rows"]}
        differ = sorted("%s (%s)" % (r, nb[r][0]) for r in nb if nb[r] != ob.get(r))
        note("%s: rows whose controller binary's SHA-256 differs from %s's: %s (information: a binary built at another "
             "commit can differ with the same source)" % (rid, "the baseline" if kind == "lab" else "the record",
                                                          ", ".join(differ) or "none"))


def part3(outdir):
    out("== 3. the kernel traces (A2, R204)")
    counts = {"AGREE": 0, "DISAGREE": 0, "INCONCLUSIVE": 0, "not run": 0}
    for rid, row in TRACED:
        d = os.path.join(RUNS, rid)
        dec = os.path.join("build/ktrace", rid)
        tl = os.path.join(outdir, "timeline", rid)
        os.makedirs(path(tl), exist_ok=True)
        out("-- %s %s" % (rid, row))
        kev = read(os.path.join(d, "ktrace", "%s.kev" % row), binary=True)
        kl = kv_line(read(os.path.join(d, "ktrace.txt")), "row=%s " % row) or {}
        decode = read(os.path.join(dec, "decode.txt"))
        shutil.copyfile(path(os.path.join(dec, "decode.txt")), path(os.path.join(tl, "decode.txt")))
        dl = kv_line(decode, "kev=%s " % os.path.join(d, "ktrace", "%s.kev" % row)) or {}
        tline = kv_line(decode, "text=%s " % os.path.join(dec, "%s.txt" % row)) or {}
        text = read(os.path.join(dec, "%s.txt" % row), binary=True)
        out("  .kev %d bytes sha256 %s; decoded text %d bytes sha256 %s" % (len(kev), sha(kev), len(text), sha(text)))
        check(kl.get("state") == "ok" and kl.get("usable") == "yes" and kl.get("match") == "yes"
              and kl.get("kev_sha256") == sha(kev) == kl.get("dump_sha256") and kl.get("kev_bytes") == str(len(kev))
              and dl.get("kev_sha256") == sha(kev) and dl.get("kev_bytes") == str(len(kev)),
              "%s %s: the committed .kev is the file ktrace.txt (capture and dump) and the decode record name" % (
                  rid, row))
        check(tline.get("text_sha256") == sha(text) and tline.get("text_bytes") == str(len(text))
              and tline.get("second_pass") == "identical",
              "%s %s: the decoded text is the one the decode record names, decoded twice and identical" % (rid, row))
        filt, frec = os.path.join(tl, "%s.filtered.txt" % row), os.path.join(tl, "%s.filter.txt" % row)
        p = py("host/ktrace.py", "filter", d, "--row", row, "--text", os.path.join(dec, "%s.txt" % row), "--decode",
               os.path.join(dec, "decode.txt"), "--out", filt, "--record", frec)
        indent(p.stdout + p.stderr)
        if p.returncode != 0:
            counts["not run"] += 1
            note("%s %s: kernel facts: INCONCLUSIVE; marker check not run (the decoder refused the trace: %s)" % (
                rid, row, (p.stdout + p.stderr).strip()[:200]))
            continue
        fdata = read(filt, binary=True)
        rec = read(frec)
        check(("full_text_sha256=%s full_text_bytes=%d " % (sha(text), len(text))) in rec
              and ("filtered_text_sha256=%s filtered_text_bytes=%d " % (sha(fdata), len(fdata))) in rec,
              "%s %s: the filter record names the decoded text and the filtered text (sha256 %s)" % (
                  rid, row, sha(fdata)))
        p = py("host/ktrace.py", "check", d, "--row", row, "--text", filt, "--verdict",
               os.path.join(outdir, "verdicts", rid, "%s.json" % row), "--out", tl)
        with open(path(os.path.join(tl, "%s.check-console.txt" % row)), "w", encoding="utf-8", newline="") as fh:
            fh.write(scrub(p.stdout + p.stderr))
        indent(p.stdout + p.stderr, keep=lambda l: l.startswith((
            "decoded text", "trace:", "markers", "crosscheck:", "A2 ", "A4 ", "measured", "send not", "tolerated")))
        check(("decoded text sha256: %s" % sha(fdata)) in p.stdout.splitlines(),
              "%s %s: the check read the filtered text (its sha256)" % (rid, row))
        m = re.search(r"(?m)^markers: (AGREE|DISAGREE|INCONCLUSIVE|NOT RUN)\b", p.stdout)
        res = m.group(1) if m else None
        if res == "NOT RUN" or re.search(r"(?m)^trace: COMPLETE", p.stdout) is None:
            counts["not run" if res in (None, "NOT RUN") else res] += 1
            note("%s %s: kernel facts: INCONCLUSIVE; marker check %s (the trace line: %s)" % (
                rid, row, "not run" if res in (None, "NOT RUN") else "gave " + res,
                (re.search(r"(?m)^trace: .*$", p.stdout) or [None])[0] if re.search(r"(?m)^trace: ", p.stdout)
                else "none"))
            continue
        counts[res] += 1
        check(p.returncode == 0 and res == "AGREE" and re.search(r"(?m)^crosscheck: AGREE$", p.stdout) is not None,
              "%s %s: trace COMPLETE, host/ktrace.py check exit 0, markers AGREE, crosscheck AGREE" % (rid, row))
    out("marker results of the %d traced rows: %s" % (len(TRACED), ", ".join("%s %d" % kv for kv in counts.items())))
    return counts


def part4():
    out("== 4. R198")
    for rid in (LAB, SIM, REF, LOGB):
        p = py("docs/evidence/T-04d/tools/plant_identity.py", "b1", os.path.join(RUNS, rid))
        indent(p.stdout + p.stderr)
        check(p.returncode == 0, "B1 %s: every simd section SAME through its own core and 1eb4440's (exit 0)" % rid)
    p = py("docs/evidence/T-04d/tools/plant_identity.py", "b2", os.path.join(RUNS, SIM), T04C_SIM,
           os.path.join(RUNS, LAB))
    indent(p.stdout + p.stderr)
    check(p.returncode == 0, "B2: S1, S2, S2-early, S3, S4-replay1, S4-replay2 against %s, and C7-replay against C7, "
          "SAME (exit 0)" % os.path.basename(T04C_SIM))
    for new, old in B3_PAIRS:
        p = py("docs/evidence/T-04d/tools/plant_identity.py", "b3", os.path.join(RUNS, new), old)
        indent(p.stdout + p.stderr)
        note("B3 (reported only) %s against %s: exit %d" % (new, old, p.returncode))


def part5():
    out("== 5. A5's check on the new .kev files (read as bytes; counts only)")
    out("  the login name is read (it is the home folder's last part: %s); neither is printed" % (
        "yes" if LOGIN and os.path.basename(HOME) == LOGIN else "no"))
    for rid, row in TRACED:
        k = os.path.join(RUNS, rid, "ktrace", "%s.kev" % row)
        h = run(["/usr/bin/grep", "-a", "-c", "-F", "--", HOME, k], show=False)
        l = run(["/usr/bin/grep", "-a", "-c", "-w", "--", LOGIN, k], show=False)
        out("  $ grep -a -c -F -- <home> %s -> %s (exit %d); grep -a -c -w -- <login> %s -> %s (exit %d)" % (
            k, h.stdout.strip(), h.returncode, k, l.stdout.strip(), l.returncode))
        check(bool(LOGIN) and h.stdout.strip() == "0" and l.stdout.strip() == "0" and h.returncode == 1
              and l.returncode == 1, "%s: no home folder and no login name in the trace's bytes" % k)


def part6():
    out("== 6. the baseline gate of d416d11 (a copy from that commit, run from outside the tree)")
    steps = read("docs/evidence/T-04d/owner-baseline.md")
    block = steps[steps.index("3. The gate:"):]
    block = block[:block.index("   rm -rf")]
    prev = re.findall(r"--previous ([0-9a-f]{7,40}:[^\s;]+)", block)   # run 1 took the block's last `;` along
    check(len(prev) == 27 and len(set(prev)) == 27, "owner-baseline.md step 3 names 27 earlier records")
    d = tempfile.mkdtemp(prefix="t04d-s2-gate-")
    try:
        if os.path.commonpath([os.path.realpath(d), REPO]) == REPO:
            check(False, "the gate's copy is outside the tree")
            return
        p = run(["git", "show", "%s:host/baseline_gate.py" % CHECKER_V7], show=False)
        gate = os.path.join(d, "baseline_gate.py")
        with open(gate, "w", encoding="utf-8", newline="") as fh:
            fh.write(p.stdout)
        out("gate copy: git show d416d11:host/baseline_gate.py (sha256 %s), in a mkdtemp folder outside the tree" %
            sha(p.stdout.encode("utf-8")))
        args = [sys.executable, "-I", gate, "--repo", ".", "--baseline-commit", CHECKER_V7]
        for x in prev:
            args += ["--previous", x]
        g = subprocess.run(args, cwd=REPO, capture_output=True, text=True, env=env(), timeout=3000,
                           stdin=subprocess.DEVNULL)
        out("$ python3 -I <mktemp -d>/baseline_gate.py --repo . --baseline-commit %s --previous ... (27 records)   "
            "(exit %d)" % (CHECKER_V7, g.returncode))
        indent((g.stdout + g.stderr).replace(d, "<mktemp -d>"))
        last = [l for l in g.stdout.splitlines() if l.strip()][-1:] or [""]
        check(g.returncode == 0 and last[0].startswith("baseline gate: PASS"), "the baseline gate exits 0 and its "
              "last line is `baseline gate: PASS ...`")
        eq = re.findall(r"(?m)^baseline gate: previous (\S+): (\d+) of (\d+) cells equal$", g.stdout)
        check(len(eq) == 27 and all(a == b for _p, a, b in eq) and sorted(p for p, _a, _b in eq) == sorted(prev),
              "each of the 27 earlier records: every cell equal (%d `N of N cells equal` lines)" % len(eq))
    finally:
        shutil.rmtree(d)


def main(argv):
    global FREEZE_PATHS
    if len(argv) != 2:
        print(__doc__)
        return 2
    outdir = os.path.normpath(argv[1])
    inputs = [os.path.join(RUNS, r, f) for r in EARLIER for f in ("serial.log", "result.txt", "deploy-manifest.txt")]
    inputs += [os.path.join("build/ktrace", r, f) for r, row in TRACED for f in ("decode.txt", "%s.txt" % row)]
    inputs += [os.path.join(RUNS, r, "ktrace", "%s.kev" % row) for r, row in TRACED]
    inputs += [os.path.join(e[2], "serial.log") for e in EARLIER.values()] + [T04C_LAB_RECORD]
    inputs += [e[3] for e in EARLIER.values() if e[3]]
    missing = [p for p in inputs if not os.path.isfile(path(p)) or os.path.getsize(path(p)) == 0]
    exists = [p for p in ([os.path.join(outdir, "verdicts", r) for r in (LAB, REF, LOGB)]
                          + [os.path.join(outdir, "timeline", r) for r in (LAB, REF, LOGB)]) if os.path.exists(path(p))]
    if missing or exists:
        print("scope 2 checks: missing or empty input %s; output folder already there %s" % (missing, exists))
        return 2
    sys.path.insert(0, os.path.join(REPO, "host"))
    import freeze_check  # noqa: E402
    FREEZE_PATHS = freeze_check.LAB_PATHS
    head = run(["git", "rev-parse", "HEAD"], show=False).stdout.strip()
    out("T-04d scope 2 checks at HEAD %s: runs %s, %s, %s, %s" % (head, LAB, SIM, REF, LOGB))
    part0()
    part1()
    part2(outdir)
    counts = part3(outdir)
    part4()
    part5()
    part6()
    out("== summary")
    out("marker results of the traced rows: %s" % ", ".join("%s %d" % kv for kv in counts.items()))
    for n in notes:
        out("NOTE %s" % n)
    if bad:
        out("scope 2 checks: %d CHECK(s) failed:" % bad)
        for f in findings:
            out("  FAIL %s" % f)
    else:
        out("scope 2 checks: every CHECK passed")
    return 0


FREEZE_PATHS = ()

if __name__ == "__main__":
    sys.exit(main(sys.argv))

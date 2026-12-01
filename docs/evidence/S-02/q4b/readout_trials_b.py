#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, stop Q4b): tries of docs/evidence/S-02/scratch/e5b_gate.py on synthetic run
folders; every line it prints is a try, never a record.

Each synthetic run is made from a committed T-04d log at HEAD (matrix-reference for e5ha and e5hb, matrix-logblock
for e5qb and e5qa) as q4a/readout_trials.py makes E5 (a)'s (its helpers od, fake, section_range and plant_late,
imported by path, unchanged): each `dump` line becomes an od dump of a small synthetic file, an e5_hog dump is added,
KTRACE-ROWS becomes `none` and the ktrace lines go, and the hog's three sections are added as e5_autorun.sh prints
them (e5_hog_start before lab_test; e5_hog and e5_hog_stop after it), with BURST lines placed over the planted late
cycles. One change per case; cases B3, B7 and B15 call the readout's c1_line and d43_line directly (no synthetic log
can make a late cycle outside every span of reference's rows, or make logblock's K2 not FAIL).
Usage (repository root): python3 -I -B <this file> <new folder> [--gate <a copy of e5b_gate.py>] [--only <case>]
Prints one line per case and trials=PASS (N cases) or trials=FAIL last; exit 0 only for PASS.
"""

import hashlib
import importlib.util
import os
import re
import subprocess
import sys

ROOT = os.getcwd()
GATE = ["docs/evidence/S-02/scratch/e5b_gate.py"]
T4 = "docs/evidence/S-02/q4a/readout_trials.py"
BASE = {"reference": "docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z",
        "logblock": "docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z"}
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


t4 = load(T4, "readout_trials_q4a")
sha = t4.sha
IMAGES = None   # the readout's, loaded from the gate under try in main()


class Run:
    def __init__(self, img, i):
        self.img, self.i, self.name = img, i, "%s-20261201T10%02d00Z" % (img, i)
        self.late = []          # (row, cycle, lateness ns)
        self.edits = []         # functions lines -> lines (after the hog sections are in)
        self.hog_edit = None    # function hog lines -> hog lines
        self.ready = "yes"
        self.bursts_at = []     # (row, cycle) to put one burst over, per thread
        self.drop_dump = None


def ctl(img):
    return IMAGES[img][0]


def bins(img):
    return ["lab_test", ctl(img), "runner", "simd", "e5_hog"]


def bin_bytes(img, n):
    return t4.fake("%s/%s" % (img, n), 48 + 16 * bins(img).index(n))


def walls_of(lines, row):
    a, b = t4.section_range(lines, "simd." + row)
    out = {}
    for i in range(a + 1, b):
        s = lines[i].rstrip("\r")
        if s.startswith("TRACE "):
            out[int(s.split(" ")[1])] = int(s.split(" ")[-1])
    return out


def hog_lines(r, lines):
    args = IMAGES[r.img][2]
    a = args.split()
    n = int(a[a.index("--threads") + 1])
    prio = a[a.index("--prio") + 1]
    out = ["E5HOG START argv=%s pid=4242" % args]
    for i in range(n):
        out.append("E5HOG THREAD i=%d created=1 ready=1 policy=1 prio=%s runmask=%s runmask_rc=0 errno=0" % (
            i, prio, ("0x%x" % (1 << i)) if "--pin" in a else "none"))
    out.append("E5HOG READY status=ok threads=%d prio=%s burst_ms=%s period_ms=%s pin=%d now_ns=1000" % (
        n, prio, a[a.index("--burst-ms") + 1], a[a.index("--period-ms") + 1], 1 if "--pin" in a else 0))
    if "--after-file" in a:
        out.append("E5HOG TRIGGER file=/data/crashlab/out/runner.M5.trace found_ns=2000 first_burst_ns=3000")
    out.append("E5HOG GO first_burst_ns=3000")
    count = int(a[a.index("--count") + 1]) if "--count" in a else None
    spots = list(r.bursts_at) or [None]
    if count is not None:
        spots = (spots * count)[:count]
    for i in range(n):
        for k, spot in enumerate(spots):
            if spot is None:
                s, e = 5000 + k, 6000 + k
            else:
                w = walls_of(lines, spot[0])
                s, e = w[spot[1] - 1] + 1000, w[spot[1]] - 1000
            out.append("E5HOG BURST i=%d k=%d start_ns=%d end_ns=%d" % (i, k, s, e))
    out.append("E5HOG END status=ok bursts=%d lost=0 signal=15" % (n * len(spots)))
    if r.hog_edit:
        out = r.hog_edit(out)
    return out


def make_serial(r):
    lines = t4.git_blob(BASE[ctl(r.img)] + "/serial.log").decode("latin-1").split("\n")
    out, last_dump = [], None
    for l in lines:
        s = l.rstrip("\r")
        cr = "\r" if l.endswith("\r") else ""
        m = re.match(r"^dump /data/crashlab/bin/(\S+): \d+ B, sha256 [0-9a-f]{64}, matches manifest: yes$", s)
        if m:
            for name in [m.group(1)] + (["e5_hog"] if m.group(1) == "simd" else []):
                if name == r.drop_dump:
                    continue
                data = bin_bytes(r.img, name)
                out.append("=== CRASHLAB DUMP BEGIN %s %d%s" % (name, len(data), cr))
                out += [x + cr for x in t4.od(data)]
                out.append("=== CRASHLAB DUMP END %s%s" % (name, cr))
            continue
        if s.startswith("ktrace M5: ") or s.startswith("KTRACE row="):
            continue
        if s.startswith("KTRACE-ROWS "):
            out.append("KTRACE-ROWS none" + cr)
            continue
        out.append(l)
    for row, k, want in r.late:
        t4.plant_late(out, row, k, want)
    i = [j for j, l in enumerate(out) if l.rstrip("\r") == "=== CRASHLAB BEGIN lab_test"][0]
    out[i:i] = ["=== CRASHLAB BEGIN e5_hog_start", "hog pid: 4242", "ready: %s (after 1 s)" % r.ready,
                "=== CRASHLAB END e5_hog_start rc=0"]
    j = [j for j, l in enumerate(out) if l.rstrip("\r").startswith("=== CRASHLAB END lab_test rc=")][0]
    out[j + 1:j + 1] = (["=== CRASHLAB BEGIN e5_hog"] + hog_lines(r, out) + ["=== CRASHLAB END e5_hog rc=0",
                        "=== CRASHLAB BEGIN e5_hog_stop", "stopped by: term (END line waited 0 s)",
                        "exit status: 0", "=== CRASHLAB END e5_hog_stop rc=0"])
    for e in r.edits:
        out = e(out)
    return "\n".join(out).encode("latin-1")


def build_record(edit=None):
    lines = ["build-q4b: S-02 stop Q4b owner build (no QEMU); started 2026-12-01T10:00:00Z (TRIAL)",
             "commit=" + "0" * 40]
    mans = {}
    for c, role in (("reference", "clone_ref_manifest"), ("logblock", "clone_lb_manifest")):
        mans[c] = t4.git_blob(BASE[c] + "/deploy-manifest.txt")
        lines.append("file %s clone-x/build/deploy-manifest.txt sha256=%s bytes=%d" % (role, sha(mans[c]),
                                                                                       len(mans[c])))
    lines += ["trial_ref=SAME", "trial_lb=SAME", "trial=SAME"]
    for img in IMAGES:
        for role in ("ifs", "vmdk", "disk"):
            b = ("%s %s" % (img, role)).encode()
            lines.append("file %s_%s image-%s/output/%s sha256=%s bytes=%d" % (img, role, img, role, sha(b), len(b)))
        for n in bins(img):
            b = bin_bytes(img, n)
            lines.append("file %s_staged_bin_%s image-%s/stage/bin/%s sha256=%s bytes=%d" % (
                img, n, img, n, sha(b), len(b)))
        lines += ["%s_ktrace_rows=none" % img, "%s_hog_args=%s" % (img, IMAGES[img][2]),
                  "%s_controller=%s" % (img, ctl(img))]
    lines.append("build_q4b=OK")
    text = "\n".join(lines) + "\n"
    if edit:
        text = edit(text)
    return text.encode(), mans


def run_txt(r, serial, record):
    lines = ["e5-run-q4b: S-02 E5 run record", "run=" + r.name, "image=" + r.img,
             "build_record_sha256=" + sha(record),
             "qemu=/usr/bin/qemu-system-x86_64 sha256=%s version=QEMU emulator version 8.2.2 (TRIAL)" % ("8" * 64),
             "accel=tcg", "host_os=Linux (TRIAL) x86_64"]
    for role in ("ifs", "vmdk", "disk"):
        b = ("%s %s" % (r.img, role)).encode()
        lines.append("file %s_%s runs/%s/image/output/%s sha256=%s bytes=%d" % (r.img, role, r.name, role, sha(b),
                                                                             len(b)))
    lines += ["qemu_rc=0", "stop_how=guest", "serial_sha256=" + sha(serial), "serial_bytes=%d" % len(serial),
              "done_lines=1"]
    return ("\n".join(lines) + "\n").encode()


def standard():
    runs = []
    for i in range(4):
        a = Run("e5ha", 2 * i + 1)
        a.late = [("M2", 100 + i, 8_000_000)]
        a.bursts_at = [("M2", 100 + i)]
        runs += [a, Run("e5hb", 2 * i + 2)]
    qb, qa = Run("e5qb", 9), Run("e5qa", 10)
    qb.late, qb.bursts_at = [("M5", 300, 8_000_000)], [("M5", 300)]
    qa.late, qa.bursts_at = [("M5", 650, 8_000_000)], [("M5", 650)]
    return runs + [qb, qa]


def setup(root, case, runs, record_edit=None):
    d = os.path.join(root, case)
    os.makedirs(os.path.join(d, "records"))
    record, mans = build_record(record_edit)
    with open(os.path.join(d, "records", "build-q4b.txt"), "xb") as f:
        f.write(record)
    for c, fname in (("reference", "clone-ref-deploy-manifest.txt"), ("logblock", "clone-lb-deploy-manifest.txt")):
        with open(os.path.join(d, "records", fname), "xb") as f:
            f.write(mans[c])
    folders = []
    for r in runs:
        rd = os.path.join(d, "runs", r.name)
        os.makedirs(rd)
        serial = make_serial(r)
        with open(os.path.join(rd, "serial.log"), "xb") as f:
            f.write(serial)
        with open(os.path.join(rd, "run.txt"), "xb") as f:
            f.write(run_txt(r, serial, record))
        folders.append(rd)
    return d, folders


def gate(d, folders):
    argv = [sys.executable, "-I", "-B", GATE[0], "--rev", "HEAD", "--work", os.path.join(d, "work"), "--build",
            os.path.join(d, "records", "build-q4b.txt"), "--trial"]
    for f in folders:
        argv += ["--run", f]
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=900)
    text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    with open(os.path.join(d, "gate.txt"), "x") as f:
        f.write(text)
    return p.returncode, text.split("\n")


def has(lines, pat):
    return [l for l in lines if re.search(pat, l)]


def edit_run(idx, attr, value):
    def f(runs):
        setattr(runs[idx], attr, value)
        return runs
    return f


def cases():
    def runs_with(*changes):
        rs = standard()
        for ch in changes:
            rs = ch(rs)
        return rs

    def no_late(i):
        def f(rs):
            rs[i].late, rs[i].bursts_at = [], []
            return rs
        return f

    def late(i, row, k):
        def f(rs):
            rs[i].late, rs[i].bursts_at = [(row, k, 8_000_000)], [(row, k)]
            return rs
        return f

    def late_no_burst(i, row, k):
        def f(rs):
            rs[i].late, rs[i].bursts_at = [(row, k, 8_000_000)], []
            return rs
        return f

    def hog_sub(i, old, new):
        def f(rs):
            rs[i].hog_edit = lambda ls: [re.sub(old, new, l) for l in ls]
            return rs
        return f

    def drop_burst(i, thread, k):
        def f(rs):
            rs[i].hog_edit = lambda ls: [l for l in ls if not l.startswith("E5HOG BURST i=%d k=%d " % (thread, k))]
            return rs
        return f

    return [
        ("B1", runs_with(), None, [r"^E5\.c1=PASS ", r"^E5\.c2=PASS ", r"^E5\.d43=PASS ",
                                   r"e5ha-20261201T1001\d\dZ\.M2: .*cycles over 5 ms 1 \(10\d\*\).*WITHHELD"]),
        ("B2", runs_with(no_late(0)), None, [r"^E5\.c1=FAIL .*the hog did not load simd", r"^E5\.c2=PASS "]),
        ("B4", runs_with(late_no_burst(1, "M3", 120)), None,
         [r"^E5\.c2=FAIL 1 row\(s\) withheld: e5hb-\S+ M3 \(late cycles \[120\]; under a burst: no\)",
          r"^E5\.c1=PASS "]),
        ("B5", runs_with(lambda rs: rs[:7] + rs[8:]), None, [r"^E5\.c2=INCONCLUSIVE 3 hog-between runs given",
                                                            r"^E5\.c1=PASS "]),
        ("B6", runs_with(late(9, "M5", 550)), None, [r"^E5\.d43=INCONCLUSIVE .*e5qa-\S+: the hog missed its place"]),
        ("B8", runs_with(hog_sub(0, r"^E5HOG READY status=ok", "E5HOG READY status=fail")), None,
         [r"e5ha-\S+\.complete=INCONCLUSIVE .*not one READY line", r"^E5\.c1=INCONCLUSIVE 4 hog-above runs given, 3 "
                                                                   r"complete"]),
        ("B9", runs_with(edit_run(2, "ready", "no")), None,
         [r"e5ha-\S+\.complete=INCONCLUSIVE .*e5_hog_start does not say ready: yes", r"^E5\.c1=INCONCLUSIVE "]),
        ("B10", runs_with(hog_sub(2, r"--prio 50", "--prio 49")), None,
         [r"\.complete=INCONCLUSIVE .*not one START line with the staged arguments"]),
        ("B11", runs_with(drop_burst(8, 1, 1)), None,
         [r"e5qb-\S+\.complete=INCONCLUSIVE .*thread 1 ran 1 burst\(s\)", r"^E5\.d43=INCONCLUSIVE "]),
        ("B12", runs_with(edit_run(0, "drop_dump", "e5_hog")), None,
         [r"e5ha-\S+\.inputs=INCONCLUSIVE .*not the record's five staged files"]),
        ("B13", runs_with(), lambda t: t.replace("e5hb_hog_args=--threads 1 --prio 33", "e5hb_hog_args=--threads 1 "
                                                 "--prio 34"),
         [r"e5hb-\S+\.inputs=INCONCLUSIVE .*e5hb_hog_args is not the fixed line", r"^E5\.c2=INCONCLUSIVE "]),
        ("B14", runs_with(late(8, "M5", 600)), None,
         [r"^E5\.d43=INCONCLUSIVE .*e5qb-\S+: the hog missed its place"]),
    ]


def direct_cases(gm):
    """B3, B7 and B15: the readout's c1_line and d43_line on hand-made run facts."""
    out = []

    def row(over, withheld, cells=None, facts=None):
        return {"over": over, "withheld": withheld, "under": {k: True for k in over},
                "cells": cells or {}, "facts": facts or {}}
    clean = {r: row([], {}) for r in ["M1", "M3", "M4", "M5"]}
    runs = {}
    for i in range(4):
        rows = dict(clean)
        rows["M2"] = row([100], {"K1": 100})
        runs["e5ha-%d" % i] = ("e5ha", rows, True, [])
    runs["e5ha-0"][1]["M5"] = row([200], {})
    v, why = gm.c1_line(runs)
    out.append(("B3", v == "FAIL" and "e5ha-0 M5 (cycles over 5 ms [200], not withheld)" in why, v + " " + why))
    fails = {"K1": {"contact_tick": 595}, "K2": {"first_break_tick": 511}}
    lb = {"M5": row([300], {"K2": 300}, {"K1": "FAIL", "K2": "FAIL"}, fails)}
    runs = {"qb": ("e5qb", lb, True, []),
            "qa": ("e5qa", {"M5": row([650], {"K4": 650}, {"K1": "FAIL", "K2": "PASS"}, {"K1": {"contact_tick": 595},
                                                                                         "K2": {}})}, True, [])}
    v, why = gm.d43_line(runs, {"K1": 595, "K2": 511})
    out.append(("B7", v == "FAIL" and "K1=FAIL K2=PASS, not both FAIL" in why, v + " " + why))
    # B15: the before run's K2 is not FAIL (so its span is the whole run) and its only late cycle (600) is after the
    # committed breaking tick (511): K2 is withheld, but the hog missed its place
    runs = {"qb": ("e5qb", {"M5": row([600], {"K2": 600, "K4": 600}, {"K1": "FAIL", "K2": "PASS"},
                                      {"K1": {"contact_tick": 595}, "K2": {}})}, True, []),
            "qa": ("e5qa", {"M5": row([650], {"K4": 650}, {"K1": "FAIL", "K2": "FAIL"}, fails)}, True, [])}
    v, why = gm.d43_line(runs, {"K1": 595, "K2": 511})
    out.append(("B15", v == "INCONCLUSIVE" and "qb: the hog missed its place or K2 has no span (K2=PASS, tick 511" in
                why, v + " " + why))
    return out


def main(argv):
    global IMAGES
    root = argv[0]
    only = None
    if "--gate" in argv:
        GATE[0] = argv[argv.index("--gate") + 1]
    if "--only" in argv:
        only = argv[argv.index("--only") + 1]
    gm = load(GATE[0], "e5b_gate_try")
    IMAGES = gm.IMAGES
    print("trials: gate %s sha256=%s; %s sha256=%s (TRIAL: not a record)" % (
        GATE[0], sha(open(GATE[0], "rb").read()), T4, sha(open(T4, "rb").read())))
    os.makedirs(root)
    ok = []
    for name, runs, redit, pats in cases():
        if only and name != only:
            continue
        d, folders = setup(root, name, runs, redit)
        rc, lines = gate(d, folders)
        miss = [p for p in pats if not has(lines, p)]
        good = rc == 0 and not miss
        ok.append(good)
        print("trial %s=%s rc=%d%s" % (name, "PASS" if good else "FAIL", rc,
                                     "" if good else "; missing: %s" % miss))
        for l in has(lines, r"^E5\.(c1|c2|d43)="):
            print("  %s" % l[:220])
    for name, good, detail in direct_cases(gm):
        if only and name != only:
            continue
        ok.append(good)
        print("trial %s=%s %s" % (name, "PASS" if good else "FAIL", detail[:220]))
    v = "PASS" if ok and all(ok) else "FAIL"
    print("trials=%s (%d cases) (TRIAL: not a record)" % (v, len(ok)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

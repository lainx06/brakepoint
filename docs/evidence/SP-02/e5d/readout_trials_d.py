#!/usr/bin/env python3
"""throwaway, not product code (SP-02 stop 1, plan.md section 2.3): tries of docs/evidence/SP-02/e5d/e5d_gate.py on
synthetic run folders, and its mutants; every line it prints is a try, never a record.

The synthetic runs are made exactly as docs/evidence/S-02/q4c/readout_trials_c.py makes them (its helpers Run, setup,
QLINE and t4 imported by path, unchanged): T-04d's committed matrix-reference log at HEAD, each `dump` line an od dump
of a small synthetic file, KTRACE-ROWS `none`, no ktrace lines; run.txt in e5-run-q4c.sh's form. One thing is added
here, because e5d_gate.py reads it and readout_trials_c.py's run.txt has none: a `start_utc=` line after `image=`, as
e5-run-q4c.sh writes it. One change per case.

The gate runs with --trial and --rev REV, the plan's commit bc71f06 (committer time 2026-12-01T18:41:37Z), so the
start-time rule meets a fixed time: runs start 2026-12-02T10:0<i>:00Z unless the case says otherwise. Case D14 runs
without --trial at --rev REV, where e5d_gate.py is not committed: it must refuse.
Usage (repository root):
  python3 -I -B docs/evidence/SP-02/e5d/readout_trials_d.py trials <new folder under build/>
  python3 -I -B docs/evidence/SP-02/e5d/readout_trials_d.py mutants <new folder under build/>
trials: one line per case, trials=PASS (N cases) last only if every case gives its named lines.
mutants: each mutant is a copy of e5d_gate.py with one change (its search text must occur once), run on the cases it
names; it is caught when at least one named case fails; mutants=PASS last only if every mutant is caught.
"""

import os
import re
import subprocess
import sys

GATE = "docs/evidence/SP-02/e5d/e5d_gate.py"
TC = "docs/evidence/S-02/q4c/readout_trials_c.py"
REV = "bc71f06d4fb41aa104d026012d131a286e564803"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": os.path.expanduser("~")}
Q4C_START = "2026-12-01T02:09:19Z"   # stop Q4c's first e5o run's start_utc (before REV)
AT_REV = "2026-12-01T18:41:37Z"      # REV's committer time exactly


def load(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


tc = load(TC, "readout_trials_c")
sha = tc.sha


def six(n=6, img="e5o"):
    rs = [tc.Run(img, i) for i in range(1, n + 1)]
    for r in rs:
        r.start = ["2026-12-02T10:%02d:00Z" % r.i]
    return rs


def add_start(folder, starts):
    p = os.path.join(folder, "run.txt")
    with open(p, "rb") as f:
        lines = f.read().decode().split("\n")
    i = [j for j, l in enumerate(lines) if l.startswith("image=")][0]
    lines[i + 1:i + 1] = ["start_utc=" + s for s in starts]
    with open(p, "wb") as f:
        f.write("\n".join(lines).encode())


def make(root, case, runs, twice=None):
    d, folders = tc.setup(root, case, runs)
    for r, f in zip(runs, folders):
        add_start(f, r.start)
    if twice is not None:
        folders = folders + [folders[twice]]
    return d, folders


def gate(gate_path, d, folders, trial=True, rev=REV):
    argv = [sys.executable, "-I", "-B", gate_path, "--rev", rev, "--work", os.path.join(d, "work"), "--build",
            os.path.join(d, "records", "build-q4c.txt")] + (["--trial"] if trial else [])
    for f in folders:
        argv += ["--run", f]
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=1800)
    text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    with open(os.path.join(d, "gate-%s.txt" % os.path.basename(gate_path)), "x") as f:
        f.write(text)
    return p.returncode, [l for l in text.split("\n") if l]


def late(i, row, cycle):
    def f(rs):
        rs[i].late.append((row, cycle, 8_000_000))
        return rs
    return f


def cases():
    """(name, runs, twice, trial, rev, rc, [patterns]); the last pattern is matched against the last line."""
    PASS1 = r"^D4\.9=one-CPU "
    FAIL1 = r"^D4\.9=two-CPU "
    OPEN1 = r"^D4\.9=open "

    def with_(*fs, n=6):
        rs = six(n)
        for f in fs:
            rs = f(rs)
        return rs

    def start(i, s):
        def f(rs):
            rs[i].start = s
            return rs
        return f

    def add_run(r, s):
        def f(rs):
            r.start = s
            return rs + [r]
        return f

    def qline(i, q):
        def f(rs):
            rs[i].qline = q
            return rs
        return f

    e5r = tc.Run("e5r", 7)
    early = tc.Run("e5o", 8)
    early.late = [("M1", 50, 8_000_000), ("M4", 60, 8_000_000)]
    seventh = tc.Run("e5o", 9)
    smp2 = (tc.QLINE["e5o"] % ("x", "x")).replace("-smp 1", "-smp 2")
    return [
        ("D1_six_clean", with_(), None, True, REV, 0,
         [r"^e5d: counted runs 6 .*readable rows 30; withheld 0 ", r"^E5d\.c3_1cpu=PASS 0 of 30 rows withheld", PASS1]),
        ("D2_one_withheld", with_(late(0, "M2", 100)), None, True, REV, 0,
         [r"e5o-20261202T100100Z\.M2: .*WITHHELD", r"^e5d\.counted: e5c\.e5o: .*rows withheld 1 ",
          r"^E5d\.c3_1cpu=PASS 1 of 30 rows withheld", PASS1]),
        ("D3_two_withheld", with_(late(0, "M2", 100), late(3, "M5", 200)), None, True, REV, 0,
         [r"withheld 2 \(e5o-20261202T100100Z M2, e5o-20261202T100400Z M5\)",
          r"^E5d\.c3_1cpu=FAIL 2 rows withheld", FAIL1]),
        ("D4_five_runs", with_(n=5), None, True, REV, 0,
         [r"^E5d\.c3_1cpu=INCONCLUSIVE 5 e5o runs counted, 5 with inputs", OPEN1]),
        ("D5_five_runs_two_withheld", with_(late(1, "M1", 30), late(2, "M3", 40), n=5), None, True, REV, 0,
         [r"^E5d\.c3_1cpu=FAIL 2 rows withheld", FAIL1]),
        ("D6_one_run_before_rev", with_(start(5, [Q4C_START])), None, True, REV, 0,
         [r"^e5d: e5o-20261202T100600Z counted=no \(image=e5o, started 2026-12-01T02:09:19Z, not after",
          r"^e5d\.not_counted \(data\): e5c\.e5o: .*runs 1 ", r"^E5d\.c3_1cpu=INCONCLUSIVE 5 e5o runs counted", OPEN1]),
        ("D7_e5r_among_six", with_(add_run(e5r, ["2026-12-02T10:07:00Z"])), None, True, REV, 0,
         [r"^e5d: e5r-20261202T100700Z counted=no \(run\.txt's image= lines \['e5r'\]",
          r"^e5d\.not_counted \(data\): e5c\.e5r: .*runs 1 ", r"^E5d\.c3_1cpu=PASS 0 of 30", PASS1]),
        ("D8_run_given_twice", with_(), 2, True, REV, 0,
         [r"^e5d: e5o-20261202T100300Z given twice; judged once", r"^e5d: counted runs 6 ", r"^E5d\.c3_1cpu=PASS", PASS1]),
        ("D9_inputs_fail", with_(qline(4, smp2)), None, True, REV, 0,
         [r"^e5o-20261202T100500Z\.inputs=INCONCLUSIVE .*-smp values \['2'\]",
          r"^E5d\.c3_1cpu=INCONCLUSIVE 6 e5o runs counted, 5 with inputs", OPEN1]),
        ("D10_start_at_rev_time", with_(start(0, [AT_REV])), None, True, REV, 0,
         [r"^e5d: e5o-20261202T100100Z counted=no .*started 2026-12-01T18:41:37Z, not after",
          r"^E5d\.c3_1cpu=INCONCLUSIVE 5 e5o runs counted", OPEN1]),
        ("D11_no_start_line", with_(start(3, [])), None, True, REV, 0,
         [r"^e5d: e5o-20261202T100400Z counted=no \(run\.txt's start_utc= lines \[\], not one UTC time\)",
          r"^E5d\.c3_1cpu=INCONCLUSIVE 5 e5o runs counted", OPEN1]),
        ("D12_seven_counted", with_(add_run(seventh, ["2026-12-02T10:09:00Z"])), None, True, REV, 0,
         [r"^e5d: counted runs 7 ", r"^E5d\.c3_1cpu=INCONCLUSIVE 7 e5o runs counted, 7 with inputs", OPEN1]),
        ("D13_withheld_only_in_uncounted", with_(add_run(early, [Q4C_START])), None, True, REV, 0,
         [r"^e5d\.not_counted \(data\): e5c\.e5o: .*rows withheld 2 ", r"^e5d: counted runs 6 .*withheld 0 ",
          r"^E5d\.c3_1cpu=PASS 0 of 30", PASS1]),
        ("D14_not_committed_refused", with_(), None, False, REV, 2,
         [r"^e5d: rev=\S+ e5d_gate\.py sha256=\S+ at_rev=absent",
          r"^e5d=STOPPED readout_not_at_rev "]),
        ("D15_two_start_lines", with_(start(1, ["2026-12-02T10:02:00Z", "2026-12-02T10:02:30Z"])), None, True, REV, 0,
         [r"^e5d: e5o-20261202T100200Z counted=no \(run\.txt's start_utc= lines \[", OPEN1]),
    ]


MUTANTS = [
    ("m1_fail_at_3", "    if len(withheld) >= 2:\n", "    if len(withheld) >= 3:\n", ["D3_two_withheld"]),
    ("m2_no_start_check", "    if s <= ct:\n", "    if False:\n", ["D6_one_run_before_rev"]),
    ("m3_e5r_counted", "    if img != [COUNTED_IMAGE]:\n", "    if img not in ([COUNTED_IMAGE], ['e5r']):\n",
     ["D7_e5r_among_six"]),
    ("m4_no_complete_count", "    if len(counted) != C3_RUNS or len(ok) != C3_RUNS:\n",
     "    if len(counted) != C3_RUNS:\n", ["D9_inputs_fail"]),
    ("m5_at_least_six", "    if len(counted) != C3_RUNS or len(ok) != C3_RUNS:\n",
     "    if len(counted) < C3_RUNS or len(ok) < C3_RUNS:\n", ["D12_seven_counted"]),
    ("m6_start_at_rev_counts", "    if s <= ct:\n", "    if s < ct:\n", ["D10_start_at_rev_time"]),
]


def run_case(gate_path, root, case):
    name, runs, twice, trial, rev, want_rc, pats = case
    d, folders = make(root, name, runs, twice)
    rc, lines = gate(gate_path, d, folders, trial, rev)
    miss = [p for p in pats[:-1] if not any(re.search(p, l) for l in lines)]
    if not lines or not re.search(pats[-1], lines[-1]):
        miss.append("last line " + pats[-1])
    if trial and any("(TRIAL: not a record)" not in l for l in lines):
        miss.append("a line without the TRIAL mark")
    good = rc == want_rc and not miss
    return good, rc, miss, lines


def main(argv):
    if len(argv) != 2 or argv[0] not in ("trials", "mutants") or not argv[1].startswith("build/"):
        print("usage: readout_trials_d.py trials|mutants <new folder under build/>")
        return 2
    mode, root = argv
    if os.path.lexists(root):
        print("%s=STOPPED %s exists" % (mode, root))
        return 2
    os.makedirs(root)
    gsrc = open(GATE, "rb").read()
    print("%s: this file sha256=%s; gate %s sha256=%s; %s sha256=%s; REV %s (TRIAL: not a record)" % (
        mode, sha(open(os.path.realpath(__file__), "rb").read()), GATE, sha(gsrc), TC, sha(open(TC, "rb").read()),
        REV))
    allc = {c[0]: c for c in cases()}
    ok = []
    if mode == "trials":
        for name, c in allc.items():
            good, rc, miss, lines = run_case(GATE, root, c)
            ok.append(good)
            print("trial %s=%s rc=%d%s (TRIAL: not a record)" % (name, "PASS" if good else "FAIL", rc,
                                                                 "" if good else "; missing: %s" % miss))
            for l in lines:
                if re.search(r"^E5d\.c3_1cpu=|^D4\.9=|^e5d=STOPPED|counted=no|given twice|^e5d: counted runs", l):
                    print("  %s" % l[:240])
        v = "PASS" if ok and all(ok) else "FAIL"
        print("trials=%s (%d cases) (TRIAL: not a record)" % (v, len(ok)))
    else:
        mdir = os.path.join(root, "gates")
        os.makedirs(mdir)
        for mname, old, new, names in MUTANTS:
            src = gsrc.decode()
            if src.count(old) != 1:
                print("mutant %s=FAIL its search text occurs %d times, not once" % (mname, src.count(old)))
                ok.append(False)
                continue
            mp = os.path.join(mdir, "%s.py" % mname)
            with open(mp, "x") as f:
                f.write(src.replace(old, new))
            caught = []
            for n in names:
                good, rc, miss, lines = run_case(mp, os.path.join(root, mname), allc[n])
                caught.append(not good)
                last = lines[-2:] if lines else []
                print("mutant %s case %s: %s rc=%d; %s (TRIAL: not a record)" % (
                    mname, n, "case FAILS (caught)" if not good else "case passes (NOT caught)", rc,
                    " | ".join(l[:120] for l in last)))
            ok.append(any(caught))
            print("mutant %s=%s (TRIAL: not a record)" % (mname, "CAUGHT" if any(caught) else "NOT_CAUGHT"))
        v = "PASS" if ok and all(ok) else "FAIL"
        print("mutants=%s (%d mutants) (TRIAL: not a record)" % (v, len(ok)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

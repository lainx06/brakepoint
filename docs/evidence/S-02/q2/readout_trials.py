#!/usr/bin/env python3
"""throwaway, not product code (S-02 E2q, R186). TRIES of docs/evidence/S-02/scratch/e2q_readout.py on SYNTHETIC run
folders (docs/evidence/S-02/q2/trial_gen.py); nothing here is a record of a run, and every readout line says TRIAL.

The readout reads its own blob, host/serial_dump.py, host/evidence.py and the controllers' sources from git, so the
try runs it in a scratch clone (`git clone --shared` of this repository at HEAD, under build/s02/q2/rt/, made again
each time) into which the working tree's e2_hang.c, e2_crash.c, e2q_readout.py and trial_gen.py are copied and
committed (a TRIAL ONLY commit in the scratch clone; this repository is not changed). Then trial_gen.py makes the
cases there, and the readout runs once per case (`--trial --rev HEAD`), plus once on the pass case with only the hang
run. For each case the expected outcome, fixed below before the first try of this file: E2.q's value, the rows that are
not PASS with their verdicts, and the reason's first word for those rows (A1-A5, D, B1, B2, UNREADABLE, or the run
reason). Prints each case's lines and `as expected` or `NOT as expected`, then readout-trials=PASS only if every case
is as expected. stdlib only; no QEMU, no network, no AI; git runs by its absolute path with an environment built for it.
Usage (repository root): python3 -I -B docs/evidence/S-02/q2/readout_trials.py [--mutant a1trace|dhang]
--mutant: the copy of e2q_readout.py committed in the scratch clone gets one change (MUTANTS: its search text must
occur exactly once), to show that this runner sees a readout that misses a check: a1trace drops A1's TRACE-ticks
check, dhang drops the e2-hang ACCEPT-count design check. A mutant run must end readout-trials=FAIL, with
a1_trace_tick_missing (a1trace) or d_hang_99_accepts (dhang) NOT as expected.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys

ROOT = os.getcwd()
RT = os.path.join(ROOT, "build", "s02", "q2", "rt")
FILES = ["docs/evidence/S-02/scratch/e2_hang.c", "docs/evidence/S-02/scratch/e2_crash.c",
         "docs/evidence/S-02/scratch/e2q_readout.py", "docs/evidence/S-02/q2/trial_gen.py"]
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
       "HOME": RT}
RUN_REASON = "the run is not tied to the committed code or did not complete"
H = ["e2-hang.M%d" % i for i in range(1, 6)]
C = ["e2-crash.M%d" % i for i in range(1, 6)]
# case: (E2.q, {row: (verdict, reason prefix)})
EXPECTED = {
    "pass": ("PASS", {}),
    "a1_trace_tick_missing": ("FAIL", {"e2-hang.M1": ("FAIL", "A1")}),
    "a1_summary_incomplete": ("FAIL", {"e2-hang.M2": ("FAIL", "A1")}),
    "a2_record_after_end": ("FAIL", {"e2-crash.M2": ("FAIL", "A2")}),
    "a3_hard_timeout": ("FAIL", {"e2-hang.M4": ("FAIL", "A3")}),
    "a4_group_not_gone": ("FAIL", {"e2-hang.M5": ("FAIL", "A4")}),
    "a5_no_spawn_tick": ("FAIL", {"e2-crash.M1": ("FAIL", "A5")}),
    "d_hang_99_accepts": ("INCONCLUSIVE", {"e2-hang.M2": ("INCONCLUSIVE", "D")}),
    "d_crash_no_close": ("INCONCLUSIVE", {"e2-crash.M5": ("INCONCLUSIVE", "D")}),
    "b1_hang_fault_not_sent": ("FAIL", {"e2-hang.M3": ("FAIL", "B1")}),
    "b1_crash_no_fault_line": ("FAIL", {"e2-crash.M4": ("FAIL", "B1")}),
    "b2_hang_no_expiry": ("FAIL", {"e2-hang.M1": ("FAIL", "B2")}),
    "inputs_crash_dump_differs": ("INCONCLUSIVE", {r: ("INCONCLUSIVE", RUN_REASON) for r in C}),
    "complete_two_done_lines": ("INCONCLUSIVE", {r: ("INCONCLUSIVE", RUN_REASON) for r in H}),
    "unreadable_section_not_ended": ("INCONCLUSIVE", {"e2-crash.M5": ("INCONCLUSIVE", "UNREADABLE")}),
    "inputs_serial_not_run_txt": ("INCONCLUSIVE", {r: ("INCONCLUSIVE", RUN_REASON) for r in H}),
    "pass_without_the_crash_run": ("INCONCLUSIVE", {}),
}
MUTANTS = {"a1trace": ("    if ticks != list(range(n_total + 1)):\n", "    if False:\n"),
           "dhang": ("        if f[\"accepts\"] != HANG_ACCEPTS:\n", "        if False:\n")}
ROW_RE = re.compile(r"^E2\.q\.(e2-(?:hang|crash)\.M\d)=(PASS|FAIL|INCONCLUSIVE) (.*) \(TRIAL: not a record\)$")


def run(argv, cwd):
    p = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, env=ENV, timeout=600)
    return p.returncode, p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")


def scrub(s):
    home = os.path.expanduser("~").rstrip("/")
    return s.replace(RT, "<rt>").replace(ROOT, "<repo>").replace(home, "~") if home.startswith("/") else s


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    if not os.path.isfile(os.path.join(ROOT, "docs/evidence/S-02/q2/readout_trials.py")):
        print("readout-trials: run me from the repository root")
        return 1
    print("readout-trials: script sha256=%s" % sha(os.path.join(ROOT, "docs/evidence/S-02/q2/readout_trials.py")))
    mutant = None
    if sys.argv[1:] and (len(sys.argv) != 3 or sys.argv[1] != "--mutant" or sys.argv[2] not in MUTANTS):
        print("readout-trials: usage: readout_trials.py [--mutant %s]" % "|".join(sorted(MUTANTS)))
        return 2
    if sys.argv[1:]:
        mutant = sys.argv[2]
        print("readout-trials: MUTANT %s: %r -> %r in the scratch clone's copy of e2q_readout.py" % (
            mutant, MUTANTS[mutant][0].strip(), MUTANTS[mutant][1].strip()))
    if os.path.lexists(RT):
        shutil.rmtree(RT)
    os.makedirs(RT)
    repo = os.path.join(RT, "repo")
    rc, out = run(["/usr/bin/git", "clone", "-q", "--shared", ROOT, repo], ROOT)
    if rc != 0:
        print("readout-trials: clone failed: %s" % scrub(out))
        return 1
    for f in FILES:
        os.makedirs(os.path.dirname(os.path.join(repo, f)), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, f), os.path.join(repo, f))
        print("readout-trials: %s sha256=%s (the working tree's, copied into the scratch clone)" % (
            f, sha(os.path.join(ROOT, f))))
        if mutant and f.endswith("e2q_readout.py"):
            old, new = MUTANTS[mutant]
            with open(os.path.join(repo, f)) as fh:
                text = fh.read()
            if text.count(old) != 1:
                print("readout-trials: MUTANT %s: its search text occurs %d times, not once" % (mutant,
                                                                                              text.count(old)))
                return 1
            with open(os.path.join(repo, f), "w") as fh:
                fh.write(text.replace(old, new))
            print("readout-trials: MUTANT copy sha256=%s" % sha(os.path.join(repo, f)))
    rc1, _ = run(["/usr/bin/git", "add", "--"] + FILES, repo)
    rc2, out = run(["/usr/bin/git", "-c", "user.name=trial", "-c", "user.email=trial@invalid", "commit", "-q", "-m",
                    "TRIAL ONLY (scratch clone): E2q files"], repo)
    rc3, head = run(["/usr/bin/git", "rev-parse", "HEAD"], repo)
    _, base = run(["/usr/bin/git", "rev-parse", "HEAD~1"], repo)
    if rc1 or rc2 or rc3:
        print("readout-trials: the scratch clone's commit failed: %s" % scrub(out))
        return 1
    head = head.strip()
    print("readout-trials: scratch clone at %s (this repository's HEAD %s plus the four files)" % (head[:12],
                                                                                                  base.strip()[:12]))
    cases = os.path.join(RT, "cases")
    rc, out = run([sys.executable, "-I", "-B", "docs/evidence/S-02/q2/trial_gen.py", "--out", cases, "--commit", head,
                   "--src-hang", sha(os.path.join(repo, FILES[0])), "--src-crash", sha(os.path.join(repo, FILES[1]))],
                  repo)
    print("readout-trials: trial_gen rc=%d: %s" % (rc, scrub(out.strip().split("\n")[-1])))
    if rc != 0:
        return 1
    made = sorted(os.listdir(cases))
    if sorted(made + ["pass_without_the_crash_run"]) != sorted(EXPECTED):
        print("readout-trials: the generated cases are not the expected table's: %s" % made)
        return 1
    all_ok = True
    for case in sorted(EXPECTED):
        folder = "pass" if case == "pass_without_the_crash_run" else case
        runs = ["--run", os.path.join(cases, folder, "runs", "e2-hang-T")]
        if case != "pass_without_the_crash_run":
            runs += ["--run", os.path.join(cases, folder, "runs", "e2-crash-T")]
        argv = [sys.executable, "-I", "-B", "docs/evidence/S-02/scratch/e2q_readout.py", "--trial", "--rev", "HEAD",
                "--records", os.path.join(cases, folder, "records")] + runs
        rc, out = run(argv, repo)
        lines = out.split("\n")
        rows = {}
        for l in lines:
            m = ROW_RE.match(l)
            if m:
                rows[m.group(1)] = (m.group(2), m.group(3))
        q = [l for l in lines if l.startswith("E2.q=")]
        e2 = [l for l in lines if l.startswith("E2=")]
        want_q, want_rows = EXPECTED[case]
        got_bad = {r: v for r, v in rows.items() if v[0] != "PASS"}
        ok = (rc == 0 and len(q) == 1 and q[0] == "E2.q=%s (TRIAL: not a record)" % want_q and len(e2) == 1 and
              e2[0].startswith("E2=FAIL (E2.h=FAIL,") and sorted(got_bad) == sorted(want_rows) and
              all(got_bad[r][0] == want_rows[r][0] and got_bad[r][1].startswith(want_rows[r][1]) for r in want_rows)
              and len(rows) == (5 if case == "pass_without_the_crash_run" else 10))
        all_ok = all_ok and ok
        print()
        print("== case %s: %s" % (case, "as expected" if ok else "NOT as expected"))
        print("   $ python3 -I -B docs/evidence/S-02/scratch/e2q_readout.py --trial --rev HEAD --records "
              "<rt>/cases/%s/records %s" % (folder, " ".join(scrub(x) for x in runs)))
        print("   rc=%d; rows read %d; expected: E2.q=%s, not PASS: %s" % (rc, len(rows), want_q, ", ".join(
            "%s=%s (%s)" % (r, v[0], v[1][:30]) for r, v in sorted(want_rows.items())) or "none"))
        for l in lines:
            if (l.startswith(("E2.q=", "E2=")) or "inputs=INCONCLUSIVE" in l or
                    (ROW_RE.match(l) and ROW_RE.match(l).group(2) != "PASS") or l.startswith("Traceback")):
                print("   | " + scrub(l)[:300])
    print()
    print("readout-trials=%s (%d cases)" % ("PASS" if all_ok else "FAIL", len(EXPECTED)))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

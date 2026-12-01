#!/usr/bin/env python3
"""throwaway, not product code (SP-02 scope 1, stop 1: E5d, the one-CPU measurement; R323's D4.9 rule "Measure 1 CPU,
then decide"; docs/evidence/SP-02/plan.md section 2.3, accepted by NEXT 59 with Q-P2 and Q-P3 as recommended).

Reads the run folders of docs/evidence/SP-02/e5d/block-e5d.sh (six e5o boots of stop Q4c's image through
docs/evidence/S-02/q4c/e5-run-q4c.sh: serial.log and run.txt) and the build record
~/s02-scratch/q4c/records/build-q4c.txt (with the clone's deploy manifest beside it). It loads
docs/evidence/S-02/scratch/e5c_gate.py by path (which loads docs/evidence/S-02/scratch/e5_gate.py) and uses, unchanged:
the driver and its reproduction of T-04d's committed matrix-logblock verdicts (R212), judge_run per run (inputs,
complete, measure 2, late over 5,000,000 ns, D4.3 (a)'s spans and "withheld", as E5 (a) and stop Q4c read them), and
config_lines (data per configuration). No QEMU, no network, no AI; stdlib only; git through e5_gate.py's helper (its
absolute path, an environment built for it, read commands only). It writes only under --work, a folder that must not
exist (a fixed path under build/, never TMPDIR).

Usage (repository root):
  python3 -I -B docs/evidence/SP-02/e5d/e5d_gate.py --rev <stop 1's commit> --work build/sp02/e5d/<new> \
      --run <run folder> ... [--build <record>] [--trial]
  --rev is the commit that holds this file and its rule: the last commit at or before it that changed this file must
  be --rev itself. Without --trial it gives no line but its refusal unless that holds, this file, e5c_gate.py and
  e5_gate.py are their blobs at --rev, and e5c_gate.py and e5_gate.py are also their blobs at dfc5464 and 0c8112a (the
  readings stop Q4c and E5 (a) used).
  --trial: for the builder's tries on synthetic folders only: those checks are skipped and every line says TRIAL.

Readings, fixed before any run (plan.md section 2.3):
- Which runs count: a run counts only if its run.txt has exactly one image= line, image=e5o, and exactly one
  start_utc= line holding a UTC time (YYYY-MM-DDTHH:MM:SSZ, as e5-run-q4c.sh writes it) later than the --rev commit's
  committer time. Every other run is named, judged as data, and not counted, so stop Q4c's two e5o runs (seen before
  this rule) never count (Q-P2). A run given twice is judged once.
- E5d.c3_1cpu: E5 (a)'s c3 reading (e5_gate.py's docstring and main) word for word, with the counted e5o runs for its
  tracing-off e5u runs: FAIL if 2 or more readable rows of the counted runs are withheld (no further run can undo it,
  even with a run missing, R314 Q-Q4a-3); else INCONCLUSIVE unless exactly 6 runs are counted, each with inputs and
  complete met and all 5 rows readable (30 rows); else PASS (0 or 1 of 30 withheld). A driver that does not reproduce
  T-04d's verdicts, or a missing build record, gives INCONCLUSIVE.
- R323's rule, fixed before the data, is the last line: PASS gives D4.9=one-CPU (D4.9 is amended so the lab's normal
  runs use one CPU; the lab change goes to T-07, which also says how F7's hog runs keep their meaning); FAIL gives
  D4.9=two-CPU (D4.9 keeps two CPUs and states the measured withholding rate, with withheld rows reported
  INCONCLUSIVE); INCONCLUSIVE gives D4.9=open (R323 covers no such case: a stop to the lead and no D4.9 text; a rerun
  is its own stop, chosen on the runs' health, never their verdicts; Q-P3). The 5 ms limit is not changed in any
  branch.
- Data, no verdict: config_lines over the counted runs, and over the runs not counted.
"""

import argparse
import calendar
import importlib.util
import os
import re
import sys
import time

SELF_PATH = "docs/evidence/SP-02/e5d/e5d_gate.py"
E5C_PATH = "docs/evidence/S-02/scratch/e5c_gate.py"
E5_PATH = "docs/evidence/S-02/scratch/e5_gate.py"
OLDER = {E5C_PATH: "dfc5464", E5_PATH: "0c8112a"}
COUNTED_IMAGE = "e5o"
C3_RUNS = 6
UTC_RE = r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$"
D49 = {
    "PASS": "D4.9=one-CPU (R323's rule, fixed before the run: at most 1 of the 30 rows withheld, so D4.9 is amended so "
            "the lab's normal runs use one CPU; the lab change goes to T-07, which also says how F7's hog runs keep "
            "their meaning; the 5 ms limit is not changed)",
    "FAIL": "D4.9=two-CPU (R323's rule, fixed before the run: more than 1 row withheld, so D4.9 keeps two CPUs and "
            "states the measured withholding rate, with withheld rows reported INCONCLUSIVE; the 5 ms limit is not "
            "changed)",
    "INCONCLUSIVE": "D4.9=open (R323's rule covers no INCONCLUSIVE E5d: a stop to the lead and no D4.9 text; a rerun "
                    "is its own stop, chosen on the runs' health, never their verdicts (Q-P3); the 5 ms limit is not "
                    "changed)",
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def counts(g, folder, ct):
    """(counted, why) for one run folder, by its run.txt and the --rev commit's committer time ct (epoch seconds)."""
    t = g.read(os.path.join(folder, "run.txt"))
    if not t:
        return False, "run.txt is missing or empty"
    lines = t.decode("utf-8", "replace").split("\n")
    img = [l[len("image="):] for l in lines if l.startswith("image=")]
    st = [l[len("start_utc="):] for l in lines if l.startswith("start_utc=")]
    if img != [COUNTED_IMAGE]:
        return False, "run.txt's image= lines %s, not one image=%s" % (img, COUNTED_IMAGE)
    if len(st) != 1 or not re.match(UTC_RE, st[0]):
        return False, "run.txt's start_utc= lines %s, not one UTC time" % st
    s = calendar.timegm(time.strptime(st[0], "%Y-%m-%dT%H:%M:%SZ"))
    if s <= ct:
        return False, "image=%s, started %s, not after the --rev commit's time" % (COUNTED_IMAGE, st[0])
    return True, "image=%s, started %s, after the --rev commit's time" % (COUNTED_IMAGE, st[0])


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--build", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "q4c", "records",
                                                     "build-q4c.txt"))
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args(argv)
    mark = " (TRIAL: not a record)" if a.trial else ""

    def out(s):
        print(s + mark)

    def finish(c3, why):
        out("E5d.c3_1cpu=%s %s" % (c3, why))
        out(D49[c3])
        return 0

    if not (os.path.isfile(E5C_PATH) and os.path.isfile(E5_PATH) and os.path.isfile(SELF_PATH)):
        print("e5d=STOPPED not_at_repository_root (run me from the repository root)%s" % mark)
        return 2
    c = load(os.path.abspath(E5C_PATH), "e5c_gate")
    g = c.g
    rc, o = g.git("rev-parse", "--verify", a.rev + "^{commit}")
    rev = o.decode().strip() if rc == 0 else None
    states = []
    for path, local in ((SELF_PATH, os.path.realpath(__file__)), (E5C_PATH, os.path.abspath(E5C_PATH)),
                        (E5_PATH, os.path.abspath(E5_PATH))):
        me = g.read(local)
        line = "e5d: rev=%s %s sha256=%s" % (rev, os.path.basename(path), g.sha(me))
        for r in [rev] + ([OLDER[path]] if path in OLDER else []):
            at = None
            if r is not None:
                rc, at = g.git("cat-file", "blob", "%s:%s" % (r, path))
                at = at if rc == 0 else None
            st = "absent" if at is None else "same" if at == me else "differs"
            states.append(st)
            line += " at_%s=%s" % ("rev" if r == rev else r, st)
        out(line)
    last = None
    if rev is not None:
        rc, o = g.git("log", "-1", "--format=%H", rev, "--", SELF_PATH)
        last = o.decode().strip() if rc == 0 and o.strip() else None
    out("e5d: the last commit at or before --rev that changed %s: %s (%s)" % (
        SELF_PATH, last, "--rev itself" if last is not None and last == rev else "not --rev"))
    if not a.trial and (states != ["same"] * 5 or last is None or last != rev):
        print("e5d=STOPPED readout_not_at_rev (this file, e5c_gate.py or e5_gate.py is not its blob at --rev or at its "
              "older commit, or --rev is not the commit that last changed this file)")
        return 2
    if rev is None:
        print("e5d=STOPPED no_rev%s" % mark)
        return 2
    if os.path.lexists(a.work):
        print("e5d=STOPPED work_exists (%s exists; give a new folder)%s" % (a.work, mark))
        return 2
    rc, o = g.git("show", "-s", "--format=%ct %cI", rev)
    parts = o.decode().split() if rc == 0 else []
    if len(parts) != 2 or not parts[0].isdigit():
        print("e5d=STOPPED no_commit_time%s" % mark)
        return 2
    ct = int(parts[0])
    out("e5d: --rev committer time %s (%s UTC): only %s runs started after it count" % (
        parts[1], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ct)), COUNTED_IMAGE))
    os.makedirs(a.work)
    check, tar_sha = g.load_checker(a.work)
    out("e5d: %s archive sha256=%s; evidence_in.run_gate replaced by one that returns no problems (R212)" % (
        g.TAG, tar_sha))
    if g.REPRO_RUN != c.REPRO_RUN or not g.reproduce(check, a.work, rev, out):
        return finish("INCONCLUSIVE", "driver_not_reproduced (T-04d's committed matrix-logblock verdicts)")
    build = g.read(a.build)
    if not build:
        out("e5d: the build record is missing or empty")
        return finish("INCONCLUSIVE", "no_build_record")
    btext = build.decode("utf-8", "replace")
    bfiles = g.record_files(btext)
    man = g.read(os.path.join(os.path.dirname(a.build), "clone-deploy-manifest.txt"))
    cm = bfiles.get("clone_manifest")
    manifest = man if man is not None and cm is not None and g.sha(man) == cm[1] and len(man) == cm[2] else None
    runs = {}
    counted = []
    for folder in a.run:
        name = os.path.basename(os.path.normpath(folder))
        if name in runs:
            out("e5d: %s given twice; judged once" % name)
            continue
        cnt, why = counts(g, folder, ct)
        runs[name] = c.judge_run(check, folder, build, btext, bfiles, manifest, a.work, out)
        out("e5d: %s counted=%s (%s)" % (name, "yes" if cnt else "no", why))
        if cnt:
            counted.append(name)
    rest = {n: v for n, v in runs.items() if n not in counted}
    c.config_lines(COUNTED_IMAGE, {n: runs[n] for n in counted}, lambda s: out("e5d.counted: " + s))
    for img in c.IMAGES:
        if any(v[0] == img for v in rest.values()):
            c.config_lines(img, rest, lambda s: out("e5d.not_counted (data): " + s))
    if any(v[0] not in c.IMAGES for v in rest.values()):
        out("e5d.not_counted (data): %s: no image e5c_gate.py reads" % " ".join(
            n for n, v in rest.items() if v[0] not in c.IMAGES))
    rows = [(n, r, f) for n in counted for r, f in sorted(runs[n][1].items())]
    withheld = [(n, r) for n, r, f in rows if f["withheld"]]
    ok = [n for n in counted if runs[n][2] and len(runs[n][1]) == len(g.ROWS)]
    out("e5d: counted runs %d (%s); with inputs and complete met and all 5 rows readable %d; readable rows %d; "
        "withheld %d%s" % (len(counted), " ".join(counted) or "none", len(ok), len(rows), len(withheld),
                           "" if not withheld else " (%s)" % ", ".join("%s %s" % x for x in withheld)))
    if len(withheld) >= 2:
        return finish("FAIL", "%d rows withheld (at most 1 in 30)" % len(withheld))
    if len(counted) != C3_RUNS or len(ok) != C3_RUNS:
        return finish("INCONCLUSIVE", "%d e5o runs counted, %d with inputs and complete met and all 5 rows readable "
                                      "(6 needed)" % (len(counted), len(ok)))
    return finish("PASS", "%d of %d rows withheld (at most 1 in 30)" % (len(withheld), len(rows)))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186; docs/evidence/S-02/plan.md section 3, "E5", and section 4 item 5 (c);
D4.9 (a) as ruled by R255: "2 one-CPU normal and 2 shift-2 recordings (for D4.5's data)").

E5 at stop Q4c: the one-CPU runs. Reads the run folders of block-q4c.sh (serial.log and run.txt, written by
docs/evidence/S-02/q4c/e5-run-q4c.sh) and the build record (~/s02-scratch/q4c/records/build-q4c.txt, with the clone's
deploy manifest beside it, written by docs/evidence/S-02/q4c/build-q4c.sh). It uses docs/evidence/S-02/scratch/e5_gate.py
(stop Q4a's readout, beside this file) for the driver, the dump split, the sections, measure 2, the spans and the row
facts, unchanged. No QEMU, no network, no AI; stdlib only; git by its absolute path with an environment built for it,
read commands only. It writes only under --work, a folder that must not exist (a fixed path under build/, never
TMPDIR).

Usage (repository root):
  python3 -I -B docs/evidence/S-02/scratch/e5c_gate.py --rev <commit> --work build/s02/e5c/<new> \
      --run <run folder> ... [--build <record>] [--trial]
  --trial: for the builder's tries on synthetic folders only: the rev check is skipped and every line says TRIAL.
Without --trial it gives no line but its refusal unless this file and e5_gate.py are their blobs at --rev.

One image (build-q4c.sh's e5c: the lab's matrix image at the record's commit with tracing off, ktrace-rows `none`,
as E5 (a)'s e5u), booted in two configurations (e5-run-q4c.sh):
  e5o: one-CPU normal: the matrix run's QEMU line with `-smp 1` in place of `-smp 2`, nothing else
  e5r: one-CPU shift-2 recording: S-01's committed Rn2b line (docs/evidence/S-01/part1c/Rn2b/command.txt), only its
       paths changed (`-smp 1 ... -icount shift=2,rr=record,rrfile=<run>/replay.bin`, blkreplay drives)

Readings, fixed before any run:
- driver, judged form, measure 2, late (over 5,000,000 ns), spans and withheld: e5_gate.py's, unchanged (R314's
  answers). The driver must reproduce T-04d's committed matrix-logblock verdicts first, else nothing else is read.
  Each run is judged with the clone's deploy manifest, which the scratch image differs from only in stage/ktrace-rows.
- inputs (each run): run.txt's serial_sha256 and serial_bytes are serial.log's; run.txt names the build record's
  SHA-256; the record ends with build_q4c=OK, has one trial=SAME line and one e5c_ktrace_rows=none line; the booted
  e5c_ifs, e5c_vmdk and e5c_disk are the record's; the clone's manifest beside the record is the record's
  clone_manifest; the guest's od dumps are exactly the record's four staged bin/ files (lab_test, reference, runner,
  simd), byte for byte; and run.txt's one qemu_line= is the configuration its image= names: `-smp 1` in both; for e5o
  no -icount; for e5r one `-icount` whose value starts `shift=2,rr=record,rrfile=`. Else the run is INCONCLUSIVE.
- complete (each run): one DONE; lab_test's section ended with one TEST line per row and one TESTS line; each simd.M<n>
  section ended; `KTRACE-ROWS none`, no KTRACE row line, no kernel-trace dump. Else INCONCLUSIVE.
- Outputs (data, D4.9 (a)'s list, per configuration): runs, complete runs, readable rows, largest lateness, p99, rows
  with a cycle over 5 ms, rows withheld, simd's STALL lines (D4.5: "whose one-CPU sets report the stall rate"), and
  per row the largest lateness; for e5r, each run's replay.bin size as run.txt records it.
- No verdict is given: D4.9 (a)'s three pass conditions cover the two-CPU runs only, and E5 is FAIL since stop Q4a
  (c3; R319). The last line says so.
"""

import argparse
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SELF_PATH = "docs/evidence/S-02/scratch/e5c_gate.py"
GATE_PATH = "docs/evidence/S-02/scratch/e5_gate.py"
REPRO_RUN = "docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z"
IMAGES = {"e5o": "one-CPU normal, tracing off", "e5r": "one-CPU shift-2 recording, tracing off"}
STAGED = {"lab_test", "reference", "runner", "simd"}
ICOUNT_HEAD = "shift=2,rr=record,rrfile="


def load_gate():
    spec = importlib.util.spec_from_file_location("e5_gate", os.path.join(HERE, "e5_gate.py"))
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


g = load_gate()


def qemu_words(line):
    """The words of run.txt's qemu_line value, with printf %q's backslash before a comma removed."""
    return [w.replace("\\,", ",") for w in line.split()]


def config_problems(img, qline):
    """Why run.txt's QEMU line is not the configuration img names (empty list: it is)."""
    w = qemu_words(qline)
    why = []
    smp = [w[i + 1] for i, x in enumerate(w[:-1]) if x == "-smp"]
    if smp != ["1"]:
        why.append("-smp values %s, not one 1" % smp)
    ic = [w[i + 1] for i, x in enumerate(w[:-1]) if x == "-icount"]
    if img == "e5o" and (ic or "-icount" in w):
        why.append("an -icount in a one-CPU normal run")
    if img == "e5r" and (len(ic) != 1 or not ic[0].startswith(ICOUNT_HEAD)):
        why.append("-icount values %s, not one starting %s" % (ic, ICOUNT_HEAD))
    return why


def judge_run(check, folder, build, btext, bfiles, manifest, work, out):
    """One run: (image, {row: facts}, ok, stalls); prints its lines."""
    name = os.path.basename(os.path.normpath(folder))
    serial = g.read(os.path.join(folder, "serial.log"))
    runtxt = g.read(os.path.join(folder, "run.txt"))
    if not serial or not runtxt:
        out("%s.inputs=INCONCLUSIVE serial.log or run.txt is missing or empty" % name)
        return None, {}, False, 0
    rtext = runtxt.decode("utf-8", "replace")
    rlines = rtext.split("\n")
    rk = dict(l.split("=", 1) for l in rlines if re.match(r"^\w+=", l))
    rfiles = g.record_files(rtext)
    img = rk.get("image")
    if img not in IMAGES:
        out("%s.inputs=INCONCLUSIVE run.txt names no image of %s (%s)" % (name, " ".join(IMAGES), img))
        return None, {}, False, 0
    problems = []
    if rk.get("serial_sha256") != g.sha(serial) or rk.get("serial_bytes") != str(len(serial)):
        problems.append("serial.log is not the file run.txt records")
    if rk.get("build_record_sha256") != g.sha(build):
        problems.append("the build record is not the one run.txt names")
    blines = btext.split("\n")
    if blines and blines[-1] == "":
        blines.pop()
    if not blines or blines[-1] != "build_q4c=OK" or blines.count("trial=SAME") != 1:
        problems.append("the build record does not end with build_q4c=OK or has no single trial=SAME line")
    if [l for l in blines if l.startswith("e5c_ktrace_rows=")] != ["e5c_ktrace_rows=none"]:
        problems.append("the record's e5c_ktrace_rows is not one line saying none")
    for role in ("ifs", "vmdk", "disk"):
        k = "e5c_%s" % role
        if k not in bfiles or k not in rfiles or bfiles[k][1:] != rfiles[k][1:]:
            problems.append("the booted %s is not the build record's" % k)
    if manifest is None:
        problems.append("the clone's deploy manifest beside the record is missing or not the record's clone_manifest")
    ql = [l[len("qemu_line="):] for l in rlines if l.startswith("qemu_line=")]
    if len(ql) != 1:
        problems.append("run.txt has %d qemu_line= lines, not one" % len(ql))
    else:
        problems += ["the QEMU line is not %s's configuration: %s" % (img, w) for w in config_problems(img, ql[0])]
    keep, dumps, kdumps, sproblems = g.split_serial(serial.decode("latin-1"))
    staged = {}
    for role, v in bfiles.items():
        m = re.match(r"^e5c_staged_bin_(\S+)$", role)
        if m:
            staged[m.group(1)] = v
    if set(staged) != STAGED or set(dumps) != set(staged):
        problems.append("the guest's dumps %s are not the record's four staged files %s" % (sorted(dumps),
                                                                                           sorted(staged)))
    for n in sorted(set(dumps) & set(staged)):
        size, data = dumps[n]
        if data is None or len(data) != size or g.sha(data) != staged[n][1] or len(data) != staged[n][2]:
            problems.append("the guest's %s is not the record's staged file" % n)
    out("%s: image=%s (%s) serial.log sha256=%s bytes=%d; build record sha256=%s" % (
        name, img, IMAGES[img], g.sha(serial), len(serial), g.sha(build)))
    if img == "e5r":
        out("%s: data: replay.bin %s" % (name, " ".join("%s=%s" % (k, rk[k]) for k in sorted(rk)
                                                        if k.startswith("replay_bin")) or "not recorded"))
    if problems:
        out("%s.inputs=INCONCLUSIVE %s" % (name, "; ".join(problems)))
        return img, {}, False, 0
    out("%s.inputs=PASS serial.log, image, QEMU configuration and every dumped file are the records' (%d dumps: %s)"
        % (name, len(dumps), " ".join(sorted(dumps))))
    secs, ended, done = g.sections(keep)
    lab = secs.get("lab_test", [])
    why = list(sproblems)
    if done != 1:
        why.append("DONE lines %d" % done)
    if "lab_test" not in ended:
        why.append("lab_test's section did not end")
    for r in g.ROWS:
        if len([l for l in lab if l.startswith("TEST %s " % r)]) != 1:
            why.append("not one TEST %s line" % r)
        if "simd.%s" % r not in ended:
            why.append("simd.%s did not end" % r)
    if len([l for l in lab if l.startswith("TESTS ")]) != 1:
        why.append("not one TESTS line")
    kr = [l for l in lab if l.startswith("KTRACE-ROWS")]
    if kr != ["KTRACE-ROWS none"]:
        why.append("KTRACE-ROWS lines %s" % kr)
    krow = [l for l in lab if l.startswith("KTRACE row=")]
    if krow or kdumps:
        why.append("%d KTRACE row line(s) and kernel-trace dumps %s in a tracing-off run" % (len(krow), sorted(kdumps)))
    stalls = sum(1 for r in g.ROWS for l in secs.get("simd.%s" % r, []) if l.startswith("STALL "))
    if why:
        out("%s.complete=INCONCLUSIVE the run is not the design's or did not complete: %s" % (name, "; ".join(why)))
        return img, {}, False, stalls
    out("%s.complete=PASS one DONE; lab_test and simd.M1-M5 ended; %s; %s; simd STALL lines %d" % (
        name, kr[0], [l for l in lab if l.startswith("TESTS ")][0], stalls))
    jd = os.path.join(work, "judge", name)
    os.makedirs(jd)
    with open(os.path.join(jd, "serial.log"), "xb") as f:
        f.write("\n".join(keep).encode("latin-1"))
    with open(os.path.join(jd, "deploy-manifest.txt"), "xb") as f:
        f.write(manifest)
    q = rk.get("qemu", "")
    qv = re.search(r" version=(.*)$", q)
    with open(os.path.join(jd, "env.txt"), "x") as f:
        f.write("qemu_version=%s\naccelerator=%s\nhost_kernel=%s\n" % (
            qv.group(1) if qv else "not recorded", rk.get("accel", "not recorded"), rk.get("host_os", "not recorded")))
    run = check.judge_run(jd, g.ROWS)
    rows = {}
    for entry in run["rows"]:
        r = entry["row"]
        try:
            rows[r] = g.judge_row(entry, secs["simd.%s" % r])
        except g.Unreadable as e:
            out("%s.%s=UNREADABLE %s" % (name, r, e))
            continue
        f = rows[r]
        out("%s.%s: cells %s (%s); lateness max %s at cycle %d, p99 %s, cycles over 5 ms %d%s; spans %s; %s" % (
            name, r, " ".join("%s=%s" % (k, f["cells"].get(k)) for k in g.RULES), g.LABEL, g.ms(f["max"]),
            f["max_k"], g.ms(f["p99"]), len(f["over"]),
            "" if not f["over"] else " (%s)" % " ".join("%d" % k for k in f["over"][:20]),
            " ".join("%s=1..%d" % (k, b) for k, (a, b) in sorted(f["spans"].items())),
            "WITHHELD (%s)" % ", ".join("%s: cycle %d" % x for x in sorted(f["withheld"].items()))
            if f["withheld"] else "not withheld"))
    if run["errors"]:
        out("%s: data: the checker failed on %d rule(s) or row(s)" % (name, run["errors"]))
    return img, rows, True, stalls


def config_lines(img, runs, out):
    names = [n for n, v in runs.items() if v[0] == img]
    done = [n for n in names if runs[n][2] and len(runs[n][1]) == len(g.ROWS)]
    rows = [(n, r, f) for n in names for r, f in sorted(runs[n][1].items())]
    vals = [v for _, _, f in rows for v in f["late"].values()]
    stalls = sum(runs[n][3] for n in names if runs[n][2])
    out("e5c.%s: %s: runs %d (%s), complete %d, readable rows %d%s" % (
        img, IMAGES[img], len(names), " ".join(names) or "none", len(done), len(rows),
        "" if not vals else "; largest lateness %s; p99 %s; rows with a cycle over 5 ms %d; rows withheld %d%s; simd "
        "STALL lines %d" % (
            g.ms(max(vals)), g.ms(g.pct(vals, 0.99)), sum(1 for _, _, f in rows if f["over"]),
            sum(1 for _, _, f in rows if f["withheld"]),
            "".join(" (%s %s)" % (n, r) for n, r, f in rows if f["withheld"]), stalls)))
    for r in g.ROWS:
        fs = [f for _, rr, f in rows if rr == r]
        if fs:
            out("e5c.%s.%s: runs %d; largest lateness %s; median of the runs' p99 %s" % (
                img, r, len(fs), g.ms(max(f["max"] for f in fs)), g.ms(g.median([f["p99"] for f in fs]))))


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

    rc, o = g.git("rev-parse", "--verify", a.rev + "^{commit}")
    rev = o.decode().strip() if rc == 0 else None
    states = []
    for path, local in ((SELF_PATH, os.path.realpath(__file__)), (GATE_PATH, os.path.join(HERE, "e5_gate.py"))):
        me = g.read(local)
        at = None
        if rev is not None:
            rc, at = g.git("cat-file", "blob", "%s:%s" % (rev, path))
            at = at if rc == 0 else None
        st = "absent" if at is None else "same" if at == me else "differs"
        states.append(st)
        out("e5c: rev=%s %s sha256=%s at_rev=%s" % (rev, os.path.basename(path), g.sha(me), st))
    if not a.trial and states != ["same", "same"]:
        print("e5c=STOPPED readout_not_at_rev (this file or e5_gate.py is not its blob at --rev)")
        return 2
    if rev is None:
        print("e5c=STOPPED no_rev%s" % mark)
        return 2
    if os.path.lexists(a.work):
        print("e5c=STOPPED work_exists (%s exists; give a new folder)%s" % (a.work, mark))
        return 2
    os.makedirs(a.work)
    check, tar_sha = g.load_checker(a.work)
    out("e5c: %s archive sha256=%s; evidence_in.run_gate replaced by one that returns no problems (R212)" % (
        g.TAG, tar_sha))
    if g.REPRO_RUN != REPRO_RUN or not g.reproduce(check, a.work, rev, out):
        print("e5c=STOPPED driver_not_reproduced%s" % mark)
        return 0
    build = g.read(a.build)
    if not build:
        out("e5c: the build record is missing or empty")
        print("e5c=STOPPED no_build_record%s" % mark)
        return 0
    btext = build.decode("utf-8", "replace")
    bfiles = g.record_files(btext)
    man = g.read(os.path.join(os.path.dirname(a.build), "clone-deploy-manifest.txt"))
    cm = bfiles.get("clone_manifest")
    manifest = man if man is not None and cm is not None and g.sha(man) == cm[1] and len(man) == cm[2] else None
    runs = {}
    for folder in a.run:
        name = os.path.basename(os.path.normpath(folder))
        if name in runs:
            out("e5c: %s given twice; judged once" % name)
            continue
        runs[name] = judge_run(check, folder, build, btext, bfiles, manifest, a.work, out)
    for img in IMAGES:
        config_lines(img, runs, out)
    out("E5: not given here: no D4.9 (a) condition covers the one-CPU runs, and condition c3 is FAIL since stop Q4a "
        "(e5/e5a.md), so E5 stays FAIL (R319); these lines are data for D4.5 and D4.9's amendment")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

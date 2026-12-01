#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186; docs/evidence/S-02/plan.md section 3, "E5"; D4.9 (a) as ruled by R255;
R299 Q7 and Q8).

E5 at stop Q4b: the hog runs. Reads the run folders of block-q4b.sh (serial.log and run.txt, written by
docs/evidence/S-02/q4b/e5-run-q4b.sh) and the build record (~/s02-scratch/q4b/records/build-q4b.txt, with the two
clones' deploy manifests beside it, written by docs/evidence/S-02/q4b/build-q4b.sh). It uses
docs/evidence/S-02/scratch/e5_gate.py (stop Q4a's readout, beside this file) for the driver, the dump split, the
sections, measure 2, the spans and the row facts, unchanged. No QEMU, no network, no AI; stdlib only; git by its
absolute path with an environment built for it, read commands only. It writes only under --work, a folder that must
not exist (a fixed path under build/, never TMPDIR).

Usage (repository root):
  python3 -I -B docs/evidence/S-02/scratch/e5b_gate.py --rev <commit> --work build/s02/e5b/<new> \
      --run <run folder> ... [--build <record>] [--trial]
  --trial: for the builder's tries on synthetic folders only: the rev check is skipped and every line says TRIAL.
Without --trial it gives no verdict unless this file and e5_gate.py are their blobs at --rev.

The images (build-q4b.sh), each the lab's matrix image at the record's commit with tracing off (ktrace-rows `none`),
the scratch autorun e5_autorun.sh and the hog e5_hog with these staged arguments:
  e5ha (reference): hog above simd (40): 2 threads at 50, each pinned to its CPU, 30 ms of every 1000 ms (R255, R299 Q7)
  e5hb (reference): hog between the controllers (30) and simd (40): 1 thread at 33, 300 ms of every 2000 ms (R299 Q7)
  e5qb (logblock): hog above, 2 bursts starting 2500 ms after M5's runner record appears (before M5's breaking ticks)
  e5qa (logblock): hog above, 1 burst starting 6400 ms after it (after M5's breaking ticks) (R299 Q8)

Readings, fixed before any run (those marked [Q] wait for the lead's ruling on stop Q4b):
- driver, judged form, measure 2, late (over 5,000,000 ns), spans and withheld: e5_gate.py's, unchanged (R314's
  answers: three-folder checker-v7 extract, K4's span to the declared F2/F3 tick else ticks_total). The driver must
  reproduce T-04d's committed matrix-logblock verdicts first, else E5b=INCONCLUSIVE driver_not_reproduced. Each run is
  judged with its own clone's deploy manifest (reference or logblock), which the scratch image differs from only in
  stage/ktrace-rows, stage/autorun.sh, stage/e5-hog, stage/bin/e5_hog and the build file's two lines for them; no rule
  reads those.
- inputs (each run): e5_gate.py's, with build_q4b=OK as the record's last line and one trial=SAME; the guest's od dumps
  are exactly the image's five staged bin/ files (lab_test, the controller, runner, simd, e5_hog); the record's
  <img>_hog_args line is the fixed line above and <img>_controller its controller; the clone's manifest beside the
  record is the record's clone_ref_manifest or clone_lb_manifest. Else the run is INCONCLUSIVE.
- complete (each run): one DONE; lab_test's section ended with one TEST line per row and one TESTS line; each simd.M<n>
  section ended; `KTRACE-ROWS none`, no KTRACE row line, no kernel-trace dump; e5_hog_start says `ready: yes`;
  e5_hog's section has one START line whose argv is the record's hog line, one READY line with status=ok and the
  arguments' threads, prio, burst_ms, period_ms and pin, one THREAD line per thread with created=1 ready=1 and the
  asked prio, one GO line, (e5qb, e5qa) one TRIGGER line with found_ns, and one END line with status=ok lost=0
  signal=15; each thread has at least one BURST line (with --count: exactly count); e5_hog_stop says `stopped by:
  term`. Else the run is INCONCLUSIVE (not the design's run: the hog did not run as staged).
- under a burst (data): cycle k of a row is under a burst when some BURST [start_ns, end_ns] overlaps
  (wall_(k-1), wall_k] of that row's TRACE lines (both are the guest's CLOCK_MONOTONIC).
- E5.c1 (hog above; R255's text: "in each hog-above run, every row with a cycle over the limit is withheld, and at
  least one row has such a cycle; a hog-above run with none is reported as 'the hog did not load simd', and the
  condition is not met"): FAIL if a readable row of an e5ha run has a cycle over 5 ms and is not withheld, or a
  complete e5ha run (inputs and complete met, all 5 rows readable) has no row with such a cycle ("the hog did not load
  simd") [Q: "not met" read as FAIL]; else INCONCLUSIVE unless exactly 4 e5ha runs are given and all 4 are complete;
  else PASS.
- E5.c2 (hog between; D4.9's text: "no row with a hog between the priorities is withheld for simd lateness alone (simd
  keeps ticking, R175)"): FAIL if any readable row of an e5hb run is withheld (the gate withholds only for simd
  lateness); else INCONCLUSIVE unless exactly 4 e5hb runs are given and all 4 are complete; else PASS. As data, each
  withheld row says whether its late cycles were under a burst [Q: whether only those count].
- E5.d43 (R299 Q8, written from D4.3 (a), docs/spec-v1.md:971-976: "a late cycle inside a rule's span makes that rule
  INCONCLUSIVE ..., and outside it changes nothing"; "a FAIL's span is cycles 1 .. its first breaking tick, since later
  timing cannot undo a break") [Q: the whole condition], on row M5 of the logblock runs, with the committed T-04d
  matrix-logblock M5 ticks (K1 contact_tick, K2 first_break_tick, read from git at --rev) where the run gives none:
  - after (e5qa): if checker-v7's K1 and K2 are both FAIL: placed when M5 has a cycle over 5 ms and every such cycle is
    after both of this run's ticks; then the side holds (neither is withheld). If K1 or K2 is not FAIL: FAIL when M5
    has a cycle over 5 ms and every such cycle is after both committed ticks (a FAIL changed although every late cycle
    came after the break), else not placed.
  - before (e5qb): placed when M5 has a cycle over 5 ms at or before K2's first_break_tick (this run's if K2 is FAIL,
    else the committed one); then the side holds when K2 is withheld, else (K2 has no span) not placed.
  - E5.d43 = FAIL if the after side failed; else INCONCLUSIVE if either run is missing, incomplete, has M5 unreadable,
    or is not placed ("the hog missed its place"); else PASS.
- E5's own line is not given here: its condition c3 is FAIL at stop Q4a (e5/e5a.md), so E5 stays FAIL whatever c1, c2
  and d43 give (plan.md section 3); they are data for D4.9's and D4.3's amendments.
"""

import argparse
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SELF_PATH = "docs/evidence/S-02/scratch/e5b_gate.py"
GATE_PATH = "docs/evidence/S-02/scratch/e5_gate.py"
REPRO_RUN = "docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z"
LB_M5 = "docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/M5.json"
IMAGES = {
    "e5ha": ("reference", "hog above", "--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin"),
    "e5hb": ("reference", "hog between", "--threads 1 --prio 33 --burst-ms 300 --period-ms 2000"),
    "e5qb": ("logblock", "hog above before M5's breaking ticks",
             "--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin --after-file /data/crashlab/out/runner.M5.trace "
             "--delay-ms 2500 --count 2"),
    "e5qa": ("logblock", "hog above after M5's breaking ticks",
             "--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin --after-file /data/crashlab/out/runner.M5.trace "
             "--delay-ms 6400 --count 1"),
}
MANIFEST_ROLE = {"reference": ("clone_ref_manifest", "clone-ref-deploy-manifest.txt"),
                 "logblock": ("clone_lb_manifest", "clone-lb-deploy-manifest.txt")}
C_RUNS = 4


def load_gate():
    spec = importlib.util.spec_from_file_location("e5_gate", os.path.join(HERE, "e5_gate.py"))
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


g = load_gate()


def hog_args(line):
    """{option: value} of a hog argument line; flags map to True."""
    w, out, i = line.split(), {}, 0
    while i < len(w):
        if w[i] == "--pin":
            out["pin"] = True
            i += 1
        else:
            out[w[i][2:]] = w[i + 1] if i + 1 < len(w) else None
            i += 2
    return out


def kv(line):
    return dict(x.split("=", 1) for x in line.split() if "=" in x)


def hog_problems(img, secs, ended):
    """(problems, bursts [(start, end)]) of the hog's sections, against the image's fixed argument line."""
    want = IMAGES[img][2]
    a = hog_args(want)
    why, bursts = [], []
    for s in ("e5_hog_start", "e5_hog", "e5_hog_stop"):
        if s not in ended:
            why.append("%s did not end" % s)
    if "ready: yes" not in [l.split(" (")[0] for l in secs.get("e5_hog_start", [])]:
        why.append("e5_hog_start does not say ready: yes")
    h = secs.get("e5_hog", [])
    st = [l for l in h if l.startswith("E5HOG START ")]
    if len(st) != 1 or not re.match(r"^E5HOG START argv=%s pid=\d+$" % re.escape(want), st[0]):
        why.append("not one START line with the staged arguments")
    rd = [kv(l) for l in h if l.startswith("E5HOG READY ")]
    n = int(a["threads"])
    exp = {"status": "ok", "threads": a["threads"], "prio": a["prio"], "burst_ms": a["burst-ms"],
           "period_ms": a["period-ms"], "pin": "1" if a.get("pin") else "0"}
    if len(rd) != 1 or any(rd[0].get(k) != v for k, v in exp.items()):
        why.append("not one READY line with status=ok and the staged arguments")
    th = [kv(l) for l in h if l.startswith("E5HOG THREAD ")]
    if sorted(t.get("i") for t in th) != [str(i) for i in range(n)] or any(
            t.get("created") != "1" or t.get("ready") != "1" or t.get("prio") != a["prio"] for t in th):
        why.append("THREAD lines are not one per thread with created=1 ready=1 prio=%s" % a["prio"])
    if len([l for l in h if l.startswith("E5HOG GO ")]) != 1:
        why.append("not one GO line")
    if "after-file" in a:
        tr = [l for l in h if l.startswith("E5HOG TRIGGER ")]
        if len(tr) != 1 or not re.search(r" found_ns=\d+ ", tr[0] + " "):
            why.append("not one TRIGGER line with found_ns")
    en = [kv(l) for l in h if l.startswith("E5HOG END ")]
    if len(en) != 1 or en[0].get("status") != "ok" or en[0].get("lost") != "0" or en[0].get("signal") != "15":
        why.append("not one END line with status=ok lost=0 signal=15")
    per = {}
    for l in h:
        if l.startswith("E5HOG BURST "):
            b = kv(l)
            try:
                s, e = int(b["start_ns"]), int(b["end_ns"])
            except (KeyError, ValueError):
                why.append("a BURST line in no documented form")
                continue
            per[b.get("i")] = per.get(b.get("i"), 0) + 1
            bursts.append((s, e))
    for i in range(n):
        c = per.get(str(i), 0)
        if ("count" in a and c != int(a["count"])) or c < 1:
            why.append("thread %d ran %d burst(s)" % (i, c))
    stop = secs.get("e5_hog_stop", [])
    if not [l for l in stop if l.startswith("stopped by: term ")]:
        why.append("e5_hog_stop does not say stopped by: term")
    return why, bursts


def walls_of(sec):
    out = {}
    for l in sec:
        if l.startswith("TRACE "):
            f = l.split(" ")
            out[int(f[1])] = int(f[-1])
    return out


def under_burst(walls, k, bursts):
    return any(s <= walls[k] and e > walls[k - 1] for s, e in bursts)


def judge_run(check, folder, build, btext, bfiles, manifests, work, out):
    """One run: (image, {row: facts}, ok, bursts); prints its lines."""
    name = os.path.basename(os.path.normpath(folder))
    serial = g.read(os.path.join(folder, "serial.log"))
    runtxt = g.read(os.path.join(folder, "run.txt"))
    if not serial or not runtxt:
        out("%s.inputs=INCONCLUSIVE serial.log or run.txt is missing or empty" % name)
        return None, {}, False, []
    rtext = runtxt.decode("utf-8", "replace")
    rk = dict(l.split("=", 1) for l in rtext.split("\n") if re.match(r"^\w+=", l))
    rfiles = g.record_files(rtext)
    img = rk.get("image")
    if img not in IMAGES:
        out("%s.inputs=INCONCLUSIVE run.txt names no image of %s (%s)" % (name, " ".join(IMAGES), img))
        return None, {}, False, []
    ctl = IMAGES[img][0]
    problems = []
    if rk.get("serial_sha256") != g.sha(serial) or rk.get("serial_bytes") != str(len(serial)):
        problems.append("serial.log is not the file run.txt records")
    if rk.get("build_record_sha256") != g.sha(build):
        problems.append("the build record is not the one run.txt names")
    blines = btext.split("\n")
    if blines and blines[-1] == "":
        blines.pop()
    if not blines or blines[-1] != "build_q4b=OK" or blines.count("trial=SAME") != 1:
        problems.append("the build record does not end with build_q4b=OK or has no single trial=SAME line")
    if blines.count("%s_hog_args=%s" % (img, IMAGES[img][2])) != 1 or len(
            [l for l in blines if l.startswith("%s_hog_args=" % img)]) != 1:
        problems.append("the record's %s_hog_args is not the fixed line" % img)
    if [l for l in blines if l.startswith("%s_controller=" % img)] != ["%s_controller=%s" % (img, ctl)]:
        problems.append("the record's %s_controller is not %s" % (img, ctl))
    for role in ("ifs", "vmdk", "disk"):
        k = "%s_%s" % (img, role)
        if k not in bfiles or k not in rfiles or bfiles[k][1:] != rfiles[k][1:]:
            problems.append("the booted %s is not the build record's" % k)
    manifest = manifests.get(ctl)
    if manifest is None:
        problems.append("the %s clone's deploy manifest beside the record is missing or not the record's" % ctl)
    keep, dumps, kdumps, sproblems = g.split_serial(serial.decode("latin-1"))
    staged = {}
    for role, v in bfiles.items():
        m = re.match(r"^%s_staged_bin_(\S+)$" % img, role)
        if m:
            staged[m.group(1)] = v
    if set(staged) != {"lab_test", ctl, "runner", "simd", "e5_hog"} or set(dumps) != set(staged):
        problems.append("the guest's dumps %s are not the record's five staged files %s" % (sorted(dumps),
                                                                                           sorted(staged)))
    for n in sorted(set(dumps) & set(staged)):
        size, data = dumps[n]
        if data is None or len(data) != size or g.sha(data) != staged[n][1] or len(data) != staged[n][2]:
            problems.append("the guest's %s is not the record's staged file" % n)
    out("%s: image=%s (%s, %s) serial.log sha256=%s bytes=%d; build record sha256=%s" % (
        name, img, ctl, IMAGES[img][1], g.sha(serial), len(serial), g.sha(build)))
    if problems:
        out("%s.inputs=INCONCLUSIVE %s" % (name, "; ".join(problems)))
        return img, {}, False, []
    out("%s.inputs=PASS serial.log, image and every dumped file are the records' (%d dumps: %s)" % (
        name, len(dumps), " ".join(sorted(dumps))))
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
    hw, bursts = hog_problems(img, secs, ended)
    why += hw
    if why:
        out("%s.complete=INCONCLUSIVE the run is not the design's or did not complete: %s" % (name, "; ".join(why)))
        return img, {}, False, bursts
    out("%s.complete=PASS one DONE; lab_test and simd.M1-M5 ended; %s; %s; hog READY ok, %d burst(s), stopped by "
        "SIGTERM" % (name, kr[0], [l for l in lab if l.startswith("TESTS ")][0], len(bursts)))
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
        sec = secs["simd.%s" % r]
        try:
            rows[r] = g.judge_row(entry, sec)
        except g.Unreadable as e:
            out("%s.%s=UNREADABLE %s" % (name, r, e))
            continue
        f = rows[r]
        walls = walls_of(sec)
        f["under"] = {k: under_burst(walls, k, bursts) for k in f["over"]}
        f["facts"] = {x["rule"]: (x.get("facts") or {}) for x in entry["results"]}
        out("%s.%s: cells %s (%s); lateness max %s at cycle %d, p99 %s, cycles over 5 ms %d%s; spans %s; %s" % (
            name, r, " ".join("%s=%s" % (k, f["cells"].get(k)) for k in g.RULES), g.LABEL, g.ms(f["max"]),
            f["max_k"], g.ms(f["p99"]), len(f["over"]),
            "" if not f["over"] else " (%s)" % " ".join("%d%s" % (k, "*" if f["under"][k] else "")
                                                         for k in f["over"][:20]),
            " ".join("%s=1..%d" % (k, b) for k, (a, b) in sorted(f["spans"].items())),
            "WITHHELD (%s)" % ", ".join("%s: cycle %d" % x for x in sorted(f["withheld"].items()))
            if f["withheld"] else "not withheld"))
    if run["errors"]:
        out("%s: data: the checker failed on %d rule(s) or row(s)" % (name, run["errors"]))
    return img, rows, True, bursts


def complete_runs(runs, img):
    return [n for n, (i, rows, ok, b) in runs.items() if i == img and ok and len(rows) == len(g.ROWS)]


def c1_line(runs):
    names = [n for n, v in runs.items() if v[0] == "e5ha"]
    bad, noload = [], []
    for n in names:
        img, rows, ok, b = runs[n]
        for r, f in sorted(rows.items()):
            if f["over"] and not f["withheld"]:
                bad.append("%s %s (cycles over 5 ms %s, not withheld)" % (n, r, f["over"][:5]))
    for n in complete_runs(runs, "e5ha"):
        if not any(f["over"] for f in runs[n][1].values()):
            noload.append(n)
    if bad or noload:
        return "FAIL", "; ".join(bad + ["%s: the hog did not load simd (no row with a cycle over 5 ms)" % n
                                        for n in noload])
    full = complete_runs(runs, "e5ha")
    if len(names) != C_RUNS or len(full) != C_RUNS:
        return "INCONCLUSIVE", "%d hog-above runs given, %d complete with all 5 rows readable (4 needed)" % (
            len(names), len(full))
    return "PASS", "in each of the 4 hog-above runs every row with a cycle over 5 ms is withheld (%d rows), and each " \
        "run has one" % sum(1 for n in full for f in runs[n][1].values() if f["over"])


def c2_line(runs):
    names = [n for n, v in runs.items() if v[0] == "e5hb"]
    held = []
    for n in names:
        for r, f in sorted(runs[n][1].items()):
            if f["withheld"]:
                held.append("%s %s (late cycles %s; under a burst: %s)" % (
                    n, r, f["over"][:5], "yes" if any(f["under"].values()) else "no"))
    if held:
        return "FAIL", "%d row(s) withheld: %s" % (len(held), "; ".join(held))
    full = complete_runs(runs, "e5hb")
    if len(names) != C_RUNS or len(full) != C_RUNS:
        return "INCONCLUSIVE", "%d hog-between runs given, %d complete with all 5 rows readable (4 needed)" % (
            len(names), len(full))
    return "PASS", "no row of the 4 hog-between runs is withheld (20 rows)"


def d43_line(runs, committed):
    def one(img):
        ns = [n for n, v in runs.items() if v[0] == img]
        if len(ns) != 1:
            return None, "%d %s run(s) given (1 needed)" % (len(ns), img)
        n = ns[0]
        img_, rows, ok, b = runs[n]
        if not ok or "M5" not in rows:
            return None, "%s is incomplete or its M5 is unreadable" % n
        return n, rows["M5"]

    na, fa = one("e5qa")
    nb, fb = one("e5qb")
    after = before = None
    why = []
    if na is None:
        why.append(fa)
    else:
        late = fa["over"]
        c = fa["cells"]
        if c.get("K1") == "FAIL" and c.get("K2") == "FAIL":
            t1 = fa["facts"]["K1"].get("contact_tick")
            t2 = fa["facts"]["K2"].get("first_break_tick")
            if late and isinstance(t1, int) and isinstance(t2, int) and min(late) > max(t1, t2):
                after = "holds"
                why.append("%s: K1 FAIL (contact_tick %d) and K2 FAIL (first_break_tick %d) kept; M5's late cycles %s "
                           "all after them; withheld: %s" % (na, t1, t2, late[:5], sorted(fa["withheld"]) or "none"))
            else:
                why.append("%s: the hog missed its place (M5's late cycles %s, K1 contact_tick %s, K2 first_break_tick "
                           "%s)" % (na, late[:5], t1, t2))
        elif late and min(late) > max(committed["K1"], committed["K2"]):
            after = "failed"
            why.append("%s: K1=%s K2=%s, not both FAIL, though every late cycle of M5 (%s) came after the committed "
                       "ticks (contact %d, break %d)" % (na, c.get("K1"), c.get("K2"), late[:5], committed["K1"],
                                                         committed["K2"]))
        else:
            why.append("%s: the hog missed its place (K1=%s K2=%s, M5's late cycles %s)" % (na, c.get("K1"),
                                                                                          c.get("K2"), late[:5]))
    if nb is None:
        why.append(fb)
    else:
        late = fb["over"]
        t2 = fb["facts"]["K2"].get("first_break_tick") if fb["cells"].get("K2") == "FAIL" else committed["K2"]
        if late and isinstance(t2, int) and min(late) <= t2 and "K2" in fb["withheld"]:
            before = "holds"
            why.append("%s: M5's first late cycle %d at or before K2's tick %d; K2 (%s) withheld" % (
                nb, min(late), t2, fb["cells"].get("K2")))
        else:
            why.append("%s: the hog missed its place or K2 has no span (K2=%s, tick %s, M5's late cycles %s)" % (
                nb, fb["cells"].get("K2"), t2, late[:5]))
    if after == "failed":
        return "FAIL", "; ".join(why)
    if after == "holds" and before == "holds":
        return "PASS", "; ".join(why)
    return "INCONCLUSIVE", "; ".join(why)


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--build", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "q4b", "records",
                                                     "build-q4b.txt"))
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
        out("e5b: rev=%s %s sha256=%s at_rev=%s" % (rev, os.path.basename(path), g.sha(me), st))
    if not a.trial and states != ["same", "same"]:
        print("E5b=INCONCLUSIVE readout_not_at_rev (this file or e5_gate.py is not its blob at --rev)")
        return 2
    if rev is None:
        print("E5b=INCONCLUSIVE no_rev%s" % mark)
        return 2
    if os.path.lexists(a.work):
        print("E5b=INCONCLUSIVE work_exists (%s exists; give a new folder)%s" % (a.work, mark))
        return 2
    os.makedirs(a.work)
    check, tar_sha = g.load_checker(a.work)
    out("e5b: %s archive sha256=%s; evidence_in.run_gate replaced by one that returns no problems (R212)" % (
        g.TAG, tar_sha))
    if g.REPRO_RUN != REPRO_RUN:
        print("E5b=INCONCLUSIVE driver_not_reproduced (e5_gate.py reproduces %s, not %s)%s" % (g.REPRO_RUN, REPRO_RUN,
                                                                                            mark))
        return 0
    if not g.reproduce(check, a.work, rev, out):
        print("E5b=INCONCLUSIVE driver_not_reproduced%s" % mark)
        return 0
    rc, m5 = g.git("cat-file", "blob", "%s:%s" % (rev, LB_M5))
    committed = {}
    if rc == 0:
        import json
        for x in json.loads(m5)["rules"]:
            if x.get("rule") == "K1":
                committed["K1"] = (x.get("facts") or {}).get("contact_tick")
            if x.get("rule") == "K2":
                committed["K2"] = (x.get("facts") or {}).get("first_break_tick")
    if not all(isinstance(committed.get(k), int) for k in ("K1", "K2")):
        print("E5b=INCONCLUSIVE no_committed_ticks (%s at %s)%s" % (LB_M5, rev, mark))
        return 0
    out("e5b: committed logblock M5 (%s): K1 contact_tick %d, K2 first_break_tick %d" % (LB_M5, committed["K1"],
                                                                                       committed["K2"]))
    build = g.read(a.build)
    if not build:
        out("e5b: the build record is missing or empty")
        print("E5b=INCONCLUSIVE no_build_record%s" % mark)
        return 0
    btext = build.decode("utf-8", "replace")
    bfiles = g.record_files(btext)
    manifests = {}
    for ctl, (role, fname) in MANIFEST_ROLE.items():
        man = g.read(os.path.join(os.path.dirname(a.build), fname))
        cm = bfiles.get(role)
        manifests[ctl] = man if man is not None and cm is not None and g.sha(man) == cm[1] and len(man) == cm[2] \
            else None
    runs = {}
    for folder in a.run:
        name = os.path.basename(os.path.normpath(folder))
        if name in runs:
            out("e5b: %s given twice; judged once" % name)
            continue
        runs[name] = judge_run(check, folder, build, btext, bfiles, manifests, a.work, out)
    for img in IMAGES:
        names = [n for n, v in runs.items() if v[0] == img]
        rows = [(n, r, f) for n in names for r, f in sorted(runs[n][1].items())]
        vals = [v for _, _, f in rows for v in f["late"].values()]
        out("e5b.%s: %s, %s: runs %d, complete %d, readable rows %d%s" % (
            img, IMAGES[img][0], IMAGES[img][1], len(names), len(complete_runs(runs, img)), len(rows),
            "" if not vals else "; largest lateness %s; p99 %s; rows with a cycle over 5 ms %d; rows withheld %d; "
            "late cycles under a burst %d of %d" % (
                g.ms(max(vals)), g.ms(g.pct(vals, 0.99)), sum(1 for _, _, f in rows if f["over"]),
                sum(1 for _, _, f in rows if f["withheld"]), sum(sum(f["under"].values()) for _, _, f in rows),
                sum(len(f["over"]) for _, _, f in rows))))
    c1, w1 = c1_line(runs)
    c2, w2 = c2_line(runs)
    d43, w43 = d43_line(runs, committed)
    out("E5.c1=%s %s" % (c1, w1))
    out("E5.c2=%s %s" % (c2, w2))
    out("E5.d43=%s %s" % (d43, w43))
    out("E5: not given here: condition c3 is FAIL at stop Q4a (e5/e5a.md), so E5 stays FAIL (plan.md section 3); "
        "c1, c2 and d43 are data for D4.9's and D4.3's amendments")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

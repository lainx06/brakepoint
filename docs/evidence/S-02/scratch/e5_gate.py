#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186; docs/evidence/S-02/plan.md section 3, "E5"; D4.9 (a) as ruled by R255).

E5 at stop Q4a: the timing gate (D4.1-D4.4 as ruled by R255) on two-CPU normal matrix runs of `reference` on the
committed matrix fixtures (rows M1-M5), in two configurations: tracing off (image e5u, ktrace-rows `none`) and every row
traced (image e5t, ktrace-rows `M1 M2 M3 M4 M5`). Reads the run folders of block-q4a.sh (serial.log and run.txt, written
by docs/evidence/S-02/q4a/e5-run.sh) and the build record (~/s02-scratch/q4a/records/build-q4a.txt with the clone's
deploy manifest beside it, written by docs/evidence/S-02/q4a/build-q4a.sh). No QEMU, no network, no AI; stdlib only;
git runs by its absolute path with an environment built for it, read commands only. It writes only under --work, a
folder that must not exist (a fixed path under build/, never TMPDIR): the checker-v7 archive, the R212 reproduction's
committed files (from git blobs at --rev) and one judge folder per run.

Usage (repository root):
  python3 -I -B docs/evidence/S-02/scratch/e5_gate.py --rev <commit> --work build/s02/e5/<new> \
      --run <run folder> ... [--build <record>] [--trial]
  --trial: for the builder's tries on synthetic folders only: the rev check is skipped and every line says TRIAL; a
           trial is a try of this script, never a record.
Without --trial it gives no verdict unless this file is the blob of docs/evidence/S-02/scratch/e5_gate.py at --rev.

The pass condition this stop's runs test (D4.9 (a), approved as written by R299 and R255, plan.md section 3): "in
two-CPU normal mode with tracing off, at most 1 row in 30 is withheld". The traced configuration is data for D4.9's
"tracing overhead (tracing on against off, R176)"; it decides nothing. E5's other two conditions (the hog runs) are
stop Q4b's, so E5's own line here is FAIL only if this condition fails, else INCONCLUSIVE (plan.md section 3: E5 is
PASS when all three hold).

Readings, fixed before any run (those marked [Q] wait for the lead's ruling on stop Q4a):
- driver (R212): `git archive checker-v7 checker host target/tests/fixtures` (those three folders of the tag, unchanged:
  the checker reads only them [Q]) is extracted under --work and its checker/check.py is loaded with one change,
  evidence_in.run_gate returns no problems (S-01's docs/evidence/S-01/scratch-copies/s01-verdicts.py, its `load`).
  Before any run is judged, it reproduces the committed T-04d matrix-logblock-20261119T175705Z verdicts from that run's
  committed serial.log, deploy-manifest.txt and env.txt (read from git at --rev): matrix.json byte for byte, its 25
  cells, each row's rules equal to the committed M<n>.json, and no checker error. Else E5=INCONCLUSIVE
  driver_not_reproduced and nothing is judged. Every verdict cell printed is labelled "checker-v7 rules, run gate not
  run"; the cells are data, never a verdict (R212).
- inputs (each run): serial.log's SHA-256 and size are run.txt's; run.txt names the build record's SHA-256 and its image
  (e5u or e5t); the record says build_q4a=OK as its last line and trial=SAME; the booted image files are the record's
  for that image; the guest's od dumps are exactly that image's staged bin/ files in the record, each with its SHA-256
  and size; the clone's deploy manifest beside the record is the record's clone_manifest file. Else the run is
  INCONCLUSIVE (not tied to the build).
- complete (each run): exactly one DONE line; lab_test's section ended, with one TEST line for each of M1-M5 and one
  TESTS line; each simd.M<n> section ended; lab_test's KTRACE-ROWS line is `KTRACE-ROWS none` (e5u) or
  `KTRACE-ROWS M1 M2 M3 M4 M5` (e5t); e5u: no KTRACE row line and no kernel-trace dump; e5t: for each row one
  `KTRACE row=M<n> state=ok` line whose kev_bytes and kev_sha256 are its kernel-trace dump's. Else the run is
  INCONCLUSIVE (not the design's run).
- judged form: the judge folder's serial.log is the run's serial.log with every od dump and kernel-trace dump left out
  (each BEGIN .. END block, both lines included; the lab's own host/serial_dump.py puts one summary line there, which
  only the run gate reads); its deploy-manifest.txt is the clone's (the scratch images differ from the clone's only in
  stage/ktrace-rows, which no rule reads); its env.txt holds qemu_version, accelerator and host_kernel from run.txt
  (only the reports' assumption lists read env.txt; no rule does).
- measure 2 (D4.1 (a), R255; committed form): for row M<n>, the simd.M<n> section's TRACE lines must be ticks 0 ..
  ticks_total (its SCENARIO line's) each once, wall_ns their last field; the deadline is rebuilt by simd's own rule
  (target/include/sim_core.h, sim_next_deadline): d_1 = wall_0 + 10 ms, d_(k+1) = d_k + 10 ms if that is after wall_k,
  else wall_k + 10 ms; the lateness of cycle k (1 .. ticks_total) is wall_k - d_k. Tick 0 is not judged. Else the row
  is UNREADABLE. The overrun needs done_ns (CYCLE lines), which this form does not record: not judged, listed as such.
- late (D4.2 (a), R255): a cycle whose lateness is over 5,000,000 ns (the frozen limit; exactly 5 ms is within it).
- spans (D4.3 (a), R255), for each gated rule (D4.4 (a): K1-K4 here; checker-v7 has no K7 or K8) whose checker-v7
  verdict is PASS or FAIL:
  - K1: PASS cycles 1 .. ticks_total; FAIL 1 .. its contact_tick.
  - K2: PASS 1 .. ticks_total; FAIL 1 .. its first_break_tick.
  - K3 (either verdict): 1 .. its fault_tick (N).
  - K4 [Q]: 1 .. the excuse, the declared F2 or F3's tick (the row's identity at_tick), when the row declares one; else
    1 .. ticks_total. checker-v7's K4 is not D2.6's: it records no job point J. 1 .. ticks_total holds every cycle
    D2.6's span could hold (J is at most ticks_total), so this reading withholds at least whenever D2.6's would; for a
    cruise row (M1) it is D4.7's "its span is the run".
  A rule that does not apply, or that checker-v7 already calls INCONCLUSIVE, has no span. A missing fact a span needs
  makes the row UNREADABLE.
- withheld: a row is withheld when some gated rule's span holds a late cycle (that rule would be INCONCLUSIVE, "the
  plant ran late").
- per configuration (data): the runs, the readable rows, the largest lateness (its run, row and cycle), the 99th
  percentile of lateness over every judged cycle of every readable row (nearest rank, as S-01's timing_records.py),
  the rows with a cycle over 5 ms, the rows withheld (each with its rules and its first late cycle); per row M<n>, the
  largest lateness and the median of the runs' own 99th percentiles.
- tracing overhead (data, D4.9): per row M<n> and for the whole configuration, the traced figure minus the untraced
  one, for the 99th percentile and for the largest lateness.
- E5.c3 (the pass condition): over the tracing-off runs, FAIL if 2 or more readable rows are withheld (no further run can
  undo it) [Q]; else INCONCLUSIVE unless exactly 6 tracing-off runs are given, each with inputs and complete met and all
  5 rows readable (30 rows); else PASS (0 or 1 withheld).
"""

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile

GIT = "/usr/bin/git"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))))
SELF_PATH = "docs/evidence/S-02/scratch/e5_gate.py"
LABEL = "checker-v7 rules, run gate not run"
TAG = "checker-v7"
ROWS = ["M1", "M2", "M3", "M4", "M5"]
RULES = ["K1", "K2", "K3", "K4", "K5"]
GATED = ["K1", "K2", "K3", "K4"]
IMAGES = {"e5u": "none", "e5t": "M1 M2 M3 M4 M5"}
CONFIG = {"e5u": "two-CPU normal, tracing off", "e5t": "two-CPU normal, every row traced"}
TICK = 10_000_000
LIMIT = 5_000_000
REPRO_RUN = "docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z"
REPRO_VERDICTS = "docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z"
C3_RUNS = 6
ARCHIVE_PATHS = ["checker", "host", "target/tests/fixtures"]   # [Q] the folders the checker reads


class Unreadable(Exception):
    pass


GIT_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
_TOP = []


def top():
    """The repository's top level (git archive's paths are relative to the folder it runs in)."""
    if not _TOP:
        p = subprocess.run([GIT, "-C", ROOT, "rev-parse", "--show-toplevel"], stdin=subprocess.DEVNULL,
                           capture_output=True, env=GIT_ENV, timeout=60)
        _TOP.append(p.stdout.decode().strip() if p.returncode == 0 and p.stdout.strip() else ROOT)
    return _TOP[0]


def git(*args):
    p = subprocess.run([GIT, "-C", top(), "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=GIT_ENV, timeout=300)
    return p.returncode, p.stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def ms(ns):
    return "%.3f ms" % (ns / 1e6)


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) // 2


# ---- the driver (R212)
def load_checker(work):
    rc, tar = git("archive", "--format=tar", TAG, *ARCHIVE_PATHS)
    if rc != 0 or not tar:
        raise RuntimeError("git archive %s failed" % TAG)
    root = os.path.join(work, TAG)
    os.mkdir(root)
    with tarfile.open(fileobj=io.BytesIO(tar)) as tf:
        tf.extractall(root, filter="data")
    sys.path.insert(0, os.path.join(root, "checker"))
    import check  # noqa: E402  (the archive's own)
    if os.path.dirname(os.path.realpath(check.__file__)) != os.path.realpath(os.path.join(root, "checker")):
        raise RuntimeError("imported a checker from outside the archive")
    check.evidence_in.run_gate = lambda run_dir: []   # the one change: the run gate is not run (R212)
    return check, sha(tar)


def cells(obj):
    out = {}
    for r in obj["rows"]:
        for k in RULES:
            v = r["rules"][k]
            out[(r["row"], k)] = "does not apply" if v["verdict"] is None else v["verdict"]
    return out


def reproduce(check, work, rev, out):
    d = os.path.join(work, "reproduce")
    os.mkdir(d)
    for name in ("serial.log", "deploy-manifest.txt", "env.txt"):
        rc, b = git("cat-file", "blob", "%s:%s/%s" % (rev, REPRO_RUN, name))
        if rc != 0:
            out("e5: reproduce: %s/%s is not in git at %s" % (REPRO_RUN, name, rev))
            return False
        with open(os.path.join(d, name), "xb") as f:
            f.write(b)
    committed = {}
    for name in ["matrix.json"] + ["%s.json" % r for r in ROWS]:
        rc, b = git("cat-file", "blob", "%s:%s/%s" % (rev, REPRO_VERDICTS, name))
        if rc != 0:
            out("e5: reproduce: %s/%s is not in git at %s" % (REPRO_VERDICTS, name, rev))
            return False
        committed[name] = b
    run = check.judge_run(d, ROWS)
    run["run"] = os.path.basename(REPRO_RUN)
    obj, _md = check.report.matrix(run)
    mine = check.report.dump(obj).encode("utf-8")
    same_bytes = mine == committed["matrix.json"]
    c_mine, c_theirs = cells(obj), cells(json.loads(committed["matrix.json"]))
    same = sum(1 for k in c_theirs if c_mine.get(k) == c_theirs[k])
    rows_ok = True
    for entry in run["rows"]:
        robj, _ = check.report.row_report(run, entry)
        rows_ok &= robj["rules"] == json.loads(committed["%s.json" % entry["row"]])["rules"]
    good = same_bytes and same == len(c_theirs) == len(ROWS) * len(RULES) and rows_ok and run["errors"] == 0
    out("e5: reproduce %s: matrix.json %s (mine sha256 %s, committed %s); cells %d of %d equal; row rules %s; "
        "checker errors %d: %s" % (run["run"], "byte-identical" if same_bytes else "DIFFERENT", sha(mine)[:16],
                                    sha(committed["matrix.json"])[:16], same, len(c_theirs),
                                    "equal" if rows_ok else "DIFFERENT", run["errors"], "PASS" if good else "FAIL"))
    return good


# ---- the records
def record_files(text):
    out = {}
    for line in text.split("\n"):
        m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", line)
        if m:
            out[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
    return out


def split_serial(text):
    """(lines without the dumps, dumps {name: (size, bytes|None)}, kdumps {row: (size, bytes|None)}, problems)."""
    keep, dumps, kdumps, problems = [], {}, {}, []
    dump, hexbuf = None, []
    for n, raw in enumerate(text.split("\n"), 1):
        line = raw[:-1] if raw.endswith("\r") else raw
        if dump is not None:
            if line == "=== CRASHLAB %s END %s" % (dump[0], dump[1]):
                try:
                    data = bytes.fromhex("".join(hexbuf))
                except ValueError:
                    data = None
                target = dumps if dump[0] == "DUMP" else kdumps
                if dump[1] in target:
                    problems.append("line %d: a second %s of %s" % (n, dump[0], dump[1]))
                target[dump[1]] = (dump[2], data)
                dump, hexbuf = None, []
            else:
                hexbuf.append(line.replace(" ", ""))
            continue
        m = re.match(r"^=== CRASHLAB (DUMP|KDUMP) BEGIN (\S+) (\d+)$", line)
        if m:
            dump = (m.group(1), m.group(2), int(m.group(3)))
            continue
        keep.append(raw)
    if dump is not None:
        problems.append("the %s of %s never ended" % (dump[0], dump[1]))
    return keep, dumps, kdumps, problems


def sections(lines):
    """({name: [lines]}, {name: rc}, done_count): the plain section structure, a trailing CR removed."""
    secs, ended, cur, done = {}, {}, None, 0
    for raw in lines:
        line = raw[:-1] if raw.endswith("\r") else raw
        if line.startswith("=== CRASHLAB DONE"):
            done += 1
            continue
        m = re.match(r"^=== CRASHLAB BEGIN (\S+)$", line)
        if m:
            cur = m.group(1)
            secs.setdefault(cur, [])
            continue
        m = re.match(r"^=== CRASHLAB END (\S+) rc=(-?\d+)$", line)
        if m:
            if m.group(1) == cur:
                ended[cur] = int(m.group(2))
            cur = None
            continue
        if cur is not None:
            secs[cur].append(line)
    return secs, ended, done


def lateness(sec):
    """{k: wall_k - d_k} for k = 1 .. ticks_total, from a simd section's SCENARIO and TRACE lines (measure 2)."""
    sc = [l for l in sec if l.startswith("SCENARIO ")]
    tt = re.search(r" ticks_total=(\d+)( |$)", sc[0]) if len(sc) == 1 else None
    if tt is None:
        raise Unreadable("no single SCENARIO line with ticks_total")
    total = int(tt.group(1))
    walls = {}
    for l in sec:
        if l.startswith("TRACE "):
            f = l.split(" ")
            if not re.fullmatch(r"\d+", f[1]) or not re.fullmatch(r"\d+", f[-1]):
                raise Unreadable("a TRACE line in no documented form")
            k = int(f[1])
            if k in walls:
                raise Unreadable("TRACE %d twice" % k)
            walls[k] = int(f[-1])
    if sorted(walls) != list(range(total + 1)):
        raise Unreadable("TRACE ticks are not 0 .. %d each once" % total)
    d, late = walls[0] + TICK, {}
    for k in range(1, total + 1):
        late[k] = walls[k] - d
        d = d + TICK if d + TICK > walls[k] else walls[k] + TICK
    return total, late


def spans(results, identity, total):
    """{rule: (1, end)} for each gated rule with a PASS or FAIL verdict (D4.3 (a)); Unreadable if a fact is missing."""
    out = {}
    for r in results:
        name, v, facts = r.get("rule"), r.get("verdict"), r.get("facts") or {}
        if name not in GATED or v not in ("PASS", "FAIL"):
            continue
        if name in ("K1", "K2"):
            key = "contact_tick" if name == "K1" else "first_break_tick"
            if v == "PASS":
                end = total
            elif isinstance(facts.get(key), int):
                end = facts[key]
            else:
                raise Unreadable("%s FAIL without its %s" % (name, key))
        elif name == "K3":
            if not isinstance(facts.get("fault_tick"), int):
                raise Unreadable("K3 without its fault_tick")
            end = facts["fault_tick"]
        else:
            fault = (identity or {}).get("fault")
            at = (identity or {}).get("at_tick")
            if fault in ("F2", "F3"):
                if not isinstance(at, int):
                    raise Unreadable("K4: a declared %s without its tick" % fault)
                end = at
            else:
                end = total
        out[name] = (1, min(end, total))
    return out


def withheld_of(sp, late):
    """{rule: its first late cycle} for each span that holds a late cycle (over LIMIT)."""
    out = {}
    for rule, (a, b) in sorted(sp.items()):
        lk = [k for k in range(a, b + 1) if late[k] > LIMIT]
        if lk:
            out[rule] = lk[0]
    return out


def judge_row(entry, sec):
    """(row facts dict) for one judged row; Unreadable if the row can't be read."""
    if entry["results"] is None or entry["identity"] is None:
        why = [r.get("reason") for r in (entry["results"] or [])][:1]
        raise Unreadable("checker-v7 refused the row: %s" % (why[0] if why else "no results"))
    total, late = lateness(sec)
    sp = spans(entry["results"], entry["identity"], total)
    withheld = withheld_of(sp, late)
    over = [k for k in late if late[k] > LIMIT]
    vals = list(late.values())
    kmax = max(late, key=lambda k: (late[k], -k))
    return {"total": total, "late": late, "spans": sp, "withheld": withheld, "over": over, "max": late[kmax],
            "max_k": kmax, "p99": pct(vals, 0.99),
            "cells": {r["rule"]: ("does-not-apply" if r["verdict"] is None else r["verdict"])
                      for r in entry["results"]}}


def judge_run(check, folder, build, btext, bfiles, manifest, work, out):
    """One run: (image, {row: facts}, ok) where ok says inputs and complete were met; prints its lines."""
    name = os.path.basename(os.path.normpath(folder))
    serial = read(os.path.join(folder, "serial.log"))
    runtxt = read(os.path.join(folder, "run.txt"))
    if not serial or not runtxt:
        out("%s.inputs=INCONCLUSIVE serial.log or run.txt is missing or empty" % name)
        return None, {}, False
    rtext = runtxt.decode("utf-8", "replace")
    rk = dict(l.split("=", 1) for l in rtext.split("\n") if re.match(r"^\w+=", l))
    rfiles = record_files(rtext)
    img = rk.get("image")
    problems = []
    if img not in IMAGES:
        out("%s.inputs=INCONCLUSIVE run.txt names no image e5u or e5t (%s)" % (name, img))
        return None, {}, False
    if rk.get("serial_sha256") != sha(serial) or rk.get("serial_bytes") != str(len(serial)):
        problems.append("serial.log is not the file run.txt records")
    if rk.get("build_record_sha256") != sha(build):
        problems.append("the build record is not the one run.txt names")
    blines = btext.split("\n")
    if blines and blines[-1] == "":
        blines.pop()
    if not blines or blines[-1] != "build_q4a=OK" or blines.count("trial=SAME") != 1:
        problems.append("the build record does not end with build_q4a=OK or has no single trial=SAME line")
    for role in ("ifs", "vmdk", "disk"):
        k = "%s_%s" % (img, role)
        if k not in bfiles or k not in rfiles or bfiles[k][1:] != rfiles[k][1:]:
            problems.append("the booted %s is not the build record's" % k)
    if manifest is None:
        problems.append("the clone's deploy manifest beside the record is missing or not the record's clone_manifest")
    keep, dumps, kdumps, sproblems = split_serial(serial.decode("latin-1"))
    staged = {}
    for role, v in bfiles.items():
        m = re.match(r"^%s_staged_bin_(\S+)$" % img, role)
        if m:
            staged[m.group(1)] = v
    if not staged or set(dumps) != set(staged):
        problems.append("the guest's dumps %s are not the record's staged files %s" % (sorted(dumps), sorted(staged)))
    for n in sorted(set(dumps) & set(staged)):
        size, data = dumps[n]
        if data is None or len(data) != size or sha(data) != staged[n][1] or len(data) != staged[n][2]:
            problems.append("the guest's %s is not the record's staged file" % n)
    out("%s: image=%s (%s) serial.log sha256=%s bytes=%d; build record sha256=%s" % (
        name, img, CONFIG[img], sha(serial), len(serial), sha(build)))
    if problems:
        out("%s.inputs=INCONCLUSIVE %s" % (name, "; ".join(problems)))
        return img, {}, False
    out("%s.inputs=PASS serial.log, image and every dumped file are the records' (%d dumps: %s)" % (
        name, len(dumps), " ".join(sorted(dumps))))
    # ---- complete
    secs, ended, done = sections(keep)
    lab = secs.get("lab_test", [])
    why = list(sproblems)
    if done != 1:
        why.append("DONE lines %d" % done)
    if "lab_test" not in ended:
        why.append("lab_test's section did not end")
    for r in ROWS:
        if len([l for l in lab if l.startswith("TEST %s " % r)]) != 1:
            why.append("not one TEST %s line" % r)
        if "simd.%s" % r not in ended:
            why.append("simd.%s did not end" % r)
    if len([l for l in lab if l.startswith("TESTS ")]) != 1:
        why.append("not one TESTS line")
    kr = [l for l in lab if l.startswith("KTRACE-ROWS")]
    if kr != ["KTRACE-ROWS %s" % IMAGES[img]]:
        why.append("KTRACE-ROWS lines %s" % kr)
    krow = [l for l in lab if l.startswith("KTRACE row=")]
    if img == "e5u":
        if krow or kdumps:
            why.append("%d KTRACE row line(s) and kernel-trace dumps %s in a tracing-off run" % (len(krow), sorted(kdumps)))
    else:
        for r in ROWS:
            ls = [l for l in krow if l.startswith("KTRACE row=%s " % r)]
            m = re.match(r"^KTRACE row=%s state=(\S+) .*kev_bytes=(-?\d+) kev_sha256=(\S+)" % r, ls[0]) if len(ls) == 1 else None
            kd = kdumps.get(r)
            if m is None or m.group(1) != "ok":
                why.append("row %s: KTRACE row lines %s" % (r, [l[:80] for l in ls]))
            elif kd is None or kd[1] is None or len(kd[1]) != kd[0] or kd[0] != int(m.group(2)) or sha(kd[1]) != m.group(3):
                why.append("row %s: no kernel-trace dump of kev_bytes=%s kev_sha256=%s" % (r, m.group(2), m.group(3)[:16]))
        extra = sorted(set(kdumps) - set(ROWS))
        if extra or len(krow) != len(ROWS):
            why.append("KTRACE row lines %d, kernel-trace dumps of other rows %s" % (len(krow), extra))
    if why:
        out("%s.complete=INCONCLUSIVE the run is not the design's or did not complete: %s" % (name, "; ".join(why)))
        return img, {}, False
    out("%s.complete=PASS one DONE; lab_test and simd.M1-M5 ended; %s; %s" % (
        name, kr[0], [l for l in lab if l.startswith("TESTS ")][0]))
    # ---- the judged form and the driver's verdicts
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
    run = check.judge_run(jd, ROWS)
    run["gate_ran"] = False
    rows = {}
    for entry in run["rows"]:
        r = entry["row"]
        try:
            rows[r] = judge_row(entry, secs["simd.%s" % r])
        except Unreadable as e:
            out("%s.%s=UNREADABLE %s" % (name, r, e))
            continue
        f = rows[r]
        out("%s.%s: cells %s (%s); lateness max %s at cycle %d, p99 %s, cycles over 5 ms %d; spans %s; %s" % (
            name, r, " ".join("%s=%s" % (k, f["cells"].get(k)) for k in RULES), LABEL, ms(f["max"]), f["max_k"],
            ms(f["p99"]), len(f["over"]), " ".join("%s=1..%d" % (k, b) for k, (a, b) in sorted(f["spans"].items())),
            "WITHHELD (%s)" % ", ".join("%s: cycle %d" % kv for kv in sorted(f["withheld"].items()))
            if f["withheld"] else "not withheld"))
    if run["errors"]:
        out("%s: data: the checker failed on %d rule(s) or row(s)" % (name, run["errors"]))
    return img, rows, True


def config_lines(x, runs, out):
    """Per-configuration data; returns (readable rows, withheld rows, per-row stats)."""
    allrows = [(n, r, f) for n, (img, rows, ok) in runs.items() if img == x for r, f in sorted(rows.items())]
    names = [n for n, (img, rows, ok) in runs.items() if img == x]
    out("e5.%s: %s: runs %d (%s)" % (x, CONFIG[x], len(names), " ".join(names) or "none"))
    if not allrows:
        out("e5.%s: no readable row" % x)
        return [], [], {}
    vals = [v for _, _, f in allrows for v in f["late"].values()]
    top = max(allrows, key=lambda t: t[2]["max"])
    withheld = [(n, r, f) for n, r, f in allrows if f["withheld"]]
    over = [(n, r, f) for n, r, f in allrows if f["over"]]
    out("e5.%s: readable rows %d; judged cycles %d; largest lateness %s (%s %s cycle %d); p99 %s; rows with a cycle "
        "over 5 ms %d; rows withheld %d%s" % (
            x, len(allrows), len(vals), ms(top[2]["max"]), top[0], top[1], top[2]["max_k"], ms(pct(vals, 0.99)),
            len(over), len(withheld), "" if not withheld else ": " + "; ".join(
                "%s %s (%s)" % (n, r, ", ".join("%s cycle %d" % kv for kv in sorted(f["withheld"].items())))
                for n, r, f in withheld)))
    per = {}
    for r in ROWS:
        fs = [f for _, rr, f in allrows if rr == r]
        if fs:
            per[r] = (max(f["max"] for f in fs), median([f["p99"] for f in fs]), len(fs))
            out("e5.%s.%s: runs %d; largest lateness %s; median of the runs' p99 %s" % (
                x, r, per[r][2], ms(per[r][0]), ms(per[r][1])))
    per["all"] = (max(vals), pct(vals, 0.99), len(allrows))
    return allrows, withheld, per


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--build", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "q4a", "records",
                                                     "build-q4a.txt"))
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args(argv)
    mark = " (TRIAL: not a record)" if a.trial else ""

    def out(s):
        print(s + mark)

    me = read(os.path.realpath(__file__))
    rc, o = git("rev-parse", "--verify", a.rev + "^{commit}")
    rev = o.decode().strip() if rc == 0 else None
    at_rev = None
    if rev is not None:
        rc, at_rev = git("cat-file", "blob", "%s:%s" % (rev, SELF_PATH))
        at_rev = at_rev if rc == 0 else None
    state = "absent" if at_rev is None else "same" if at_rev == me else "differs"
    out("e5: rev=%s script_sha256=%s script_at_rev=%s" % (rev, sha(me), state))
    if not a.trial and state != "same":
        print("E5=INCONCLUSIVE readout_not_at_rev (this file is not the blob of %s at --rev)" % SELF_PATH)
        return 2
    if rev is None:
        print("E5=INCONCLUSIVE no_rev%s" % mark)
        return 2
    if os.path.lexists(a.work):
        print("E5=INCONCLUSIVE work_exists (%s exists; give a new folder)%s" % (a.work, mark))
        return 2
    os.makedirs(a.work)
    check, tar_sha = load_checker(a.work)
    out("e5: %s archive sha256=%s; evidence_in.run_gate replaced by one that returns no problems (R212)" % (TAG, tar_sha))
    if not reproduce(check, a.work, rev, out):
        print("E5=INCONCLUSIVE driver_not_reproduced%s" % mark)
        return 0
    build = read(a.build)
    if not build:
        out("e5: the build record is missing or empty")
        print("E5=INCONCLUSIVE no_build_record%s" % mark)
        return 0
    btext = build.decode("utf-8", "replace")
    bfiles = record_files(btext)
    man = read(os.path.join(os.path.dirname(a.build), "clone-deploy-manifest.txt"))
    cm = bfiles.get("clone_manifest")
    manifest = man if man is not None and cm is not None and sha(man) == cm[1] and len(man) == cm[2] else None
    runs = {}
    for folder in a.run:
        name = os.path.basename(os.path.normpath(folder))
        if name in runs:
            out("e5: %s given twice; judged once" % name)
            continue
        runs[name] = judge_run(check, folder, build, btext, bfiles, manifest, a.work, out)
    u_rows, u_withheld, u_per = config_lines("e5u", runs, out)
    t_rows, t_withheld, t_per = config_lines("e5t", runs, out)
    for r in ROWS + ["all"]:
        if r in u_per and r in t_per:
            out("e5: data: tracing overhead %s (e5t minus e5u): p99 %+.3f ms, largest lateness %+.3f ms" % (
                r if r != "all" else "all rows", (t_per[r][1] - u_per[r][1]) / 1e6, (t_per[r][0] - u_per[r][0]) / 1e6))
    u_runs = [n for n, (img, rows, ok) in runs.items() if img == "e5u"]
    u_ok = [n for n, (img, rows, ok) in runs.items() if img == "e5u" and ok and len(rows) == len(ROWS)]
    if len(u_withheld) >= 2:
        c3 = "FAIL"
        why = "%d rows withheld (at most 1 in 30)" % len(u_withheld)
    elif len(u_runs) != C3_RUNS or len(u_ok) != C3_RUNS:
        c3 = "INCONCLUSIVE"
        why = "%d tracing-off runs given, %d with inputs and complete met and all 5 rows readable (6 needed)" % (
            len(u_runs), len(u_ok))
    else:
        c3 = "PASS"
        why = "%d of %d rows withheld (at most 1 in 30)" % (len(u_withheld), len(u_rows))
    out("E5.c3=%s %s" % (c3, why))
    out("E5=%s (stop Q4a: condition c3 only; the hog conditions are stop Q4b's)" % ("FAIL" if c3 == "FAIL" else
                                                                                     "INCONCLUSIVE"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

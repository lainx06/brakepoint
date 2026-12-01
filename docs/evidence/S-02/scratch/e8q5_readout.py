#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186; docs/evidence/S-02/plan.md section 3, "E8"; pass condition R299, Q6).

Stop Q5 (R314 Q-Q4a-6): this file is docs/evidence/S-02/scratch/e8_readout.py (ebde21b, the readings R311 ruled on)
with only its own path, the build record it reads (build-q5b.txt, ending build_q5b=OK) and the run folders' place
(~/s02-scratch/q5b) changed. Every reading below is unchanged.

E8: libsecpolev beside tracelogger. Reads the two run folders of block-q5b.sh (~/s02-scratch/q5b/runs/e8a-<UTC> and
e8b-<UTC>: serial.log and run.txt, written by docs/evidence/S-02/q5/e8-run-q5.sh) and the build record
(~/s02-scratch/q5b/records/build-q5b.txt, written by docs/evidence/S-02/q5/build-q5b.sh). Read only; no QEMU, no
network, no AI; stdlib only. git runs by its absolute path with an environment built for it, read commands only.

Usage (repository root):
  python3 -I -B docs/evidence/S-02/scratch/e8q5_readout.py --rev <commit> --run-a <e8a folder> --run-b <e8b folder>
      [--build <record>]
  --trial: for the builder's tries on synthetic folders only: the rev check is skipped and every line says TRIAL; a
           trial is a try of this script, never a record.
Without --trial it gives no verdict unless this file is the blob of docs/evidence/S-02/scratch/e8q5_readout.py at --rev.

The pass condition (approved as written by R299): "A matching secpolev event": a CUSTOM_PERM event with the DENIED
flag, the DENIED line's pid and type name, and the permission its device maps to (sim_motor:write for motor,
sim_ctl:open for ctl), during row C9. "No event is dropped": the header offers no drop report (F7), so it is read as: no
ERROR event, END reached after secpolev_shutdown(), and the monitor's DENIED CUSTOM_PERM events for the two permissions
equal simd's DENIED lines for them over the whole run in number (Q6). PASS: both hold in run E8a (C9 traced, monitor
beside tracelogger). FAIL: a DENIED line has no match, the counts differ, an ERROR event comes, or secpolev_init() fails
beside tracelogger. INCONCLUSIVE: the run does not complete or C9's records are missing. Run E8b (no row traced) is
reported beside it; it decides nothing alone (R299 Q6).

Readings, fixed before any run (stop-q3.md section 4; those marked [Q] wait for the lead's ruling on stop Q3):
- inputs (each run): serial.log's SHA-256 and size are run.txt's; run.txt's build record SHA-256 is the record's; the
  record says build_q5b=OK and trial=SAME; run.txt names its image (e8a or e8b) and the image files it booted are the
  record's for that image; the guest's od dumps are exactly the record's staged bin/ and lib/ files of that image, each
  with its SHA-256 and size, and that image's e8_monitor, lab_test and libsecpolev.so.1 are the record's built ones.
  Anything else: the run is INCONCLUSIVE (it is not tied to the committed code).
- complete (each run): exactly one DONE line; the env, e8_start, lab_test and e8_run sections each begin once and end;
  lab_test printed one TEST C9 line and one TESTS line; the simd.C9 section begins and ends; the env line
  "e8 ktrace-rows:" names the image's rows (C9 in e8a, none in e8b) and "e8 secpolgenerate: absent". Anything else:
  INCONCLUSIVE. A line of the monitor's section in no documented form is UNREADABLE: INCONCLUSIVE.
- rows (each run): e8a: lab_test's KTRACE-ROWS line is "KTRACE-ROWS C9". e8b: it is "KTRACE-ROWS none", with no KTRACE
  row line and no kernel-trace dump. Anything else: INCONCLUSIVE (the run is not the design's).
- traced [Q] (e8a): "C9 traced, monitor beside tracelogger" holds when lab_test's one "KTRACE row=C9" line says
  state=ok and the run holds the C9 kernel-trace dump with that line's kev_bytes and kev_sha256. state=ok with no such
  dump: INCONCLUSIVE. Any other state: FAIL (tracelogger did not trace C9 while the monitor ran), lab_test's KTRACE-LOG
  C9 lines shown as data.
- init: the monitor's "E8MON init rc=0": else FAIL (secpolev_init() failed; in e8a the monitor starts before lab_test,
  so before C9's tracelogger).
- end ("no event is dropped", R299 Q6): the monitor's section ends with rc=0, its stop line names signal 15 with
  shutdown_rc=0, its end line says how=end (not error: no ERROR event), and e8_run says how=term (it was not killed).
  Else FAIL.
- dropped [Q]: secpolev_get_dropped_count() read 0 after every event and after END (EV dropped=0, end line
  dropped_last=0 and dropped_after_end=0). Else FAIL. The header has this count (secpolev.h, the
  secpolev_get_dropped_count() declaration); plan F7, which said it has none, was wrong (stop-q3.md section 1).
- match (C9): every DENIED line of the simd.C9 section has its own custom_perm EV with denied=1, its pid, ptype = its
  type and class:perm = its device's permission: per (pid, type, permission), the events are at least the lines. Else
  FAIL, naming the line.
- counts (whole run): over every simd.* section, the DENIED lines with device=motor equal the EVs with denied=1 and
  sim_motor:write, and those with device=ctl the EVs with denied=1 and sim_ctl:open, in number. Else FAIL.
- Data, never a verdict: the granted custom_perm events (denied=0) by process type and permission (a granted check
  that simd does not record is listed, not counted: R299 Q6), the denied ability tests, the path events, the monitor's
  start line (its priority), and the TEST C9 line.
A run's verdict: INCONCLUSIVE if inputs, complete or rows is not met; else FAIL if any reading is FAIL; else
INCONCLUSIVE if any is INCONCLUSIVE; else PASS. E8 is E8a's verdict (R299 Q6); E8b is printed beside it.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

GIT = "/usr/bin/git"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))))
SELF_PATH = "docs/evidence/S-02/scratch/e8q5_readout.py"
PERM = {"motor": ("sim_motor", "write"), "ctl": ("sim_ctl", "open")}
ROWS = {"e8a": "C9", "e8b": "none"}
TOK = r"[!-~]+"
EV_HEAD = (r"^EV seq=(\d+) kind=(custom_perm|path_attach|path_link|ability) flags=0x([0-9a-f]+) denied=([01]) "
           r"cycles=(\d+) pid=(-?\d+) name=(%s) ptype=(%s)" % (TOK, TOK))
EV_RES = {
    "custom_perm": re.compile(EV_HEAD + r" class=(%s) perm=(%s) otype=(%s) info_rc=(-?\d+) dropped=(\d+)$" % (
        TOK, TOK, TOK)),
    "path": re.compile(EV_HEAD + r" path=(%s) status=(-?\d+) info_rc=(-?\d+) dropped=(\d+)$" % TOK),
    "ability": re.compile(EV_HEAD + r" aid=(\d+) ability=(%s) aflags=0x([0-9a-f]+) start=(\d+) end=(\d+) "
                                    r"info_rc=(-?\d+) dropped=(\d+)$" % TOK),
}
EV_OTHER = re.compile(r"^EV seq=(\d+) kind=other type=(-?\d+) flags=0x([0-9a-f]+) dropped=(\d+)$")
MON_RES = [
    re.compile(r"^E8MON start pid=\d+ prio=-?\d+ sched=-?\d+ buffers=\d+ flush_ms=\d+ cycles_per_sec=\d+$"),
    re.compile(r"^E8MON init rc=(-?\d+) errno=(-?\d+)\((\w+)\)$"),
    re.compile(r"^E8MON ready$"),
    re.compile(r"^E8MON stop signal=(\d+|none) flush_rc=(-?\d+) shutdown_rc=(-?\d+) shutdown_errno=(-?\d+)\((\w+)\)$"),
    re.compile(r"^E8MON end how=(end|error|init_failed) events=(\d+) custom=(\d+) custom_denied=(\d+) path=(\d+) "
               r"ability=(\d+) ability_denied=(\d+) other=(\d+) dropped_last=(\d+) dropped_after_end=(\d+) "
               r"ab_overflow=(\d+)$"),
    re.compile(r"^AB ptype=(%s) ability=(%s) denied=([01]) count=(\d+)$" % (TOK, TOK)),
    re.compile(r"^E8MON usage: .*$"),
    re.compile(r"^E8MON (sigmask failed|stopper thread failed)$"),
]
DENIED_RE = re.compile(r"^DENIED (\d+) device=(motor|ctl) pid=(\d+) type=(\S+) result=(\S+) writer_held=([01])$")
KTRACE_RE = re.compile(r"^KTRACE row=C9 state=(\S+) .*kev_bytes=(-?\d+) kev_sha256=(\S+)")


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
    p = subprocess.run([GIT, "-C", ROOT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=120)
    return p.returncode, p.stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def parse_serial(text):
    """(sections, ended, dumps, kdumps, done_count, problems): sections {name: [lines]}, ended {name: rc}, dumps and
    kdumps {name: (size, bytes or None)}; a trailing CR is removed from every line (CLAUDE.md, T-01b)."""
    secs, ended, dumps, kdumps, problems = {}, {}, {}, {}, []
    cur, dump, hexbuf, done = None, None, [], 0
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
            if cur is not None:
                problems.append("line %d: a dump inside section %s" % (n, cur))
            dump = (m.group(1), m.group(2), int(m.group(3)))
            continue
        if line.startswith("=== CRASHLAB DONE"):
            done += 1
            continue
        m = re.match(r"^=== CRASHLAB BEGIN (\S+)$", line)
        if m:
            if cur is not None and cur != "e8_monitor":
                problems.append("line %d: BEGIN %s inside open section %s" % (n, m.group(1), cur))
            # an e8_monitor section left open (the monitor killed before its END line) is the monitor's own record,
            # judged by the end reading, not a fault of the run's log
            if m.group(1) in secs:
                problems.append("line %d: a second section %s" % (n, m.group(1)))
            cur = m.group(1)
            secs[cur] = []
            continue
        m = re.match(r"^=== CRASHLAB END (\S+) rc=(-?\d+)$", line)
        if m:
            if m.group(1) != cur:
                problems.append("line %d: END %s outside its section" % (n, m.group(1)))
            else:
                ended[cur] = int(m.group(2))
            cur = None
            continue
        if cur is not None:
            secs[cur].append(line)
    if dump is not None:
        problems.append("the %s of %s never ended" % (dump[0], dump[1]))
    if cur is not None and cur != "e8_monitor":
        problems.append("section %s never ended" % cur)
    return secs, ended, dumps, kdumps, done, problems


def record_files(text):
    """{role: (path, sha256, bytes)} of `file <role> <path> sha256=<h> bytes=<n>` lines."""
    out = {}
    for line in text.split("\n"):
        m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", line)
        if m:
            out[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
    return out


def judge_run(x, folder, build, btext, bfiles, out):
    """One run's readings; prints them through out(); returns its verdict."""
    res = {}

    def r(name, verdict, why):
        res[name] = verdict
        out("%s.%s=%s %s" % (x, name, verdict, why))

    serial = read(os.path.join(folder, "serial.log"))
    runtxt = read(os.path.join(folder, "run.txt"))
    if not serial or not runtxt:
        r("inputs", "INCONCLUSIVE", "serial.log or run.txt is missing or empty")
        return finish(x, res, out)
    rtext = runtxt.decode("utf-8", "replace")
    rk = dict(l.split("=", 1) for l in rtext.split("\n") if re.match(r"^\w+=", l))
    rfiles = record_files(rtext)
    problems = []
    out("%s: run=%s serial.log sha256=%s bytes=%d; run.txt says sha256=%s bytes=%s image=%s; build record sha256=%s "
        "(run.txt: %s)" % (x, os.path.basename(os.path.normpath(folder)), sha(serial), len(serial),
                           rk.get("serial_sha256"), rk.get("serial_bytes"), rk.get("image"), sha(build),
                           rk.get("build_record_sha256")))
    if rk.get("serial_sha256") != sha(serial) or rk.get("serial_bytes") != str(len(serial)):
        problems.append("serial.log is not the file run.txt records")
    if rk.get("build_record_sha256") != sha(build):
        problems.append("the build record is not the one run.txt names")
    if rk.get("image") != x:
        problems.append("run.txt does not name image %s" % x)
    if not re.search(r"^build_q5b=OK$", btext, re.M) or not re.search(r"^trial=SAME$", btext, re.M):
        problems.append("the build record does not say build_q5b=OK and trial=SAME")
    for role in ("ifs", "vmdk", "disk"):
        k = "%s_%s" % (x, role)
        if k not in bfiles or k not in rfiles or bfiles[k][1:] != rfiles[k][1:]:
            problems.append("the booted %s is not the build record's" % k)
    secs, ended, dumps, kdumps, done, sproblems = parse_serial(serial.decode("latin-1"))
    staged = {}
    for role, v in bfiles.items():
        m = re.match(r"^%s_staged_(bin|lib)_(\S+)$" % x, role)
        if m:
            staged[m.group(2)] = v
    if not staged or set(dumps) != set(staged):
        problems.append("the guest's dumps %s are not the record's staged files %s" % (sorted(dumps), sorted(staged)))
    for name in sorted(set(dumps) & set(staged)):
        size, data = dumps[name]
        if data is None or len(data) != size or sha(data) != staged[name][1] or len(data) != staged[name][2]:
            problems.append("the guest's %s is not the record's staged file" % name)
    for name, role in (("e8_monitor", "e8_monitor_bin"), ("lab_test", "e8_lab_test_bin"),
                       ("libsecpolev.so.1", "e8_libsecpolev")):
        if name not in staged or role not in bfiles or staged[name][1:] != bfiles[role][1:]:
            problems.append("the image's %s is not the record's %s" % (name, role))
    if problems:
        r("inputs", "INCONCLUSIVE", "; ".join(problems))
        return finish(x, res, out)
    r("inputs", "PASS", "serial.log, image and every dumped file are the records' (%d dumps: %s)" % (
        len(dumps), " ".join(sorted(dumps))))
    # ---- complete
    miss = [s for s in ("env", "e8_start", "lab_test", "e8_run", "simd.C9") if s not in ended]
    lab = secs.get("lab_test", [])
    t9 = [l for l in lab if l.startswith("TEST C9 ")]
    tt = [l for l in lab if l.startswith("TESTS ")]
    env = secs.get("env", [])
    want_rows = "e8 ktrace-rows: %s" % ROWS[x]
    why = []
    if done != 1:
        why.append("DONE lines %d" % done)
    if sproblems:
        why.append("; ".join(sproblems))
    if miss:
        why.append("no ended section %s" % " ".join(miss))
    if len(t9) != 1 or len(tt) != 1:
        why.append("TEST C9 lines %d, TESTS lines %d" % (len(t9), len(tt)))
    if env.count(want_rows) != 1 or env.count("e8 secpolgenerate: absent") != 1:
        why.append("the env section has not one '%s' and one 'e8 secpolgenerate: absent' line" % want_rows)
    mon = secs.get("e8_monitor")
    unread = [l for l in (mon or []) if not (any(rx.match(l) for rx in MON_RES) or EV_OTHER.match(l) or
                                               any(rx.match(l) for rx in EV_RES.values()))]
    if mon is None:
        why.append("no e8_monitor section")
    elif unread:
        why.append("UNREADABLE e8_monitor line(s): %s" % unread[:3])
    if why:
        r("complete", "INCONCLUSIVE", "the run did not complete: %s" % "; ".join(why))
        return finish(x, res, out)
    r("complete", "PASS", "one DONE; env, e8_start, lab_test, e8_run, simd.C9 ended; %s" % t9[0][:120])
    # ---- rows
    kr = [l for l in lab if l.startswith("KTRACE-ROWS")]
    krow = [l for l in lab if l.startswith("KTRACE row=")]
    if x == "e8a":
        ok = kr == ["KTRACE-ROWS C9"]
    else:
        ok = kr == ["KTRACE-ROWS none"] and not krow and not kdumps
    if not ok:
        r("rows", "INCONCLUSIVE", "the run is not the design's: %s, %d KTRACE row line(s), kernel dumps %s" % (
            kr, len(krow), sorted(kdumps)))
        return finish(x, res, out)
    r("rows", "PASS", "%s%s" % (kr[0], "" if x == "e8a" else ", no KTRACE row line, no kernel-trace dump"))
    # ---- traced [Q] (e8a)
    if x == "e8a":
        m = [KTRACE_RE.match(l) for l in krow]
        m = [y for y in m if y]
        logs = [l for l in lab if l.startswith("KTRACE-LOG C9 ")]
        if len(m) != 1 or len(krow) != 1:
            r("traced", "INCONCLUSIVE", "KTRACE row lines: %s" % [l[:100] for l in krow])
        elif m[0].group(1) != "ok":
            r("traced", "FAIL", "KTRACE row=C9 state=%s: tracelogger did not trace C9 while the monitor ran; "
              "tracelogger's lines: %s" % (m[0].group(1), [l[len("KTRACE-LOG C9 "):] for l in logs]))
        else:
            kd = kdumps.get("C9")
            good = (kd is not None and kd[1] is not None and len(kd[1]) == kd[0] == int(m[0].group(2)) and
                    sha(kd[1]) == m[0].group(3))
            if good:
                r("traced", "PASS", "KTRACE row=C9 state=ok kev_bytes=%s; its dump is that file" % m[0].group(2))
            else:
                r("traced", "INCONCLUSIVE", "state=ok, but the run holds no C9 dump of kev_bytes=%s kev_sha256=%s" % (
                    m[0].group(2), m[0].group(3)))
    # ---- the monitor
    lines = {k: [l for l in mon if rx.match(l)] for k, rx in (
        ("init", MON_RES[1]), ("stop", MON_RES[3]), ("end", MON_RES[4]), ("start", MON_RES[0]))}
    out("%s: data: %s" % (x, lines["start"]))
    init = MON_RES[1].match(lines["init"][0]) if len(lines["init"]) == 1 else None
    if init is None:
        r("init", "INCONCLUSIVE", "init lines: %s" % lines["init"])
        return finish(x, res, out)
    if init.group(1) != "0":
        r("init", "FAIL", "secpolev_init() failed: %s" % lines["init"][0])
        return finish(x, res, out)
    r("init", "PASS", lines["init"][0])
    stop = MON_RES[3].match(lines["stop"][0]) if len(lines["stop"]) == 1 else None
    end = MON_RES[4].match(lines["end"][0]) if len(lines["end"]) == 1 else None
    run_l = [l for l in secs["e8_run"] if l.startswith("e8_monitor rc=")]
    good = (stop is not None and end is not None and ended.get("e8_monitor") == 0 and stop.group(1) == "15" and
            stop.group(3) == "0" and end.group(1) == "end" and len(run_l) == 1 and
            re.match(r"^e8_monitor rc=0 how=term$", run_l[0]) is not None)
    r("end", "PASS" if good else "FAIL", "%s; %s; section rc=%s; %s" % (
        lines["stop"], lines["end"], ended.get("e8_monitor"), run_l))
    evs = []
    for l in mon:
        for kind, rx in EV_RES.items():
            mm = rx.match(l)
            if mm:
                evs.append((kind, mm))
    oth = [EV_OTHER.match(l) for l in mon if EV_OTHER.match(l)]
    drops = [int(mm.groups()[-1]) for _, mm in evs] + [int(o.group(4)) for o in oth]
    if end is not None:
        drops += [int(end.group(9)), int(end.group(10))]
    r("dropped", "PASS" if end is not None and not any(drops) else "FAIL",
      "secpolev_get_dropped_count() after %d events and END: largest %d%s" % (
          len(evs) + len(oth), max(drops) if drops else -1, "" if end is not None else "; no end line"))
    cps = [(mm.group(4), mm.group(6), mm.group(8), mm.group(9), mm.group(10)) for kind, mm in evs
           if kind == "custom_perm"]
    # ---- match (C9)
    den9 = [DENIED_RE.match(l) for l in secs["simd.C9"] if l.startswith("DENIED ")]
    bad9 = [l for l in secs["simd.C9"] if l.startswith("DENIED ") and not DENIED_RE.match(l)]
    if bad9 or not den9:
        r("match", "INCONCLUSIVE", "simd.C9: %d DENIED line(s) in no documented form, %d readable" % (
            len(bad9), len(den9)))
    else:
        need = {}
        for d in den9:
            key = (d.group(3), d.group(4)) + PERM[d.group(2)]
            need[key] = need.get(key, 0) + 1
        have = {}
        for c in cps:
            if c[0] == "1":
                key = (c[1], c[2], c[3], c[4])
                have[key] = have.get(key, 0) + 1
        short = {k: (n, have.get(k, 0)) for k, n in need.items() if have.get(k, 0) < n}
        r("match", "FAIL" if short else "PASS",
          "C9's %d DENIED line(s) by (pid, type, class, perm): %s; events with denied=1 for them: %s%s" % (
              len(den9), sorted(need.items()), sorted((k, have.get(k, 0)) for k in need),
              "" if not short else "; short: %s" % sorted(short.items())))
    # ---- counts (whole run)
    tot = {"motor": 0, "ctl": 0}
    badall = 0
    for name, ls in secs.items():
        if name.startswith("simd."):
            for l in ls:
                if l.startswith("DENIED "):
                    d = DENIED_RE.match(l)
                    if d:
                        tot[d.group(2)] += 1
                    else:
                        badall += 1
    evn = {dev: sum(1 for c in cps if c[0] == "1" and (c[3], c[4]) == PERM[dev]) for dev in PERM}
    if badall:
        r("counts", "INCONCLUSIVE", "%d DENIED line(s) in no documented form" % badall)
    else:
        r("counts", "PASS" if tot == evn else "FAIL",
          "DENIED lines over every simd section: motor %d, ctl %d; denied events: sim_motor:write %d, sim_ctl:open %d" % (
              tot["motor"], tot["ctl"], evn["motor"], evn["ctl"]))
    # ---- data
    granted = {}
    for c in cps:
        if c[0] == "0":
            k = "%s %s:%s" % (c[2], c[3], c[4])
            granted[k] = granted.get(k, 0) + 1
    out("%s: data: granted custom_perm events by ptype and permission (listed, not counted: R299 Q6): %s" % (
        x, sorted(granted.items()) or "none"))
    out("%s: data: denied ability tests: %s" % (x, [l[:160] for l in mon if l.startswith("EV ") and
                                                     " kind=ability " in l][:20]))
    out("%s: data: path events %d, other events %d" % (x, sum(1 for k, _ in evs if k == "path"), len(oth)))
    return finish(x, res, out)


def finish(x, res, out):
    vs = list(res.values())
    v = "FAIL" if "FAIL" in vs else "INCONCLUSIVE" if "INCONCLUSIVE" in vs or not vs else "PASS"
    out("E8%s=%s" % (x[2:], v))
    return v


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--run-a", required=True)
    ap.add_argument("--run-b", required=True)
    ap.add_argument("--build", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "q5b", "records",
                                                     "build-q5b.txt"))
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
    out("e8: rev=%s script_sha256=%s script_at_rev=%s" % (rev, sha(me), state))
    if not a.trial and state != "same":
        print("E8=INCONCLUSIVE readout_not_at_rev (this file is not the blob of %s at --rev)" % SELF_PATH)
        return 2
    build = read(a.build)
    if not build:
        out("e8: the build record is missing or empty")
        out("E8a=INCONCLUSIVE")
        out("E8b=INCONCLUSIVE")
        out("E8=INCONCLUSIVE (E8a's verdict, R299 Q6; E8b=INCONCLUSIVE beside it)")
        return 0
    btext = build.decode("utf-8", "replace")
    bfiles = record_files(btext)
    va = judge_run("e8a", a.run_a, build, btext, bfiles, out)
    vb = judge_run("e8b", a.run_b, build, btext, bfiles, out)
    out("E8=%s (E8a's verdict, R299 Q6; E8b=%s beside it)" % (va, vb))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

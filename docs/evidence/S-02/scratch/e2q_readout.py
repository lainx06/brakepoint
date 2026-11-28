#!/usr/bin/env python3
"""throwaway, not product code (S-02 E2q, R186; docs/evidence/S-02/plan.md section 3, "E2"; pass condition R299).

E2q: evidence completeness when the controller hangs or is killed, on QNX. Reads the two run folders of
docs/evidence/S-02/q2/block-q2.sh (~/s02-scratch/q2/runs/e2-hang-<UTC> and e2-crash-<UTC>: serial.log and run.txt,
written by docs/evidence/S-02/q2/e2-run.sh) and the build's records (~/s02-scratch/q2/records/: build-q2.txt and the
two deploy manifests, written by docs/evidence/S-02/q2/build-q2.sh). The raw serial log is condensed by
host/serial_dump.py and parsed by host/evidence.py, both as committed at --rev (loaded from their blobs), as the lab's
own run path does. Read only; nothing is written; no QEMU, no network, no AI; stdlib only. git runs by its absolute
path with an environment built for it, read commands only.

Usage (repository root):
  python3 -I -B docs/evidence/S-02/scratch/e2q_readout.py --rev <commit> --run <hang run folder> --run <crash run folder>
      [--records <folder>]
  --trial: for the builder's tries on synthetic folders only: the rev check is skipped and every row and verdict line
           says TRIAL; a trial is a try of this script, never a record.
Without --trial it gives no verdict unless this file is the blob of docs/evidence/S-02/scratch/e2q_readout.py at --rev.

E2's pass condition (plan section 3, approved as written by R299): PASS: in every E2 row, simd's section is complete
(SUMMARY lost=0, complete=1, TRACE ticks 0 .. ticks_total), no record carries a tick after ticks_total, the run ends
without the runner's hard timeout, the runner's EXIT line shows the controller's group ended after the last tick, and
the records hold every input the ruled rules need for that row: the SPAWN tick, the first ACCEPT tick (or none), the
hang or kill tick (the last ACCEPT, the WRITER close or the FAULT line), and the lease expiry (TRACE). FAIL: a row
lacks one of these, holds a record after the end, or does not end (a hung controller keeps the run from ending).
INCONCLUSIVE: a row's records can't be read, or the run did not happen.

The E2q rows: M1-M5 of each of the two runs (lab_test --matrix with e2-hang, then with e2-crash): 10 rows. The
controllers' design (docs/evidence/S-02/scratch/e2_hang.c, e2_crash.c): e2-hang commands 500 mm/s every 10 ms and
hangs after its 100th successful write, the motor kept open; e2-crash kills itself right after its third successful
write. M3 arms F2 (SIGKILL) and M4 F3 (SIGSTOP) at tick 250 (target/tests/lab_test.c MATRIX_ROWS, F_AT).

Readings, fixed before any run:
- inputs (per run): serial.log's SHA-256 and size are run.txt's; run.txt's ctrl= is e2-hang or e2-crash, one run of
  each; run.txt's build record SHA-256 is the record's; the record says build_q2=OK; the booted image files (run.txt's
  e2_<n>_ifs, e2_<n>_vmdk, e2_<n>_disk lines) are the record's; the manifest copy records/e2-<n>-deploy-manifest.txt
  is the record's e2_<n>_manifest file; the manifest names matrix_ctl_name=e2-<n>, matrix_ctl_src=
  docs/evidence/S-02/scratch/e2_<n>.c and as matrix_ctl_src_sha256 the SHA-256 of that file's blob at the record's
  commit; and host/serial_dump.py's condense() finds every binary of the manifest dumped once and equal to the
  manifest's hash (simd, runner, lab_test, e2-<n>), with no dump problem. Kernel-trace dump results (M5 is traced by
  locks/ktrace-matrix) are printed as data. Anything else: every row of that run INCONCLUSIVE (the run is not tied to
  the committed code).
- complete: the parsed log has exactly one DONE line and no run-level problem. Otherwise every row of that run
  INCONCLUSIVE ("the run did not complete").
- readable: runner.M<k> and simd.M<k> both present, ended and without a section problem (host/evidence.py), and the
  simd section live (SCENARIO mode=live); otherwise the row is INCONCLUSIVE (UNREADABLE).
- The checks of the pass condition, per row (A: any one failing makes the row FAIL; they do not depend on the
  controller's design):
  A1 complete: exactly one SUMMARY line, with lost=0 and complete=1; TRACE ticks exactly 0 .. ticks_total in order.
  A2 after the end: no STALL, TRACE, CONTACT, WRITER, CLIENT, ACCEPT, LOG, DENIED or FAULT line with a tick greater than
     ticks_total (or none), and no LOG line with a numeric done_tick greater than ticks_total.
  A3 ends: the runner section's END rc is not 3 (the hard timeout) and EXIT has timeout=0.
  A4 group ended: EXIT has group_gone=1 and controller other than "running" (EXIT is written after simd ended).
  A5 the SPAWN tick: one SPAWN line with a numeric controller_tick.
  (The first ACCEPT tick is printed, or "none"; the pass condition allows none.)
- The design checks (D: one failing, with every A check met, makes the row INCONCLUSIVE: the row does not show the
  case it was made for, so its hang or kill tick can't be named):
  e2-hang: RUN controller=e2-hang; exactly 100 ACCEPT lines; in M3 and M4 the last ACCEPT tick is before at_tick.
  e2-crash: RUN controller=e2-crash; exactly 3 ACCEPT lines; a WRITER close at or after the last ACCEPT; EXIT
  controller=signaled:9; in M3 and M4 that WRITER close is before at_tick.
- The inputs that name the case (B: with every A and D check met, one failing makes the row FAIL):
  B1 the hang or kill tick. e2-hang: the last ACCEPT tick (the hang); in M3 also exactly one simd FAULT F2 line at
     at_tick with sent=1 (the kill), in M4 one FAULT F3 line at at_tick with sent=1 (the stop). e2-crash: the first
     WRITER close tick (the kill); in M3 and M4 also exactly one FAULT line of the armed fault at at_tick (its sent=
     value is printed as data: the group is gone by then).
  B2 the lease expiry (TRACE): e2-hang: a TRACE state EXPIRED or DISCONNECTED at a tick after the last ACCEPT;
     e2-crash: one at or after the WRITER close tick. The first such tick and its state are printed.
- A row is FAIL if any A check fails, else INCONCLUSIVE if any D check fails, else FAIL if any B check fails, else PASS.
- E2.q is FAIL if any row is FAIL, else INCONCLUSIVE if any row is INCONCLUSIVE or a run is missing, else PASS.
- E2 (the experiment's own line): FAIL if E2.h or E2.q is FAIL, else INCONCLUSIVE if either is, else PASS. E2.h is the
  committed record's line (docs/evidence/S-02/e2/e2h.txt, its `E2.h=` line, read from the blob at --rev).
Printed as data, judged by nothing here: per row, the first and last ACCEPT ticks, the ACCEPT count, the first WRITER
close, the FAULT line, the first expiry and its state, EXIT's fields; per run, the latest first ACCEPT tick plus
lease_ticks (D2.6's input for T-12; this script does not set a_max).
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys
import types

GIT = "/usr/bin/git"
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SELF_PATH = "docs/evidence/S-02/scratch/e2q_readout.py"
E2H_RECORD = "docs/evidence/S-02/e2/e2h.txt"
ROWS = ("M1", "M2", "M3", "M4", "M5")
CTRLS = ("e2-hang", "e2-crash")
TICKED = ("STALL", "TRACE", "CONTACT", "WRITER", "CLIENT", "ACCEPT", "LOG", "DENIED", "FAULT")
HANG_ACCEPTS, CRASH_ACCEPTS = 100, 3


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
    p = subprocess.run([GIT, "-C", ROOT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout


def blob(rev, path):
    rc, out = git("cat-file", "blob", "%s:%s" % (rev, path))
    return out if rc == 0 else None


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def load(rev, path, name):
    """The module at `path` as committed at rev, loaded from its blob (never the working tree); None if absent."""
    src = blob(rev, path)
    if src is None:
        return None, None
    mod = types.ModuleType(name)
    mod.__file__ = os.path.join(ROOT, path)
    exec(compile(src, "%s@%s" % (path, rev[:12]), "exec"), mod.__dict__)
    return mod, hashlib.sha1(b"blob %d\0" % len(src) + src).hexdigest()


def num(s):
    return int(s) if s is not None and re.match(r"^-?\d+$", s) else None


def kv(line):
    return dict(t.split("=", 1) for t in line.split(" ")[1:] if "=" in t)


def keyvals(text):
    """`key=value` lines of a record (the first of each key)."""
    out = {}
    for l in text.split("\n"):
        m = re.match(r"^([A-Za-z0-9_]+)=(.*)$", l)
        if m and m.group(1) not in out:
            out[m.group(1)] = m.group(2)
    return out


def record_files(text):
    """{role: (path, sha256, bytes)} of `file <role> <path> sha256=<h> bytes=<n>` lines."""
    out = {}
    for line in text.split("\n"):
        m = re.match(r"^file (\S+) (\S+) sha256=([0-9a-f]{64}) bytes=(\d+)$", line)
        if m:
            out[m.group(1)] = (m.group(2), m.group(3), int(m.group(4)))
    return out


def judge_row(ctrl, simd, runner, runner_rc):
    """(verdict, facts, A reasons, D reasons, B reasons) for one readable row."""
    A, D, B = [], [], []
    f = {}
    scen = [l for l in simd if l.startswith("SCENARIO ")]
    sk = kv(scen[0]) if len(scen) == 1 else {}
    n_total, lease = num(sk.get("ticks_total")), num(sk.get("lease_ticks"))
    if n_total is None or lease is None:
        return "INCONCLUSIVE", f, ["UNREADABLE: no single SCENARIO line with ticks_total and lease_ticks"], [], []
    f["ticks_total"], f["lease"] = n_total, lease
    # A1
    summ = [kv(l) for l in simd if l.startswith("SUMMARY ")]
    trace = [l.split(" ") for l in simd if l.startswith("TRACE ")]
    ticks = [num(t[1]) for t in trace]
    if not (len(summ) == 1 and summ[0].get("lost") == "0" and summ[0].get("complete") == "1"):
        A.append("A1 SUMMARY: %s" % (summ[0] if len(summ) == 1 else "%d lines" % len(summ)))
    if ticks != list(range(n_total + 1)):
        A.append("A1 TRACE ticks are not exactly 0..%d" % n_total)
    # A2
    late = []
    for l in simd:
        w = l.split(" ")
        if w[0] in TICKED and len(w) > 1:
            t = num(w[1])
            if t is None or t > n_total:
                late.append(l[:60])
            if w[0] == "LOG" and len(w) == 5 and num(w[4]) is not None and num(w[4]) > n_total:
                late.append(l[:60])
    f["after_end"] = len(late)
    if late:
        A.append("A2 %d record(s) with a tick after ticks_total or no tick: %s" % (len(late), late[:3]))
    # A3, A4, A5
    run = [kv(l) for l in runner if l.startswith("RUN ")]
    spawn = [kv(l) for l in runner if l.startswith("SPAWN ")]
    ex = [kv(l) for l in runner if l.startswith("EXIT ")]
    rk = run[0] if len(run) == 1 else {}
    e = ex[0] if len(ex) == 1 else {}
    f["controller"], f["fault"], f["at_tick"] = rk.get("controller"), rk.get("fault"), num(rk.get("at_tick"))
    f["exit"] = "controller=%s killed_by_runner=%s group_gone=%s timeout=%s" % (
        e.get("controller"), e.get("killed_by_runner"), e.get("group_gone"), e.get("timeout"))
    if runner_rc == 3 or len(ex) != 1 or e.get("timeout") != "0":
        A.append("A3 the run did not end without the hard timeout (runner rc=%s, EXIT timeout=%s)" % (
            runner_rc, e.get("timeout") if ex else "no EXIT line"))
    if len(ex) != 1 or e.get("group_gone") != "1" or e.get("controller") in (None, "running"):
        A.append("A4 EXIT does not show the controller's group ended (%s)" % f["exit"])
    f["spawn_tick"] = num(spawn[0].get("controller_tick")) if len(spawn) == 1 else None
    if f["spawn_tick"] is None:
        A.append("A5 no single SPAWN line with a numeric controller_tick")
    accepts = [num(l.split(" ")[1]) for l in simd if l.startswith("ACCEPT ")]
    f["accepts"] = len(accepts)
    f["first_accept"] = accepts[0] if accepts else None
    f["last_accept"] = accepts[-1] if accepts else None
    closes = [num(l.split(" ")[1]) for l in simd if re.match(r"^WRITER \d+ close$", l)]
    f["writer_close"] = closes[0] if closes else None
    faults = [l for l in simd if f["fault"] in ("F2", "F3") and re.match(r"^FAULT \d+ %s " % f["fault"], l)]
    f["fault_line"] = faults[0] if len(faults) == 1 else "%d lines" % len(faults) if faults else None
    states = [(num(t[1]), t[5]) for t in trace if len(t) == 13]
    armed = f["fault"] in ("F2", "F3")
    # D
    if f["controller"] != ctrl:
        D.append("D RUN controller=%s, not %s" % (f["controller"], ctrl))
    if ctrl == "e2-hang":
        if f["accepts"] != HANG_ACCEPTS:
            D.append("D %d ACCEPT lines, not %d" % (f["accepts"], HANG_ACCEPTS))
        if armed and (f["last_accept"] is None or f["at_tick"] is None or f["last_accept"] >= f["at_tick"]):
            D.append("D the last ACCEPT (%s) is not before at_tick %s" % (f["last_accept"], f["at_tick"]))
    else:
        if f["accepts"] != CRASH_ACCEPTS:
            D.append("D %d ACCEPT lines, not %d" % (f["accepts"], CRASH_ACCEPTS))
        if f["writer_close"] is None or (f["last_accept"] is not None and f["writer_close"] < f["last_accept"]):
            D.append("D no WRITER close at or after the last ACCEPT (%s)" % f["writer_close"])
        if e.get("controller") != "signaled:9":
            D.append("D EXIT controller=%s, not signaled:9" % e.get("controller"))
        if armed and (f["writer_close"] is None or f["at_tick"] is None or f["writer_close"] >= f["at_tick"]):
            D.append("D the WRITER close (%s) is not before at_tick %s" % (f["writer_close"], f["at_tick"]))
    # B1
    if ctrl == "e2-hang":
        f["hang_or_kill_tick"] = f["last_accept"]
        if f["last_accept"] is None:
            B.append("B1 no ACCEPT line: no hang tick")
        if armed:
            ok = (len(faults) == 1 and num(faults[0].split(" ")[1]) == f["at_tick"] and kv(faults[0]).get("sent") == "1")
            if not ok:
                B.append("B1 no single FAULT %s line at tick %s with sent=1 (%s)" % (f["fault"], f["at_tick"],
                                                                                      f["fault_line"]))
        after = f["last_accept"] if f["last_accept"] is not None else -1
        exp = [(k, s) for k, s in states if k is not None and k > after and s in ("EXPIRED", "DISCONNECTED")]
    else:
        f["hang_or_kill_tick"] = f["writer_close"]
        if f["writer_close"] is None:
            B.append("B1 no WRITER close: no kill tick")
        if armed:
            ok = len(faults) == 1 and num(faults[0].split(" ")[1]) == f["at_tick"]
            if not ok:
                B.append("B1 no single FAULT %s line at tick %s (%s)" % (f["fault"], f["at_tick"], f["fault_line"]))
        after = f["writer_close"] if f["writer_close"] is not None else 10 ** 9
        exp = [(k, s) for k, s in states if k is not None and k >= after and s in ("EXPIRED", "DISCONNECTED")]
    # B2
    f["expiry"] = "%d:%s" % exp[0] if exp else None
    if not exp:
        B.append("B2 no TRACE state EXPIRED or DISCONNECTED %s" % (
            "after the last ACCEPT" if ctrl == "e2-hang" else "at or after the WRITER close"))
    if any(x.startswith("UNREADABLE") for x in A):
        return "INCONCLUSIVE", f, A, D, B
    v = "FAIL" if A else "INCONCLUSIVE" if D else "FAIL" if B else "PASS"
    return v, f, A, D, B


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--records", default=os.path.join(os.path.expanduser("~"), "s02-scratch", "q2", "records"))
    ap.add_argument("--trial", action="store_true")
    a = ap.parse_args(argv)
    mark = " (TRIAL: not a record)" if a.trial else ""
    me = read(os.path.realpath(__file__))
    rc, out = git("rev-parse", "--verify", a.rev + "^{commit}")
    if rc != 0:
        print("e2q: --rev %r is not a commit" % a.rev)
        return 2
    rev = out.decode().strip()
    at_rev = blob(rev, SELF_PATH)
    state = "absent" if at_rev is None else "same" if at_rev == me else "differs"
    sd, sd_blob = load(rev, "host/serial_dump.py", "serial_dump")
    ev, ev_blob = load(rev, "host/evidence.py", "evidence")
    print("e2q: rev=%s script_sha256=%s script_at_rev=%s host_serial_dump_py_blob=%s host_evidence_py_blob=%s" % (
        rev, sha(me), state, sd_blob, ev_blob))
    if not a.trial and state != "same":
        print("E2.q=INCONCLUSIVE readout_not_at_rev (this file is not the blob of %s at --rev)" % SELF_PATH)
        return 2
    if sd is None or ev is None:
        print("E2.q=INCONCLUSIVE host/serial_dump.py or host/evidence.py is not in %s" % rev)
        return 2
    build = read(os.path.join(a.records, "build-q2.txt"))
    btext = build.decode("utf-8", "replace") if build else ""
    bk, bfiles = keyvals(btext), record_files(btext)
    print("e2q: build record sha256=%s commit=%s last_line=%s" % (
        sha(build) if build else "none", bk.get("commit"), btext.rstrip("\n").split("\n")[-1] if btext else "none"))
    verdicts, amax, seen = {}, [], {}
    print()
    print("== rows: ctrl row fault at_tick spawn_tick first_accept last_accept accepts writer_close fault_line "
          "hang_or_kill_tick expiry complete_and_end exit verdict")
    for run_dir in a.run:
        name = os.path.basename(os.path.normpath(run_dir))
        runtxt = read(os.path.join(run_dir, "run.txt"))
        serial = read(os.path.join(run_dir, "serial.log"))
        rk = keyvals(runtxt.decode("utf-8", "replace")) if runtxt else {}
        ctrl = rk.get("ctrl")
        n = ctrl[3:] if ctrl in CTRLS else None
        problems = []
        if not runtxt or not serial:
            problems.append("serial.log or run.txt is missing or empty")
        if ctrl not in CTRLS:
            problems.append("run.txt's ctrl=%s is not e2-hang or e2-crash" % ctrl)
        elif ctrl in seen:
            problems.append("a second run of %s (%s)" % (ctrl, seen[ctrl]))
        else:
            seen[ctrl] = name
        manifest_path = os.path.join(a.records, "e2-%s-deploy-manifest.txt" % n) if n else None
        man = read(manifest_path) if manifest_path else None
        if not problems:
            if rk.get("serial_sha256") != sha(serial) or rk.get("serial_bytes") != str(len(serial)):
                problems.append("serial.log is not the file run.txt records")
            if not build or rk.get("build_record_sha256") != sha(build):
                problems.append("the build record is not the one run.txt names")
            if not re.search(r"^build_q2=OK$", btext, re.M):
                problems.append("the build record does not say build_q2=OK")
            rfiles = record_files(runtxt.decode("utf-8", "replace"))
            for role in ("e2_%s_ifs" % n, "e2_%s_vmdk" % n, "e2_%s_disk" % n):
                if role not in bfiles or role not in rfiles or bfiles[role][1:] != rfiles[role][1:]:
                    problems.append("the booted %s is not the build record's" % role)
            mrole = "e2_%s_manifest" % n
            if man is None or mrole not in bfiles or sha(man) != bfiles[mrole][1] or len(man) != bfiles[mrole][2]:
                problems.append("records/e2-%s-deploy-manifest.txt is not the build record's %s" % (n, mrole))
            else:
                mk = keyvals(man.decode("utf-8", "replace"))
                src_path = "docs/evidence/S-02/scratch/e2_%s.c" % n
                src = blob(bk.get("commit", "none"), src_path) if bk.get("commit") else None
                if (mk.get("matrix_ctl_name") != ctrl or mk.get("matrix_ctl_src") != src_path or src is None or
                        mk.get("matrix_ctl_src_sha256") != sha(src)):
                    problems.append("the manifest's matrix_ctl lines are not %s from %s at the record's commit" % (
                        ctrl, src_path))
                at_rev_src = blob(rev, src_path)
                print("e2q: %s source %s at the record's commit sha256=%s; at --rev: %s" % (
                    ctrl, src_path, sha(src) if src else "none",
                    "same" if src is not None and at_rev_src == src else "differs or absent"))
        log = None
        if not problems:
            manifest = sd.read_manifest(manifest_path)
            ktm = sd.read_ktrace(manifest_path)
            kt = sd.new_ktrace()
            text, dprob, results = sd.condense(serial.decode("latin-1"), manifest, ktm["rows"], kt)
            kreport, kprob, _kfiles = sd.ktrace_report(ktm["rows"], ktm["sdp"], kt)
            binp = [x for x in dprob if not x.startswith("ktrace")]
            print("e2q: %s %s: dumps %s; manifest binaries %d" % (name, ctrl, " ".join(
                "%s=%s" % (r[0], "yes" if r[1] else "no") for r in results), len(manifest)))
            for line in kreport:
                print("e2q: %s ktrace (data): %s" % (name, line))
            for x in ktm["problems"] + kprob + [x for x in dprob if x.startswith("ktrace")]:
                print("e2q: %s ktrace problem (data): %s" % (name, x))
            if binp or not manifest or sorted(manifest) != sorted(["simd", "runner", "lab_test", ctrl]):
                problems.append("binary dumps: %s; manifest binaries %s" % ("; ".join(binp) or "ok",
                                                                         sorted(manifest)))
            else:
                log = ev.parse(text, test_owner=ev.LAB_TEST)
        print("e2q: run %s ctrl=%s inputs=%s" % (name, ctrl, "PASS" if not problems else "INCONCLUSIVE " +
                                                 "; ".join(problems)))
        if log is not None and (len(log.done) != 1 or log.problems):
            problems.append("the run did not complete: DONE lines %d; %s" % (len(log.done), "; ".join(
                log.problems[:3]) or "no run problem"))
        firsts = []
        for row in ROWS:
            key = "%s.%s" % (ctrl or name, row)
            if problems:
                v, f, why = "INCONCLUSIVE", {}, ["the run is not tied to the committed code or did not complete"]
            else:
                rname, sname = "runner." + row, "simd." + row
                secs = log.sections

                def readable(s):
                    return s in secs and secs[s]["ended"] and not log.section_problems(s)

                if not (readable(rname) and readable(sname)):
                    v, f = "INCONCLUSIVE", {}
                    why = ["UNREADABLE: %s" % ("; ".join((log.section_problems(rname) + log.section_problems(
                        sname)) or ["a section is missing or did not end"])[:160])]
                elif not any(l.startswith("SCENARIO ") and " mode=live" in l + " " for l in secs[sname]["lines"]):
                    v, f, why = "INCONCLUSIVE", {}, ["UNREADABLE: simd.%s is not a live run" % row]
                else:
                    v, f, A, D, B = judge_row(ctrl, secs[sname]["lines"], secs[rname]["lines"], secs[rname]["rc"])
                    why = A + (D if not A else []) + (B if not A and not D else [])
                    if v == "PASS":
                        why = ["A1-A5, D, B1-B2 met"]
                    elif A and (D or B):
                        why += ["(not judged after an A check: %s)" % "; ".join(D + B)]
            verdicts[key] = v
            if f.get("first_accept") is not None:
                firsts.append(f["first_accept"] + f["lease"])
            g = lambda k: "none" if f.get(k) is None else str(f.get(k)).replace(" ", ",")
            print("%s %s %s %s %s %s %s %s %s %s %s %s %s %s %s" % (
                ctrl or name, row, g("fault"), g("at_tick"), g("spawn_tick"), g("first_accept"), g("last_accept"),
                g("accepts"), g("writer_close"), g("fault_line"), g("hang_or_kill_tick"), g("expiry"),
                "after_end=%s" % g("after_end"), g("exit"), v))
            print("E2.q.%s=%s %s%s" % (key, v, "; ".join(why), mark))
        amax.append("%s %s latest_first_accept_plus_lease=%s over %d row(s) with an ACCEPT" % (
            ctrl or name, name, max(firsts) if firsts else "none", len(firsts)))
    print()
    print("== data for T-12 (D2.6's input; not a_max): per run, the latest first ACCEPT tick plus lease_ticks")
    for x in amax:
        print("  " + x)
    print()
    missing = [c for c in CTRLS if c not in seen]
    vs = list(verdicts.values())
    q = "FAIL" if "FAIL" in vs else "INCONCLUSIVE" if "INCONCLUSIVE" in vs or missing or not vs else "PASS"
    print("e2q: rows PASS=%d FAIL=%d INCONCLUSIVE=%d; runs missing: %s" % (
        vs.count("PASS"), vs.count("FAIL"), vs.count("INCONCLUSIVE"), " ".join(missing) or "none"))
    print("E2.q=%s%s" % (q, mark))
    rec = blob(rev, E2H_RECORD)
    hl = [l for l in (rec or b"").decode("utf-8", "replace").split("\n") if l.startswith("E2.h=")]
    h = hl[0].split(" ", 1)[0][len("E2.h="):] if len(hl) == 1 else None
    if h not in ("PASS", "FAIL", "INCONCLUSIVE"):
        h = "INCONCLUSIVE"
        print("e2q: %s at --rev has no single E2.h= line: E2.h read as INCONCLUSIVE" % E2H_RECORD)
    e2 = "FAIL" if "FAIL" in (h, q) else "INCONCLUSIVE" if "INCONCLUSIVE" in (h, q) else "PASS"
    print("E2=%s (E2.h=%s, the committed record %s; E2.q=%s)%s" % (e2, h, E2H_RECORD, q, mark))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

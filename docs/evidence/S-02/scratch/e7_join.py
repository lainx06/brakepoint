#!/usr/bin/env python3
"""throwaway, not product code (S-02 E7, R186; docs/evidence/S-02/plan.md section 3, "E7"; pass condition R299).

E7: one trace-to-cycle join on a known delayed reply. Host only, read only, after the owner's licensed decode
(`make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/lab-20261119T173829Z`, which writes build/ktrace/<run>/). It
reads the decoded text C7.txt and decode.txt from that folder (the only inputs outside git), and from git's blobs at
--rev: the run's serial.log, ktrace.txt, ktrace/C7.kev and deploy-manifest.txt, and host/evidence.py and
host/ktrace.py, which it loads from their blobs to parse traceprinter's text with the project's own reader
(parse_text, attribute, buffer_gaps, log_connection, kernel_writes, tick_of). Nothing is written; no QEMU, no
network, no AI; stdlib only. git runs by its absolute path with an environment built for it.

Usage (repository root): python3 -I -B docs/evidence/S-02/scratch/e7_join.py --rev <commit>
                                       [--decoded build/ktrace/lab-20261119T173829Z]

The pass condition (plan section 3, approved as written by R299): PASS: for one LOG line of the committed T-04d C7
row (logblock under f5, L = 8), chosen by a rule fixed now (the first LOG line whose accept tick is at or after
person_appear_tick = 300; none is INCONCLUSIVE), the decoded kernel trace holds logblock's send of that write and
simd's reply to it, each falls in one interval between consecutive cycle marks, and those intervals are the cycles
simd's record names (accept tick and done_tick), so their distance is the recorded delay. The boundary rule (which
marks bracket "tick k") is read from simd's source and committed with the join script before the join runs. FAIL:
the events are found but fall in other cycles, or their distance differs from done_tick - tick. INCONCLUSIVE: the
decode can't run, the trace reports dropped buffers, or the send and reply can't be matched to that write without
ambiguity.

The boundary rule is BOUNDARY_RULE below (printed with every result). Readings, fixed before the join runs:
- the run is the one docs/evidence/T-04d/system-profiler.md names (its table and line 85): this RUN, row C7, its
  kernel trace's SHA-256 KEV_SHA256; the committed .kev blob, the run's ktrace.txt line for C7 and decode.txt must all
  give it, and decode.txt's text_sha256 must be C7.txt's, with second_pass=identical; otherwise INCONCLUSIVE.
- the rule was read from the simd sources of the run's commit (the manifest's git_commit); the script checks that
  those three files are the blobs SOURCE_BLOBS names (otherwise the rule may not hold: INCONCLUSIVE).
- the cycle marks: user events 1000 (sim_marks.h); the join needs exactly ticks_total + 1 of them, data0 0 ..
  ticks_total in time order, data1 ticks_total, each on simd's thread 1 by host/ktrace.py's inference (the thread last
  seen running on its CPU); otherwise the intervals are not simd's: INCONCLUSIVE.
- "dropped buffers": host/ktrace.py's buffer_gaps finds a missing CONTROL buffer number: INCONCLUSIVE.
- matching: the writes simd received on the controller's log connection (kernel_writes with the marks as the
  boundaries) and simd's LOG lines are matched in order; any difference in their number or in a write's byte count is
  ambiguity: INCONCLUSIVE. The chosen line must be `replied` and its write must have a REPLY_MESSAGE from simd.
- "logblock's send": the controller's MsgSendv entry for that write (kernel_writes' send_t); "simd's reply": simd's
  REPLY_MESSAGE to it (reply_t). Each falls in exactly one interval by construction; PASS needs the send's interval
  to be the LOG line's tick and the reply's to be its done_tick. The receive's interval is printed beside them as
  data, and so is the same join for every LOG line of the row (judged: the chosen line only).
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
SELF_PATH = "docs/evidence/S-02/scratch/e7_join.py"
RUN = "docs/evidence/T-04d/runs/lab-20261119T173829Z"
ROW = "C7"
KEV_SHA256 = "d0e9b4eebb7ca7078a6e02ad409890d2d20b26353bd2687e27fd8e0498c7c1d7"
SOURCE_BLOBS = {"target/sim/simd.c": "f59a89d6718bdda3b19a7d10c7e623d531a9f24e",
                "target/include/sim_core.h": "36d1ee3fc0c7e2ee144c40ec08feab8e2f30ed70",
                "target/include/sim_marks.h": "a3cc34bd737e311a7afa796fd971a12a2d5e9df2"}
MARK_CYCLE = 1000
BOUNDARY_RULE = (
    "tick k is the interval [T(mark k), T(mark k+1)) of the kernel trace's clock, where mark k is simd's cycle mark "
    "with data0 = k; tick ticks_total runs from its mark to the end of the trace. From simd's source at the run's "
    "commit: simd handles one message or pulse at a time on one thread (target/sim/simd.c:873-884, the dispatch loop; "
    "no other thread is created); the tick pulse runs on_tick (simd.c:608-626), which first steps the core to tick k "
    "(simd.c:616), then makes mark k with data0 = the core's tick (simd.c:618; sim_marks.h:30-33), the fault marks, the "
    "timer's re-arm and the armed fault, and last replies to every write due at k (simd.c:624, reply_due_logs at "
    "simd.c:488-498); a write is accepted by log_write (simd.c:407-440) at the core's current tick, its due tick being "
    "that tick + log_latency_ticks (simd.c:426; sim_core.h:428). So a write simd handles after on_tick(k) and before "
    "on_tick(k+1) has LOG tick k and is handled after mark k and before mark k+1, and the reply to a write whose "
    "done_tick is d is made after mark d and before mark d+1. Mark 0 is made after the core's start, before the first "
    "re-arm (simd.c:865-871).")


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
    p = subprocess.run([GIT, "-C", ROOT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout


def blob(rev, path):
    rc, out = git("cat-file", "blob", "%s:%s" % (rev, path))
    return out if rc == 0 else None


def blob_id(rev, path):
    rc, out = git("rev-parse", "--verify", "%s:%s" % (rev, path))
    return out.decode().strip() if rc == 0 else None


def kv(line):
    return dict(t.split("=", 1) for t in line.split(" ")[1:] if "=" in t)


def load_modules(rev):
    """host/evidence.py and host/ktrace.py as committed at rev (ktrace imports evidence, given from sys.modules)."""
    mods, ids = {}, {}
    for name in ("evidence", "ktrace"):
        src = blob(rev, "host/%s.py" % name)
        if src is None:
            return None, None
        mod = types.ModuleType(name)
        mod.__file__ = os.path.join(ROOT, "host", name + ".py")
        sys.modules[name] = mod
        exec(compile(src, "host/%s.py@%s" % (name, rev[:12]), "exec"), mod.__dict__)
        mods[name], ids[name] = mod, blob_id(rev, "host/%s.py" % name)
    return mods, ids


def section_lines(ev, serial_bytes, row):
    """(simd lines, runner lines) of the row, or (None, why)."""
    log = ev.parse(serial_bytes.decode("latin-1"), test_owner=ev.LAB_TEST)
    out = []
    for name in ("simd." + row, "runner." + row):
        sec = log.sections.get(name)
        if sec is None or not sec["ended"] or log.section_problems(name):
            return None, "section %s is missing, did not end or has a problem" % name
        out.append(sec["lines"])
    return out, None


def join(kt, text, simd, runner, out):
    """The join itself: (verdict, reason). Prints its facts through out(line)."""
    try:
        scen = kv([l for l in simd if l.startswith("SCENARIO ")][0])
        n_total, L = int(scen["ticks_total"]), int(scen["log_latency_ticks"])
        appear = scen["person_appear_tick"]
        spawn = kv([l for l in runner if l.startswith("SPAWN ")][0])
        simd_pid, ctl_pid = int(spawn["simd_pid"]), int(spawn["controller_pid"])
        logs = []
        for l in simd:
            if l.startswith("LOG "):
                f = l.split(" ")
                logs.append({"tick": int(f[1]), "bytes": int(f[2]), "outcome": f[3],
                             "done": None if f[4] == "none" else int(f[4]), "line": l})
    except (IndexError, KeyError, ValueError) as e:
        return "INCONCLUSIVE", "UNREADABLE: the row's SCENARIO, SPAWN or LOG lines (%s)" % e
    out("row: ticks_total=%d log_latency_ticks=%d person_appear_tick=%s simd_pid=%d controller_pid=%d LOG lines=%d"
        % (n_total, L, appear, simd_pid, ctl_pid, len(logs)))
    if not appear.isdigit():
        return "INCONCLUSIVE", "person_appear_tick is %s: the rule chooses no line" % appear
    pick = [i for i, g in enumerate(logs) if g["tick"] >= int(appear)]
    if not pick:
        return "INCONCLUSIVE", "no LOG line with an accept tick at or after %s" % appear
    i = pick[0]
    chosen = logs[i]
    out("chosen (the first LOG line with tick >= person_appear_tick): LOG line %d of %d: %r" % (
        i + 1, len(logs), chosen["line"]))
    try:
        header, events = kt.parse_text(text)
        kt.attribute(events)
        seen, missing = kt.buffer_gaps(events)
    except kt.Refused as e:
        return "INCONCLUSIVE", "the decoded text is refused by host/ktrace.py: %s" % e
    out("trace: events=%d CONTROL buffers per CPU %s, missing buffer numbers=%d" % (
        len(events), " ".join("cpu%d:%d..%d(%d)" % (c, a, b, n) for c, (a, b, n) in sorted(seen.items())), missing))
    if missing or not seen:
        return "INCONCLUSIVE", "the trace reports dropped buffers (%d missing CONTROL buffer numbers, %d CPUs seen)" % (
            missing, len(seen))
    marks = sorted((e for e in events if e["cls"] == "USREVENT" and e.get("code") == MARK_CYCLE), key=lambda e: e["t"])
    d0s = [e["f"]["d0"] for e in marks]
    d1s = {e["f"]["d1"] for e in marks}
    whos = {e.get("who") for e in marks}
    times = [e["t"] for e in marks]
    out("cycle marks: %d (want %d), data0 in time order 0..%d: %s, data1 %s, inferred threads %s, increasing times: %s"
        % (len(marks), n_total + 1, n_total, d0s == list(range(n_total + 1)), sorted(d1s), sorted(map(str, whos)),
           all(b > a for a, b in zip(times, times[1:]))))
    if (len(marks) != n_total + 1 or d0s != list(range(n_total + 1)) or d1s != {n_total} or
            whos != {(simd_pid, 1)} or not all(b > a for a, b in zip(times, times[1:]))):
        return "INCONCLUSIVE", "the cycle marks are not one per cycle, in order, on simd's thread 1"
    row = {"simd_pid": simd_pid, "controller_pid": ctl_pid}
    try:
        coid = kt.log_connection(events, row)
        writes = kt.kernel_writes(events, times, row, coid) if coid is not None else []
    except kt.Refused as e:
        return "INCONCLUSIVE", "host/ktrace.py refused the controller's writes: %s" % e
    if coid is None:
        return "INCONCLUSIVE", "the trace does not show the controller's log connection"
    got = [w for w in writes if w["recv_t"] is not None]
    out("controller's log connection coid=%d: sends=%d, received by simd=%d, LOG lines=%d" % (
        coid, len(writes), len(got), len(logs)))
    out("data (every LOG line, in order): n tick done bytes_simd | bytes_kernel send_k recv_k reply_k reply")
    for n, g in enumerate(logs):
        w = got[n] if n < len(got) else None
        out("  %d %d %s %d | %s" % (n + 1, g["tick"], g["done"], g["bytes"], "none" if w is None else "%d %s %s %s %s" % (
            w["bytes"], w["send_tick"], w["recv_tick"], w["reply_tick"], w["reply"])))
    if len(got) != len(logs) or any(w["bytes"] != g["bytes"] for w, g in zip(got, logs)):
        return "INCONCLUSIVE", "the received writes and the LOG lines differ in number or byte counts: no unambiguous match"
    w = got[i]
    if chosen["outcome"] != "replied" or w["reply"] != "reply" or w["reply_t"] is None:
        return "INCONCLUSIVE", "the chosen write has no reply to join (outcome %s, kernel reply %s)" % (
            chosen["outcome"], w["reply"])
    send_k, recv_k, reply_k = w["send_tick"], w["recv_tick"], w["reply_tick"]
    out("join: send t=0x%x in tick %d (LOG tick %d); receive t=0x%x in tick %d (data); reply t=0x%x in tick %d "
        "(done_tick %d); distance %d (recorded delay %d)" % (w["send_t"], send_k, chosen["tick"], w["recv_t"], recv_k,
                                                              w["reply_t"], reply_k, chosen["done"], reply_k - send_k,
                                                              chosen["done"] - chosen["tick"]))
    if send_k == chosen["tick"] and reply_k == chosen["done"]:
        return "PASS", "the send is in cycle %d and the reply in cycle %d, as the LOG line records" % (send_k, reply_k)
    return "FAIL", "the send is in cycle %d (LOG tick %d) and the reply in cycle %d (done_tick %d)" % (
        send_k, chosen["tick"], reply_k, chosen["done"])


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--decoded", default="build/ktrace/" + RUN.rsplit("/", 1)[1])
    a = ap.parse_args(argv)
    rc, o = git("rev-parse", "--verify", a.rev + "^{commit}")
    if rc != 0:
        print("e7: --rev %r is not a commit" % a.rev)
        return 2
    rev = o.decode().strip()
    with open(os.path.realpath(__file__), "rb") as f:
        me = f.read()
    at_rev = blob(rev, SELF_PATH)
    print("e7: rev=%s script_sha256=%s script_at_rev=%s" % (
        rev, hashlib.sha256(me).hexdigest(), "absent" if at_rev is None else "same" if at_rev == me else "differs"))
    print("e7: run=%s row=%s" % (RUN, ROW))
    print("e7: boundary rule: " + BOUNDARY_RULE)
    cases = []

    def case(name, verdict, why):
        cases.append(verdict)
        print("E7.%s=%s %s" % (name, verdict, why))

    def finish():
        print("E7=%s" % ("FAIL" if "FAIL" in cases else "INCONCLUSIVE" if "INCONCLUSIVE" in cases else "PASS"))
        return 0

    mods, ids = load_modules(rev)
    if mods is None:
        case("inputs", "INCONCLUSIVE", "host/evidence.py or host/ktrace.py is not in %s" % rev[:12])
        return finish()
    print("e7: host/evidence.py blob %s, host/ktrace.py blob %s (at rev)" % (ids["evidence"], ids["ktrace"]))
    problems = []
    man = blob(rev, RUN + "/deploy-manifest.txt")
    m = re.search(rb"^git_commit=([0-9a-f]{40})$", man or b"", re.M)
    run_commit = m.group(1).decode() if m else None
    print("e7: run commit (manifest git_commit) %s" % run_commit)
    for path, want in SOURCE_BLOBS.items():
        got = blob_id(run_commit, path) if run_commit else None
        print("e7: source %s at the run's commit: blob %s (the rule was read from %s)" % (path, got, want))
        if got != want:
            problems.append("%s at the run's commit is not the blob the rule was read from" % path)
    kev = blob(rev, RUN + "/ktrace/%s.kev" % ROW)
    kev_sha = hashlib.sha256(kev).hexdigest() if kev is not None else None
    kt_txt = (blob(rev, RUN + "/ktrace.txt") or b"").decode("utf-8", "replace")
    kline = [l for l in kt_txt.split("\n") if l.startswith("row=%s " % ROW)]
    kk = dict(t.split("=", 1) for t in kline[0].split(" ") if "=" in t) if len(kline) == 1 else {}
    print("e7: committed %s.kev sha256=%s bytes=%s; ktrace.txt row=%s kev_sha256=%s usable=%s; want %s" % (
        ROW, kev_sha, len(kev) if kev is not None else None, ROW, kk.get("kev_sha256"), kk.get("usable"), KEV_SHA256))
    if kev_sha != KEV_SHA256 or kk.get("kev_sha256") != KEV_SHA256 or kk.get("usable") != "yes":
        problems.append("the committed trace is not the one system-profiler.md names, or ktrace.txt does not call it "
                        "usable")
    serial = blob(rev, RUN + "/serial.log")
    secs, why = section_lines(mods["evidence"], serial or b"", ROW)
    if secs is None:
        problems.append("UNREADABLE: " + why)
    dec_path = os.path.join(ROOT, a.decoded, "decode.txt")
    txt_path = os.path.join(ROOT, a.decoded, ROW + ".txt")
    if not (os.path.isfile(dec_path) and os.path.isfile(txt_path)):
        case("inputs", "INCONCLUSIVE", "the decode has not run: no %s/decode.txt and %s.txt (the owner's step "
             "`make ktrace-decode RUN_DIR=%s`)" % (a.decoded, ROW, RUN))
        return finish()
    with open(dec_path, "rb") as f:
        dec = f.read().decode("utf-8", "replace")
    with open(txt_path, "rb") as f:
        raw = f.read()
    text_sha = hashlib.sha256(raw).hexdigest()
    run_ok = re.search(r"^run=%s$" % re.escape(RUN.rsplit("/", 1)[1]), dec, re.M) is not None
    usable = re.search(r"^row=%s usable=yes$" % ROW, dec, re.M) is not None
    kev_d = re.search(r"^kev=\S*/%s\.kev kev_bytes=(\d+) kev_sha256=([0-9a-f]{64})$" % ROW, dec, re.M)
    txt_d = re.search(r"^text=\S*/%s\.txt text_bytes=(\d+) text_sha256=([0-9a-f]{64}) second_pass=identical$" % ROW,
                      dec, re.M)
    print("e7: decode.txt run=%s row_usable=%s kev_sha256=%s text_sha256=%s; %s.txt sha256=%s bytes=%d" % (
        run_ok, usable, kev_d.group(2) if kev_d else None, txt_d.group(2) if txt_d else None, ROW, text_sha, len(raw)))
    if not (run_ok and usable and kev_d and kev_d.group(2) == KEV_SHA256 and txt_d and txt_d.group(2) == text_sha
            and int(txt_d.group(1)) == len(raw) and len(raw) > 0):
        problems.append("decode.txt does not record this run's C7 trace and this C7.txt (two identical passes)")
    if problems:
        case("inputs", "INCONCLUSIVE", "; ".join(problems))
        return finish()
    case("inputs", "PASS", "the run, its trace, the decode and simd's sources are the ones the rule was written for")
    verdict, why = join(mods["ktrace"], mods["ktrace"].read_text(txt_path), secs[0], secs[1], lambda s: print("e7: " + s))
    case("join", verdict, why)
    return finish()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

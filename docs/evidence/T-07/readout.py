"""T-07 readout (card scope 8; acceptance A1, A4, A5, A6; R326 item 6; R329). Throwaway, not product code: it reads
the block's raw serial logs and decoded kernel traces and prints one line per check; it gives no verdict on any
controller. Run with `python3 -I -B`.

  readout.py --rev REV --work DIR --run RUN [--run RUN ...]
    REV   the commit whose headers build sim_host (the host C core, for A4's replays) and whose scenario files the
          rows ran (docs/evidence/T-07/scn/); DIR a fixed folder under build/ that must not exist; RUN a run folder
          of docs/evidence/T-07/t07-run.sh (serial.log, run.txt, and ktrace/<row>.txt for traced rows).
  readout.py --tries
    the seeds of A1's record check and the mutants of F7.m2, on host-made sections (sim_host replay-new) and made-up
    row data; prints each with what it gave.

Lines (each a fact of the block; the last line is F7.m2's):
  records=PASS|FAIL <run> <section> [reasons]   A1, every simd section (D8.3 (a), D8.7 (a))
  a4 <run> <section> replay=SAME|DIFFERS model=SAME|DIFFERS faults=PASS|FAIL frozen=PASS|FAIL|n/a [reply=...]
  a5 <run> <section> fault=PASS|FAIL hog=PASS|FAIL start_tick=<n> stop_tick=<n> [...]
  f7m2-row <run> <section> readable|withheld drops=<n> max_late_ns=<n> ready_10ms=<n> ...
  data ...                                       R326 item 6's data lines (no rule)
  F7.m2=KEPT|NOT_KEPT|OPEN readable=<n> withheld=<n>
R326 item 6's numbers are constants here and are never changed to fit the data: LATE_NS, MIN_READABLE, READY_NS.
"""

import argparse
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import ktrace  # noqa: E402
import sim_model  # noqa: E402

LATE_NS = 5000000        # R326 item 6: every measure-2 lateness in the window at most this
MIN_READABLE = 2         # R326 item 6: at least this many readable rows for KEPT
READY_NS = 10000000      # R326 item 6: a READY interval of at least this, starting in the window
F7_PRIO_KEPT, F7_THREADS_KEPT = 33, 2
CYCLE_RE = re.compile(r"^CYCLE (0|[1-9]\d*) deadline_ns=(0|[1-9]\d*) wall_ns=(0|[1-9]\d*) done_ns=(0|[1-9]\d*) "
                      r"msgs=(0|[1-9]\d*)$")
LAUNCH_RE = re.compile(r"^LAUNCH prefix=/dev/sim contract=(4|5) plant=1d$")
BEGIN_RE = re.compile(r"^=== CRASHLAB BEGIN (\S+)$")
END_RE = re.compile(r"^=== CRASHLAB END (\S+) rc=(-?\d+)$")
DUMP_RE = re.compile(r"^=== CRASHLAB (?:K?DUMP) BEGIN ")


def sections(text):
    """{name: [lines]} of the log's top-level sections (dump bodies skipped). A repeated name is kept as name#2."""
    out, cur, name, skip = {}, None, None, False
    for line in text.replace("\r", "").split("\n"):
        if skip:
            skip = not re.match(r"^=== CRASHLAB K?DUMP END ", line)
            continue
        if DUMP_RE.match(line):
            skip = True
            continue
        m = BEGIN_RE.match(line)
        if m and cur is None:
            name, cur = m.group(1), [line]
            continue
        if cur is not None:
            cur.append(line)
            e = END_RE.match(line)
            if e and e.group(1) == name:
                key = name if name not in out else name + "#2"
                out[key] = cur
                cur = None
    return out


def kv(line):
    return dict(x.split("=", 1) for x in line.split()[1:] if "=" in x)


# ---- A1: the new form's records -----------------------------------------------------------------------------------

def records_problems(lines):
    """A1: exactly one LAUNCH, right after SCENARIO (and REPLAY), contract = the scenario's version; ticks_total + 1
    CYCLE lines, ticks 0 .. ticks_total in order, each right after its TRACE line, fields in D8.3's order, wall_ns
    equal to TRACE's."""
    p = []
    scen = [l for l in lines if l.startswith("SCENARIO ")]
    if len(scen) != 1:
        return ["%d SCENARIO lines" % len(scen)]
    sk = kv(scen[0])
    want_contract = "5" if sk.get("contract_version") == "5" else "4"
    ticks_total = int(sk["ticks_total"])
    launch = [i for i, l in enumerate(lines) if l.startswith("LAUNCH")]
    first_trace = next((i for i, l in enumerate(lines) if l.startswith("TRACE ")), None)
    if len(launch) != 1:
        p.append("%d LAUNCH lines" % len(launch))
    else:
        m = LAUNCH_RE.match(lines[launch[0]])
        head = [l.split()[0] for l in lines[1:launch[0]]]
        if not m:
            p.append("malformed LAUNCH %r" % lines[launch[0]])
        elif m.group(1) != want_contract:
            p.append("LAUNCH contract=%s, the scenario's version is %s" % (m.group(1), want_contract))
        if head not in (["SCENARIO"], ["SCENARIO", "REPLAY"]):
            p.append("LAUNCH is not right after SCENARIO (and REPLAY): %s" % head)
        if first_trace is None or launch[0] > first_trace:
            p.append("LAUNCH is not before TRACE 0")
    cyc = [i for i, l in enumerate(lines) if l.startswith("CYCLE")]
    if len(cyc) != ticks_total + 1:
        p.append("%d CYCLE lines, not ticks_total + 1 = %d" % (len(cyc), ticks_total + 1))
    for k, i in enumerate(cyc):
        m = CYCLE_RE.match(lines[i])
        prev = lines[i - 1].split()
        if not m:
            p.append("malformed or out of field order: %r" % lines[i])
            break
        if int(m.group(1)) != k:
            p.append("CYCLE %s where %d was due" % (m.group(1), k))
            break
        if prev[:2] != ["TRACE", m.group(1)] or prev[-1] != m.group(3):
            p.append("CYCLE %s is not right after TRACE %s with its wall_ns" % (m.group(1), m.group(1)))
            break
    return p


def cycles(lines):
    """{tick: (deadline_ns, wall_ns, done_ns, msgs)}"""
    out = {}
    for l in lines:
        m = CYCLE_RE.match(l)
        if m:
            out[int(m.group(1))] = tuple(int(m.group(i)) for i in range(2, 6))
    return out


def tick_at(cyc, t_ns):
    """The tick running at guest time t_ns: the largest k whose CYCLE wall_ns is at most t_ns (R329 C1)."""
    ks = [k for k, c in cyc.items() if c[1] <= t_ns]
    return max(ks) if ks else None


# ---- A4: F6 ------------------------------------------------------------------------------------------------------

MAY_DIFFER = ("STALL", "CYCLE", "DENIED", "CLIENT", "REPLAY")


def comparable(lines):
    """A section's lines outside the new form's may-differ list (docs/trace-format.md, the determinism claim and its
    T-07 addition): no STALL, CYCLE, DENIED, CLIENT or REPLAY line; TRACE without wall_ns; SCENARIO without mode;
    SUMMARY without stall= and max_lateness_ns; the WRITER witness plain; no markers."""
    out = []
    for l in lines:
        w = l.split(" ", 1)[0]
        if w in MAY_DIFFER or l.startswith("=== CRASHLAB"):
            continue
        if w == "TRACE":
            l = l.rsplit(" ", 1)[0]
        elif w == "SCENARIO":
            l = re.sub(r" file=\S+", "", re.sub(r" mode=\w+$", "", l))   # the replay names its own copy of the file
        elif w == "SUMMARY":
            l = re.sub(r" (stall|max_lateness_ns)=\S+", "", l)
        elif w == "WRITER":
            l = re.sub(r"^(WRITER \d+ open) uid=.*$", r"\1", l)
        out.append(l)
    return out


def accept_log(lines):
    out = []
    for l in lines:
        if re.match(r"^(WRITER |ACCEPT |LOG |FAULT \d+ F[23] )", l):
            out.append(re.sub(r"^(WRITER \d+ open) uid=.*$", r"\1", l))
    return "".join(l + "\n" for l in out)


def model_log(acc):
    """The accept log as sim_model.run takes it (WRITER and ACCEPT only; the block's F6 rows have no LOG or F2/F3)."""
    log = []
    for l in acc.splitlines():
        f = l.split()
        if f[0] == "WRITER":
            log.append((int(f[1]), f[2]))
        elif f[0] == "ACCEPT":
            log.append((int(f[1]), "accept", int(f[2]), int(f[3])))
        else:
            return None
    return log


def a4_row(lines, scn_text, sim_host, work, tag):
    sk = kv([l for l in lines if l.startswith("SCENARIO ")][0])
    sc = sim_model.parse_scenario(scn_text)
    acc = accept_log(lines)
    sp, lp = os.path.join(work, tag + ".scn"), os.path.join(work, tag + ".accept")
    with open(sp, "w", encoding="ascii", newline="") as f:
        f.write(scn_text)
    with open(lp, "w", encoding="ascii", newline="") as f:
        f.write(acc)
    r = subprocess.run([sim_host, "replay-new", sp, lp, tag.split(".", 1)[-1]], capture_output=True, text=True,
                       timeout=120)
    rep = r.stdout.splitlines()
    replay = "SAME" if r.returncode in (0, 3) and comparable(rep) == comparable(lines) and rep else "DIFFERS"
    log = model_log(acc)
    trace = [tuple(l.split()[1:-1]) for l in lines if l.startswith("TRACE ")]
    model = "n/a(log)"
    if log is not None:
        rows = sim_model.run(sc, log).rows
        model = "SAME" if [tuple(str(x) for x in row) for row in rows] == trace else "DIFFERS"
    at = sc["f6_at_tick"]
    faults = [l for l in lines if re.match(r"^FAULT \d+ F6 ", l)]
    want = ["FAULT %d F6 event=onset variant=%s ticks=%s" % (at, sc["f6_variant"],
                                                                "none" if sc["f6_ticks"] is None else sc["f6_ticks"])]
    end = int(sk["ticks_total"]) + 1 if sc["f6_ticks"] is None else at + sc["f6_ticks"]
    if sc["f6_ticks"] is not None:
        want.append("FAULT %d F6 event=end variant=%s" % (end, sc["f6_variant"]))
    fpass = "PASS" if faults == want else "FAIL"
    frozen = "n/a"
    if sc["f6_variant"] == "a":
        reps = {int(t[0]): t[7] for t in trace}
        frozen = "PASS" if len({reps[k] for k in range(at - 1, min(end, int(sk["ticks_total"]) + 1))}) == 1 else "FAIL"
    return {"replay": replay, "model": model, "faults": fpass, "frozen": frozen, "end": end, "at": at}


# ---- the kernel trace ---------------------------------------------------------------------------------------------

def trace_facts(text, simd_pid, ctl_pid, start_tick, end_tick):
    """From a decoded trace: the dropped-buffer count, the cycle marks' times, and the control thread's (ctl_pid, 1)
    state intervals [(t0, t1, state)] in cycles, with the cycles per second. Raises ktrace.Refused."""
    header, events = ktrace.parse_text(text)
    ktrace.attribute(events)
    _, missing = ktrace.buffer_gaps(events)
    cps = int(header["TRACE_CYCLES_PER_SEC"])
    marks = {}
    for e in events:
        if e["cls"] == "USREVENT" and e.get("code") == ktrace.MARK_CYCLE:
            k = int(e["f"]["d0"])
            if k in marks:
                raise ktrace.Refused("two cycle marks for cycle %d" % k)
            marks[k] = e["t"]
    states, last = [], None
    for e in events:
        if e["cls"] == "THREAD" and e.get("who") == (ctl_pid, 1):
            st = ktrace.STATES.get(e["ev"], e["ev"][2:].lower())
            if last is not None:
                states.append((last[0], e["t"], last[1]))
            last = (e["t"], st)
    on_simd = []   # the control thread's sends that simd received: (receive time)
    for e in events:
        if e.get("who") == (simd_pid, 1) and e["cls"] == "KER_EXIT" and e["ev"] == "MSG_RECEIVEV" and \
                e["f"].get("info->pid") == str(ctl_pid) and e["f"].get("info->tid") == "1":
            on_simd.append(e["t"])
    if start_tick not in marks or end_tick not in marks:
        raise ktrace.Refused("no cycle mark for cycle %d or %d" % (start_tick, end_tick))
    return {"drops": missing, "cps": cps, "w0": marks[start_tick], "w1": marks[end_tick], "states": states,
            "on_simd": on_simd}


def intervals(facts, state, min_ns):
    """The control thread's intervals in `state` of at least min_ns that start inside [w0, w1)."""
    cps = facts["cps"]
    return [(a, b) for a, b, s in facts["states"]
            if s == state and facts["w0"] <= a < facts["w1"] and (b - a) * 1000000000 // cps >= min_ns]


# ---- F7.m2 (R326 item 6) ------------------------------------------------------------------------------------------

def f7m2_row(drops, window_late, ready_long):
    """readable: 0 dropped buffers and every measure-2 lateness in the window at most LATE_NS; kept: a READY interval
    of READY_NS or more starting in the window."""
    readable = drops == 0 and all(x <= LATE_NS for x in window_late)
    return readable, readable and ready_long > 0


def f7m2(rows):
    """rows: [(readable, has_interval)] of the traced rows at 33 with 2 threads. KEPT, NOT_KEPT or OPEN."""
    readable = [r for r in rows if r[0]]
    withheld = len(rows) - len(readable)
    if len(readable) < MIN_READABLE:
        return "OPEN", len(readable), withheld
    if all(r[1] for r in readable):
        return "KEPT", len(readable), withheld
    return "NOT_KEPT", len(readable), withheld


def window_lateness(cyc, at, ticks):
    last = at + ticks - 1
    return [cyc[k][1] - cyc[k][0] for k in range(at, last + 1) if k in cyc]


# ---- the run -----------------------------------------------------------------------------------------------------

def git_show(rev, path):
    return subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (rev, path)], capture_output=True, check=True,
                          timeout=60).stdout


def build_sim_host(rev, work):
    inc = os.path.join(work, "include")
    os.makedirs(inc)
    for n in ("sim_core.h", "sim_scenario.h", "sim_sha256.h", "sim_motor.h", "sim_lidar.h", "sim_log.h", "sim_ctl.h"):
        with open(os.path.join(inc, n), "wb") as f:
            f.write(git_show(rev, "target/include/" + n))
    src = os.path.join(work, "sim_host.c")
    with open(src, "wb") as f:
        f.write(git_show(rev, "tests/host/sim_host.c"))
    exe = os.path.join(work, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", inc, "-o", exe, src], check=True,
                   capture_output=True, timeout=120)
    return exe


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev")
    ap.add_argument("--work")
    ap.add_argument("--run", action="append", default=[])
    ap.add_argument("--tries", action="store_true")
    a = ap.parse_args(argv)
    if a.tries:
        return tries()
    if not a.rev or not a.work or not a.run:
        ap.error("--rev, --work and at least one --run are required")
    work = os.path.abspath(a.work)
    if not work.startswith(os.path.join(REPO, "build") + os.sep) or os.path.exists(work):
        ap.error("--work must be a new folder under build/")
    os.makedirs(work)
    sim_host = build_sim_host(a.rev, work)
    m2rows, data = [], []
    for run in a.run:
        rn = os.path.basename(run.rstrip("/"))
        with open(os.path.join(run, "serial.log"), "rb") as f:
            sec = sections(f.read().decode("latin-1"))
        for name in sorted(n for n in sec if n.startswith("simd.")):
            lines = sec[name]
            label = name[5:]
            p = records_problems(lines)
            print("records=%s %s %s%s" % ("PASS" if not p else "FAIL", rn, name, "" if not p else " " + "; ".join(p)))
            runner = sec.get("runner." + label, [])
            run_line = next((l for l in runner if l.startswith("RUN ")), "")
            scn = kv(run_line).get("scenario") if run_line else None
            sk = kv([l for l in lines if l.startswith("SCENARIO ")][0])
            spawn = kv(next((l for l in runner if l.startswith("SPAWN ")), "SPAWN"))
            cyc = cycles(lines)
            kt_path = os.path.join(run, "ktrace", label + ".txt")
            if "f6_at_tick" in sk and scn:
                scn_text = git_show(a.rev, "docs/evidence/T-07/scn/" + scn).decode("ascii")
                r = a4_row(lines, scn_text, sim_host, work, "%s.%s" % (rn, label))
                extra = ""
                if os.path.exists(kt_path) and sk.get("f6_variant") == "b":
                    try:
                        with open(kt_path, encoding="latin-1") as f:
                            fx = trace_facts(f.read(), int(spawn["simd_pid"]), int(spawn["controller_pid"]),
                                             r["at"], min(r["end"], int(sk["ticks_total"])))
                        rep = intervals(fx, "reply", 0)
                        on = [x for x in rep if any(t <= x[0] for t in fx["on_simd"])]
                        extra = " reply_intervals=%d reply_on_simd=%d longest_ms=%.3f drops=%d" % (
                            len(rep), len(on), max(((b - x) * 1000 / fx["cps"] for x, b in on), default=0.0),
                            fx["drops"])
                    except (ktrace.Refused, KeyError, ValueError) as e:
                        extra = " reply=INCONCLUSIVE (%s)" % e
                print("a4 %s %s replay=%s model=%s faults=%s frozen=%s%s" % (rn, name, r["replay"], r["model"],
                                                                         r["faults"], r["frozen"], extra))
            if "f7_at_tick" in sk:
                at, ticks = int(sk["f7_at_tick"]), sk["f7_ticks"]
                prio, nth = int(sk["f7_priority"]), int(sk["f7_threads"])
                tks = int(sk["ticks_total"]) - at + 1 if ticks == "none" else int(ticks)
                flt = [l for l in lines if re.match(r"^FAULT \d+ F7 ", l)]
                fpass = flt == ["FAULT %d F7 priority=%d threads=%d ticks=%s" % (at, prio, nth, ticks)]
                hog = sec.get("hog." + label, [])
                hl = next((l for l in hog if l.startswith("HOG ")), None)
                rl = next((l for l in runner if l.startswith("HOG ")), None)
                h, rh = kv(hl) if hl else {}, kv(rl) if rl else {}
                ths = [kv(l) for l in hog if l.startswith("HOG-THREAD ") and not l.startswith("HOG-THREAD main")]
                why = []
                if not hl or not rl:
                    why.append("no hog record or no runner HOG line")
                else:
                    if h.get("priority") != str(prio) or h.get("threads") != str(nth) or len(ths) != nth:
                        why.append("priority or threads differ from the scenario's")
                    if any(t.get("policy") != "SCHED_FIFO" or t.get("priority") != str(prio) for t in ths):
                        why.append("a busy thread is not SCHED_FIFO at the asked priority")
                    if h.get("uid") in (None, "0") or h.get("uid") != rh.get("cred_uid") or \
                            h.get("gid") != rh.get("cred_gid") or h.get("type") != "default__" + rh.get("settypeid", "?"):
                        why.append("uid, gid or type differ between the hog's record and the runner's (or root)")
                st = tick_at(cyc, int(h["start_ns"])) if h.get("start_ns", "none") != "none" else None
                sp = tick_at(cyc, int(h["stop_ns"])) if h.get("stop_ns") else None
                if st is None or abs(st - at) > 1:
                    why.append("start tick %s not within one of %d" % (st, at))
                if prio > 35:   # R329 Q-L3
                    span = int(h.get("stop_ns", 0)) - int(h.get("start_ns", 0) if h.get("start_ns", "none") != "none" else 0)
                    if h.get("stop_by") != "wall" or abs(span - tks * 10000000) > 10000000:
                        why.append("above 35: stop_by=%s span_ns=%d, not wall within 10 ms of %d" % (
                            h.get("stop_by"), span, tks * 10000000))
                elif sp is None or abs(sp - (at + tks)) > 1:
                    why.append("stop tick %s not within one of %d" % (sp, at + tks))
                print("a5 %s %s fault=%s hog=%s start_tick=%s stop_tick=%s stop_by=%s uid=%s type=%s%s" % (
                    rn, name, "PASS" if fpass else "FAIL", "PASS" if not why else "FAIL", st, sp, h.get("stop_by"),
                    h.get("uid"), h.get("type"), "" if not why else " (" + "; ".join(why) + ")"))
                late = window_lateness(cyc, at, tks)
                maxlate = max(late) if late else None
                if prio == F7_PRIO_KEPT and os.path.exists(kt_path):
                    try:
                        with open(kt_path, encoding="latin-1") as f:
                            fx = trace_facts(f.read(), int(spawn["simd_pid"]), int(spawn["controller_pid"]), at,
                                             at + tks)
                        ready = intervals(fx, "ready", READY_NS)
                        readable, kept = f7m2_row(fx["drops"], late, len(ready))
                        line = "f7m2-row %s %s threads=%d %s drops=%d max_late_ns=%s ready_10ms=%d" % (
                            rn, name, nth, "readable" if readable else "withheld", fx["drops"], maxlate, len(ready))
                        if nth == F7_THREADS_KEPT:
                            m2rows.append((readable, kept))
                        else:
                            data.append("data f7_threads=1 at 33: " + line)
                        print(line)
                    except (ktrace.Refused, KeyError, ValueError) as e:
                        print("f7m2-row %s %s threads=%d withheld trace=INCONCLUSIVE (%s)" % (rn, name, nth, e))
                        if nth == F7_THREADS_KEPT:
                            m2rows.append((False, False))
                if prio == 50:
                    data.append("data f7_priority=50 %s %s max_late_ns_in_window=%s" % (rn, name, maxlate))
    for d in data:
        print(d)
    verdict, readable, withheld = f7m2(m2rows)
    print("F7.m2=%s readable=%d withheld=%d" % (verdict, readable, withheld))
    return 0


# ---- tries: A1's seeds and F7.m2's mutants (R317 item 4), on host-made data ---------------------------------------

def tries():
    import tempfile
    work = tempfile.mkdtemp(prefix="t07-readout-tries-")
    sim_host = os.path.join(work, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(REPO, "target",
                    "include"), "-o", sim_host, os.path.join(REPO, "tests", "host", "sim_host.c")], check=True,
                   capture_output=True, timeout=120)
    scn = os.path.join(HERE, "scn", "f6a-100.scn")
    empty = os.path.join(work, "empty.accept")
    open(empty, "w").close()
    lines = subprocess.run([sim_host, "replay-new", scn, empty, "f6a100"], capture_output=True, text=True,
                           timeout=60).stdout.splitlines()
    good = records_problems(lines)
    print("try a1 good: records=%s %s" % ("PASS" if not good else "FAIL", good))
    ci = [i for i, l in enumerate(lines) if l.startswith("CYCLE ")]
    li = [i for i, l in enumerate(lines) if l.startswith("LAUNCH")][0]
    sw = lines[ci[9]].split()
    sw[2], sw[3] = sw[3], sw[2]
    seeds = {"a CYCLE line missing": lines[:ci[7]] + lines[ci[7] + 1:],
             "two fields swapped": lines[:ci[9]] + [" ".join(sw)] + lines[ci[9] + 1:],
             "a second LAUNCH": lines[:li + 1] + [lines[li]] + lines[li + 1:],
             "contract=4 on a v5 row": lines[:li] + [lines[li].replace("contract=5", "contract=4")] + lines[li + 1:]}
    ok = not good
    for name, s in seeds.items():
        p = records_problems(s)
        ok = ok and bool(p)
        print("try a1 seed %s: records=%s %s" % (name, "PASS" if not p else "FAIL", p[:1]))
    r = a4_row(lines, open(scn).read(), sim_host, work, "try.f6a100")
    print("try a4 on the host-made section: %s" % {k: r[k] for k in ("replay", "model", "faults", "frozen")})
    ok = ok and (r["replay"], r["model"], r["faults"], r["frozen"]) == ("SAME", "SAME", "PASS", "PASS")
    bad = list(lines)
    i = next(i for i, l in enumerate(bad) if l.startswith("TRACE 250 "))
    f = bad[i].split()
    f[8] = str(int(f[8]) + 1)
    bad[i] = " ".join(f)
    r = a4_row(bad, open(scn).read(), sim_host, work, "try.f6a100b")
    print("try a4 seed rep_tick changed at tick 250: %s" % {k: r[k] for k in ("replay", "model", "frozen")})
    ok = ok and r["replay"] == "DIFFERS" and r["frozen"] == "FAIL"
    # F7.m2's rule on made-up rows: (drops, lateness in the window, READY intervals of 10 ms or more)
    base = [(0, [1000000] * 150, 1)] * 4
    def verdict(rows):
        return f7m2([f7m2_row(*r) for r in rows])
    print("try f7m2 base (4 readable rows, each with an interval): %s" % (verdict(base),))
    ok = ok and verdict(base)[0] == "KEPT"
    mut = {"a READY interval shortened under 10 ms (none left in a readable row)": [(0, [1000000] * 150, 0)] + base[1:],
           "a dropped buffer in three rows": [(1, [1000000] * 150, 1)] * 3 + base[3:],
           "a late cycle (5,000,001 ns) in the window of three rows": [(0, [1000000] * 149 + [5000001], 1)] * 3 + base[3:],
           "one dropped buffer (row withheld, 3 readable left)": [(1, [1000000] * 150, 1)] + base[1:]}
    want = {"a READY interval shortened under 10 ms (none left in a readable row)": "NOT_KEPT",
            "a dropped buffer in three rows": "OPEN", "a late cycle (5,000,001 ns) in the window of three rows": "OPEN",
            "one dropped buffer (row withheld, 3 readable left)": "KEPT"}
    for name, rows in mut.items():
        v = verdict(rows)
        ok = ok and v[0] == want[name]
        print("try f7m2 mutant %s: %s (wanted %s)" % (name, v, want[name]))
    # intervals() on made-up facts: cycles at 1 GHz; the window [1000, 2000) cycles x 10^6
    fx = {"cps": 1000000000, "w0": 1000000000, "w1": 2000000000,
          "states": [(1000000000, 1010000000, "ready"), (1500000000, 1509990000, "ready"), (900000000, 950000000, "ready"),
                     (1600000000, 1700000000, "reply"), (2000000000, 2050000000, "ready")]}
    got = (len(intervals(fx, "ready", READY_NS)), len(intervals(fx, "reply", 0)))
    print("try intervals: a 10 ms READY at the window's start counts, 9.99 ms does not, before and at its end do not: "
          "%s (wanted (1, 1))" % (got,))
    ok = ok and got == (1, 1)
    print("try 5,000,000 ns exactly is within the limit: %s" % (f7m2_row(0, [5000000], 1),))
    ok = ok and f7m2_row(0, [5000000], 1) == (True, True)
    print("tries=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

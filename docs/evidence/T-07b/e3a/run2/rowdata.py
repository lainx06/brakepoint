"""T-07b NEXT 72 step 2: block A run 2's row (e3l1) as data, each item with its excerpt. Throwaway, not product code;
stdlib only; no verdict (the row is never an E3 row, R332 Q-L3). Usage (repository root):
  python3 -I -B docs/evidence/T-07b/e3a/run2/rowdata.py > docs/evidence/T-07b/e3a/run2/rowdata.txt
It reads ~/t07b-scratch/e3a/runs/e3l-20261202T193354Z/serial.log, refuses it unless its sha256 and size are NEXT 72's,
removes each line's trailing \\r and prints, each line of the log with its serial line number ("<n> | <line>"):
  1. HAM's log (section e3_ham_log), every line as written;
  2. the launcher's record (section e3_launch.e3l1), whole, then its fields one per line in the order the line holds
     them (R334's: the policy handle, type0, the ids, setgid, setuid, the transition, the read-back, pgid, sid, result);
  3. the driver's lines for the row and HAM's start and stop (CONF, HAM, FIND, HAMCALL, ARMED, LEFTOVER, ROWEND,
     HAMSTOP, and the secpolgenerate lines inside section e3_rows); armed_ns against simd's CYCLE N wall_ns;
  4. whether HAM restarted the controller, as the records state it: HAM's log lines that name the entity or the
     killed pid, its Restarted: lines, the launcher record's result (data; nothing is decided here), and the
     launcher's start (its mono_ns) against CYCLE N's wall_ns;
  5. simd's CLIENT and WRITER lines (all of them), FAULT, the last ACCEPT at or before N and the first after N; the
     CLIENT lines of a pid other than the runner's and the killed controller's (the "new pid");
  6. c - N, and R_regain read as R332 Q-L5 rules (a tick: N + lease - 1 + ceil(|v_(N+lease-1)| / dv_brk), with lease
     = SCENARIO's lease_ticks, v = TRACE's v_um_s at tick N+lease-1, dv_brk = brake_mm_s2 * 1000 * tick_ns / 10^9
     um/s per tick), in emulation;
  7. HAM's view after the row (section e3_hamstate.e3l1, whole);
  8. pidin's lines for HAM's threads (name ending /ham) in each pidin listing of section e3_rows, with the listing's
     header line;
  9. the GROUP lines (getpgid, getsid of the launcher pid, from the driver) and the launcher's own pgid and sid;
  10. the sections e3_ham_stdio and e3_hamctrl, whole.
Writes nothing but its standard output."""

import hashlib
import math
import os
import re
import sys

RUN = os.path.join(os.path.expanduser("~"), "t07b-scratch", "e3a", "runs", "e3l-20261202T193354Z")
SERIAL_SHA = "39601e3fc64c6f62f906139dd85244c8589a4990205edd8bef68e64e059c4aa5"
SERIAL_BYTES = 2856213
ROW = "e3l1"


def section(lines, name):
    """[(line number, line)] inside the one "=== CRASHLAB BEGIN <name>" .. "=== CRASHLAB END <name> rc=N" section."""
    begins = [i for i, l in enumerate(lines) if l == "=== CRASHLAB BEGIN %s" % name]
    if len(begins) != 1:
        raise SystemExit("rowdata=REFUSED section %s begins %d times" % (name, len(begins)))
    out = []
    for i in range(begins[0] + 1, len(lines)):
        if re.match(r"^=== CRASHLAB END %s rc=-?\d+$" % re.escape(name), lines[i]):
            return out
        out.append((i + 1, lines[i]))
    raise SystemExit("rowdata=REFUSED section %s is not ended" % name)


def show(items):
    for n, l in items:
        print("%6d | %s" % (n, l))


def kv(line):
    return dict(re.findall(r"(\w+)=(\S+)", line))


def main():
    with open(os.path.join(RUN, "serial.log"), "rb") as f:
        raw = f.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != SERIAL_SHA or len(raw) != SERIAL_BYTES:
        print("rowdata=REFUSED serial.log sha256=%s bytes=%d is not NEXT 72's" % (got, len(raw)))
        return 1
    lines = [l[:-1] if l.endswith("\r") else l for l in raw.decode("latin-1").split("\n")]
    print("# rowdata.py: serial.log of run e3l-20261202T193354Z (block A run 2), sha256=%s bytes=%d; row %s; data, "
          "no verdict" % (got, len(raw), ROW))
    drv = section(lines, "e3_rows")
    runner = section(lines, "runner.%s" % ROW)
    simd = section(lines, "simd.%s" % ROW)
    launch = section(lines, "e3_launch.%s" % ROW)
    hamlog = section(lines, "e3_ham_log")

    print("\n== 1. HAM's log (section e3_ham_log), every line as written: %d lines" % len(hamlog))
    show(hamlog)

    print("\n== 2. the launcher's record (section e3_launch.%s): %d line(s)" % (ROW, len(launch)))
    show(launch)
    rec = [l for _, l in launch if l.startswith("E3LAUNCH ")]
    for l in rec:
        for k, v in re.findall(r"(\w+)=(\S+)", l):
            print("  launcher %s=%s" % (k, v))

    print("\n== 3. the driver's lines (section e3_rows), and armed_ns against CYCLE N")
    show([(n, l) for n, l in drv if re.match(r"^(CONF|HAM|FIND|HAMCALL|ARMED|LEFTOVER|ROWEND|HAMSTOP) ", l)
          or l.startswith("secpolgenerate: ")])
    rowend = [kv(l) for _, l in drv if l.startswith("ROWEND row=%s " % ROW)]
    armed = [kv(l) for _, l in drv if l.startswith("ARMED row=%s " % ROW)]
    spawn = [kv(l) for _, l in runner if l.startswith("SPAWN ")]
    if len(rowend) != 1 or len(armed) != 1 or len(spawn) != 1:
        print("rowdata=REFUSED not one ROWEND, ARMED and SPAWN line for the row")
        return 1
    big_n = int(rowend[0]["N"])
    killed = spawn[0]["controller_pid"]
    runner_pid = [kv(l) for _, l in drv if l.startswith("FIND row=%s " % ROW)][0]["runner_pid"]
    cyc = [(n, l) for n, l in simd if l.startswith("CYCLE %d " % big_n)]
    show(cyc)
    wall = int(kv(cyc[0][1])["wall_ns"]) if len(cyc) == 1 else None
    a_ns = int(armed[0]["armed_ns"])
    print("  N=%d armed_ns=%d CYCLE_N_wall_ns=%s armed_ns_minus_wall_ns=%s (CLOCK_MONOTONIC both, in emulation)" % (
        big_n, a_ns, wall, a_ns - wall if wall is not None else "none"))

    print("\n== 4. whether HAM restarted the controller, as the records state it (killed pid %s, runner pid %s)"
          % (killed, runner_pid))
    entity = "e3%s" % ROW
    show([(n, l) for n, l in hamlog if entity in l or re.search(r"\bPid %s\b|pid: %s\b" % (killed, killed), l)
          or "Restarted:" in l])
    for l in rec:
        f = kv(l)
        print("  launcher pid=%s ppid=%s result=%s (the pid HAM spawned; an exec happens only on result=exec)"
              % (f.get("pid"), f.get("ppid"), f.get("result")))
        if wall is not None and "mono_ns" in f:
            print("  launcher mono_ns=%s minus CYCLE N wall_ns=%d: %d ns (CLOCK_MONOTONIC both, in emulation)"
                  % (f["mono_ns"], wall, int(f["mono_ns"]) - wall))
    print("  E3LAUNCH_EXEC lines: %d" % sum(l.startswith("E3LAUNCH_EXEC ") for _, l in launch))

    print("\n== 5. simd: CLIENT, WRITER, FAULT, ACCEPT around N")
    show([(n, l) for n, l in simd if re.match(r"^(CLIENT|WRITER|FAULT) ", l)])
    acc = [(n, l) for n, l in simd if l.startswith("ACCEPT ")]
    before = [x for x in acc if int(x[1].split()[1]) <= big_n]
    after = [x for x in acc if int(x[1].split()[1]) > big_n]
    print("  ACCEPT lines: %d; the last at or before N:" % len(acc))
    show(before[-1:])
    print("  the first after N: %s" % ("none" if not after else ""))
    show(after[:1])
    new = [(n, l) for n, l in simd if l.startswith("CLIENT ") and kv(l).get("pid") not in (killed, runner_pid)]
    print("  CLIENT lines of a pid other than the runner's (%s) and the killed controller's (%s): %d"
          % (runner_pid, killed, len(new)))
    show(new)
    show([(n, l) for n, l in simd if l.startswith("SUMMARY ")])

    print("\n== 6. c - N and R_regain (R332 Q-L5: a tick), in emulation")
    scn = [kv(l) for _, l in simd if l.startswith("SCENARIO ")][0]
    lease, tick_ns, brake = int(scn["lease_ticks"]), int(scn["tick_ns"]), int(scn["brake_mm_s2"])
    k = big_n + lease - 1
    tr = [(n, l) for n, l in simd if re.match(r"^TRACE %d " % k, l)]
    show(tr)
    v = int(tr[0][1].split()[3])
    dv = brake * 1000 * tick_ns // 10 ** 9
    if brake * 1000 * tick_ns % 10 ** 9:
        print("rowdata=REFUSED dv_brk is not a whole number of um/s per tick")
        return 1
    regain = big_n + lease - 1 + math.ceil(abs(v) / dv)
    c = int(after[0][1].split()[1]) if after else None
    print("  lease_ticks=%d tick_ns=%d brake_mm_s2=%d dv_brk=%d um/s per tick; v_um_s at tick %d = %d" % (
        lease, tick_ns, brake, dv, k, v))
    print("  R_regain = %d + %d - 1 + ceil(%d / %d) = %d" % (big_n, lease, abs(v), dv, regain))
    print("  c=%s c_minus_N=%s regain_margin=%s" % (c if c is not None else "none",
                                                   c - big_n if c is not None else "none",
                                                   regain - c if c is not None else "none"))

    print("\n== 7. HAM's view after the row (section e3_hamstate.%s), whole" % ROW)
    show(section(lines, "e3_hamstate.%s" % ROW))

    print("\n== 8. pidin's lines for HAM's threads (section e3_rows)")
    show([(n, l) for n, l in drv if re.match(r"^\s+pid tid name", l) or re.search(r"/ham\s", l)
          or l.startswith("PIDIN ")])

    print("\n== 9. getpgid and getsid")
    show([(n, l) for n, l in section(lines, "e3_hamstate.%s" % ROW) if l.startswith("GROUP ")])
    for l in rec:
        f = kv(l)
        print("  launcher's own: pid=%s pgid=%s sid=%s" % (f.get("pid"), f.get("pgid"), f.get("sid")))
    show([(n, l) for n, l in runner if l.startswith(("SPAWN ", "EXIT "))])

    print("\n== 10. sections e3_ham_stdio and e3_hamctrl, whole")
    for name in ("e3_ham_stdio", "e3_hamctrl"):
        s = section(lines, name)
        print("  %s: %d line(s)" % (name, len(s)))
        show(s)
    print("\n# rowdata=OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

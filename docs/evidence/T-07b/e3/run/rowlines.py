"""T-07b NEXT 76 step 3: the serial lines behind each row's facts in E3's readout, for e3.md. Throwaway, not product
code; stdlib only; no verdict (the verdict is the readout's last line, docs/evidence/T-07b/e3/run/readout.txt).
Usage (repository root):
  python3 -I -B docs/evidence/T-07b/e3/run/rowlines.py > docs/evidence/T-07b/e3/run/rowlines.txt
It reads only committed files: the dump-free excerpt docs/evidence/T-07b/e3/run/excerpt.txt (refused unless its first
line names the run's serial sha256 from NEXT 76 and its last line is `# excerpt=OK ...`) and the rows of
docs/evidence/T-07b/e3/rows-e3.txt. Each printed line is `<serial line number> | <the serial line>`, as the excerpt
holds it. Per row it prints, under the fact they bear on (the readout's docstring states each fact's pattern):
  ham_ran   the driver's five HAMCALL lines of the row and HAM's log lines `Attached Other Entity: e3<row>`,
            `Condition Added: e3<row>/death`, `Action Restart Added: e3<row>/death/restart`;
  armed     the driver's ARMED line of the row and simd's CYCLE N line;
  complete  simd's FAULT and SUMMARY lines, the runner's SPAWN, ARM and EXIT lines and its END line;
  (a)       HAM's log line `Entity "e3<row>" with pid: <killed> died`, the line after it, and the launcher's E3LAUNCH line;
  (b)       simd's CLIENT lines of the launcher record's pid;
  (c)       simd's WRITER open lines at a tick > N and the line after each;
  (d)       simd's first ACCEPT line at a tick > N after the first such WRITER open, and any WRITER close after it;
  (h)       every CLIENT line and WRITER open line of the row's simd section, by type (R342's check reads these);
  data      SCENARIO's lease_ticks, tick_ns and brake_mm_s2, the TRACE line of tick N + lease - 1, and three values
            computed here on their own, to set beside the readout's data: c - N, R_regain (R332 Q-L5: N + lease - 1
            + ceil(|v| / dv_brk), dv_brk = brake_mm_s2 x 1000 x tick_ns / 10^9 um/s per tick) and its margin, and the
            largest wall_ns - deadline_ns of the CYCLE lines N .. c; the driver's ROWEND line and the GROUP lines of
            HAM's view of the row.
Writes nothing but its standard output."""

import os
import re
import sys

X = "docs/evidence/T-07b/e3/run/excerpt.txt"
ROWS = "docs/evidence/T-07b/e3/rows-e3.txt"
SERIAL_SHA = "d744cc152cc3d14db88f231e6a27159e219ebd0ebd70d720f434f3c8ea660bb3"


def refuse(msg):
    print("rowlines=REFUSED " + msg)
    sys.exit(1)


def main():
    if not (os.path.isfile(X) and os.path.isfile(ROWS)):
        refuse("run me from the repository root")
    raw = open(X, encoding="latin-1").read().rstrip("\n").split("\n")
    if not raw[0].startswith("# excerpt.py: ") or ("sha256=%s " % SERIAL_SHA) not in raw[0] \
            or not raw[-1].startswith("# excerpt=OK "):
        refuse("%s is not the excerpt of serial %s" % (X, SERIAL_SHA))
    L = []   # (serial line number, text)
    for l in raw[1:-1]:
        m = re.match(r"^ *([0-9]+) \| (.*)$", l)
        if m:
            L.append((int(m.group(1)), m.group(2)))
    print("# rowlines.py: %s (%d serial lines with numbers), rows from %s" % (X, len(L), ROWS))

    def sec(name):
        b = [i for i, (_, t) in enumerate(L) if t == "=== CRASHLAB BEGIN " + name]
        e = [i for i, (_, t) in enumerate(L) if re.fullmatch(r"=== CRASHLAB END %s rc=-?[0-9]+" % re.escape(name), t)]
        if len(b) != 1 or len(e) != 1 or e[0] < b[0]:
            refuse("section %s is not there once" % name)
        return L[b[0] + 1:e[0]], L[e[0]]

    def show(tag, items):
        for n, t in items:
            print("  %-8s %5d | %s" % (tag, n, t))
        if not items:
            print("  %-8s (no line)" % tag)

    rows = []
    for l in open(ROWS, encoding="utf-8").read().split("\n"):
        w = l.split()
        if len(w) == 3 and not l.startswith("#"):
            rows.append((w[0], int(w[2])))
    drv, _ = sec("e3_rows")
    hamlog, _ = sec("e3_ham_log")
    for lab, n in rows:
        run, run_end = sec("runner." + lab)
        simd, _ = sec("simd." + lab)
        launch, _ = sec("e3_launch." + lab)
        state, _ = sec("e3_hamstate." + lab)
        spawn = [x for x in run if x[1].startswith("SPAWN ")]
        killed = int(re.search(r" controller_pid=([0-9]+) ", spawn[0][1]).group(1)) if len(spawn) == 1 else None
        e3l = [x for x in launch if x[1].startswith("E3LAUNCH ")]
        newpid = int(re.search(r"^E3LAUNCH pid=([0-9]+) ", e3l[0][1]).group(1)) if len(e3l) == 1 else None
        print("== row %s N=%d killed=%s new_pid=%s (the runner's SPAWN controller_pid; the launcher record's pid)" % (
            lab, n, killed, newpid))
        ent = "e3" + lab
        show("ham_ran", [x for x in drv if x[1].startswith("HAMCALL row=%s " % lab)] +
             [x for x in hamlog if re.search(r"Ham: (Attached Other Entity: %s|Condition Added: %s/death|Action "
                                             r"Restart Added: %s/death/restart)$" % (ent, ent, ent), x[1])])
        show("armed", [x for x in drv if x[1].startswith("ARMED row=%s " % lab)] +
             [x for x in simd if x[1].startswith("CYCLE %d " % n)])
        show("complete", [x for x in simd if x[1].startswith(("FAULT ", "SUMMARY "))] +
             [x for x in run if x[1].startswith(("SPAWN ", "ARM ", "EXIT "))] + [run_end])
        died = [i for i, x in enumerate(hamlog) if x[1].endswith('Ham: Entity "%s" with pid: %s died' % (ent, killed))]
        show("(a)", [x for i in died for x in hamlog[i:i + 2]] + e3l)
        show("(b)", [x for x in simd if x[1].startswith("CLIENT ") and (" pid=%s " % newpid) in x[1]])
        wo = [i for i, x in enumerate(simd) if re.match(r"WRITER ([0-9]+) open ", x[1])
              and int(x[1].split()[1]) > n]
        show("(c)", [x for i in wo for x in simd[i:i + 2]])
        ctick, dl = None, []
        if wo:
            for x in simd[wo[0] + 1:]:
                m = re.match(r"ACCEPT ([0-9]+) ", x[1])
                if m and int(m.group(1)) > n:
                    ctick, dl = int(m.group(1)), [x]
                    break
            dl += [x for x in simd[wo[0] + 1:] if re.fullmatch(r"WRITER [0-9]+ close", x[1])]
        show("(d)", dl)
        cw = [x for x in simd if x[1].startswith("CLIENT ") or re.match(r"WRITER [0-9]+ open ", x[1])]
        types = sorted({w[5:] for _, t in cw for w in t.split() if w.startswith("type=")})
        print("  %-8s %d CLIENT and WRITER open lines in simd.%s; their types: %s" % ("(h)", len(cw), lab,
                                                                                     ", ".join(types)))
        show("(h)", cw)
        scen = [x for x in simd if x[1].startswith("SCENARIO ")]
        sk = dict(w.split("=", 1) for w in scen[0][1].split()[1:] if "=" in w) if len(scen) == 1 else {}
        lease, tick_ns, brake = int(sk["lease_ticks"]), int(sk["tick_ns"]), int(sk["brake_mm_s2"])
        tr = [x for x in simd if x[1].startswith("TRACE %d " % (n + lease - 1))]
        print("  %-8s SCENARIO lease_ticks=%d tick_ns=%d brake_mm_s2=%d (serial line %d)" % (
            "data", lease, tick_ns, brake, scen[0][0]))
        show("data", tr)
        v = abs(int(tr[0][1].split()[3])) if len(tr) == 1 else None
        reg = n + lease - 1 + -(-v * 10 ** 9 // (brake * 1000 * tick_ns)) if v is not None else None
        late = []
        for _, t in simd:
            m = re.match(r"CYCLE ([0-9]+) deadline_ns=([0-9]+) wall_ns=([0-9]+) ", t)
            if m and ctick is not None and n <= int(m.group(1)) <= ctick:
                late.append(int(m.group(3)) - int(m.group(2)))
        print("  %-8s recomputed here: c=%s c_minus_N=%s v_um_s=%s R_regain=%s margin=%s max_lateness_ns_N_to_c=%s "
              "(over %d CYCLE lines)" % ("data", ctick, ctick - n if ctick is not None else None, v, reg,
                                         reg - ctick if reg is not None and ctick is not None else None,
                                         max(late) if late else None, len(late)))
        show("data", [x for x in drv if x[1].startswith("ROWEND row=%s " % lab)] +
             [x for x in state if x[1].startswith("GROUP ")] + [x for x in simd if x[1].startswith("DENIED ")])
    print("# rowlines=OK rows=%d" % len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())

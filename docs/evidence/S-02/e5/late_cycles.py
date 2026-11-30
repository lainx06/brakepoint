#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, NEXT 53 step 2): data only, decides nothing.

For each of the twelve committed serial excerpts under docs/evidence/S-02/e5/records-a/ (records_a.py's), and each
simd.M<n> section in it, recomputes measure 2's lateness (stop-q4a.md section 4: d_1 = wall_0 + 10 ms, then
d_(k+1) = d_k + 10 ms if that is after wall_k, else wall_k + 10 ms; lateness_k = wall_k - d_k) on its own, a second
reading beside scratch/e5_gate.py's, and prints, for every cycle over 5,000,000 ns, the excerpt's lines from TRACE k-2
to TRACE k+2 (numbered as in the serial log), with each TRACE line's lateness and its gap from the TRACE before. Last:
per run and row, the count of cycles over 5 ms and the largest lateness, so they can be set beside readout-a.txt.
Read only; no QEMU, no network, no AI; stdlib only.
Usage (repository root): python3 -I -B docs/evidence/S-02/e5/late_cycles.py
"""

import hashlib
import os
import re
import sys

REC = "docs/evidence/S-02/e5/records-a"
TICK = 10_000_000
LIMIT = 5_000_000


def main():
    me = open(os.path.realpath(__file__), "rb").read()
    print("late_cycles: script sha256=%s; data only, decides nothing" % hashlib.sha256(me).hexdigest())
    summary = []
    for run in sorted(os.listdir(REC), key=lambda n: n.split("-", 1)[1]):
        path = os.path.join(REC, run, "serial-excerpt.txt")
        if not os.path.isfile(path):
            continue
        raw = open(path, "rb").read()
        print("== %s (%s sha256=%s)" % (run, path, hashlib.sha256(raw).hexdigest()))
        lines = raw.decode("latin-1").split("\n")[2:]
        cur, secs = None, {}
        for l in lines:
            m = re.match(r"^\s*(\d+): (.*)$", l)
            if not m:
                continue
            n, text = int(m.group(1)), m.group(2)
            b = re.match(r"^=== CRASHLAB BEGIN (simd\.M\d)$", text)
            if b:
                cur = b.group(1)
                secs[cur] = []
                continue
            if text.startswith("=== CRASHLAB END "):
                cur = None
                continue
            if cur:
                secs[cur].append((n, text))
        for sec in sorted(secs):
            body = secs[sec]
            walls = {}
            for i, (n, text) in enumerate(body):
                if text.startswith("TRACE "):
                    f = text.split(" ")
                    walls[int(f[1])] = (int(f[-1]), i)
            ks = sorted(walls)
            if ks != list(range(len(ks))):
                print("  %s: TRACE ticks not 0 .. %d each once: not read" % (sec, len(ks) - 1))
                continue
            late, d = {}, walls[0][0] + TICK
            for k in ks[1:]:
                late[k] = walls[k][0] - d
                d = d + TICK if d + TICK > walls[k][0] else walls[k][0] + TICK
            over = [k for k in ks[1:] if late[k] > LIMIT]
            kmax = max(late, key=lambda k: (late[k], -k))
            summary.append("%s %s: cycles over 5 ms %d%s; largest lateness %.3f ms at cycle %d" % (
                run, sec[5:], len(over), (" (" + " ".join(str(k) for k in over) + ")") if over else "",
                late[kmax] / 1e6, kmax))
            for k in over:
                print("  %s cycle %d: lateness %.3f ms" % (sec, k, late[k] / 1e6))
                a = walls[max(0, k - 2)][1]
                z = walls[min(ks[-1], k + 2)][1]
                for n, text in body[a:z + 1]:
                    extra = ""
                    if text.startswith("TRACE "):
                        j = int(text.split(" ")[1])
                        gap = (walls[j][0] - walls[j - 1][0]) / 1e6 if j else 0.0
                        extra = "    [gap %.3f ms%s]" % (gap, "; lateness %.3f ms" % (late[j] / 1e6) if j else "")
                    print("    %6d: %s%s" % (n, text[:150], extra))
    print("== summary (compare readout-a.txt's per-row lines)")
    for s in summary:
        print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())

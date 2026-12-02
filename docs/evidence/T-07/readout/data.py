"""T-07 NEXT 63 step 2, the data beside the readout (no rule; throwaway, not product code). Run with `python3 -I -B`
from the repository root; reads the three run folders under ~/t07-scratch/stop1/runs, writes the dump-free excerpts
into docs/evidence/T-07/readout/records/<run>/serial-excerpt.txt (its own fixed folder, refused if it exists), and
prints on stdout:
  - lab_test's M1-M5 lines (R329 Q-L1 expects INCONCLUSIVE, trace_malformed) and its TESTS line;
  - t07_rows' ROW and KTRACE lines;
  - each DUMPTIME line, with the section's ticks, its bytes per tick, and the CYCLE lines' own bytes per tick
    (plan Q-P7; card A9);
  - every hog record (the hog's HOG and HOG-THREAD lines) and the runner's HOG line;
  - the autorun's pidin lines (plan Q-P5: every thread's priority), from the t07n boot;
  - the excerpts' sizes and SHA-256."""

import hashlib
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
S = os.path.expanduser("~/t07-scratch/stop1/runs")
RUNS = ("t07n-20261202T000504Z", "t07t1-20261202T000711Z", "t07t2-20261202T001724Z")
OUT = os.path.join(REPO, "docs", "evidence", "T-07", "readout", "records")


def sections(lines):
    out, name, cur = {}, None, None
    for line in lines:
        m = re.match(r"^=== CRASHLAB BEGIN (\S+)$", line)
        if m and cur is None:
            name, cur = m.group(1), []
            continue
        if cur is not None:
            if re.match(r"^=== CRASHLAB END %s rc=-?\d+$" % re.escape(name), line):
                out[name] = cur
                cur = None
            else:
                cur.append(line)
    return out


def excerpt(lines):
    """The log with each DUMP/KDUMP body replaced by one line naming it; every other line kept with its number."""
    out, i = [], 0
    while i < len(lines):
        m = re.match(r"^=== CRASHLAB (K?DUMP) BEGIN (\S+)", lines[i])
        if m:
            j = i + 1
            while j < len(lines) and not re.match(r"^=== CRASHLAB %s END " % m.group(1), lines[j]):
                j += 1
            out.append("%6d-%d: [the %s of %s, %d lines, BEGIN and END included: left out]" % (
                i + 1, j + 1, "od dump" if m.group(1) == "DUMP" else "kernel-trace dump", m.group(2), j - i + 1))
            i = j + 1
            continue
        out.append("%6d: %s" % (i + 1, lines[i]))
        i += 1
    return out


def main():
    if os.path.exists(OUT):
        sys.exit("data: %s exists" % OUT)
    for run in RUNS:
        with open(os.path.join(S, run, "serial.log"), "rb") as f:
            lines = f.read().decode("latin-1").replace("\r", "").split("\n")
        sec = sections(lines)
        print("== %s" % run)
        lab = sec.get("lab_test", [])
        for l in lab:
            if l.startswith(("TEST ", "TESTS ")):
                print("lab_test %s" % l)
        for l in sec.get("t07_rows", []):
            if l.startswith(("ROW ", "KTRACE ")):
                print("t07_rows %s" % l)
        for l in sec.get("t07_dumptime", []):
            m = re.match(r"^DUMPTIME label=(\S+) bytes=(\d+) ns=(\d+)$", l)
            if not m:
                continue
            simd = sec.get("simd." + m.group(1), [])
            ticks = sum(1 for x in simd if x.startswith("TRACE "))
            cyc = [x for x in simd if x.startswith("CYCLE ")]
            cyc_bytes = sum(len(x) + 1 for x in cyc)
            print("%s ticks=%d bytes_per_tick=%.1f cycle_lines=%d cycle_bytes_per_line=%.1f dump_ms=%.1f" % (
                l, ticks, int(m.group(2)) / max(ticks, 1), len(cyc), cyc_bytes / max(len(cyc), 1),
                int(m.group(3)) / 1e6))
        for name in sorted(n for n in sec if n.startswith("hog.")):
            for l in sec[name]:
                print("%s %s" % (name, l))
            runner = sec.get("runner." + name[4:], [])
            for l in runner:
                if l.startswith("HOG "):
                    print("runner.%s %s" % (name[4:], l))
        if run.startswith("t07n"):
            for l in sec.get("t07_pidin", []):
                print("pidin %s" % l)
        rd = os.path.join(OUT, run)
        os.makedirs(rd)
        ex = os.path.join(rd, "serial-excerpt.txt")
        with open(ex, "w", encoding="latin-1") as f:
            f.write("\n".join(excerpt(lines)) + "\n")
        with open(ex, "rb") as f:
            data = f.read()
        print("excerpt %s bytes=%d sha256=%s" % (os.path.relpath(ex, REPO), len(data), hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

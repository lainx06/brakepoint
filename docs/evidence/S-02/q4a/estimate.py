#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). Stop Q4a: an estimate (UNVERIFIED: no E5 boot has run) of how long
block-q4a.sh's boots take, made from committed records only (git blobs at HEAD), to choose the block's timeout.

1. The guest's od output rate: E8's two boots differ in one kernel-trace dump; the extra serial bytes over the extra
   seconds (docs/evidence/S-02/e8/records/e8a/run.txt and e8b/run.txt: start_utc, end_utc, serial_bytes).
2. An untraced matrix boot: E2q's two matrix boots (docs/evidence/S-02/e2/records-q/e2-hang/run.txt, e2-crash/run.txt)
   each printed one kernel-trace dump of M5 (their images traced locks/ktrace-matrix's row); their time less that
   dump's serial bytes at rate 1. The dump's serial bytes are its od lines (from the serial excerpt's "left out" line,
   less BEGIN and END) times 50 (16 bytes as " xx" times 16, then CR LF).
3. A traced boot (e5t, rows M1-M5): an untraced boot plus the five rows' dumps at rate 1. A 700-tick row's trace is
   taken as the mean size of the committed 700-tick traces (C6, C7, M5 of T-04d's runs, git ls-tree -l); M1 has 400
   ticks, so its trace is taken as 400/700 of that mean. od makes 50 bytes of serial from 16 bytes of trace.
4. The block: 6 untraced and 6 traced boots; and the same with every traced boot cut at e5-run.sh's QEMU timeout
   (1200 s, plus timeout's 10 s kill-after and about 5 s of image copies).
Prints each input with its source and every step's number. Read only; stdlib only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/S-02/q4a/estimate.py
"""

import datetime
import re
import subprocess
import sys

ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}


def git(*args):
    return subprocess.run(["/usr/bin/git"] + list(args), stdin=subprocess.DEVNULL, capture_output=True, env=ENV,
                          check=True).stdout.decode("utf-8", "replace")


def runtxt(path):
    kv = dict(l.split("=", 1) for l in git("cat-file", "blob", "HEAD:" + path).split("\n") if re.match(r"^\w+=", l))
    t = lambda s: datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
    return (t(kv["end_utc"]) - t(kv["start_utc"])).total_seconds(), int(kv["serial_bytes"])


def kdump_lines(excerpt):
    m = re.findall(r"\[the kernel-trace dump of (\S+), (\d+) lines, BEGIN and END included: left out\]",
                   git("cat-file", "blob", "HEAD:" + excerpt))
    return m


def main():
    print("estimate: an estimate from committed records, UNVERIFIED (no E5 boot has run)")
    ea, eb = "docs/evidence/S-02/e8/records/e8a/run.txt", "docs/evidence/S-02/e8/records/e8b/run.txt"
    (da, sa), (db, sb) = runtxt(ea), runtxt(eb)
    rate = (sa - sb) / (da - db)
    print("1. %s: %d s, %d serial bytes; %s: %d s, %d bytes; rate (%d - %d) / (%d - %d) = %.0f bytes/s" % (
        ea, da, sa, eb, db, sb, sa, sb, da, db, rate))
    bases = []
    for n in ("e2-hang", "e2-crash"):
        p = "docs/evidence/S-02/e2/records-q/%s/run.txt" % n
        d, s = runtxt(p)
        k = kdump_lines("docs/evidence/S-02/e2/records-q/%s/serial-excerpt.txt" % n)
        if len(k) != 1:
            print("estimate: STOPPED: %s's excerpt has %d kernel-trace dump lines, not 1" % (n, len(k)))
            return 1
        kb = (int(k[0][1]) - 2) * 50
        base = d - kb / rate
        bases.append(base)
        print("2. %s: %d s, %d serial bytes; its %s dump %s lines -> about %d bytes -> %.1f s; untraced about %.1f s" % (
            p, d, s, k[0][0], k[0][1], kb, kb / rate, base))
    base = sum(bases) / len(bases)
    print("   an untraced matrix boot: about %.1f s (the mean of the two)" % base)
    sizes = []
    for line in git("ls-tree", "-r", "-l", "HEAD", "docs/evidence/T-04d/runs").split("\n"):
        m = re.match(r"^\S+ blob \S+\s+(\d+)\t(\S+/ktrace/(C6|C7|M5)\.kev)$", line)
        if m:
            sizes.append(int(m.group(1)))
            print("3. %s: %s bytes" % (m.group(2), m.group(1)))
    mean = sum(sizes) / len(sizes)
    total = 4 * mean + mean * 400 / 700
    serial = total * 50 / 16
    traced = base + serial / rate
    print("   %d traces, mean %.0f bytes; M2-M5 4 x %.0f + M1 %.0f = %.0f bytes of trace -> %.0f bytes of serial -> "
          "%.1f s; a traced boot about %.1f s (e5-run.sh's QEMU timeout 1200 s)" % (
              len(sizes), mean, mean, mean * 400 / 700, total, serial, serial / rate, traced))
    block = 6 * base + 6 * traced
    cap = 6 * base + 6 * (1200 + 10 + 5)
    print("4. the block: 6 x %.1f + 6 x %.1f = %.0f s; with every traced boot cut at its QEMU timeout: 6 x %.1f + 6 x "
          "1215 = %.0f s" % (base, traced, block, base, cap))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""S-01 part 3: what simd's own records say about its cycle timing (read only, stdlib only).

Usage: python3 -I -B timing_records.py SERIAL_LOG ROW [ROW ...]

For each row's simd section (=== CRASHLAB BEGIN simd.<ROW> .. END), it reads the TRACE lines' last field (wall_ns,
docs/trace-format.md), the STALL lines and SUMMARY's max_lateness_ns, and prints:
  - the per-cycle lateness of docs/trace-format.md (wall_k - wall_(k-1) - 10 ms), its distribution, and how many
    cycles exceed S5's 5 ms;
  - the 10-cycle window (wall_(k+10) - wall_k) and how many exceed S5's 105 ms;
  - the armed deadline of each cycle, reconstructed from the recorded wall times with simd's own rule
    (sim_next_deadline in target/include/sim_core.h: d_1 = wall_0 + 10 ms; d_(k+1) = d_k + 10 ms if that is after
    wall_k, else wall_k + 10 ms), and wall_k - d_k, the time from that deadline to when simd handled the pulse;
  - whether the recomputed max lateness and STALL set equal what simd recorded.
It writes nothing. CRLF line ends are stripped (CLAUDE.md, T-01b).
"""
import statistics
import sys

TICK = 10_000_000
STALL_NS = 3 * TICK


def section(lines, row):
    begin, end = "=== CRASHLAB BEGIN simd.%s" % row, "=== CRASHLAB END simd.%s " % row
    starts = [i for i, l in enumerate(lines) if l == begin]
    ends = [i for i, l in enumerate(lines) if l.startswith(end)]
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        sys.exit("refused: %s needs exactly one BEGIN and one END after it (found %d, %d)" % (row, len(starts), len(ends)))
    return lines[starts[0] + 1:ends[0]]


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]


def ms(ns):
    return "%.3f ms" % (ns / 1e6)


def report(sec, row):
    walls, stalls, summary = {}, {}, None
    for l in sec:
        f = l.split(" ")
        if f[0] == "TRACE":
            k = int(f[1])
            if k in walls:
                sys.exit("refused: %s TRACE %d twice" % (row, k))
            walls[k] = int(f[-1])
        elif f[0] == "STALL":
            stalls[int(f[1])] = f[2]
        elif f[0] == "SUMMARY":
            summary = dict(x.split("=", 1) for x in f[1:])
    n = max(walls)
    if sorted(walls) != list(range(n + 1)) or summary is None:
        sys.exit("refused: %s TRACE ticks are not 0..%d each once, or no SUMMARY" % (row, n))
    late = {k: walls[k] - walls[k - 1] - TICK for k in range(1, n + 1)}
    win = {k: walls[k + 10] - walls[k] for k in range(0, n - 9)}
    d, dl = walls[0] + TICK, {}
    for k in range(1, n + 1):
        dl[k] = walls[k] - d
        d = d + TICK if d + TICK > walls[k] else walls[k] + TICK
    lv = list(late.values())
    print("== %s: cycles 0..%d (%d TRACE lines), STALL lines %d, SUMMARY max_lateness_ns=%s complete=%s"
          % (row, n, len(walls), len(stalls), summary.get("max_lateness_ns"), summary.get("complete")))
    print("lateness_k = wall_k - wall_(k-1) - 10 ms, k=1..%d: min %s, median %s, p99 %s, max %s (at cycle %d)"
          % (n, ms(min(lv)), ms(statistics.median(lv)), ms(pct(lv, 0.99)), ms(max(lv)), max(late, key=late.get)))
    print("cycles with lateness > 5 ms (S5 threshold): %d; > 1 ms: %d; < -1 ms (early): %d"
          % (sum(v > 5_000_000 for v in lv), sum(v > 1_000_000 for v in lv), sum(v < -1_000_000 for v in lv)))
    wv = list(win.values())
    print("window_k = wall_(k+10) - wall_k, k=0..%d: min %s, max %s; windows > 105 ms (S5 threshold): %d"
          % (n - 10, ms(min(wv)), ms(max(wv)), sum(v > 105_000_000 for v in wv)))
    dv = list(dl.values())
    print("wall_k - deadline_k (deadline reconstructed with sim_next_deadline): min %s, median %s, max %s (at cycle %d);"
          " negative (pulse handled before its deadline): %d"
          % (ms(min(dv)), ms(statistics.median(dv)), ms(max(dv)), max(dl, key=dl.get), sum(v < 0 for v in dv)))
    want_stalls = sorted(k for k in late if late[k] + TICK > STALL_NS)
    print("recomputed max lateness == SUMMARY max_lateness_ns: %s; recomputed STALL cycles == STALL lines: %s"
          % (max(lv) == int(summary["max_lateness_ns"]), want_stalls == sorted(stalls)))
    top = sorted(late, key=late.get, reverse=True)[:5]
    print("the five latest cycles (k: lateness, wall - deadline): "
          + "; ".join("%d: %s, %s" % (k, ms(late[k]), ms(dl[k])) for k in top))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8", errors="strict", newline="") as fh:
        lines = [l.rstrip("\n").rstrip("\r") for l in fh]
    for row in sys.argv[2:]:
        report(section(lines, row), row)


main()

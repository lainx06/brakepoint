#!/usr/bin/env python3
"""numbers.py: throwaway evidence script, not product code (T-12c scope item 7, A5; NEXT 137). It writes
docs/evidence/T-12c/numbers.md's text to stdout: the numbers the README and the video need from the fresh lab run
f1 (lab-20261213T210439Z, rows C6 and C7), each found by a pattern in a committed record and printed with that
record's file and line and the line itself, and with the sentence "in emulation, under these assumptions" and the
assumption list of the row's own checker report. Nothing is computed here but two differences of ticks and their
products with the tick length, each shown with its inputs. A pattern that does not match exactly once is an error
(exit 1): no number is printed without its record.
The records: f1/verdicts/ (checker-v8's reports: `checker/check.py matrix <run> --rows ... --out`), f1/timeline/
(host/ktrace.py filter and check on the decoded kernel traces of C6 and C7), the run's serial.log.
    python3 -I -B docs/evidence/T-12c/numbers.py > docs/evidence/T-12c/numbers.md
    python3 -I -B docs/evidence/T-12c/numbers.py --check      (the committed numbers.md is this text: NUMBERS=SAME)
stdlib only; reads only."""

import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
E = "docs/evidence/T-12c"
RUN = E + "/runs/lab-20261213T210439Z"
FILES = {}


def lines(path):
    if path not in FILES:
        with open(os.path.join(REPO, path), encoding="utf-8", errors="replace") as f:
            FILES[path] = [l.rstrip("\r\n") for l in f]
    return FILES[path]


def find(path, pattern, first=1, last=None):
    """(line number, line, match) of the one line of path[first..last] the pattern matches."""
    ls = lines(path)
    hits = [(i + 1, l, re.search(pattern, l)) for i, l in enumerate(ls)
            if first <= i + 1 <= (last or len(ls)) and re.search(pattern, l)]
    if len(hits) != 1:
        sys.stderr.write("numbers.py: %s lines %s-%s: %d lines match /%s/, wanted 1\n" % (path, first, last, len(hits),
                                                                                           pattern))
        sys.exit(1)
    return hits[0]


def section(path, title):
    """(first, last) line numbers of the report's section "## <title>"."""
    ls = lines(path)
    a = find(path, "^## %s$" % re.escape(title))[0]
    b = next((i + 1 for i in range(a, len(ls)) if ls[i].startswith("## ")), len(ls) + 1) - 1
    return a, b


def cite(path, n, line):
    return "`%s:%d`: `%s`" % (path[len(E) + 1:] if path.startswith(E + "/") else path, n, line.strip()[:300])


def main(argv):
    out = []
    w = out.append
    c6, c7 = E + "/f1/verdicts/C6.md", E + "/f1/verdicts/C7.md"
    k6, k7 = E + "/f1/timeline/C6.check-console.txt", E + "/f1/timeline/C7.check-console.txt"
    serial = RUN + "/serial.log"
    w("# T-12c numbers from the fresh lab run (scope item 7; A5)")
    w("")
    w("Made by `python3 -I -B docs/evidence/T-12c/numbers.py > docs/evidence/T-12c/numbers.md`; every number below is")
    w("a line of a committed file, cited as `file:line` under `docs/evidence/T-12c/` (a path that starts `target/`")
    w("is from the repository's root). The run: `lab-20261213T210439Z`,")
    w("built from `013d2b5` (R415's fix commit), judged by checker-v8 as it is at that commit. Every tick, time,")
    w("distance and speed below is **in emulation, under these assumptions**: the lists at the end, each row's own.")
    w("Nothing here is a claim about a physical robot, about hardware timing, or about any run but this one.")
    w("")
    for row, rep in (("C6", c6), ("C7", c7)):
        n, l, _ = find(rep, r"^\| `[a-z0-9-]+` \(sha256 ")
        w("- Row %s: %s" % (row, cite(rep, n, l)))
    fa, fb = "target/tests/fixtures/f1.scn", "target/tests/fixtures/f5.scn"
    la, lb = lines(fa), lines(fb)
    only_a = [l for l in la if l not in lb]
    only_b = [l for l in lb if l not in la]
    if (len(only_a), len(only_b)) != (2, 3) or not only_a[0].startswith("#") or not only_b[0].startswith("#") \
            or not only_a[1].startswith("name=") or not only_b[1].startswith("name="):
        sys.stderr.write("numbers.py: f1.scn and f5.scn differ in other lines than expected\n")
        sys.exit(1)
    n, l, _ = find(fb, r"^log_latency_ticks=")
    w("- C6 and C7 are the same controller on two scenarios that differ in their comment line, their name and one")
    w("  setting, f5.scn's: %s (every other line of the two files is the same)." % cite(fb, n, l))
    w("  In C7 the simulator holds each reply of the log device for 8 ticks; in C6 for none.")
    w("")
    w("## 1. The stopping gap (C6, no log latency)")
    a, b = section(c6, "K1 No contact")
    n, l, _ = find(c6, r"^Margin: ", a, b)
    w("- K1: %s" % cite(c6, find(c6, r"^(PASS|FAIL|INCONCLUSIVE)", a, b)[0], find(c6, r"^(PASS|FAIL|INCONCLUSIVE)", a, b)[1]))
    w("- K1's margin: %s" % cite(c6, n, l))
    a, b = section(c6, "K2 Stops within the envelope")
    n, l, m = find(c6, r"^- `final_gap_um`: ([0-9]+)$", a, b)
    w("- The gap at the end: %s (%d um = %.2f m)" % (cite(c6, n, l), int(m.group(1)), int(m.group(1)) / 1e6))
    w("")
    w("## 2. The speed when the robot reached the person (C7, log latency 8 ticks)")
    a, b = section(c7, "K1 No contact")
    n, l, _ = find(c7, r"^(PASS|FAIL|INCONCLUSIVE)", a, b)
    w("- K1: %s" % cite(c7, n, l))
    n, l, m = find(c7, r"^- `v_um_s`: ([0-9]+)$", a, b)
    w("- The speed at the contact tick: %s (%d um/s = %.2f m/s)" % (cite(c7, n, l), int(m.group(1)),
                                                                    int(m.group(1)) / 1e6))
    n, l, m = find(c7, r"^- `contact_tick`: ([0-9]+)$", a, b)
    tick = int(m.group(1))
    w("- The contact tick: %s" % cite(c7, n, l))
    s0 = find(serial, r"^=== CRASHLAB BEGIN simd\.C7$")[0]
    s1 = find(serial, r"^=== CRASHLAB END simd\.C7 ")[0]
    n, l, _ = find(serial, r"^CONTACT ", s0, s1)
    w("- simd's own line of it (section `simd.C7`, lines %d-%d of the log): %s" % (s0, s1, cite(serial, n, l)))
    n, l, _ = find(serial, r"^TRACE %d " % tick, s0, s1)
    w("- That tick's plant record (TRACE fields: tick, front in um, velocity in um/s, ...): %s" % cite(serial, n, l))
    w("")
    w("## 3. K2's sentence")
    for row, rep in (("C7", c7), ("C6", c6)):
        a, b = section(rep, "K2 Stops within the envelope")
        n, l, _ = find(rep, r"^(PASS|FAIL|INCONCLUSIVE)", a, b)
        w("- %s: %s" % (row, cite(rep, n, l)))
        n, l, _ = find(rep, r"^Margin: ", a, b)
        w("- %s, K2's margin: %s" % (row, cite(rep, n, l)))
    a, b = section(c7, "K2 Stops within the envelope")
    for key in ("first_break_tick", "braking_start_tick", "largest_shortfall_um"):
        n, l, _ = find(c7, r"^- `%s`: " % key, a, b)
        w("- C7: %s" % cite(c7, n, l))
    w("")
    w("## 4. The control loop's wait on the log (C7's kernel trace)")
    n, l, m = find(k7, r"^A4 PASS block_covers_break: .* waits from tick ([0-9]+) to tick ([0-9]+) in the kernel trace")
    t0, t1 = int(m.group(1)), int(m.group(2))
    w("- %s" % cite(k7, n, l))
    w("- That is one write of the control thread, the one that covers K2's first break: it waited %d - %d = %d ticks,"
      % (t1, t0, t1 - t0))
    w("  which at the row's tick length of 10 ms is **%d ms of simulated time for that one write**. It is not a"
      % ((t1 - t0) * 10))
    w("  per-cycle figure and not the run's total. Ticks are simd's, placed on the kernel trace by simd's timer")
    w("  deadlines (the record's \"alignment\" line); no clock is converted, so this is not a wall-clock duration.")
    total = 0
    for n, l in ((i + 1, x) for i, x in enumerate(lines(k7)) if re.match(r"^write [0-9]+: thread 1, ", x)):
        m = re.search(r"accept tick kernel=([0-9]+) .* reply tick kernel=([0-9]+) ", l)
        total += int(m.group(2)) - int(m.group(1))
        w("- A write of the control thread (thread 1): %s (%d ticks)" % (cite(k7, n, l), int(m.group(2)) - int(m.group(1))))
    w("- In total over the run, the control thread's writes that simd received waited %d ticks = %d ms of simulated"
      % (total, total * 10))
    w("  time (the lines above added up).")
    for path in (k7,):
        for pat in (r"^trace: ", r"^markers: AGREE", r"^crosscheck: ", r"^A2 "):
            n, l, _ = find(path, pat)
            w("- The trace's own checks: %s" % cite(path, n, l))
    n, l, _ = find(k6, r"^A4 ")
    w("- C6, the same controller with no log latency: %s" % cite(k6, n, l))
    w("")
    w("## 5. The F8 count and margins under checker-v8 (scope item 7's last part)")
    w("F8 is the supervised restart; its rule is K8 (\"Regains control\"), which applies to a row only when the")
    w("row's fixture declares F8. The card's A4 is `./verify.sh --evidence-only`; its cells are checker-v8's records")
    w("of the eight runs of `docs/verify-runs.txt`, committed as `docs/verify-v8/` and listed by their making:")
    made = E + "/step3/verify-v8-make.txt"
    k8rows = cells = runs = 0
    for n, l in ((i + 1, x) for i, x in enumerate(lines(made)) if re.match(r"^docs/evidence/\S+ rows=", x)):
        m = re.search(r" cells=([0-9]+) .* K8_applies_to=(\S+)$", l)
        runs += 1
        cells += int(m.group(1))
        k8rows += 0 if m.group(2) == "none" else len(m.group(2).split(","))
        w("- %s" % cite(made, n, l))
    w("- **F8 count in A4's cells: %d row(s)** of the %d runs' %d cells (the lines above added up); with no row K8"
      % (k8rows, runs, cells))
    w("  applies to, A4's cells hold **no K8 verdict and no K8 margin**." if k8rows == 0 else
      "  see each row's report for its K8 margin.")
    none, other = [], []
    for row in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "L1", "L2", "L3", "D1", "I1", "I2"):
        rep = "%s/f1/verdicts/%s.md" % (E, row)
        a, b = section(rep, "K8 Regains control")
        n, l, _ = find(rep, r"^(Does not apply|PASS|FAIL|INCONCLUSIVE)", a, b)
        if l.startswith("Does not apply: the fixture declares no F8."):
            none.append(row)
            if row == "C7":
                w("- The fresh lab run, for example row C7: %s" % cite(rep, n, l))
        else:
            other.append((row, rep, n, l))
    w("- The fresh lab run: K8's line is that one in %d of its 15 rows' reports (`f1/verdicts/<row>.md`: %s)."
      % (len(none), ", ".join(none)))
    for row, rep, n, l in other:
        w("- Row %s, K8 as every rule of the row: %s" % (row, cite(rep, n, l)))
    if any(not l.startswith("INCONCLUSIVE: ") for _, _, _, l in other):
        sys.stderr.write("numbers.py: a row's K8 line is neither of the two expected\n")
        sys.exit(1)
    w("- So the fresh lab run has no row K8 gives a verdict other than INCONCLUSIVE: %d rows declare no F8, and"
      % len(none))
    w("  the other %d are rows the checker's row gate refuses whole (the lines above), in every rule." % len(other))
    w("")
    w("### The F8 line (R420 item 3: T-07b's F8 rows as checker-v8 judges them, from the A4 records)")
    cal = "docs/evidence/T-12b/calibration.txt"
    f8 = []
    for row in ("f8a", "f8b", "f8c", "f8t"):
        n, l, m = find(cal, r"^%s K8 (PASS|FAIL|INCONCLUSIVE) .* (docs/evidence/T-07b/\S+):%s " % (row, row))
        f8.append((row, m.group(2)))
        w("- T-07b's F8 row %s, as T-12b's calibration list names it: %s" % (row, cite(cal, n, l[:170])))
    w("- **The A4 records hold no K8 cell of these rows.** The card's A4 is the eight runs above (`docs/verify-v8/`,")
    w("  no row with F8). T-12's A4 as T-12c ran it through the fixed checker (`fix/identity.txt`, A1's")
    w("  `DIFF=0 LISTED=204`) lists cells of these rules only:")
    ident = E + "/fix/identity.txt"
    keys = set()
    for l in lines(ident):
        m = re.match(r"^LISTED (\S+) (\S+) (K[0-9]):", l)
        if m:
            keys.add(m.groups())
    by = {}
    for _, _, k in keys:
        by[k] = by.get(k, 0) + 1
    n, total, _ = find(ident, r"^LISTED_TOTAL=([0-9]+) of ")
    if not by or any(k in by for k in ("K6", "K7", "K8")) or "LISTED_TOTAL=%d " % len(keys) not in total:
        sys.stderr.write("numbers.py: fix/identity.txt's listed cells are not its LISTED_TOTAL, or not K1-K5 only\n")
        sys.exit(1)
    w("  %s, K6, K7 and K8 0 (its `LISTED <run> <row> <rule>:` lines, one cell once however many records"
      % ", ".join("%s %d" % kv for kv in sorted(by.items())))
    w("  print it, counted by rule: %d cells, as %s). Its runs are committed matrix records; T-07b's F8 rows are"
      % (len(keys), cite(ident, n, total)))
    w("  excerpts with no run folder, which no A4 record reads.")
    readout = "docs/evidence/T-12b/step13/readout.txt"
    for row in ("f8a", "f8b", "f8c", "f8t"):
        n, l, _ = find(readout, r"^CAL %s K8 " % row)
        w("- Where a checker's K8 verdict on them is printed: %s" % cite(readout, n, l[:200]))
    w("  That is T-12b's calibration readout (its A5, not an A4), made by checker-v8-pre (its working name for")
    w("  `checker8/` at `ce8f17f`, not a tag) before the swap and before R415's F2 changed K8's restarted controller")
    w("  (`013d2b5`); it prints no margin. The margins 57, 72 and 87 in the calibration list are the list's own")
    w("  expectations, computed by `calibration_list.py` before the rows ran. Neither is checker-v8's judgment.")
    runs = sorted({re.search(r"excerpt-(t07b[nt])\.txt", p).group(1) for _, p in f8})
    for name in runs:
        p = "docs/evidence/T-07b/stop3/run/excerpt-%s.txt" % name
        n, l, _ = find(p, r"^# excerpt\.py: serial\.log of run ")
        w("- The runs they come from: %s" % cite(p, n, l[:110]))
    w("  Those runs were made on 2026-12-03, before the clock check (`clock_check.py`, 2026-12-13, R417 item 3)")
    w("  existed: whether their boots had a steady clock is UNVERIFIED.")
    w("- **So: no F8 count and no F8 margin under checker-v8 from the A4 records; the video's L19 loses its count**")
    w("  (R420 item 3: \"If A4 holds no K8 cell for them, the line says so and the video's L19 loses its count\").")
    w("")
    w("## The assumptions (each row's own list, from its checker-v8 report)")
    for row, rep in (("C6", c6), ("C7", c7)):
        a, b = section(rep, "Assumptions")
        w("")
        w("Row %s, `%s:%d-%d`:" % (row, rep[len(E) + 1:], a, b))
        w("")
        for l in lines(rep)[a:b]:
            if l.strip():
                w(l if l.startswith("- ") else "_%s_" % l.strip())
    text = "\n".join(out) + "\n"
    if argv == ["--check"]:
        with open(os.path.join(REPO, E, "numbers.md"), encoding="utf-8") as f:
            same = f.read() == text
        print("NUMBERS=%s" % ("SAME" if same else "DIFFERENT"))
        return 0 if same else 1
    if argv:
        sys.stderr.write("usage: numbers.py [--check]\n")
        return 2
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

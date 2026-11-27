#!/usr/bin/env python3
# throwaway, not product code: S-02 E6 (R186), counts the override lines of ddmin's first two steps over a log schedule.
"""S-02 E6, plan section 3: "each test file of ddmin's first two steps (granularity 2 and 4) over a hunt schedule whose
write count is the committed C7 row's accepted log writes is expressible within the limits".

The reading of D7.4's "minimize (single overrides)" (docs/spec-v1.md:1650-1651) used here:
- The hunt's failing schedule gives each of the run's N log writes a delay d_1 .. d_N (D6.2: the n-th accepted write,
  n from 1). Every write is counted as a deviation from the baseline (the worst case: no drawn value equals it).
- The baseline is the minimize-style file e6_min.scn with its override lines removed: every per-reply value pinned
  (log_delay_min = log_delay_max, lidar_age_min = lidar_age_max).
- A ddmin test file for a set S of write numbers is that baseline plus one `log_delay=<n>:<d_n>` line per n in S, in
  ascending n: |S| override lines of kind log_delay, none of kind lidar_age.
- ddmin (Zeller and Hildebrandt's delta debugging) at granularity g splits 1 .. N into g contiguous chunks, sizes as
  equal as possible (the first N mod g chunks one longer), and tests each chunk and each chunk's complement. Its first
  two steps are g = 2 and g = 4 (N >= 4); at g = 2 the complements equal the other chunk, and are still counted.
- The values d_n do not change a line count, and the spec does not write the generator out (e6_scn.OPEN_RULES
  OR14), so the test files use the stand-in d_n = (37 n) mod 101, inside D6.2's 0 .. 100.
N comes from the committed serial log: the LOG lines of the simd.C7 section (each LOG line is one accepted write,
docs/trace-format.md "LOG"). Each test file is built and parsed with e6_scn.parse, and checked against D7.4's limits
(at most 256 override lines per kind, at most 16384 bytes).

A note the readout prints, not judged (the pass condition names the log write count): ddmin over a per-tick lidar-age
schedule has ticks_total + 1 values, one override line per tick.
"""

import re


def c7_log_count(serial_text):
    """The LOG lines of the simd.C7 section (CRLF stripped), or None when the section is missing, repeated or open."""
    count, inside, seen, ended = 0, False, 0, False
    for raw in serial_text.split("\n"):
        line = raw.rstrip("\r")
        if line == "=== CRASHLAB BEGIN simd.C7":
            seen += 1
            inside = True
            continue
        if inside and line.startswith("=== CRASHLAB "):
            if not re.match(r"^=== CRASHLAB END simd\.C7 rc=\d+$", line):
                return None
            inside, ended = False, True
            continue
        if inside and line.startswith("LOG "):
            count += 1
    if seen != 1 or not ended:
        return None
    return count


def chunks(n, g):
    """1 .. n split into g contiguous chunks, the first n mod g one longer."""
    size, extra, out, start = n // g, n % g, [], 1
    for i in range(g):
        length = size + (1 if i < extra else 0)
        out.append(list(range(start, start + length)))
        start += length
    return out


def steps(n, grans=(2, 4)):
    """[(g, 'chunk'|'complement', i, [write numbers])] for ddmin's steps at the given granularities."""
    out = []
    for g in grans:
        parts = chunks(n, g)
        every = set(range(1, n + 1))
        for i, part in enumerate(parts, start=1):
            out.append((g, "chunk", i, part))
            out.append((g, "complement", i, sorted(every - set(part))))
    return out


def stand_in(n):
    return (37 * n) % 101


def baseline(min_text):
    """e6_min.scn's text with its log_delay override lines removed."""
    return "".join(l for l in min_text.splitlines(True) if not l.startswith("log_delay="))


def build(base_text, writes):
    return (base_text + "".join("log_delay=%d:%d\n" % (n, stand_in(n)) for n in writes)).encode("ascii")


def check(scn, min_text, n, grans=(2, 4)):
    """{g: [(kind, i, lines, bytes, ok, why)]}: each test file built, parsed by scn.parse and held to D7.4's limits."""
    base = baseline(min_text)
    res = {}
    for g, kind, i, writes in steps(n, grans):
        data = build(base, writes)
        try:
            parsed = scn.parse(data)
        except scn.Refused as e:
            res.setdefault(g, []).append((kind, i, len(writes), len(data), False, str(e)))
            continue
        lines = len(parsed["log_delay"])
        ok = (lines == len(writes) and lines <= scn.MAX_OVERRIDES and len(parsed["lidar_age"]) <= scn.MAX_OVERRIDES
              and len(data) <= scn.V5_MAX_BYTES)
        res.setdefault(g, []).append((kind, i, lines, len(data), ok, "parsed" if ok else "over_a_limit"))
    return res


def lidar_note(ticks_total, grans=(2, 4)):
    """(g, the largest chunk's and the largest complement's override-line count) for a per-tick lidar-age ddmin."""
    n = ticks_total + 1
    out = []
    for g in grans:
        parts = chunks(n, g)
        out.append((g, max(len(p) for p in parts), max(n - len(p) for p in parts)))
    return out

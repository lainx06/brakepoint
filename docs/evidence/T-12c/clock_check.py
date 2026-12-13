#!/usr/bin/env python3
"""clock_check.py: throwaway, not product code (T-12c scope item 2; found at NEXT 135). Whether this machine's clocks
are fit for a timing run, measured, before a fresh run boots.

Why: on 2026-12-13 the builder's WSL boot had CLOCK_MONOTONIC running 4.9% faster than CLOCK_MONOTONIC_RAW and the
hardware clock, with the wall clock stepped back about 1.5 s every 32 s (docs/evidence/T-12c/step1/clock.md). A QEMU
guest without icount takes its time from the host's clocks (QEMU's documented behaviour; which clock, and what a
host clock 4.9% fast does to a run's records, was not measured: UNVERIFIED), so a timing run made then could rest on
an assumption no committed run states; and a suite run then failed two tests that rewrite a file which git re-reads
only when its whole-second timestamps change.

    python3 -I -B docs/evidence/T-12c/clock_check.py SECONDS     (10..600; the owner's wrapper uses 40)
    python3 -I -B docs/evidence/T-12c/clock_check.py --selftest

It samples CLOCK_REALTIME, CLOCK_MONOTONIC and CLOCK_MONOTONIC_RAW every 20 ms for SECONDS and prints:
  a `step` line for every change of (realtime - monotonic) between two samples larger than 50 ms;
  CLOCK seconds=<n> samples=<n> steps=<n> biggest_step=<s> monotonic_over_raw=<ratio> CLOCK=PASS|FAIL
CLOCK=PASS needs no step and a ratio within 1 +/- 0.002 (a time service slews at 0.05% at most; 0.2% leaves room for
the measurement). It reads clocks only: stdlib, no file written, no network. Exit 0 PASS, 1 FAIL, 2 misuse.
The selftest judges planted sample lists (no clock is read): a steady list, one with a step back, one with a fast
monotonic clock, one with a ratio just inside the limit.
"""
import sys
import time

STEP_S = 0.05
RATE_TOL = 0.002


def judge(samples):
    """samples: (realtime, monotonic, raw) triples in order. Returns (steps, biggest, ratio, ok)."""
    steps, biggest = [], 0.0
    last = samples[0][0] - samples[0][1]
    for i, (rt, mono, _raw) in enumerate(samples[1:], 1):
        d = (rt - mono) - last
        if abs(d) > STEP_S:
            steps.append((i, d))
            if abs(d) > abs(biggest):
                biggest = d
        last = rt - mono
    raw_span = samples[-1][2] - samples[0][2]
    ratio = (samples[-1][1] - samples[0][1]) / raw_span if raw_span > 0 else float("inf")
    ok = not steps and abs(ratio - 1.0) <= RATE_TOL
    return steps, biggest, ratio, ok


def selftest():
    def make(n, mono_rate=1.0, step_at=None, step=0.0):
        out, off = [], 1000.0
        for i in range(n):
            raw = i * 0.02
            if i == step_at:
                off += step
            out.append((off + raw * mono_rate, raw * mono_rate, raw))
        return out
    cases = (("steady", make(500), True), ("a step back of 1.5 s", make(500, step_at=250, step=-1.5), False),
             ("monotonic 4.9% fast", make(500, mono_rate=1.049), False),
             ("monotonic 0.1% fast", make(500, mono_rate=1.001), True),
             ("a step forward of 0.2 s", make(500, step_at=10, step=0.2), False))
    bad = 0
    for name, samples, want in cases:
        steps, biggest, ratio, ok = judge(samples)
        hit = ok == want
        bad += not hit
        print("selftest %s: steps=%d biggest_step=%+.3f monotonic_over_raw=%.4f CLOCK=%s (wanted %s) %s" % (
            name, len(steps), biggest, ratio, "PASS" if ok else "FAIL", "PASS" if want else "FAIL",
            "as wanted" if hit else "NOT AS WANTED"))
    print("SELFTEST=%s (%d of %d as wanted)" % ("PASS" if not bad else "FAIL", len(cases) - bad, len(cases)))
    return 1 if bad else 0


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) != 1 or not argv[0].isdigit() or not 10 <= int(argv[0]) <= 600:
        sys.stderr.write("usage: clock_check.py SECONDS (10..600) | --selftest\n")
        return 2
    n = int(argv[0])
    raw = lambda: time.clock_gettime(time.CLOCK_MONOTONIC_RAW)
    samples = [(time.time(), time.monotonic(), raw())]
    end = samples[0][2] + n
    while samples[-1][2] < end:
        time.sleep(0.02)
        samples.append((time.time(), time.monotonic(), raw()))
    steps, biggest, ratio, ok = judge(samples)
    for i, d in steps:
        print("step at +%.1f s: %+.4f s" % (samples[i][2] - samples[0][2], d))
    print("CLOCK seconds=%d samples=%d steps=%d biggest_step=%+.4f monotonic_over_raw=%.4f CLOCK=%s" % (
        n, len(samples), len(steps), biggest, ratio, "PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

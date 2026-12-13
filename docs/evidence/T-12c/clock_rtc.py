#!/usr/bin/env python3
"""clock_rtc.py: throwaway, not product code (T-12c, NEXT 135; docs/evidence/T-12c/step1/clock.md). The machine's
clocks against its hardware clock: between two ticks of /sys/class/rtc/rtc0/since_epoch about SECONDS apart, how far
CLOCK_MONOTONIC, CLOCK_MONOTONIC_RAW and CLOCK_REALTIME advanced.

    python3 -I -B docs/evidence/T-12c/clock_rtc.py SECONDS     (10..600)

Prints one RTC line with the three spans and their ratios to the hardware clock's span. Reads only; stdlib; no
network. Exit 0 when it measured, 2 on misuse or when the hardware clock cannot be read.
"""
import sys
import time

RTC = "/sys/class/rtc/rtc0/since_epoch"


def edge():
    a = int(open(RTC).read())
    while True:
        b = int(open(RTC).read())
        if b != a:
            return b, time.monotonic(), time.clock_gettime(time.CLOCK_MONOTONIC_RAW), time.time()
        time.sleep(0.002)


def main(argv):
    if len(argv) != 1 or not argv[0].isdigit() or not 10 <= int(argv[0]) <= 600:
        sys.stderr.write("usage: clock_rtc.py SECONDS (10..600)\n")
        return 2
    try:
        r0, m0, w0, t0 = edge()
        time.sleep(int(argv[0]))
        r1, m1, w1, t1 = edge()
    except OSError as e:
        sys.stderr.write("clock_rtc: cannot read the hardware clock: %s\n" % e.strerror)
        return 2
    span = r1 - r0
    print("RTC hardware_clock_seconds=%d monotonic=%.3f monotonic_raw=%.3f realtime=%.3f monotonic_over_rtc=%.4f "
          "raw_over_rtc=%.4f realtime_over_rtc=%.4f" % (span, m1 - m0, w1 - w0, t1 - t0, (m1 - m0) / span,
                                                         (w1 - w0) / span, (t1 - t0) / span))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""T-04b R142 (R140's question for ai-patch-2: "whether the controller opened /dev/sim/log (its CLIENT log open and
LOG lines in each row)"): per matrix row, from a run's serial.log (CR stripped), the plant's own records.

    logopens.py RUN_DIR

For each row M1-M5: the controller's pid (the runner.M<n> section's SPAWN controller_pid), simd.M<n>'s CLIENT lines
for device=log with that pid (the controller's granted log opens, with uid and type), every other CLIENT log line
(the lab's own), the number of LOG lines and their status words, and SUMMARY's log= count. Reads only; exit 0 when
every row's sections were found, 1 otherwise.
"""

import collections
import os
import re
import sys


def section(text, name):
    m = re.search(r"(?ms)^=== CRASHLAB BEGIN %s\n(.*?)^=== CRASHLAB END %s\b" % (re.escape(name), re.escape(name)),
                  text)
    return m.group(1) if m else None


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(os.path.join(argv[1], "serial.log"), encoding="latin-1") as f:
        text = f.read().replace("\r", "")
    bad = 0
    for row in ("M1", "M2", "M3", "M4", "M5"):
        runner, simd = section(text, "runner." + row), section(text, "simd." + row)
        if runner is None or simd is None:
            print("%s: section missing (runner %s, simd %s)" % (row, runner is not None, simd is not None))
            bad += 1
            continue
        spawn = re.search(r"(?m)^SPAWN .*\bcontroller_pid=(\d+)", runner)
        pid = spawn.group(1) if spawn else None
        logs = re.findall(r"(?m)^CLIENT (\d+) device=log access=(\S+) pid=(\d+) uid=(\d+) gid=\d+ type=(\S+)", simd)
        mine = [l for l in logs if l[2] == pid]
        other = [l for l in logs if l[2] != pid]
        lines = re.findall(r"(?m)^LOG \d+ \d+ (\S+)", simd)
        summ = re.search(r"(?m)^SUMMARY .*\blog=(\d+)", simd)
        print("%s controller_pid=%s controller_log_opens=%d%s other_log_opens=%d%s LOG_lines=%d %s SUMMARY_log=%s" % (
            row, pid, len(mine),
            "".join(" [tick=%s access=%s uid=%s type=%s]" % (t, a, u, ty) for t, a, _, u, ty in mine),
            len(other), "".join(" [tick=%s uid=%s type=%s]" % (t, u, ty) for t, _, _, u, ty in other),
            len(lines), dict(collections.Counter(lines)), summ.group(1) if summ else "-"))
        if pid is None or summ is None:
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""T-04b R142 (R141 #5: what a controller could have written through the inherited descriptor 3, F-3): each runner
section of a run, as printed in its serial.log (CR stripped), checked to be the whole runner.<label>.trace file and
nothing but the runner's own lines.

    runner_sections.py RUN_DIR...

Per row with a runner section:
- the printed section's SHA-256 (BEGIN line to END line, each line ending in \\n) equals the runner_section_sha256 its
  TEST line records, which lab_test takes over the whole file (read_runner). Then the section is the file, byte for
  byte, and anything written into the file through descriptor 3 would be in it;
- its lines, in order, are the runner's own and each once: the BEGIN line, RUN, SPAWN, ARM (only in a row with an
  armed fault), EXIT, the END line: every kind runner.c prints to its stdout (its printf lines: the two section
  lines, RUN, SPAWN, ARM, EXIT). Any other line is printed as OTHER.
Prints one line per row and a total. Reads only; exit 0 when every section matched its hash and held only those
lines, 1 otherwise.
"""

import hashlib
import os
import re
import sys

KINDS = ("RUN", "SPAWN", "ARM", "EXIT")
ORDERS = (["RUN", "SPAWN", "EXIT"], ["RUN", "SPAWN", "ARM", "EXIT"])


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    bad = rows = 0
    for run in argv[1:]:
        with open(os.path.join(run, "serial.log"), encoding="latin-1") as f:
            text = f.read().replace("\r", "")
        tests = dict(re.findall(r"(?m)^TEST (\S+) \S+ .*?\brunner_section_sha256=([0-9a-f]{64})", text))
        for m in re.finditer(r"(?ms)^(=== CRASHLAB BEGIN runner\.(\S+)\n.*?^=== CRASHLAB END runner\.\2 rc=-?\d+\n)",
                             text):
            sec, row = m.group(1), m.group(2)
            rows += 1
            got = hashlib.sha256(sec.encode("latin-1")).hexdigest()
            want = tests.get(row)
            body = sec.splitlines()[1:-1]
            kinds = [l.split(" ", 1)[0] for l in body]
            other = [l for l in body if l.split(" ", 1)[0] not in KINDS]
            ok = want == got and kinds in ORDERS and not other
            bad += not ok
            print("%s %s %s hash=%s lines=%s%s" % (
                "OK  " if ok else "BAD ", os.path.basename(run.rstrip("/")), row,
                "equal" if want == got else "DIFFERS(test=%s printed=%s)" % (want, got), ",".join(kinds),
                "".join(" OTHER=%r" % l[:80] for l in other)))
    print("runner sections: %d checked, %d not as described" % (rows, bad))
    return 1 if bad or not rows else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

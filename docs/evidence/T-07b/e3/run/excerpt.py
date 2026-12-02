"""T-07b NEXT 76 step 1: the dump-free excerpt of block B's serial log (E3's run; block A run 2's excerpt.py,
docs/evidence/T-07b/e3a/run2/excerpt.py, with block B's facts).
Throwaway, not product code; stdlib only.
Usage (repository root):
  python3 -I -B docs/evidence/T-07b/e3/run/excerpt.py > docs/evidence/T-07b/e3/run/excerpt.txt
It reads ~/t07b-scratch/e3b/runs/e3-20261202T225251Z/serial.log, refuses it unless its sha256 and size are NEXT 76's
(and run.txt's), and prints every line of it, with its line number, except the od lines inside each
"=== CRASHLAB DUMP BEGIN <name> <bytes>" .. "=== CRASHLAB DUMP END <name>" section: of those it prints the BEGIN and
END lines and one "[n od lines left out]" line. The serial log keeps CRLF line ends; the trailing \\r is removed. The
dumps' bytes are checked against the build record by readcheck.py, not here. Writes nothing but its standard output."""

import hashlib
import os
import re
import sys

RUN = os.path.join(os.path.expanduser("~"), "t07b-scratch", "e3b", "runs", "e3-20261202T225251Z")
SERIAL_SHA = "d744cc152cc3d14db88f231e6a27159e219ebd0ebd70d720f434f3c8ea660bb3"
SERIAL_BYTES = 3003678


def main():
    with open(os.path.join(RUN, "serial.log"), "rb") as f:
        raw = f.read()
    got = hashlib.sha256(raw).hexdigest()
    if got != SERIAL_SHA or len(raw) != SERIAL_BYTES:
        print("excerpt=REFUSED serial.log sha256=%s bytes=%d is not NEXT 76's" % (got, len(raw)))
        return 1
    lines = raw.decode("latin-1").split("\n")
    lines = [l[:-1] if l.endswith("\r") else l for l in lines]
    print("# excerpt.py: serial.log of run e3-20261202T225251Z (block B, E3), sha256=%s bytes=%d, %d lines when "
          "split at \\n; every line but the dumps' od lines, \\r removed" % (got, len(raw), len(lines)))
    dump, left, kept, dumps = None, 0, 0, 0
    for i, l in enumerate(lines, 1):
        if dump is None:
            m = re.match(r"^=== CRASHLAB DUMP BEGIN (\S+) (\d+)$", l)
            if m:
                dump, left = m.group(1), 0
                dumps += 1
            print("%5d | %s" % (i, l))
            kept += 1
            continue
        if l == "=== CRASHLAB DUMP END %s" % dump:
            print("      | [%d od lines left out]" % left)
            print("%5d | %s" % (i, l))
            kept += 1
            dump = None
            continue
        left += 1
    if dump is not None:
        print("excerpt=REFUSED the dump %s is not ended" % dump)
        return 1
    print("# excerpt=OK lines_kept=%d dumps=%d" % (kept, dumps))
    return 0


if __name__ == "__main__":
    sys.exit(main())

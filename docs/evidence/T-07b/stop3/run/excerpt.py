"""T-07b NEXT 82 step 1: the dump-free excerpt of one boot's serial log (the F8 block, stop 3b's run): E3's
docs/evidence/T-07b/e3/run/excerpt.py with this block's two boots, and the kernel trace's KDUMP section left out as
the od dumps are. Throwaway, not product code; stdlib only.
Usage (repository root), once per boot:
  python3 -I -B docs/evidence/T-07b/stop3/run/excerpt.py t07bn > docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt
  python3 -I -B docs/evidence/T-07b/stop3/run/excerpt.py t07bt > docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt
It reads ~/t07b-scratch/stop3/runs/<run>/serial.log, refuses it unless its sha256 and size are NEXT 82's (and
run.txt's), and prints every line of it, with its line number, except the lines inside each
"=== CRASHLAB DUMP BEGIN <name> <bytes>" .. "=== CRASHLAB DUMP END <name>" section (od lines) and each
"=== CRASHLAB KDUMP BEGIN <row> <bytes>" .. "=== CRASHLAB KDUMP END <row>" section (the kernel trace): of those it
prints the BEGIN and END lines and one "[n lines left out]" line. The serial log keeps CRLF line ends; the trailing
\\r is removed. The dumps' bytes are checked by readcheck.py and the readout, not here. Writes nothing but its
standard output."""

import hashlib
import os
import re
import sys

RUNS = {"t07bn": ("t07bn-20261203T191251Z", "81c6c0baf7e38933b66e7f8c657a8b9b2d25d4881926e04af23820b6b4a7f5a4", 3889293),
        "t07bt": ("t07bt-20261203T191421Z", "0682894cc08797ea072d14e41adac27b7c7ff8ae2a0b80c07f50105e7709212b", 16810610)}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in RUNS:
        print("usage: excerpt.py t07bn|t07bt")
        return 2
    run, want_sha, want_bytes = RUNS[sys.argv[1]]
    d = os.path.join(os.path.expanduser("~"), "t07b-scratch", "stop3", "runs", run)
    with open(os.path.join(d, "serial.log"), "rb") as f:
        raw = f.read()
    got = hashlib.sha256(raw).hexdigest()
    rt = open(os.path.join(d, "run.txt"), encoding="utf-8").read().splitlines()
    if got != want_sha or len(raw) != want_bytes or "serial_sha256=" + got not in rt:
        print("excerpt=REFUSED serial.log sha256=%s bytes=%d is not NEXT 82's and run.txt's" % (got, len(raw)))
        return 1
    lines = raw.decode("latin-1").split("\n")
    lines = [l[:-1] if l.endswith("\r") else l for l in lines]
    print("# excerpt.py: serial.log of run %s (the F8 block, stop 3b), sha256=%s bytes=%d, %d lines when split at "
          "\\n; every line but the lines inside DUMP and KDUMP sections, \\r removed" % (run, got, len(raw), len(lines)))
    sec, end, left, kept, n = None, None, 0, 0, {"DUMP": 0, "KDUMP": 0}
    for i, l in enumerate(lines, 1):
        if sec is None:
            m = re.match(r"^=== CRASHLAB (DUMP|KDUMP) BEGIN (\S+) (\d+)$", l)
            if m:
                sec, end, left = m.group(1), "=== CRASHLAB %s END %s" % (m.group(1), m.group(2)), 0
                n[sec] += 1
            print("%6d | %s" % (i, l))
            kept += 1
            continue
        if l == end:
            print("       | [%d lines left out]" % left)
            print("%6d | %s" % (i, l))
            kept += 1
            sec = None
            continue
        left += 1
    if sec is not None:
        print("excerpt=REFUSED the section %s is not ended" % end)
        return 1
    print("# excerpt=OK lines_kept=%d dumps=%d kdumps=%d" % (kept, n["DUMP"], n["KDUMP"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""T-04a acceptance A3 on the recorded run: missing or broken evidence gives INCONCLUSIVE, never PASS.

Each case copies the committed T-03a lab run into a temporary folder, makes ONE edit there, and runs the checker's
command line on the copy (rows C1-C8). The committed run is never touched. An unedited copy is judged first: it must
give the calibration's verdicts, so every INCONCLUSIVE after it is the edit's.

  control        no edit
  corrupt        a BEGIN marker inside simd.C2 (a corrupt section)
  lost           simd.C2's SUMMARY says lost=1 complete=0
  a6-failure     result.txt says the run is not COMPLETE
  replay         one TRACE position of simd.C6 changed (the replay no longer matches)
  no-fault-line  simd.C4's FAULT F2 line removed

Usage: a3_copies.py      (from anywhere; sandbox or plain shell)
Prints one block per case; exit 0 only if the control equals the calibration and every edit gives 32 INCONCLUSIVE
cells and no PASS or FAIL.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RUN = "lab-20261113T155416Z"
SOURCE = os.path.join(REPO, "docs", "evidence", "T-03a", "runs", RUN)
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
CALIBRATION = os.path.join(HERE, "calibration", "matrix.md")


def in_section(text, section, edit):
    """Apply edit(str) -> str inside one section of the serial log (line ends are kept as they are)."""
    begin = text.index("=== CRASHLAB BEGIN %s\r\n" % section)
    end = text.index("=== CRASHLAB END %s " % section)
    body = edit(text[begin:end])
    assert body != text[begin:end], "the edit changed nothing in %s" % section
    return text[:begin] + body + text[end:]


def corrupt(text):
    return in_section(text, "simd.C2", lambda s: s.replace("=== CRASHLAB BEGIN simd.C2\r\n",
                                                           "=== CRASHLAB BEGIN simd.C2\r\n=== CRASHLAB BEGIN other\r\n", 1))


def lost(text):
    return in_section(text, "simd.C2", lambda s: s.replace(" lost=0 complete=1", " lost=1 complete=0", 1))


def replay(text):
    def edit(s):
        line = re.search(r"(?m)^TRACE 450 .*$", s).group(0)
        f = line.split(" ")
        f[2] = str(int(f[2]) + 1000)
        return s.replace(line, " ".join(f), 1)
    return in_section(text, "simd.C6", edit)


def no_fault_line(text):
    return in_section(text, "simd.C4", lambda s: re.sub(r"(?m)^FAULT \d+ F2 .*\r\n", "", s, count=1))


CASES = [("control", None, None), ("corrupt", "serial.log", corrupt), ("lost", "serial.log", lost),
         ("a6-failure", "result.txt", lambda t: t.replace("status=COMPLETE", "status=TIMEOUT", 1)),
         ("replay", "serial.log", replay), ("no-fault-line", "serial.log", no_fault_line)]


def table(text):
    return [l for l in text.split("\n") if re.match(r"^\| C\d ", l)]


def main():
    for name in ("serial.log", "result.txt", "deploy-manifest.txt"):
        path = os.path.join(SOURCE, name)
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            print("a3_copies: %s is missing or empty" % name)
            return 1
    with open(CALIBRATION, encoding="utf-8") as f:
        want = table(f.read())
    if len(want) != 8:
        print("a3_copies: the calibration matrix does not have 8 rows")
        return 1
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for case, name, edit in CASES:
            folder = os.path.join(tmp, case, RUN)
            shutil.copytree(SOURCE, folder)
            if edit is not None:
                with open(os.path.join(folder, name), "rb") as f:
                    text = f.read().decode("latin-1")
                new = edit(text)
                assert new != text, "the edit changed nothing"
                with open(os.path.join(folder, name), "wb") as f:
                    f.write(new.encode("latin-1"))
            p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "checker", "check.py"), "matrix", folder,
                                "--rows", ROWS], capture_output=True, text=True, timeout=900)
            rows = table(p.stdout)
            cells = [c.strip() for r in rows for c in r.strip("|").split("|")[4:]]
            counts = {w: cells.count(w) for w in ("PASS", "FAIL", "INCONCLUSIVE", "does not apply")}
            reasons = [l[2:] for l in p.stdout.split("\n") if l.startswith("- ")]
            print("A3 %-13s exit=%d cells=%d PASS=%d FAIL=%d INCONCLUSIVE=%d does-not-apply=%d" % (
                case, p.returncode, len(cells), counts["PASS"], counts["FAIL"], counts["INCONCLUSIVE"],
                counts["does not apply"]))
            for r in reasons[:3]:
                print("     %s" % r[:170])
            if len(reasons) > 3:
                print("     (%d more reason lines)" % (len(reasons) - 3))
            if edit is None:
                ok = rows == want and p.returncode == 0
                print("     the unedited copy gives the calibration's matrix: %s" % ("yes" if ok else "NO"))
            else:
                ok = len(cells) == 32 and counts["INCONCLUSIVE"] == 32 and p.returncode == 0
            bad += not ok
    print("A3 copies: %d cases, %d as expected, %d not" % (len(CASES), len(CASES) - bad, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

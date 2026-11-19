#!/usr/bin/env python3
"""T-04d close (card A2 and A6): scope 2's checks again, from committed files only, writing nothing into the tree.

    close_checks.py

It runs the parts of docs/evidence/T-04d/scope2/scope2_checks.py (committed at 61384c1, imported unchanged) that read
only committed files, with its output folder in a temporary folder outside the repository:
  0. the tree: freeze_check (LAB_FREEZE 3 and checker-v7, 0 changed files each), the baseline's blob;
  1. each of the four runs: COMPLETE, its build commit and stamp, LAB_FREEZE 3's frozen paths, the TESTS and DONE
     lines, a6 PASS (acceptance) with rule 9, the matrix freeze lines (A6);
  2. checker-v7 on the lab run and both matrix runs, each cell against its earlier record: the baseline and T-04c's
     lab record (55 cells), T-04c's matrix records (25 each); the TEST lines against the earlier runs' (A6);
  4. R198: B1 on the four runs, B2; B3 reported (A2);
  5. A5's check on the four new .kev files;
  6. the baseline gate of d416d11 with the 27 earlier records (A1).
Then its own two checks:
  - the verdicts it wrote equal the committed ones (docs/evidence/T-04d/scope2/verdicts/<run>/), file by file, byte for
    byte (console.txt aside: it names the output folder);
  - A2, the kernel traces: for each traced row, the committed .kev is the one ktrace.txt and the committed decode
    record name, the committed filter record names the committed filtered text, and host/ktrace.py check on that
    filtered text gives trace COMPLETE, markers AGREE and crosscheck AGREE, with the cross-check and alignment files
    equal to the committed ones byte for byte. Scope 2's part 3 also ran the filter on the full decoded text; that text
    is not committed (the owner's decode writes it under build/ktrace/), so the filter step is not re-run here.
Every child runs with every GIT_* variable removed, python with -I -B. The home folder is printed as ~ and the login
name never. Exit 0 when every CHECK passes, 1 otherwise."""

import filecmp
import os
import re
import shutil
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
S2 = "docs/evidence/T-04d/scope2"
sys.path.insert(0, os.path.join(REPO, S2))
sys.path.insert(0, os.path.join(REPO, "host"))
import freeze_check  # noqa: E402
import scope2_checks as s  # noqa: E402


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    s.FREEZE_PATHS = freeze_check.LAB_PATHS
    tmp = tempfile.mkdtemp(prefix="t04d-close-")
    scrub = s.scrub
    s.scrub = lambda text: scrub(text).replace(tmp, "<mktemp -d>")   # the temporary folder is never printed
    try:
        if os.path.commonpath([os.path.realpath(tmp), REPO]) == REPO:
            print("close checks: the temporary folder is inside the repository; set TMPDIR elsewhere")
            return 2
        head = s.run(["git", "rev-parse", "HEAD"], show=False).stdout.strip()
        s.out("T-04d close checks at HEAD %s (output folder: <mktemp -d>)" % head)
        s.part0()
        s.part1()
        s.part2(tmp)
        s.out("== 2b. the verdicts written here against the committed ones")
        for rid in (s.LAB, s.REF, s.LOGB):
            new, old = os.path.join(tmp, "verdicts", rid), os.path.join(REPO, S2, "verdicts", rid)
            names = sorted(n for n in os.listdir(new) if n != "console.txt") if os.path.isdir(new) else []
            olds = sorted(n for n in os.listdir(old) if n != "console.txt")
            same = [n for n in names if os.path.getsize(os.path.join(new, n)) > 0 and
                    filecmp.cmp(os.path.join(new, n), os.path.join(old, n), shallow=False)] if names == olds else []
            s.check(names and len(same) == len(names) == len(olds),
                    "%s: the %d verdict files equal the committed ones (%s/verdicts/%s), byte for byte" % (
                        rid, len(olds), S2, rid))
        s.out("== 3b. the kernel traces, from the committed files (A2, R204)")
        counts = {"AGREE": 0, "other": 0}
        for rid, row in s.TRACED:
            d = os.path.join(s.RUNS, rid)
            tl = os.path.join(S2, "timeline", rid)
            mine = os.path.join(tmp, "timeline", rid)
            os.makedirs(mine, exist_ok=True)
            s.out("-- %s %s" % (rid, row))
            kev = s.read(os.path.join(d, "ktrace", "%s.kev" % row), binary=True)
            kl = s.kv_line(s.read(os.path.join(d, "ktrace.txt")), "row=%s " % row) or {}
            dl = s.kv_line(s.read(os.path.join(tl, "decode.txt")), "kev=%s " % os.path.join(d, "ktrace",
                                                                                         "%s.kev" % row)) or {}
            s.check(len(kev) > 0 and kl.get("state") == "ok" and kl.get("usable") == "yes" and kl.get("match") == "yes"
                    and kl.get("kev_sha256") == s.sha(kev) == kl.get("dump_sha256") == dl.get("kev_sha256")
                    and kl.get("kev_bytes") == str(len(kev)) == dl.get("kev_bytes"),
                    "%s %s: the committed .kev (%d bytes) is the file ktrace.txt and the committed decode record name"
                    % (rid, row, len(kev)))
            filt = os.path.join(tl, "%s.filtered.txt" % row)
            fdata = s.read(filt, binary=True)
            rec = s.read(os.path.join(tl, "%s.filter.txt" % row))
            s.check(len(fdata) > 0 and ("filtered_text_sha256=%s filtered_text_bytes=%d " % (s.sha(fdata), len(fdata)))
                    in rec, "%s %s: the committed filter record names the committed filtered text (sha256 %s)" % (
                        rid, row, s.sha(fdata)))
            p = s.py("host/ktrace.py", "check", d, "--row", row, "--text", filt, "--verdict",
                     os.path.join(S2, "verdicts", rid, "%s.json" % row), "--out", mine)
            s.indent(p.stdout + p.stderr, keep=lambda l: l.startswith((
                "decoded text", "trace:", "markers", "crosscheck:", "A2 ", "A4 ")))
            ok = p.returncode == 0 and re.search(r"(?m)^trace: COMPLETE", p.stdout) is not None and \
                re.search(r"(?m)^markers: AGREE\b", p.stdout) is not None and \
                re.search(r"(?m)^crosscheck: AGREE$", p.stdout) is not None and \
                ("decoded text sha256: %s" % s.sha(fdata)) in p.stdout.splitlines()
            counts["AGREE" if ok else "other"] += 1
            s.check(ok, "%s %s: host/ktrace.py check on the committed filtered text: exit 0, trace COMPLETE, markers "
                    "AGREE, crosscheck AGREE" % (rid, row))
            outs = sorted(n for n in os.listdir(mine) if n.startswith(row + "."))
            same = [n for n in outs if filecmp.cmp(os.path.join(mine, n), os.path.join(REPO, tl, n), shallow=False)
                    ] if all(os.path.isfile(os.path.join(REPO, tl, n)) for n in outs) else []
            s.check(outs and len(same) == len(outs), "%s %s: its output files (%s) equal the committed ones, byte for "
                    "byte" % (rid, row, " ".join(outs)))
        s.out("marker results of the %d traced rows: AGREE %d, other %d" % (len(s.TRACED), counts["AGREE"],
                                                                          counts["other"]))
        s.part4()
        s.part5()
        s.part6()
    finally:
        shutil.rmtree(tmp)
    s.out("== summary")
    for n in s.notes:
        s.out("NOTE %s" % n)
    if s.bad:
        s.out("close checks: %d CHECK(s) failed:" % s.bad)
        for f in s.findings:
            s.out("  FAIL %s" % f)
    else:
        s.out("close checks: every CHECK passed")
    return 1 if s.bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

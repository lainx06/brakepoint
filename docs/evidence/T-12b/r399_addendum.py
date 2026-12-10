#!/usr/bin/env python3
"""r399_addendum.py: throwaway, not product code (T-12b, R399 item 3; NEXT 119 item 2). Appends to
docs/evidence/T-12b/calibration.txt the dated addendum that corrects t12-f8-after K8's stated R_regain (the line says
509, the section's TRACE gives 505; the verdict, FAIL, either way), as R398 item 2 did for stated reasons; the list's
rows, header and R398's addendum are not rewritten (Q-S1 (a)):

    python3 -I -B docs/evidence/T-12b/r399_addendum.py SCRATCH

SCRATCH: an empty or missing folder under build/, the TMPDIR of the test it runs. Before it appends anything it
checks, and refuses (exit 1, nothing written) unless each holds:
- the list in the working tree equals HEAD's blob, holds exactly one addendum (R398's) and none of R399;
- t12-f8-after's K8 line is the one row with that id and rule, expects FAIL and states "= 509 <= ticks_total 600";
- tests/host/test_t12b_k8.py's test_t12_f8_after (T12B-K8-f8-after, step 7c), which holds checker8's k8() fact
  r_regain_tick at 505 and its verdict at the list's FAIL on that section, runs OK (env -i, PATH and TMPDIR only).
The date is New York's. stdlib only; git runs with PATH only."""

import datetime
import os
import subprocess
import sys
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LIST = "docs/evidence/T-12b/calibration.txt"
ROW = "t12-f8-after K8 FAIL "
STATED = "= 509 <= ticks_total 600"


def git(*args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        sys.exit("r399_addendum: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def main(argv):
    if len(argv) != 1:
        print("usage: r399_addendum.py SCRATCH", file=sys.stderr)
        return 2
    scratch = os.path.abspath(argv[0])
    if not scratch.startswith(os.path.join(REPO, "build") + os.sep):
        sys.exit("r399_addendum: SCRATCH must be under build/")
    if os.path.exists(scratch) and os.listdir(scratch):
        sys.exit("r399_addendum: SCRATCH is not empty")
    os.makedirs(scratch, exist_ok=True)
    head = git("rev-parse", "HEAD").decode().strip()
    with open(os.path.join(REPO, LIST), "rb") as f:
        tree = f.read()
    if not tree or tree != git("cat-file", "blob", "HEAD:" + LIST):
        sys.exit("r399_addendum: the list in the tree is not HEAD's blob")
    lines = tree.decode("utf-8").split("\n")
    adds = [l for l in lines if l.startswith("# Addendum ")]
    if len(adds) != 1 or "(R398 item 2)" not in adds[0]:
        sys.exit("r399_addendum: the list's addenda are %r, not R398's one" % adds)
    rows = [l for l in lines if l.startswith(ROW)]
    if len(rows) != 1 or STATED not in rows[0] or \
            len([l for l in lines if l.startswith("t12-f8-after K8 ")]) != 1:
        sys.exit("r399_addendum: t12-f8-after's K8 line is not the one R399 item 3 names")
    p = subprocess.run([sys.executable, "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-t",
                        "tests/host", "-s", "tests/host", "-v", "-p", "test_t12b_k8.py", "-k", "test_t12_f8_after"],
                       capture_output=True, text=True, timeout=1800, cwd=REPO, stdin=subprocess.DEVNULL,
                       env={"PATH": "/usr/bin:/bin", "TMPDIR": scratch})
    out = p.stderr.strip().split("\n")
    if p.returncode != 0 or out[-1] != "OK" or "Ran 1 test " not in p.stderr:
        sys.exit("r399_addendum: T12B-K8-f8-after did not run OK (exit %d, last line %r)" % (p.returncode, out[-1]))
    date = datetime.datetime.now(zoneinfo.ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    add = ["# Addendum %s (R399 item 3), appended by docs/evidence/T-12b/r399_addendum.py; the lines above are not" % date,
           "# rewritten (Q-S1 (a)). t12-f8-after K8: its expected verdict, FAIL, stands; its stated R_regain is 505,",
           "# not 509. D2.8 (a) reads v at N + lease - 1 = 409, which the section's TRACE gives as 1920000 um/s (the",
           "# plan's last command is at 396, the first slower tick 406), so R_regain = 409 + ceil(1920000 / 20000) = 505",
           "# <= ticks_total 600; the line's 509 took v there as 2000000 (step7c.md section 2, finding 1). At HEAD",
           "# %s, tests/host/test_t12b_k8.py's T12B-K8-f8-after (checker8's k8() on the section: FAIL," % head[:12],
           "# r_regain_tick 505) ran OK under this script."]
    for l in add:
        if len(l) > 120:
            sys.exit("r399_addendum: a line over 120 characters: %r" % l)
    with open(os.path.join(REPO, LIST), "a", encoding="utf-8") as f:
        f.write("\n".join(add) + "\n")
    print("r399_addendum: appended %d lines to %s at HEAD %s; T12B-K8-f8-after OK" % (len(add), LIST, head[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

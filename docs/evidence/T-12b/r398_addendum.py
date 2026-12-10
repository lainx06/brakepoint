#!/usr/bin/env python3
"""r398_addendum.py: throwaway, not product code (T-12b, R398 item 2; NEXT 118 item 2). Appends the dated addendum
R398 item 2 asks for to docs/evidence/T-12b/calibration.txt; the list's rows and header are not rewritten (Q-S1 (a)):

    python3 -I -B docs/evidence/T-12b/r398_addendum.py SCRATCH

SCRATCH: an empty or missing folder under build/ for the remade list. Before it appends anything it checks, and
refuses (exit 1, nothing written) unless each holds:
- the list in the working tree equals HEAD's blob and holds no addendum yet;
- the inputs that moved (docs/evidence/T-12b/cal_inputs.py's reading against HEAD) are exactly the three R398 names
  (the thresholds file, the spec, tests/host/fixtures-t12/EXPECTED.txt), each changed by the commit named below
  from the blob the header names (that commit's parent holds the header's blob);
- docs/evidence/T-12b/calibration_list.py, run at HEAD into SCRATCH, prints CAL=PASS and writes the list's rows line
  for line (every line not starting with #).
The addendum names each input's new sha256 and the commit that changed it, that every row remakes the same, and
t12-k5-new's corrected reason (checker-v7's case 1 (c), its verdict unchanged; step7a.md section 2). The date is New
York's. stdlib only; git runs with PATH only."""

import datetime
import hashlib
import importlib.util
import os
import subprocess
import sys
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LIST = "docs/evidence/T-12b/calibration.txt"
MOVES = {   # path -> (the commit that changed it, what changed); R398 item 2, step7a.md section 4, step7b.md section 4
    "checker8/thresholds.json": ("bf64ebf", "plan step 5: the timing gate's max_lateness_ns and timing_limit_ns"),
    "docs/spec-v1.md": ("e77be9c", "R397's spec amendment items 4 and 5; the list, made in that commit, read the spec "
                        "of its parent"),
    "tests/host/fixtures-t12/EXPECTED.txt": ("00bcfe0", "plan step 7a: k5-new's reason, stated there"),
}


def git(*args, ok=(0,)):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL)
    if p.returncode not in ok:
        sys.exit("r398_addendum: git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rows(text):
    return [l for l in text.split("\n") if l and not l.startswith("#")]


def main(argv):
    if len(argv) != 1:
        print("usage: r398_addendum.py SCRATCH", file=sys.stderr)
        return 2
    scratch = os.path.abspath(argv[0])
    if not scratch.startswith(os.path.join(REPO, "build") + os.sep):
        sys.exit("r398_addendum: SCRATCH must be under build/")
    if os.path.exists(scratch) and os.listdir(scratch):
        sys.exit("r398_addendum: SCRATCH is not empty")
    os.makedirs(scratch, exist_ok=True)
    head = git("rev-parse", "HEAD").decode().strip()
    with open(os.path.join(REPO, LIST), "rb") as f:
        tree = f.read()
    committed = git("cat-file", "blob", "HEAD:" + LIST)
    if not committed or tree != committed:
        sys.exit("r398_addendum: the list in the tree is not HEAD's blob")
    text = tree.decode("utf-8")
    if "\n# Addendum " in "\n" + text:
        sys.exit("r398_addendum: the list holds an addendum already")
    spec = importlib.util.spec_from_file_location("cal_inputs", os.path.join(HERE, "cal_inputs.py"))
    cal = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cal)
    listed = cal.read_list(os.path.join(REPO, LIST))
    moved = {}
    for p, h in listed.items():
        now = sha(git("cat-file", "blob", "HEAD:" + p))
        if now != h:
            moved[p] = (h, now)
    if sorted(moved) != sorted(MOVES):
        sys.exit("r398_addendum: the inputs that moved are %s, not R398's three" % sorted(moved))
    for p, (old, new) in moved.items():
        c = git("log", "-1", "--format=%H", "HEAD", "--", p).decode().strip()
        if not c.startswith(MOVES[p][0]):
            sys.exit("r398_addendum: %s was last changed by %s, not %s" % (p, c[:7], MOVES[p][0]))
        if sha(git("cat-file", "blob", "%s^:%s" % (c, p))) != old:
            sys.exit("r398_addendum: %s's parent does not hold the header's blob of %s" % (MOVES[p][0], p))
    remade = os.path.join(scratch, "calibration.txt")
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "calibration_list.py"), remade],
                       capture_output=True, text=True, timeout=1800, env={"PATH": "/usr/bin:/bin"},
                       stdin=subprocess.DEVNULL)
    out = p.stdout.strip().split("\n")
    if p.returncode != 0 or out[-1] != "CAL=PASS":
        sys.exit("r398_addendum: calibration_list.py exit %d, last line %r" % (p.returncode, out[-1]))
    with open(remade, encoding="utf-8") as f:
        again = rows(f.read())
    if not again or again != rows(text):
        sys.exit("r398_addendum: the remade rows differ from the list's")
    date = datetime.datetime.now(zoneinfo.ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    add = ["# Addendum %s (R398 item 2), appended by docs/evidence/T-12b/r398_addendum.py; the lines above are not" % date,
           "# rewritten (Q-S1 (a) froze the list, sha256 %s). Three inputs' blobs at HEAD %s differ from the" % (
               sha(committed)[:8], head[:12]),
           "# header's; each one's sha256 at HEAD, then the commit that changed it from the header's blob:"]
    for p in sorted(moved):
        add += ["#   %s  %s" % (moved[p][1], p)]
        note = "#     changed by %s (%s)" % (MOVES[p][0], MOVES[p][1])
        while len(note) > 120:
            cut = note.rfind(" ", 0, 120)
            add.append(note[:cut])
            note = "#     " + note[cut + 1:]
        add.append(note)
    add += ["# Every row remakes the same: calibration_list.py run at HEAD %s writes the rows above line for line" % (
                head[:12]),
            "# (CAL_ROWS_SAME=YES, %d lines; CAL=PASS)." % len(again),
            "# t12-k5-new K5: its expected verdict, INCONCLUSIVE, stands; its reason is checker-v7's case 1 (c) (the",
            "# motor's WRITER open carries no witness: k5-new's plan opens the motor through T-17's driver's open), not",
            "# case (l) as its line says (step7a.md section 2).",
            "# From R398 on, each step's record checks these hashes (the header's, this addendum's in place of theirs)",
            "# against HEAD with docs/evidence/T-12b/cal_inputs.py and names any that moved."]
    for l in add:
        if len(l) > 120:
            sys.exit("r398_addendum: a line over 120 characters: %r" % l)
    with open(os.path.join(REPO, LIST), "a", encoding="utf-8") as f:
        f.write("\n".join(add) + "\n")
    print("r398_addendum: appended %d lines to %s at HEAD %s; remade rows %d, same" % (len(add), LIST, head[:12],
                                                                                         len(again)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

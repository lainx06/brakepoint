#!/usr/bin/env python3
"""T-17 plan (NEXT 91 item 3; Q-P6; CLAUDE.md lessons T-07 M2 and T-16 stop 1): where every committed patch that
changes a file this card plans to change lands on today's tree, at fuzz 0. Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-17/patch_map.py

(patch makes temporary files under TMPDIR, or /tmp when it is unset; the builder's sandbox has a read-only /tmp, so
the session's TMPDIR is passed through there.)
The files: target/include/sim_core.h, target/include/sim_scenario.h, target/sim/simd.c. The patches: every *.patch
under docs/evidence/ that names one of them. Each patch is dry-run (`patch -p1 --batch --forward --fuzz=0 --dry-run
--verbose`) on a fresh copy of target/ in build/t17/patchmap/ (the only place it writes; emptied of its own copy
first). For each hunk it prints the patch, the file, and today's line range of the hunk's old text (from patch's
"Hunk #n succeeded at N" and the hunk's old length), or patch's failure line. Exit 0 when it ran."""

import glob
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t17", "patchmap")
FILES = ("target/include/sim_core.h", "target/include/sim_scenario.h", "target/sim/simd.c")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")
OK = re.compile(r"^Hunk #(\d+) succeeded at (\d+)")
BAD = re.compile(r"^Hunk #(\d+) FAILED")


def hunks(text):
    """[(file, old_start, old_len)] in the patch's order."""
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("+++ "):
            cur = line[4:].split("\t")[0]
            cur = cur[2:] if cur.startswith("b/") else cur
        m = HUNK.match(line)
        if m:
            out.append((cur, int(m.group(1)), int(m.group(2)) if m.group(2) is not None else 1))
    return out


def main():
    patches = []
    for p in sorted(glob.glob(os.path.join(REPO, "docs", "evidence", "**", "*.patch"), recursive=True)):
        with open(p, encoding="utf-8") as f:
            text = f.read()
        hs = [h for h in hunks(text) if h[0] in FILES]
        if hs:
            patches.append((os.path.relpath(p, REPO), text))
    print("patches naming %s: %d" % (", ".join(FILES), len(patches)))
    work = os.path.join(OUT, "tree")
    for rel, text in patches:
        if os.path.isdir(work):
            shutil.rmtree(work)
        os.makedirs(work)
        shutil.copytree(os.path.join(REPO, "target"), os.path.join(work, "target"))
        r = subprocess.run(["patch", "-p1", "--batch", "--forward", "--fuzz=0", "--dry-run", "--verbose", "-d", work],
                           input=text, capture_output=True, text=True, timeout=60)
        hs = hunks(text)
        per_file = {}
        for f, start, n in hs:
            per_file.setdefault(f, []).append((start, n))
        # patch's verbose output names each file ("checking file X") before its hunks' lines
        cur, results = None, []
        for line in (r.stdout + r.stderr).splitlines():
            if line.startswith("checking file "):
                cur = line[len("checking file "):].strip()
            m = OK.match(line)
            if m and cur in per_file:
                n = int(m.group(1))
                start = int(m.group(2))
                length = per_file[cur][n - 1][1]
                results.append("%s hunk %d at %d-%d" % (cur, n, start, start + max(length, 1) - 1))
            m = BAD.match(line)
            if m:
                results.append("%s hunk %s FAILED" % (cur, m.group(1)))
        for f in per_file:
            ours = [x for x in results if x.startswith(f + " ")]
            if f in FILES:
                for x in ours:
                    print("  %s: %s" % (rel, x))
        print("  %s: patch rc=%d (%s)" % (rel, r.returncode, "applies" if r.returncode == 0 else "does not apply"))
    if os.path.isdir(work):
        shutil.rmtree(work)
    return 0


if __name__ == "__main__":
    sys.exit(main())

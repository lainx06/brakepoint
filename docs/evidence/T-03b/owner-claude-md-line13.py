#!/usr/bin/env python3
"""The owner's step 0 for checker-v2 (T-03b, R100 Q-M3-1, R101 #3): CLAUDE.md's checker-scope item (lines 13-14),
replaced so that it matches docs/CONTEXT.md section 4 as amended by R100. CLAUDE.md is the owner's file: the builder
prepared this script and never runs it on the repository's CLAUDE.md.

    python3 -I docs/evidence/T-03b/owner-claude-md-line13.py CLAUDE.md

It refuses (exit 1, the file untouched) unless the old item occurs exactly once; otherwise it writes the new item in
its place and prints the change as a unified diff. Review it (git diff CLAUDE.md), then commit it.
"""

import difflib
import sys

OLD = ("- The checker judges the simulated robot's motion only, never the controller's own messages. Missing or incomplete\n"
       "  evidence is INCONCLUSIVE, never PASS. The checker contains no AI and no network calls.\n")
NEW = ("- The checker judges the simulated plant's own records only: the robot's motion, and (from checker-v2, R100) the\n"
       "  plant devices' records of which process was given or refused the motor; never the controller's own messages.\n"
       "  Missing or incomplete evidence is INCONCLUSIVE, never PASS. The checker contains no AI and no network calls.\n")


def main(argv):
    if len(argv) != 1:
        print("usage: owner-claude-md-line13.py CLAUDE.md")
        return 2
    with open(argv[0], encoding="utf-8", newline="") as f:
        text = f.read()
    if text.count(OLD) != 1:
        print("refused: the old checker-scope item occurs %d times in %s (exactly once needed); nothing written"
              % (text.count(OLD), argv[0]))
        return 1
    after = text.replace(OLD, NEW)
    with open(argv[0], "w", encoding="utf-8", newline="") as f:
        f.write(after)
    sys.stdout.writelines(difflib.unified_diff(text.splitlines(True), after.splitlines(True), "a/CLAUDE.md",
                                               "b/CLAUDE.md"))
    print("written: %s (review with git diff, then commit)" % argv[0])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""T-04b scope 5-6 (R109: "the builder never edits agent output"; card A4): the agent-output check. The files committed
for one attempt must be exactly the files the owner handed back.

    agent_output_check.py HANDBACK_LISTING COMMITTED_FOLDER

HANDBACK_LISTING is the owner's `handback.sha256` (written by agent_handback.py when the owner handed the attempt back:
`<sha256>  <size>  <path>` per file of the agent's scratch folder). COMMITTED_FOLDER is the attempt's `agent/` folder in
this repository. Both must exist and be non-empty (CLAUDE.md: assert the inputs before an "identical" check); then every
listed file must be there with that size and SHA-256, and no other file. A CHECK line per claim; exit 0 only if every
CHECK passes; 2 for bad arguments.
"""

import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import listing  # noqa: E402

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    try:
        want = listing.read(argv[1])
    except listing.Bad as e:
        check(False, "the hand-back listing can be read (%s)" % e)
        return 1
    check(len(want) > 0 and all(e[1] >= 0 for e in want), "the hand-back listing names %d file(s)" % len(want))
    try:
        got = listing.make(argv[2])
    except listing.Bad as e:
        check(False, "the committed folder can be listed (%s)" % e)
        return 1
    check(len(got) > 0, "the committed folder is not empty (%d file(s))" % len(got))
    diff = listing.compare(want, got)
    for d in diff:
        print("  %s" % d)
    check(not diff, "the committed files are exactly the handed-back files, byte for byte (%d difference(s))" % len(diff))
    print("agent-output check: %s" % ("every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

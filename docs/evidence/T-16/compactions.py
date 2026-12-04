#!/usr/bin/env python3
"""T-16's compactions (R254, R339; CLAUDE.md T-07b: count them from the transcript, never from memory).

    python3 -I -B docs/evidence/T-16/compactions.py SESSION_ID

Reads the one Claude Code transcript named SESSION_ID.jsonl under ~/.claude/projects/*/ and prints, for every entry
whose subtype is "compact_boundary", its timestamp and its trigger (auto or manual). Prints the session id, never a
path. Writes nothing. Last line: compactions=<n> (auto <a>, manual <m>, other <o>); exit 0, or 2 when there is not
exactly one such transcript or a line is not JSON."""

import glob
import json
import os
import re
import sys


def main(argv):
    if len(argv) != 1 or not re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", argv[0]):
        print(__doc__, file=sys.stderr)
        return 2
    found = glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "projects", "*", argv[0] + ".jsonl"))
    if len(found) != 1:
        print("compactions: %d transcripts named %s.jsonl" % (len(found), argv[0]))
        return 2
    counts = {"auto": 0, "manual": 0, "other": 0}
    print("compactions: transcript %s.jsonl" % argv[0])
    with open(found[0], encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            try:
                d = json.loads(line)
            except ValueError:
                print("compactions: line %d is not JSON" % n)
                return 2
            if isinstance(d, dict) and d.get("subtype") == "compact_boundary":
                trig = (d.get("compactMetadata") or {}).get("trigger")
                counts[trig if trig in ("auto", "manual") else "other"] += 1
                print("compaction %s trigger=%s (transcript line %d)" % (d.get("timestamp"), trig, n))
    print("compactions=%d (auto %d, manual %d, other %d)" % (sum(counts.values()), counts["auto"], counts["manual"],
                                                              counts["other"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

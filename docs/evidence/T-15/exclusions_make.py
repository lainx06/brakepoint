#!/usr/bin/env python3
"""T-15 step (3) (R354 item 3): write the ruled exclusion list, copied by script from the committed listing.

    python3 -I -B docs/evidence/T-15/exclusions_make.py OUT

Reads docs/evidence/T-15/listing.txt and plan.md at cd4a60b (the plan commit R354 ruled on) from git's objects, and
takes every PROPOSED-EXCLUSION line of the listing (R354 item 3: "the 99 sections of section 3.2 as listed"). Each
gets the expected kind of its first difference from plan.md section 3.2 (quoted below, checked present in plan.md at
cd4a60b), by its reason and its mutant:
  the reason names "nested BEGIN" or "no END marker"           incomplete:unended
  the reason ends "rc=3" or "rc=4" with "SUMMARY complete=0"    incomplete:rc=3 or incomplete:rc=4
  DIFF whose first differing lines are TRACE lines              diff:TRACE:<field>, the field the mutant's rule sets:
                                                                m1 and m10 state (the lease), m8 rep_valid (the
                                                                lidar latency), m9 v_um_s (the brake limit)
  MODEL-REFUSED: the model refuses an accept entry              refused:accept:<reason>, the check the mutant turned
                                                                off: m1 and m5 EXPIRED, m3 SEQ
  MODEL-REFUSED: a LOG line breaks the log rule                 refused:log (m16, m19)
Any other reason, or a mutant outside its row, refuses the list (nothing is written). Writes OUT (refused if it
exists), a header of comment lines, then one line per section in the listing's order:
    <path>#<section> mutant=<m> expect=<kind>
Prints the counts by kind and mutant. Exit 0 written, 1 refused, 2 bad input."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a2_ruled  # noqa: E402  (git through host/src_stamp.py's pinned git, GIT_* refused)

RULED_AT = a2_ruled.RULED_AT
LISTING = "docs/evidence/T-15/listing.txt"
PLAN = "docs/evidence/T-15/plan.md"
LINE = re.compile(r"^PROPOSED-EXCLUSION (\S+#\S+) mutant=(\S+) reason=(.+)$")
# plan.md section 3.2 at cd4a60b, the words each row rests on (checked present, white space read as one space)
QUOTES = (
    "m1 \"no lease expiry\" (13: 11 DIFF, first difference the state OK where the lease gives EXPIRED, and 2 refused: "
    "an ACCEPT after the lease ran out)",
    "m10 \"lease counted in wall time\" (12 DIFF, state)",
    "m3 \"seq check off\" (4 refused: an ACCEPT with an old seq)",
    "m5 \"no latch: a valid command on an EXPIRED connection is accepted\" (4 refused)",
    "m8 \"lidar latency off by one\" (19 DIFF: `rep_valid`)",
    "m9 \"brake limit ignored (instant stop)\" (14 DIFF: v)",
    "m16 \"log latency ignored: every write replied at once\" (8 refused: a LOG line against the log rule)",
    "m19 \"log reply one tick late\" (11 refused: LOG)",
)
DIFF_FIELD = {"m1": "state", "m10": "state", "m8": "rep_valid", "m9": "v_um_s"}
REFUSED_ACCEPT = {"m1": "EXPIRED", "m5": "EXPIRED", "m3": "SEQ"}
REFUSED_LOG = ("m16", "m19")


def kind_of(mutant, reason):
    if reason.startswith("DIFF (line ") and ": recorded 'TRACE " in reason and ", model 'TRACE " in reason:
        if mutant in DIFF_FIELD:
            return "diff:TRACE:" + DIFF_FIELD[mutant]
    elif reason.startswith("MODEL-REFUSED (AssertionError: model refuses log entry (") and ", 'accept', " in reason:
        if mutant in REFUSED_ACCEPT:
            return "refused:accept:" + REFUSED_ACCEPT[mutant]
    elif reason.startswith("MODEL-REFUSED (Bad: LOG line breaks the log rule: LOG "):
        if mutant in REFUSED_LOG:
            return "refused:log"
    elif "nested BEGIN" in reason or "no END marker" in reason:
        return "incomplete:unended"
    else:
        m = re.search(r"SUMMARY complete=0 lost=[0-9]+; rc=([34])$", reason)
        if m:
            return "incomplete:rc=" + m.group(1)
    return None


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    out = argv[0]
    if os.path.lexists(out):
        print("exclusions_make: refusing: %s exists" % out)
        return 2
    try:
        listing = a2_ruled.show(RULED_AT, LISTING).decode("utf-8")
        plan = a2_ruled.show(RULED_AT, PLAN).decode("utf-8")
    except (a2_ruled.Bad, UnicodeDecodeError) as e:
        print("exclusions_make: refusing: %s" % e)
        return 2
    print("exclusions_make: %s and %s at %s; listing sha256 %s" % (LISTING, PLAN, RULED_AT[:12],
                                                                   a2_ruled.sha(listing.encode())))
    flat = " ".join(plan.split())
    missing = [q for q in QUOTES if " ".join(q.split()) not in flat]
    print("plan.md section 3.2 rows quoted: %d, found: %d" % (len(QUOTES), len(QUOTES) - len(missing)))
    if missing:
        print("exclusions_make: refusing: not in plan.md: %r" % missing)
        return 1
    rows, bad = [], []
    for ln in listing.split("\n"):
        if not ln.startswith("PROPOSED-EXCLUSION "):
            continue
        m = LINE.match(ln)
        k = kind_of(m.group(2), m.group(3)) if m else None
        if k is None:
            bad.append(ln[:120])
        else:
            rows.append((m.group(1), m.group(2), k))
    if bad or len(rows) != 99 or len({r[0] for r in rows}) != len(rows):
        print("exclusions_make: refusing: %d lines taken, %d without a kind: %r" % (len(rows), len(bad), bad[:3]))
        return 1
    counts = {}
    for _, mut, k in rows:
        counts[(k, mut)] = counts.get((k, mut), 0) + 1
    for (k, mut), n in sorted(counts.items()):
        print("  %-24s mutant=%-5s %d" % (k, mut, n))
    with open(out, "x", encoding="utf-8") as f:
        head = ("# T-15 (R354 item 3): the ruled exclusions: the PROPOSED-EXCLUSION lines of\n"
                "# %s at %s, each with the expected kind of its first difference\n"
                "# (plan.md section 3.2). Written by exclusions_make.py; read by identity.py. One line per section:\n"
                "# <path>#<section> mutant=<m> expect=<kind>\n")
        f.write(head % (LISTING, RULED_AT[:12]))
        for key, mut, k in rows:
            f.write("%s mutant=%s expect=%s\n" % (key, mut, k))
    print("exclusions_make: wrote %d lines (99 sections)" % len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

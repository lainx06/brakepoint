#!/usr/bin/env python3
"""T-12 step 5 (R384 item 3; R385 items 4 and 5; plan section 2): writes R384 item 3's list, the committed rows whose
verdict checker-v8-pre changes, from docs/evidence/T-12/q-p1-facts.txt. It judges nothing: it copies the CHANGES block
of the reading the plan ruling fixed. R385 item 4 (Q-K4a (a)): case 1 counts only the excuse faults F2 and F3 in the
1D forms, never F4 or F5; R385 item 5 (Q-K4b (a)): a job point by D_job needs TRACE person = 1. In q_p1_facts.py's
names that is the reading `rec-present` (faults F2 and F3, J_present); the script's comment calls it "Q-K4b (b)", but
the plan's section 9 letters the person = 1 reading (a). R385 item 4: with that reading the list is empty (LISTED=0).

Reads only the committed facts file, checked by its sha256 first; stdlib only. Usage (repository root):
  python3 -I -B docs/evidence/T-12/v8_list.py > docs/evidence/T-12/v8-list.txt
"""

import hashlib
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
FACTS = "docs/evidence/T-12/q-p1-facts.txt"
FACTS_SHA256 = "de805a8761b4a4844e8d94df3a20379823161b2b067c2fb7ebe7161b46b7d84d"   # plan section 2
READING = "rec-present"


def main():
    with open(os.path.join(REPO, FACTS), "rb") as f:
        data = f.read()
    if not data or hashlib.sha256(data).hexdigest() != FACTS_SHA256:
        print("REFUSED %s is missing, empty or not the committed file (sha256 %s expected)" % (FACTS, FACTS_SHA256))
        return 1
    lines = data.decode("ascii").split("\n")
    head = [i for i, l in enumerate(lines) if re.fullmatch(r"CHANGES reading=%s: (0|[1-9][0-9]*)" % READING, l)]
    if len(head) != 1:
        print("REFUSED %s has %d CHANGES lines for the reading %s (exactly 1 needed)" % (FACTS, len(head), READING))
        return 1
    count = int(lines[head[0]].rsplit(" ", 1)[1])
    rows = []
    for line in lines[head[0] + 1:]:
        if not line.startswith("  "):
            break
        rows.append(line.strip())
    if len(rows) != count:
        print("REFUSED the CHANGES block for %s says %d rows and holds %d" % (READING, count, len(rows)))
        return 1
    print("# T-12 v8-list (R384 item 3; R385 items 4 and 5): committed rows whose verdict checker-v8-pre changes")
    print("# from %s (sha256 %s), reading %s: Q-K4a (a) and Q-K4b (a)" % (FACTS, FACTS_SHA256, READING))
    print("# script sha256 %s" % hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest())
    print("# reason for an empty list: R385 item 4 (Q-K4a (a)): F4 and F5 never make K4 \"does not apply\"; the 28 "
          "rows of the reading `literal` are not changes")
    for row in rows:
        print(row)
    print("LISTED=%d" % len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())

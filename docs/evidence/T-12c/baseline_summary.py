#!/usr/bin/env python3
"""baseline_summary.py: throwaway evidence script, not product code (T-12c scope item 4; NEXT 137). What a baseline
file holds, for the owner to read before committing it (reads the one file; decides nothing):
    python3 -I -B docs/evidence/T-12c/baseline_summary.py FILE
It prints the file's SHA-256 and size, its card, run folder and number of run files, the rows judged, the cells by
verdict, the guarded files (count, and each --guard file beyond the checker's own and the fixtures), then one line
per row: K1..K8, a verdict or '-' where the rule does not apply. stdlib only."""

import hashlib
import json
import sys

RULES = ["K%d" % i for i in range(1, 9)]


def main(argv):
    if len(argv) != 1:
        sys.stderr.write("usage: baseline_summary.py FILE\n")
        return 2
    with open(argv[0], "rb") as f:
        data = f.read()
    d = json.loads(data.decode("utf-8"))
    print("baseline %s: sha256 %s bytes %d" % (argv[0], hashlib.sha256(data).hexdigest(), len(data)))
    print("card=%s format=%s run=%s (%d run files)" % (d["card"], d["format"], d["run"]["path"],
                                                     len(d["run"]["files"])))
    count = {}
    cells = {}
    for c in d["rows"]:
        v = (c["verdict"] or "?") if c["applies"] else "does_not_apply"
        count[v] = count.get(v, 0) + 1
        cells.setdefault(c["row"], {})[c["rule"]] = (c["verdict"] or "?") if c["applies"] else "-"
    print("rows_judged=%d (%s) cells=%d: %s" % (len(d["rows_judged"]), ",".join(d["rows_judged"]), len(d["rows"]),
                                               " ".join("%s=%d" % kv for kv in sorted(count.items()))))
    g = sorted(d["guarded"])
    other = [p for p in g if not p.startswith(("checker/", "target/tests/fixtures/"))]
    print("guarded=%d files: checker/ %d, fixtures %d, others %d (%s)" % (
        len(g), sum(p.startswith("checker/") for p in g), sum(p.startswith("target/tests/fixtures/") for p in g),
        len(other), " ".join(other)))
    for row in d["rows_judged"]:
        print("%s %s" % (row, " ".join("%s=%s" % (k, cells.get(row, {}).get(k, "missing")) for k in RULES)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

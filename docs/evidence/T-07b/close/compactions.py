"""T-07b close: the automatic compactions the builder's session transcripts hold for the card's dates (2026-12-01 to
2026-12-03), for the report's compaction list. Throwaway, not product code; stdlib only; reads, writes nothing but its
standard output. Usage (repository root): python3 -I -B docs/evidence/T-07b/close/compactions.py
It reads every *.jsonl file of this repository's transcript folder under ~/.claude/projects/ (the folder's name is
the repository's path with "/" as "-"), and prints, per file with at least one such record dated in the card's days,
the file's name (a session id) and the UTC time of each record whose type is a compaction boundary. Paths are printed
as <transcripts>/<file>: no home folder or login name. A line it cannot parse as JSON is counted and reported, never
skipped in silence."""

import json
import os
import sys

DAYS = ("2026-12-01", "2026-12-02", "2026-12-03")


def main():
    repo = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
    d = os.path.join(os.path.expanduser("~"), ".claude", "projects", repo.replace("/", "-"))
    files = sorted(f for f in os.listdir(d) if f.endswith(".jsonl"))
    print("# <transcripts>: %d .jsonl files" % len(files))
    total, bad = 0, 0
    for f in files:
        times = []
        with open(os.path.join(d, f), encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"compact_boundary"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if rec.get("subtype") == "compact_boundary" and str(rec.get("timestamp", ""))[:10] in DAYS:
                    times.append(rec["timestamp"])
        if times:
            total += len(times)
            print("<transcripts>/%s compactions=%d %s" % (f, len(times), " ".join(times)))
    print("compactions=%d in %s..%s unparsed_lines=%d" % (total, DAYS[0], DAYS[-1], bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

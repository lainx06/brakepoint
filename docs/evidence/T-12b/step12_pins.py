"""T-12b step 12 (plan section 5, "Before step 12, every test and ruling that pins either reader is listed by script";
T-11's lesson, R358's widened): lists, from git's index (HEAD's tracked files, read from the blobs, never the working
tree), every line of a test, tool, target file or ruling that names one of the two lab-side readers
(target/include/sim_trace_read.h, target/include/lab_judge.h), their host harnesses, or a refusal text or output
form the reader prints. Prints one line per match, "PIN <path>:<line> <term> | <the line, cut at 150 characters>",
then per-term counts and a last line PINS=<n> FILES=<n>. Read-only: runs `git ls-files -s` and `git cat-file` with an
environment of PATH alone; writes nothing.

Usage: python3 -I -B docs/evidence/T-12b/step12_pins.py [REV]   (REV defaults to HEAD; the tracked list is REV's tree)
"""

import collections
import subprocess
import sys

# The readers, their harnesses and the texts they print: built from parts so that this file's own lines name each
# term once, where it is defined (the search skips this file by path besides).
TERMS = (
    "sim_trace_read", "lab_judge.h", "lab_judge_host", "trace_read_host",
    "_trace_" + "malformed_line", "_trace_" + "unfinished", "_trace_" + "incomplete_or_inconsistent",
    "_trace_" + "missing_or_empty", "_trace_" + "form_2d_not_read", "_trace_" + "form_allowance_not_read",
    "OK " + "rows=",
)
SELF = "docs/evidence/T-12b/step12_pins.py"
PLACES = ("tests/", "host/", "tools/", "target/", "checker/", "checker8/", "docs/tasks/", "Makefile", "verify.sh")


def git(*args):
    return subprocess.run(("git",) + args, capture_output=True, check=True, env={"PATH": "/usr/bin:/bin"}).stdout


def main(argv):
    rev = argv[0] if argv else "HEAD"
    tree = git("ls-tree", "-r", rev).decode("utf-8", "replace").split("\n")
    pins, files, per = 0, set(), collections.Counter()
    for entry in tree:
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        mode, kind, blob = meta.split()
        if kind != "blob" or path == SELF or not path.startswith(PLACES):
            continue
        data = git("cat-file", "blob", blob)
        if b"\0" in data[:8000]:
            continue
        for i, line in enumerate(data.decode("utf-8", "replace").split("\n"), 1):
            for term in TERMS:
                if term in line:
                    print("PIN %s:%d %s | %s" % (path, i, term, line.strip()[:150]))
                    pins += 1
                    files.add(path)
                    per[term] += 1
    for term in TERMS:
        print("TERM %s %d" % (term, per[term]))
    print("PINS=%d FILES=%d REV=%s" % (pins, len(files), git("rev-parse", rev).decode().strip()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

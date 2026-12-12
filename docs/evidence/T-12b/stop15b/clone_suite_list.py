"""T-12b stop 15b: the failing tests of a `make host-test` log, by module (information: the pins the swap's test patches
must move). Reads the log named on the command line (`make host-test` run in a clone swap.sh was applied to),
prints its Ran/FAILED lines, then per module the number of result lines ending FAIL or ERROR and their test names.
    python3 -I -B docs/evidence/T-12b/stop15b/clone_suite_list.py LOG
"""
import collections
import re
import sys

RESULT = re.compile(r"^\s*(\S+) \(([\w.]+)\)(?: \(.*\))? \.\.\. (FAIL|ERROR)$")   # subTest lines indented


def main(argv):
    with open(argv[0], encoding="utf-8", errors="replace") as f:
        lines = f.read().split("\n")
    by = collections.defaultdict(list)
    for line in lines:
        m = RESULT.match(line)
        if m:
            by[m.group(2).split(".")[0]].append("%s %s" % (m.group(1), m.group(3)))
    for line in lines:
        if line.startswith(("Ran ", "FAILED", "OK", "host-test")):
            print(line)
    print("MODULES %d RESULT_LINES %d" % (len(by), sum(len(v) for v in by.values())))
    for mod in sorted(by):
        print("%s %d: %s" % (mod, len(by[mod]), ", ".join(sorted(set(by[mod])))[:600]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

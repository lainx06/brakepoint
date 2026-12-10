"""T-12b plan step 9: the controller names of every committed RUN line (git's tree and blobs at HEAD, not the working
tree), with their counts, and whether checker8/controllers.json lists exactly those names. Prints CONTROLLERS=SAME or
CONTROLLERS=DIFFER with the names on each side; exit 0 or 1.
Usage: python3 -I -B docs/evidence/T-12b/step9_controllers.py
"""
import collections
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))))


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, check=True).stdout


def main():
    names = [n for n in git("ls-tree", "-r", "-z", "--name-only", "HEAD").decode().split("\0")
             if n.endswith("serial.log") and n.startswith(("docs/evidence/", "tests/host/"))]
    count = collections.Counter()
    for n in names:
        for line in git("show", "HEAD:" + n).decode("latin-1").split("\n"):
            line = line.rstrip("\r")
            if line.startswith("RUN "):
                m = re.search(r" controller=(\S+)", line)
                count[m.group(1) if m else "(no controller=)"] += 1
    print("serial logs read: %d" % len(names))
    for k in sorted(count):
        print("RUN controller=%s lines=%d" % (k, count[k]))
    with open(os.path.join(REPO, "checker8", "controllers.json"), encoding="utf-8") as f:
        listed = sorted(e["name"] for e in json.load(f)["controllers"])
    if listed == sorted(count):
        print("CONTROLLERS=SAME (%d names)" % len(listed))
        return 0
    print("CONTROLLERS=DIFFER listed=%s committed=%s" % (",".join(listed), ",".join(sorted(count))))
    return 1


if __name__ == "__main__":
    sys.exit(main())

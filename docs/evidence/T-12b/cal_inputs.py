#!/usr/bin/env python3
"""cal_inputs.py: throwaway, not product code (T-12b, R398 item 2). Checks the calibration list's input hashes
against a commit's blobs and names any that moved:

    python3 -I -B docs/evidence/T-12b/cal_inputs.py [--list FILE] [--rev REV]

FILE is the list (default docs/evidence/T-12b/calibration.txt in the working tree); REV the commit (default HEAD).
The list names its inputs in its header, after the line `# Inputs (HEAD's blobs):`, one line `#   <sha256>  <path>`
each; a dated addendum (a line starting `# Addendum `) may name an input's later sha256 in the same form, and the
last hash a list names for a path is the one checked. The reading is strict, and it refuses (exit 2, last line
`CAL_INPUTS=REFUSED (<reason>)`): a line in the hash form that is malformed, a hash line outside the header's list and
an addendum, a path named twice in the header, an addendum naming a path the header does not name, a header with no
inputs, a list file that is missing or empty.
For each input it prints `SAME <path>` or `MOVED <path> listed=<sha256> at_rev=<sha256> changed_by=<commit>` (the
newest commit at or before REV that changed the path), or `MISSING <path>` when REV holds no such file (a move); and
`INDEX <path> staged=<sha256>` when git's index holds another blob than REV for it (information: a step about to move
an input). Last line: `CAL_INPUTS=SAME (<n> inputs)`, exit 0, or `CAL_INPUTS=MOVED <k> of <n>: <paths>`, exit 1.
stdlib only; reads only; git runs with PATH only."""

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
DEFAULT_LIST = os.path.join(REPO, "docs", "evidence", "T-12b", "calibration.txt")
HASH_LINE = re.compile(r"^#   ([0-9a-f]{64})  (\S+)$")
LOOKS_LIKE = re.compile(r"^#\s+[0-9A-Fa-f]{8,}\s+\S")   # anything shaped like a hash line, well formed or not


class Refused(Exception):
    pass


def git(*args, ok=(0,)):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL)
    if p.returncode not in ok:
        raise Refused("git %s failed (%d)" % (" ".join(args), p.returncode))
    return p.returncode, p.stdout


def read_list(path):
    """{path: last listed sha256}, in the header's order."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise Refused("cannot read the list: %s" % e.strerror)
    if not text:
        raise Refused("the list is empty")
    lines = text.split("\n")
    for n, l in enumerate(lines, 1):
        if LOOKS_LIKE.match(l) and not HASH_LINE.match(l):
            raise Refused("line %d: a malformed hash line" % n)
    try:
        start = lines.index("# Inputs (HEAD's blobs):") + 1
    except ValueError:
        raise Refused("no line `# Inputs (HEAD's blobs):`")
    header, i = {}, start
    while i < len(lines) and HASH_LINE.match(lines[i]):
        h, p = HASH_LINE.match(lines[i]).groups()
        if p in header:
            raise Refused("the header names %s twice" % p)
        header[p] = h
        i += 1
    if not header:
        raise Refused("the header names no input")
    listed, in_addendum = dict(header), False
    for n, l in enumerate(lines, 1):
        if start <= n - 1 < i:
            continue
        if l.startswith("# Addendum "):
            in_addendum = True
            continue
        m = HASH_LINE.match(l)
        if m:
            if not in_addendum:
                raise Refused("line %d: a hash line outside the header's list and an addendum" % n)
            h, p = m.groups()
            if p not in header:
                raise Refused("line %d: the addendum names %s, which the header does not" % (n, p))
            listed[p] = h
    return listed


def main(argv):
    lst, rev = DEFAULT_LIST, "HEAD"
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--list" and args:
            lst = args.pop(0)
        elif a == "--rev" and args:
            rev = args.pop(0)
        else:
            print("usage: cal_inputs.py [--list FILE] [--rev REV]", file=sys.stderr)
            return 2
    try:
        listed = read_list(lst)
        commit = git("rev-parse", "--verify", rev + "^{commit}")[1].decode().strip()
        print("# list %s sha256 %s; rev %s = %s" % (os.path.relpath(lst, REPO) if os.path.isabs(lst) else lst,
              hashlib.sha256(open(lst, "rb").read()).hexdigest(), rev, commit))
        moved = []
        for p, h in listed.items():
            rc, data = git("cat-file", "blob", "%s:%s" % (commit, p), ok=(0, 128))
            if rc != 0:
                print("MISSING %s" % p)
                moved.append(p)
                continue
            at = hashlib.sha256(data).hexdigest()
            if at == h:
                print("SAME %s" % p)
            else:
                by = git("log", "-1", "--format=%h", commit, "--", p)[1].decode().strip()
                print("MOVED %s listed=%s at_rev=%s changed_by=%s" % (p, h, at, by))
                moved.append(p)
            rc, staged = git("cat-file", "blob", ":" + p, ok=(0, 128))
            if rc == 0 and staged != data:
                print("INDEX %s staged=%s" % (p, hashlib.sha256(staged).hexdigest()))
    except Refused as e:
        print("CAL_INPUTS=REFUSED (%s)" % e)
        return 2
    if moved:
        print("CAL_INPUTS=MOVED %d of %d: %s" % (len(moved), len(listed), " ".join(moved)))
        return 1
    print("CAL_INPUTS=SAME (%d inputs)" % len(listed))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

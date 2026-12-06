#!/usr/bin/env python3
"""throwaway, not product code: T-11 readout and close (NEXT 101 items 2 and 4): makes one evidence record from one
command, so every record of the readout and the close is made by committed code (CLAUDE.md lessons T-04f, T-17).
stdlib only.

    python3 -I -B docs/evidence/T-11/close/record.py OUT -- COMMAND ...

OUT is a new file under docs/evidence/T-11/close/ or docs/evidence/T-11/readout/ (refused if it exists). The record
holds: the command line as given, with HOME's value written as $HOME and TMPDIR's as $TMPDIR (replaced as data, lesson
T-01e; R363/T-17: every environment value given is written as its name) and the repository's path taken off; this
script's sha256; the sha256 of every argument that names a file in the repository; start= and end= (UTC); the
command's stdout and stderr, merged, in their order, with the same replacements; rc=<exit code>. The command runs with
stdin from /dev/null, the repository root as its folder, and the environment it is given (callers pass env -i ...).
Exit: the command's exit code; 2 on a usage fault."""

import datetime
import hashlib
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
DIRS = (os.path.join(REPO, "docs", "evidence", "T-11", "close"), os.path.join(REPO, "docs", "evidence", "T-11",
                                                                               "readout"))


def shown(text):
    home = os.environ.get("HOME", "")
    tmp = os.environ.get("TMPDIR", "").rstrip("/")
    if len(tmp) > 1:
        text = text.replace(tmp, "$TMPDIR")
    text = text.replace(REPO + os.sep, "").replace(REPO, ".")
    return text.replace(home, "$HOME") if home and home != "/" else text


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv):
    if len(argv) < 3 or argv[1] != "--":
        print(__doc__, file=sys.stderr)
        return 2
    out = os.path.realpath(argv[0])
    if os.path.dirname(out) not in DIRS or os.path.lexists(out):
        print("record: refusing: %s is not a new file in docs/evidence/T-11/close or readout" % argv[0],
              file=sys.stderr)
        return 2
    cmd = argv[2:]
    with open(os.path.realpath(__file__), "rb") as f:
        me = hashlib.sha256(f.read()).hexdigest()
    head = ["$ " + shown(" ".join(cmd)), "docs/evidence/T-11/close/record.py sha256 " + me]
    for a in cmd:
        p = os.path.realpath(os.path.join(REPO, a)) if not os.path.isabs(a) else os.path.realpath(a)
        if p.startswith(REPO + os.sep) and os.path.isfile(p):
            with open(p, "rb") as f:
                head.append("%s sha256 %s" % (os.path.relpath(p, REPO), hashlib.sha256(f.read()).hexdigest()))
    head.append("start=%s" % now())
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=REPO,
                       timeout=5400)
    body = shown(p.stdout.decode("utf-8", "replace"))
    text = "\n".join(head) + "\n" + body + ("" if body.endswith("\n") or not body else "\n") + \
        "rc=%d\nend=%s\n" % (p.returncode, now())
    with open(out, "x", encoding="utf-8") as f:
        f.write(text)
    print("record: %s rc=%d" % (os.path.relpath(out, REPO), p.returncode))
    return p.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

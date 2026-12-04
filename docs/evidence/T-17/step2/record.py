#!/usr/bin/env python3
"""T-17 plan step 2: makes one evidence record from one command, so every record of the step is made by committed code
(CLAUDE.md lesson T-04f). Throwaway evidence code, stdlib only.

    python3 -I -B docs/evidence/T-17/step2/record.py OUT -- COMMAND ...

OUT is a new file name under docs/evidence/T-17/step2/ or, from the close (NEXT 94 item 3),
docs/evidence/T-17/close/ (refused if it exists). The record holds: the command line as
given, with the value of HOME written as $HOME and, from the close, TMPDIR's as $TMPDIR (replaced as data, lesson
T-01e) and the repository's path taken off;
the sha256 of every argument that names a file in the repository (the scripts and inputs the command names); start=
and end= (UTC); the command's stdout and stderr, merged, in their order, with the same replacements (a path
under the repository is shown relative to its root, the command's working folder; HOME's value as $HOME; TMPDIR's
as $TMPDIR), so no
absolute path or user name is committed; rc=<exit code>. The command runs with stdin
from /dev/null and the environment it is given (callers pass env -i ...). Exit: the command's exit code; 2 on a usage
fault."""

import datetime
import hashlib
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
STEP2 = os.path.join(REPO, "docs", "evidence", "T-17", "step2")
CLOSE = os.path.join(REPO, "docs", "evidence", "T-17", "close")


def shown(text):
    home = os.environ.get("HOME", "")
    tmp = os.environ.get("TMPDIR", "").rstrip("/")
    if len(tmp) > 1:   # the close's baseline gate (NEXT 94 item 3) is given TMPDIR: its value is written as $TMPDIR
        text = text.replace(tmp, "$TMPDIR")
    text = text.replace(REPO + os.sep, "")
    return text.replace(home, "$HOME") if home and home != "/" else text


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv):
    if len(argv) < 3 or argv[1] != "--":
        print(__doc__, file=sys.stderr)
        return 2
    out = os.path.realpath(argv[0])
    if os.path.dirname(out) not in (STEP2, CLOSE) or os.path.lexists(out):
        print("record: refusing: %s is not a new file in docs/evidence/T-17/step2 or close" % argv[0], file=sys.stderr)
        return 2
    cmd = argv[2:]
    head = ["$ " + shown(" ".join(cmd))]
    for a in cmd:
        p = os.path.realpath(os.path.join(REPO, a)) if not os.path.isabs(a) else os.path.realpath(a)
        if p.startswith(REPO + os.sep) and os.path.isfile(p):
            with open(p, "rb") as f:
                head.append("%s sha256 %s" % (os.path.relpath(p, REPO), hashlib.sha256(f.read()).hexdigest()))
    head.append("start=%s" % now())
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=REPO,
                       timeout=5400)
    body = p.stdout.decode("utf-8", "replace")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(head) + "\n" + shown(body) + ("" if body.endswith("\n") or not body else "\n") +
                "rc=%d\nend=%s\n" % (p.returncode, now()))
    return p.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

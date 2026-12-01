#!/usr/bin/env python3
"""throwaway, not product code (S-02 close, NEXT 57 step 3; card A4 and A5, plan.md section 6).

The builder's commits of S-02: every commit from the plan's (4c63248) to HEAD whose subject starts "S-02 " and is not
a ruling commit (a subject starting "S-02 R<n>:" or "R<n>:"; the owner commits the lead's rulings). For each:
 A5: `git show --name-only` lists only paths under docs/evidence/S-02/ and locks/card;
 A4: the commit holds at least one suite record pair made before it: a docs/evidence/S-02/suite-*-host.txt whose blob
     at that commit ends with the line `host-test exit=0` and whose every `host-test` result line says PASS, and a
     suite-*-hero.txt the same with `hero-test` (the suite ran on the commit's tree before the commit; the records of
     runs that faulted, R305, are listed as data beside them).
Also prints, as data, every commit in the range that it does not count (the rulings, and other cards' commits).
Prints one line per check and a4a5_close=PASS or a4a5_close=FAIL last. The close commit itself is not in HEAD yet:
its A4 is its own suite record and its A5 the `git status --short` printed before it (report.md).
Read only; no QEMU, no network, no AI; stdlib only; git by its absolute path with an environment built for it.
--seed (a try of the checks, never a record) also counts T-01g's fix 12cead3, which changed the Makefile and host/
files and holds no suite record: its a5 and a4 checks should both fail, and only they.
Usage (repository root): python3 -I -B docs/evidence/S-02/a4a5_close.py [--seed]
"""

import hashlib
import os
import re
import subprocess
import sys

START = "4c63248"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
results = []


def git(*args):
    p = subprocess.run(["/usr/bin/git"] + list(args), stdin=subprocess.DEVNULL, capture_output=True, env=ENV,
                       timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def check(name, ok, detail):
    results.append(ok)
    print("%s=%s %s" % (name, "PASS" if ok else "FAIL", detail))


def clean(text, tool):
    """The record's last line is `<tool> exit=0`, it has the main `<tool>: PASS (` line, and every result line
    (`<tool>: PASS|FAIL ...` or `<tool> (<folder>): PASS|FAIL ...`) says PASS; info lines (`hero-test: nodejs ...`)
    are not result lines."""
    lines = text.rstrip("\n").split("\n")
    res = [l for l in lines if re.match(r"^%s(?: \([^)]*\))?: (PASS|FAIL|ERROR|INCONCLUSIVE)\b" % tool, l)]
    main_line = [l for l in res if l.startswith("%s: PASS (" % tool)]
    return (bool(lines) and lines[-1] == "%s exit=0" % tool and len(main_line) == 1
            and all(re.match(r"^%s(?: \([^)]*\))?: PASS \(" % tool, l) for l in res)), (lines[-1] if lines else "")


def main(argv):
    me = open(os.path.realpath(__file__), "rb").read()
    print("a4a5_close: script sha256=%s" % hashlib.sha256(me).hexdigest())
    if argv not in ([], ["--seed"]):
        print("a4a5_close: usage: a4a5_close.py [--seed]")
        return 2
    if argv:
        print("a4a5_close: SEED (a try of the checks, never a record): 12cead3 counted as a builder commit")
    rc, head = git("rev-parse", "HEAD")
    print("a4a5_close: HEAD %s; range %s~1..HEAD" % (head.strip(), START))
    rc, log = git("log", "--reverse", "--format=%H %s", "%s~1..HEAD" % START)
    builder, other = [], []
    for line in log.strip().split("\n"):
        h, s = line.split(" ", 1)
        if s.startswith("S-02 ") and not re.match(r"^(S-02 )?R[0-9]+:", s):
            builder.append((h, s))
        else:
            other.append((h, s))
    if argv:
        rc, seed = git("log", "-1", "--format=%H %s", "12cead3")
        h, s = seed.strip().split(" ", 1)
        builder.append((h, s))
        other = [(a, b) for a, b in other if a != h]
    print("a4a5_close: %d builder commit(s); %d other commit(s) in the range (data):" % (len(builder), len(other)))
    for h, s in other:
        print("  not counted: %s %s" % (h[:7], s[:100]))
    for h, s in builder:
        print("== %s %s" % (h[:7], s[:100]))
        rc, names = git("show", "--name-only", "--format=", h)
        paths = [p for p in names.split("\n") if p]
        outside = [p for p in paths if not p.startswith("docs/evidence/S-02/") and p != "locks/card"]
        check("a5.%s" % h[:7], rc == 0 and bool(paths) and not outside,
              "%d path(s); outside docs/evidence/S-02/ and locks/card: %s" % (len(paths), outside or "none"))
        ok = {"host-test": False, "hero-test": False}
        for p in paths:
            m = re.match(r"^docs/evidence/S-02/suite-.*-(host|hero)\.txt$", p)
            if not m:
                continue
            tool = m.group(1) + "-test"
            rc, text = git("show", "%s:%s" % (h, p))
            good, last = clean(text, tool) if rc == 0 else (False, "unreadable")
            ok[tool] = ok[tool] or good
            print("  %s: last line %r; every %s result line PASS and exit 0: %s" % (p, last, tool,
                                                                                    "yes" if good else "no"))
        check("a4.%s" % h[:7], ok["host-test"] and ok["hero-test"],
              "a clean host-test record: %s; a clean hero-test record: %s" % (
                  "yes" if ok["host-test"] else "no", "yes" if ok["hero-test"] else "no"))
    v = "PASS" if all(results) and builder else "FAIL"
    print("a4a5_close=%s (%d checks, %d builder commits)" % (v, len(results), len(builder)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

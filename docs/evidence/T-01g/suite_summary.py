#!/usr/bin/env python3
"""Copy a T-01g suite run's records (build/t01g/suite-<label>-{host,tools,hero,times}.txt) into docs/evidence/T-01g/
with the home folder written as ~ and the sandbox's TMPDIR (where the tests' scratch folders are) as <tmpdir> (both
read from the environment as data, never as program text), and write suite-<label>.txt: a header (given as argument 2, a
file), then each file's result lines, then the failing tests of the host record (failure blocks per test).

  python3 -I -B docs/evidence/T-01g/suite_summary.py LABEL HEADER_FILE
"""

import collections
import os
import re
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SRC = os.path.join(ROOT, "build", "t01g")
DST = os.path.join(ROOT, "docs", "evidence", "T-01g")
RESULT = re.compile(r"^(Ran \d+ tests? in .*|OK.*|FAILED.*|host-test.*: (PASS|FAIL).*|hero-test: (PASS|FAIL).*|"
                    r"host-test exit=\d+|hero-test exit=\d+|== .* exit=\d+)$")


def main(argv):
    label, header = argv
    home = os.environ["HOME"].rstrip("/")
    assert os.path.isabs(home) and len(home) > 1
    tmp = os.environ.get("TMPDIR", "").rstrip("/")
    out = [l.rstrip("\n") for l in open(header, encoding="utf-8")]
    for part in ("host", "tools", "hero", "times"):
        p = os.path.join(SRC, "suite-%s-%s.txt" % (label, part))
        if not os.path.exists(p):
            continue
        text = open(p, encoding="utf-8", errors="surrogateescape").read()
        n = text.count(home)
        text = text.replace(home, "~")
        m = text.count(tmp) if tmp and os.path.isabs(tmp) and len(tmp) > 1 else 0
        text = text.replace(tmp, "<tmpdir>") if m else text
        name = "suite-%s-%s.txt" % (label, part)
        with open(os.path.join(DST, name), "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
        out.append("# %s: copied with the home folder written as ~ (%d time(s)) and TMPDIR as <tmpdir> (%d time(s))"
                   % (name, n, m))
        out += ["%s:%s" % (name, l) for l in text.split("\n") if RESULT.match(l)]
    host = open(os.path.join(DST, "suite-%s-host.txt" % label), encoding="utf-8", errors="replace").read()
    fails = collections.Counter(re.findall(r"(?m)^(FAIL|ERROR): (test_\w+) ", host))
    out.append("# the failing tests of suite-%s-host.txt (failure blocks per test): %d test(s), %d block(s)"
               % (label, len(fails), sum(fails.values())))
    out += ["%7d %s: %s" % (n, k, t) for (k, t), n in sorted(fails.items(), key=lambda x: x[0][1])]
    with open(os.path.join(DST, "suite-%s.txt" % label), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1:])

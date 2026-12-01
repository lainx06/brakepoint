#!/usr/bin/env python3
"""throwaway, not product code (SP-02 close; plan Q-P12 and SP-01's lesson: ruled words are copied from the committed
file and checked by script).

Reads docs/spec-v1.md's section "## Amendments from S-02 (SP-02)" (git's blob at --rev, default HEAD; --spec FILE for
the seed try only) and finds every double-quoted string in it (the section's text with its line breaks made spaces).
Each quote must be, word for word (runs of white space made one space), part of a source file's text at --rev:
- a quote right after "R324: " must be in docs/tasks/SP-02.md (R324's ruling);
- a quote right after "R323: " or "R300's words: " must be in docs/tasks/S-02.md;
- a quote after "R256's own clause (" must be in docs/spec-v1.md above the section (R256's Ruling line);
- any other quote must be in one of: docs/spec-v1.md above the section, docs/evidence/S-02/results.md,
  docs/tasks/S-02.md, docs/tasks/SP-02.md, docs/evidence/SP-02/e5d/readcheck.txt, or the commit message of 38e41ef.
Prints each quote with the source that holds it, then quote_check=PASS or quote_check=FAIL. --seed (a try, never a
record) changes one word of the first R324 quote in a planted copy and must give FAIL for that quote only.
Read only; stdlib only; git by its absolute path, read commands only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/SP-02/quote_check.py [--rev REV] [--seed]
"""

import argparse
import hashlib
import re
import subprocess
import sys

GIT = "/usr/bin/git"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}
SECTION = "## Amendments from S-02 (SP-02)"
NAMED = [("R324: ", ["docs/tasks/SP-02.md"]), ("R323: ", ["docs/tasks/S-02.md"]),
         ("R300's words: ", ["docs/tasks/S-02.md"]), ("R256's own clause (", ["spec above"])]
OTHERS = ["spec above", "docs/evidence/S-02/results.md", "docs/tasks/S-02.md", "docs/tasks/SP-02.md",
          "docs/evidence/SP-02/e5d/readcheck.txt", "commit 38e41ef"]


def git(*args):
    p = subprocess.run([GIT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def flat(s):
    return re.sub(r"\s+", " ", s)


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--spec")
    ap.add_argument("--seed", action="store_true")
    a = ap.parse_args(argv)
    mark = " (TRY: not a record)" if (a.seed or a.spec) else ""
    me = open(__file__, "rb").read()
    rc, rev = git("rev-parse", "--verify", a.rev + "^{commit}")
    if rc != 0:
        print("quote_check=FAIL (no commit %s)%s" % (a.rev, mark))
        return 2
    rev = rev.strip()
    if a.spec:
        spec = open(a.spec, encoding="utf-8").read()
    else:
        rc, spec = git("cat-file", "blob", "%s:docs/spec-v1.md" % rev)
    print("quote_check: script sha256=%s; rev=%s; spec %s sha256=%s%s" % (
        hashlib.sha256(me).hexdigest(), rev, a.spec or "docs/spec-v1.md at rev",
        hashlib.sha256(spec.encode("utf-8")).hexdigest(), mark))
    lines = spec.split("\n")
    at = [i for i, l in enumerate(lines) if l.startswith(SECTION)]
    if len(at) != 1:
        print("quote_check=FAIL (%d section headings)%s" % (len(at), mark))
        return 1
    end = next((i for i in range(at[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    above = flat("\n".join(lines[:at[0]]))
    text = flat("\n".join(lines[at[0]:end]))
    if a.seed:
        m = re.search(r'R324: "([^"]+)"', text)
        q = m.group(1)
        w = q.split(" ")
        i = next(j for j, x in enumerate(w) if x.isalpha() and len(x) > 3)
        w[i] = w[i] + "s"
        text = text.replace(q, " ".join(w), 1)
        print("quote_check: seed: the first R324 quote's word %r made %r" % (q.split(" ")[i], w[i]))
    src = {"spec above": above}
    for p in OTHERS[1:-1]:
        rc, body = git("cat-file", "blob", "%s:%s" % (rev, p))
        src[p] = flat(body) if rc == 0 else ""
    rc, body = git("log", "-1", "--format=%B", "38e41ef")
    src["commit 38e41ef"] = flat(body) if rc == 0 else ""
    bad, n = 0, 0
    for m in re.finditer(r'"([^"]+)"', text):
        n += 1
        q = m.group(1)
        before = text[max(0, m.start() - 30):m.start()]
        where = OTHERS
        for lead, files in NAMED:
            if before.endswith(lead):
                where = files
        hits = [w for w in where if q in src[w]]
        ok = bool(hits)
        bad += 0 if ok else 1
        print("quote_check.%02d=%s %r: %s" % (n, "PASS" if ok else "FAIL", q[:90] + ("..." if len(q) > 90 else ""),
                                              ("in " + ", ".join(hits)) if hits else "in none of " + ", ".join(where)))
    v = "PASS" if bad == 0 and n > 0 else "FAIL"
    print("quote_check=%s (%d quotes, %d not found)%s" % (v, n, bad, mark))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

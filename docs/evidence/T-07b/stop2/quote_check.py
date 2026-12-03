#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 2; NEXT 77 step 3: "the quote check over the section's double-quoted strings
(each word for word in the file it quotes), with one seed"; SP-02's docs/evidence/SP-02/quote_check.py, its form).

Reads docs/spec-v1.md's section "## Amendments from E3 (T-07b), 2026-12-02" (git's blob at --rev, default HEAD; --spec
FILE reads the spec from FILE instead: the record made before the commit, on the working tree's file, with its SHA-256
printed beside the blob's at --rev) and finds every double-quoted string in it (the section's text with its line
breaks made spaces). Each quote must be, word for word (runs of white space made one space), part of its source's text
at --rev:
- a quote right after a ruling's name and a colon ("R<n>: ", "R<n> item <k>: ", "R<n> Q-L<k>: ",
  "R<n> Q-L<k> (<letter>): ", "R<n>'s <words>: ", or any of these followed by ", word for word: ") must be in the file
  that holds that ruling: R255 and R256 in docs/spec-v1.md above the section, R326 in docs/tasks/T-07.md, R327-R344 in
  docs/tasks/T-07b.md; any other ruling number has no source here, so its quote FAILs;
- a quote right after "read-stop S<n>: " must be in docs/evidence/T-07b/read-stop.md;
- any other quote must be in one of: docs/spec-v1.md above the section, docs/tasks/T-07b.md,
  docs/evidence/T-07b/read-stop.md, docs/evidence/T-07b/e3/e3.md.
Prints each quote with the source that holds it, then quote_check=PASS or quote_check=FAIL. --seed (a try, never a
record) changes one word of the first quote after "R342's sentence: " in a planted copy and must give FAIL for that
quote only. Read only; stdlib only; git by its absolute path, read commands only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/T-07b/stop2/quote_check.py [--rev REV] [--spec FILE] [--seed]
"""

import argparse
import hashlib
import re
import subprocess
import sys

GIT = "/usr/bin/git"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}
SECTION = "## Amendments from E3 (T-07b), 2026-12-02"
LEAD_RE = re.compile(r"(?:^|[ (])R(\d{3})(?: item \d+| Q-L\d+(?: \([a-z]\))?|'s [a-z]+(?: [a-z]+)?)?"
                     r"(?:, word for word)?: $")
STOP_RE = re.compile(r"(?:^|[ (])read-stop S\d+: $")
RULING_FILE = {255: "spec above", 256: "spec above", 326: "docs/tasks/T-07.md"}
RULING_FILE.update({n: "docs/tasks/T-07b.md" for n in range(327, 345)})
FILES = ["docs/tasks/T-07.md", "docs/tasks/T-07b.md", "docs/evidence/T-07b/read-stop.md", "docs/evidence/T-07b/e3/e3.md"]
OTHERS = ["spec above", "docs/tasks/T-07b.md", "docs/evidence/T-07b/read-stop.md", "docs/evidence/T-07b/e3/e3.md"]
SEED_LEAD = "R342's sentence: "


def git(*args):
    p = subprocess.run([GIT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=120)
    return p.returncode, p.stdout


def flat(s):
    return re.sub(r"\s+", " ", s)


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--spec")
    ap.add_argument("--seed", action="store_true")
    a = ap.parse_args(argv)
    mark = " (TRY: not a record)" if a.seed else ""
    me = open(__file__, "rb").read()
    rc, rev = git("rev-parse", "--verify", a.rev + "^{commit}")
    if rc != 0:
        print("quote_check=FAIL (no commit %s)%s" % (a.rev, mark))
        return 2
    rev = rev.decode().strip()
    rc, at_rev = git("cat-file", "blob", "%s:docs/spec-v1.md" % rev)
    at_rev = at_rev if rc == 0 else None
    if a.spec:
        spec_b = open(a.spec, "rb").read()
        same = "absent" if at_rev is None else "same" if at_rev == spec_b else "differs"
        where = "%s (read from the file)" % a.spec
    else:
        spec_b, same, where = at_rev or b"", "same", "docs/spec-v1.md at rev"
    print("quote_check: script sha256=%s; rev=%s; spec %s sha256=%s bytes=%d spec_at_rev=%s%s" % (
        hashlib.sha256(me).hexdigest(), rev, where, hashlib.sha256(spec_b).hexdigest(), len(spec_b), same, mark))
    spec = spec_b.decode("utf-8")
    lines = spec.split("\n")
    at = [i for i, l in enumerate(lines) if l.startswith(SECTION)]
    if len(at) != 1:
        print("quote_check=FAIL (%d section headings)%s" % (len(at), mark))
        return 1
    end = next((i for i in range(at[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    text = flat("\n".join(lines[at[0]:end]))
    if a.seed:
        m = re.search(re.escape(SEED_LEAD) + r'"([^"]+)"', text)
        q = m.group(1)
        w = q.split(" ")
        i = next(j for j, x in enumerate(w) if x.isalpha() and len(x) > 3)
        w[i] = w[i] + "s"
        text = text.replace(q, " ".join(w), 1)
        print("quote_check: seed: the first quote after %r: its word %r made %r" % (SEED_LEAD, q.split(" ")[i], w[i]))
    src = {"spec above": flat("\n".join(lines[:at[0]]))}
    for p in FILES:
        rc, body = git("cat-file", "blob", "%s:%s" % (rev, p))
        src[p] = flat(body.decode("utf-8", "replace")) if rc == 0 else ""
        print("quote_check: source %s at rev sha256=%s" % (p, hashlib.sha256(body).hexdigest() if rc == 0 else
                                                           "ABSENT"))
    if text.count('"') % 2:
        print("quote_check=FAIL (an odd number of double quotation marks: %d)%s" % (text.count('"'), mark))
        return 1
    bad, n = 0, 0
    for m in re.finditer(r'"([^"]+)"', text):
        n += 1
        q = m.group(1)
        before = text[max(0, m.start() - 60):m.start()]
        lead = LEAD_RE.search(before)
        if lead:
            f = RULING_FILE.get(int(lead.group(1)))
            where = [f] if f else []
            how = "after R%s" % lead.group(1)
        elif STOP_RE.search(before):
            where, how = ["docs/evidence/T-07b/read-stop.md"], "after read-stop S<n>"
        else:
            where, how = OTHERS, "unattributed"
        hits = [w for w in where if q in src[w]]
        ok = bool(hits)
        bad += 0 if ok else 1
        print("quote_check.%02d=%s %r (%s): %s" % (
            n, "PASS" if ok else "FAIL", q[:90] + ("..." if len(q) > 90 else ""), how,
            ("in " + ", ".join(hits)) if hits else ("in none of " + ", ".join(where) if where else "no source")))
    v = "PASS" if bad == 0 and n > 0 else "FAIL"
    print("quote_check=%s (%d quotes, %d not found)%s" % (v, n, bad, mark))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

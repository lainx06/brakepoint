#!/usr/bin/env python3
"""throwaway, not product code (SP-02 acceptance A3; docs/evidence/SP-02/plan.md section 6, accepted by NEXT 59).

A3: "`git show --name-only` of each builder commit lists only `docs/spec-v1.md` and `docs/evidence/SP-02/`."

The builder's commits of SP-02, told as S-02's docs/evidence/S-02/a4a5_close.py told S-02's: every commit after the
card's (539e8d3, the owner's R323 commit that holds docs/tasks/SP-02.md) up to --rev (default HEAD) whose subject
starts "SP-02 " and is not a ruling commit (a subject starting "SP-02 R<n>:" or "R<n>:"; the owner commits the lead's
rulings). For each: `git show --name-only --format=` lists only docs/spec-v1.md and paths under docs/evidence/SP-02/
(one check per commit). As data, no check: every commit in the range it does not count, and each counted commit's
suite record (A4: the docs/evidence/SP-02/suite-*-host.txt and -hero.txt files it adds, with their last lines).
A commit not yet made is not in the range: the close's own list is the `git status` printed before it (report.md).
--seed (a try of the check, never a record) also counts the ruling commits as the builder's: R324's commit (5b31e28)
changed docs/tasks/SP-02.md, so its check must fail, and only it.
Prints one line per check and a3=PASS or a3=FAIL last. Read only; no QEMU, no network, no AI; stdlib only; git by its
absolute path, read commands only, with an environment built for it.
Usage (repository root): python3 -I -B docs/evidence/SP-02/a3_check.py [--rev REV] [--seed]
"""

import argparse
import hashlib
import re
import subprocess
import sys

START = "539e8d3"
GIT = "/usr/bin/git"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "HOME": "/nonexistent"}
RULING_RE = re.compile(r"^(SP-02 )?R\d+:")


def git(*args):
    p = subprocess.run([GIT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=ENV, timeout=120)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def allowed(path):
    return path == "docs/spec-v1.md" or path.startswith("docs/evidence/SP-02/")


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--seed", action="store_true")
    a = ap.parse_args(argv)
    mark = " (TRY: --seed counts the ruling commits, not a record)" if a.seed else ""
    me = open(__file__, "rb").read()
    rc, rev = git("rev-parse", "--verify", a.rev + "^{commit}")
    rc2, start = git("rev-parse", "--verify", START + "^{commit}")
    if rc != 0 or rc2 != 0:
        print("a3=FAIL (no commit %s or %s)%s" % (a.rev, START, mark))
        return 2
    rev, start = rev.strip(), start.strip()
    print("a3: script sha256=%s; range %s..%s%s" % (hashlib.sha256(me).hexdigest(), start[:7], rev[:7], mark))
    rc, log = git("log", "--reverse", "--format=%H %s", "%s..%s" % (start, rev))
    if rc != 0:
        print("a3=FAIL (git log failed)%s" % mark)
        return 2
    results = []
    for line in [l for l in log.split("\n") if l]:
        h, subj = line.split(" ", 1)
        builder = subj.startswith("SP-02 ") and not RULING_RE.match(subj)
        ruling = bool(RULING_RE.match(subj))
        if not builder and not (a.seed and ruling and subj.startswith("SP-02 ")):
            print("a3: data: not counted: %s %s" % (h[:7], subj[:100]))
            continue
        rc, names = git("show", "--name-only", "--format=", h)
        paths = [p for p in names.split("\n") if p]
        outside = [p for p in paths if not allowed(p)]
        ok = rc == 0 and bool(paths) and not outside
        results.append(ok)
        print("a3.%s=%s %s%s: %d paths, outside docs/spec-v1.md and docs/evidence/SP-02/ %d%s" % (
            h[:7], "PASS" if ok else "FAIL", subj[:80], " (a ruling commit, counted by --seed)" if ruling else "",
            len(paths), len(outside), (": " + " ".join(outside)) if outside else ""))
        suites = sorted(p for p in paths if re.match(r"^docs/evidence/SP-02/suite-[a-z0-9-]+-(host|hero)\.txt$", p))
        for p in suites:
            rc, body = git("cat-file", "blob", "%s:%s" % (h, p))
            last = body.rstrip("\n").split("\n")[-1] if rc == 0 and body else "(unreadable)"
            print("  data: A4: %s ends %r" % (p, last))
        if not suites:
            print("  data: A4: no suite record file in this commit")
    v = "PASS" if results and all(results) else "FAIL"
    print("a3=%s (%d builder commits)%s" % (v, len(results), mark))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

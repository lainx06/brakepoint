#!/usr/bin/env python3
"""T-04b (plan section 10, N3): the evidence check a6 before and after a change, on every committed run folder it
recognises (target-test, sim and lab runs, by a6's own RUN_RE) in every card's docs/evidence/<card>/runs at the OLD
commit. A stricter a6 that refuses a record the
old one accepted is a finding, never hidden. The form of docs/evidence/T-03c/a6_on_committed.py, with T-02 and T-03c
added (T-03c's runs are the ones that hold CLIENT lines, which R134 reads).

    python3 -I docs/evidence/T-04b/r134/a6_on_committed.py OLD NEW

Two fresh clones (OLD and NEW), GIT_* removed (R43); each clone's own host/a6_check.py runs on that clone's
docs/evidence/<card>/runs (the committed run folders are the same in both: checked). Prints both verdict lines per run
and a CHECK that every run the old a6 accepts, the new one accepts too. Exit 0 only if every CHECK passes.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))   # r134/ -> T-04b/ -> evidence/ -> docs/
CARDS = ()   # set in main(): the cards with a runs folder at OLD
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def verdicts(clone, env):
    """{card/run: (PASS|FAIL, label)} from the clone's own a6, run on each card's runs folder."""
    out = {}
    for card in CARDS:
        p = subprocess.run([sys.executable, "-I", os.path.join(clone, "host", "a6_check.py"),
                            os.path.join(clone, "docs", "evidence", card, "runs")], capture_output=True, text=True,
                           env=env, timeout=3000)
        for m in re.finditer(r"(?m)^A6 (PASS|FAIL) run=(\S+) \(([^)]*)\)", p.stdout):
            out["%s/%s" % (card, m.group(2))] = (m.group(1), m.group(3))
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    global CARDS
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    ls = subprocess.run(["git", "-C", REPO, "ls-tree", "-d", "--name-only", "%s:docs/evidence" % argv[1]],
                        capture_output=True, text=True, env=env, check=True).stdout.split()
    CARDS = tuple(c for c in sorted(ls) if subprocess.run(["git", "-C", REPO, "cat-file", "-e", "%s:docs/evidence/%s/runs"
                                                            % (argv[1], c)], env=env).returncode == 0)
    print("cards with a runs folder at %s: %s" % (argv[1], " ".join(CARDS)))
    check(len(CARDS) > 0, "at least one card's runs folder found")
    tmp = tempfile.mkdtemp()
    try:
        got = {}
        for c in (argv[1], argv[2]):
            clone = os.path.join(tmp, c)
            subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", REPO, clone], check=True, env=env)
            subprocess.run(["git", "-C", clone, "checkout", "--quiet", c], check=True, env=env)
            print("%s = %s" % (c, subprocess.run(["git", "-C", clone, "rev-parse", "HEAD"], capture_output=True,
                                                 text=True, env=env).stdout.strip()))
            got[c] = verdicts(clone, env)
        d = subprocess.run(["git", "-C", REPO, "diff", "--quiet", argv[1], argv[2], "--"] +
                           ["docs/evidence/%s/runs" % c for c in CARDS], env=env)
        check(d.returncode == 0, "the committed run folders are the same at %s and %s" % (argv[1], argv[2]))
        old, new = got[argv[1]], got[argv[2]]
        check(set(old) == set(new) and len(old) > 0, "both a6 versions checked the same %d runs" % len(old))
        for run in sorted(old):
            o, n = old[run], new.get(run, ("none", ""))
            print("%-45s old: A6 %s (%s)   new: A6 %s (%s)%s" % (run, o[0], o[1], n[0], n[1],
                                                                 "" if o[0] == n[0] else "   <- changed"))
        newly = [r for r in old if old[r][0] == "PASS" and new.get(r, ("FAIL",))[0] != "PASS"]
        check(not newly, "every run the old a6 accepts, the new a6 accepts too (newly refused: %s)" % (newly or "none"))
        accepted = sorted(r for r in new if new[r] == ("PASS", "acceptance"))
        print("accepted as acceptance runs by the new a6: %s" % ", ".join(accepted))
    finally:
        shutil.rmtree(tmp)
    print("a6 on the committed runs: %s" % ("every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

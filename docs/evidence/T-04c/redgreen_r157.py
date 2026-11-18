#!/usr/bin/env python3
"""T-04c R157 (plan.md section 12.1): the run report's own words, red then green, both from clean clones.

    redgreen_r157.py NEW_COMMIT [--old OLD_COMMIT]

Two clean clones under build/r157-redgreen/: old = OLD_COMMIT (default 5a6b3cb, stop 2, before R157) with only
NEW_COMMIT's tests/host/test_t04c_r157.py copied in; new = NEW_COMMIT. tests/host/test_t04c_r157.py runs in each
through unittest's own API (redgreen_r147.py's runner, every GIT_* variable removed). The reports it reads are made by
each clone's own generator and subjects.json. Expected: each `test_red_*` test FAILS (an assertion, not an error) on
old with `R157` in its failure text, and passes on new; the other tests pass on new; and in the new clone the
committed test file R157 changed (tests/host/test_t04c_report.py) passes. Exit 0 only if every CHECK passes; the
clones are removed at the end."""

import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import redgreen_r147 as rg  # noqa: E402  (its RUNNER, env(), sh())

REPO = rg.REPO
ROOT = os.path.join(REPO, "build", "r157-redgreen")
NEW_TESTS = ("tests/host/test_t04c_r157.py",)
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def fresh(path):
    path = os.path.abspath(path)
    assert path.startswith(ROOT + os.sep) and len(path) > len(ROOT) + 1, path
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def clone(name, commit):
    d = os.path.join(ROOT, name)
    fresh(d)
    rg.sh(["git", "clone", "--quiet", "--no-local", REPO, d])
    rg.sh(["git", "-C", d, "checkout", "--quiet", "--detach", commit])
    return d


def outcomes(d, pattern):
    runner = os.path.join(ROOT, "runner.py")
    with open(runner, "w", encoding="utf-8") as f:
        f.write(rg.RUNNER)
    p = subprocess.run([sys.executable, "-I", "-W", "ignore::ResourceWarning", runner, d, pattern], cwd=d,
                       capture_output=True, text=True, env=rg.env(), timeout=3600)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise SystemExit("the runner gave no result in %s:\n%s%s" % (d, p.stdout[-2000:], p.stderr[-2000:]))


def main(argv):
    args = list(argv[1:])
    old = "5a6b3cb"
    if "--old" in args:
        old = args[args.index("--old") + 1]
        args = [a for a in args if a not in ("--old", old)]
    if len(args) != 1:
        print(__doc__)
        return 2
    os.makedirs(ROOT, exist_ok=True)
    new_c = rg.sh(["git", "rev-parse", args[0] + "^{commit}"]).strip()
    old_c = rg.sh(["git", "rev-parse", old + "^{commit}"]).strip()
    print("red/green R157: old %s, new %s" % (old_c, new_c))
    do, dn = clone("old", old_c), clone("new", new_c)
    for rel in NEW_TESTS:
        data = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (new_c, rel)], capture_output=True, env=rg.env(),
                              check=True).stdout
        with open(os.path.join(do, rel), "wb") as f:
            f.write(data)
        print("copied into old: %s (%d bytes, from %s)" % (rel, len(data), new_c[:12]))
    so, sn = outcomes(do, "test_t04c_r157.py"), outcomes(dn, "test_t04c_r157.py")
    check(len(sn) > 0 and sorted(so) == sorted(sn), "the same %d tests on both sides" % len(sn))
    for tid in sorted(sn):
        name = tid.split(".")[-1]
        ko, text = so.get(tid, ["missing", ""])[:2]
        kn = sn[tid][0]
        print("%-90s old %-5s new %s" % (tid.split(".", 1)[1], ko, kn))
        if ko != "pass":
            why = [l for l in text.splitlines() if "R157" in l]
            print("    old failed with: %s" % (why[-1].strip()[-160:] if why else text.strip()[-160:]))
        if name.startswith("test_red_"):
            check(ko == "fail" and "R157" in text, "%s: red on old for its own reason (R157)" % name)
        check(kn == "pass", "%s: passes on new" % name)
    for t in ("test_t04c_report.py",):
        r = outcomes(dn, t)
        check(len(r) > 0 and all(v[0] == "pass" for v in r.values()), "%s (changed with its stated reason) passes on "
              "new: %d tests" % (t, len(r)))
    for d in (do, dn):
        fresh(d)
    fresh(os.path.join(ROOT, "runner.py"))
    print("red/green R157: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

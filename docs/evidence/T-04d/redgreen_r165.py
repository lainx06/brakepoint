#!/usr/bin/env python3
"""T-04d milestone 1 (card scope 1, A1; plan.md section 1.1): R165 red then green, both from clean clones.

    redgreen_r165.py NEW_COMMIT [--old OLD_COMMIT]

Two clean clones (`git clone --no-local`, tags included) at fixed paths under build/r165-redgreen/:
  old  OLD_COMMIT (default 88b5dc9, this card's start) with only NEW_COMMIT's tests/host/test_t04d_r165.py copied in;
  new  NEW_COMMIT.
In each, tests/host/test_t04d_r165.py runs through unittest's own API (no text parsing), with every GIT_* variable
removed and no bytecode written; each test's outcome and its failure text are recorded. Expected, each a CHECK line:
  - the same tests on both sides;
  - on old, every test whose name starts `test_red_` FAILS (an assertion, not an error) and its failure text holds
    "R165" (unittest puts a custom message after its diff): red for R165's own reason;
  - on old, every other A6NewestTag test (R165's own refusal reasons) FAILS as an assertion whose text holds "R165"
    and shows the old run gate refusing the record too, for another reason (`a6 gave ['...`, a non-empty list): refused
    on both, with R165's reason only on new;
  - on old, every remaining test passes (a guard);
  (run 1, redgreen-r165-run1.txt, required the text to start with "R165" and counted the second group as guards: two
  faults of this script, fixed here; run 1 is kept as its record)
  - on new, every test passes;
  - on new, the existing tests R165 touches pass: test_t04b_r141.py, test_t04c_r147.py, test_a6_matrix.py and
    test_matrix_target.py.
Exit 0 only if every CHECK passes. The clones are removed at the end (paths guarded)."""

import json
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "r165-redgreen")
NEW_TEST = "tests/host/test_t04d_r165.py"
TOUCHED = ("test_t04b_r141.py", "test_t04c_r147.py", "test_a6_matrix.py", "test_matrix_target.py")
RUNNER = r'''
import json, os, sys, unittest
clone, pattern = sys.argv[1], sys.argv[2]
host = os.path.join(clone, "tests", "host")
sys.path.insert(0, host)
os.chdir(clone)
suite = unittest.defaultTestLoader.discover(host, pattern=pattern, top_level_dir=host)
out = {}
class R(unittest.TestResult):
    def put(self, t, kind, err):
        tid = t.id()
        if tid in out and out[tid][0] != "pass":
            return
        out[tid] = (kind, "" if err is None else str(err[1])[:4000])
    def addSuccess(self, t):
        out.setdefault(t.id(), ("pass", ""))
    def addFailure(self, t, e):
        self.put(t, "fail", e)
    def addError(self, t, e):
        self.put(t, "error", e)
    def addSkip(self, t, r):
        out[t.id()] = ("skip", r)
    def addSubTest(self, t, sub, e):
        if e is not None:
            self.put(t, "fail" if issubclass(e[0], t.failureException) else "error", e)
suite.run(R())
print(json.dumps(out, sort_keys=True))
'''
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def sh(args, cwd=REPO, timeout=600):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env(), timeout=timeout)
    if p.returncode != 0:
        raise SystemExit("failed: %s\n%s%s" % (" ".join(args), p.stdout, p.stderr))
    return p.stdout


def fresh(path):
    """Remove a folder of ours under ROOT (never anything else)."""
    path = os.path.abspath(path)
    assert path.startswith(ROOT + os.sep) and len(path) > len(ROOT) + 1, path
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def clone(name, commit):
    d = os.path.join(ROOT, name)
    fresh(d)
    sh(["git", "clone", "--quiet", "--no-local", REPO, d])
    sh(["git", "-C", d, "checkout", "--quiet", "--detach", commit])
    return d


def outcomes(d, pattern):
    runner = os.path.join(ROOT, "runner.py")
    with open(runner, "w", encoding="utf-8") as f:
        f.write(RUNNER)
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", runner, d, pattern], cwd=d,
                       capture_output=True, text=True, env=env(), timeout=3600)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise SystemExit("the runner gave no result in %s:\n%s%s" % (d, p.stdout[-2000:], p.stderr[-2000:]))


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    old = "88b5dc9"
    if "--old" in argv:
        old = argv[argv.index("--old") + 1]
        args.remove(old)
    if len(args) != 1:
        print(__doc__)
        return 2
    os.makedirs(ROOT, exist_ok=True)
    new_c = sh(["git", "rev-parse", args[0] + "^{commit}"]).strip()
    old_c = sh(["git", "rev-parse", old + "^{commit}"]).strip()
    print("red/green R165: old %s, new %s" % (old_c, new_c))
    do, dn = clone("old", old_c), clone("new", new_c)
    data = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (new_c, NEW_TEST)], capture_output=True, env=env(),
                          check=True).stdout
    with open(os.path.join(do, NEW_TEST), "wb") as f:
        f.write(data)
    print("copied into old: %s (%d bytes, from %s)" % (NEW_TEST, len(data), new_c[:12]))
    so, sn = outcomes(do, "test_t04d_r165.py"), outcomes(dn, "test_t04d_r165.py")
    check(len(sn) > 0 and sorted(so) == sorted(sn), "the same %d tests on both sides" % len(sn))
    print("%-82s %-6s %-6s %s" % ("test", "old", "new", "red for its own reason"))
    reds = 0
    for tid in sorted(sn):
        name = tid.split(".")[-1]
        ko, text = so.get(tid, ["missing", ""])
        kn = sn[tid][0]
        if name.startswith("test_red_"):
            reds += 1
            own = ko == "fail" and "R165" in text
            print("%-82s %-6s %-6s %s" % (tid.split(".", 1)[1], ko, kn, "yes" if own else "NO: " + text[:200]))
            check(own, "%s: red on old for R165's own reason" % name)
        elif ".A6NewestTag." in tid:
            both = ko == "fail" and "R165" in text and "a6 gave ['" in text
            print("%-82s %-6s %-6s %s" % (tid.split(".", 1)[1], ko, kn, "refused on both" if both else
                                          "NO: " + text[:200]))
            check(both, "%s: on old the record is refused too, for another reason (R165's reason only on new)" % name)
        else:
            print("%-82s %-6s %-6s %s" % (tid.split(".", 1)[1], ko, kn, "(a guard: the same on both)"))
            check(ko == "pass", "%s: passes on old too (a guard)" % name)
        check(kn == "pass", "%s: passes on new" % name)
    print("red cases: %d; tests: %d" % (reds, len(sn)))
    for pattern in TOUCHED:
        r = outcomes(dn, pattern)
        bad_ones = sorted(t for t, v in r.items() if v[0] != "pass")
        check(len(r) > 0 and not bad_ones, "%s on new: all %d pass%s" % (pattern, len(r), (
            " (not: %s)" % ", ".join(bad_ones)) if bad_ones else ""))
    for d in (do, dn):
        fresh(d)
    fresh(os.path.join(ROOT, "runner.py"))
    print("red/green R165: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

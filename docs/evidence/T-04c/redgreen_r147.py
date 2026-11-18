#!/usr/bin/env python3
"""T-04c milestone 1 (card scope 1, A1; plan.md section 1.5): R147's fixes, the stricter S1-S6, R154 and R155 (b),
red then green, both from clean clones.

    redgreen_r147.py NEW_COMMIT [--old OLD_COMMIT] [--full]

Two clean clones (`git clone --no-local`, tags included) at fixed paths under build/r147-redgreen/:
  old  OLD_COMMIT (default 835ae8d, T-04b's close) with only the new test files of NEW_COMMIT copied in
       (tests/host/test_t04c_r147.py, tests/host/fd_limit_host.c);
  new  NEW_COMMIT.
In each, tests/host/test_t04c_r147.py runs through unittest's own API (no text parsing), every GIT_* variable
removed; each test's outcome and its failure text are recorded (a failing subTest counts for its test).
Expected, each a CHECK line:
  - on old, every test whose name starts `test_red_` FAILS (an assertion, not an error), and its failure text holds its
    finding's tag (`R147 F-n`, `S n`, `R154`, `R155b`): red for its own reason; every other test passes on old;
  - on new, every test passes;
  - NEW_COMMIT's tests/host/test_a6_matrix.py (whose made-up manifests R147 changed) run on old: only
    test_each_manifest_line fails (its two new F-8 cases), and all of it passes on new;
  - with --full: `make host-test` in the new clone prints `host-test: PASS`.
Exit 0 only if every CHECK passes. The clones are removed at the end (paths guarded)."""

import json
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "r147-redgreen")
NEW_TESTS = ("tests/host/test_t04c_r147.py", "tests/host/fd_limit_host.c")
# the tag each test's red text must hold: its class's, or S<n> for a test named *_s<n>_*
CLASS_TAG = {"A6SourceHash": "R147 F-1", "A6FreezeCommits": "R147 F-8", "FreezeHiddenChange": "R147 F-2",
             "TranscriptHiddenCall": "R147 F-3", "TranscriptEscalation": "R154", "HandbackAccountValue": "R147 F-5",
             "PreflightLinks": "R147 F-6", "PackageExtraFolder": "R147 F-7", "LabFdHighDescriptor": "R147 F-4",
             "A5Exemptions": "R155b"}
RUNNER = r'''
import json, os, sys, unittest
clone, pattern = sys.argv[1], sys.argv[2]
host = os.path.join(clone, "tests", "host")
sys.path.insert(0, host)
os.chdir(clone)
suite = unittest.defaultTestLoader.discover(host, pattern=pattern, top_level_dir=host)
out, subs = {}, {}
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
            subs.setdefault(t.id(), []).append(str(sub))
            self.put(t, "fail" if issubclass(e[0], t.failureException) else "error", e)
suite.run(R())
print(json.dumps({k: [v[0], v[1], subs.get(k, [])] for k, v in out.items()}, sort_keys=True))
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
    p = subprocess.run([sys.executable, "-I", "-W", "ignore::ResourceWarning", runner, d, pattern], cwd=d,
                       capture_output=True, text=True, env=env(), timeout=3600)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise SystemExit("the runner gave no result in %s:\n%s%s" % (d, p.stdout[-2000:], p.stderr[-2000:]))


def tag_of(tid):
    cls, name = tid.split(".")[-2:]
    for n in range(1, 7):
        if "_s%d_" % n in name:
            return "S%d" % n
    return CLASS_TAG[cls]


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    old = "835ae8d"
    if "--old" in argv:
        old = argv[argv.index("--old") + 1]
        args.remove(old)
    if len(args) != 1:
        print(__doc__)
        return 2
    new = args[0]
    os.makedirs(ROOT, exist_ok=True)
    new_c, old_c = sh(["git", "rev-parse", new + "^{commit}"]).strip(), sh(["git", "rev-parse", old + "^{commit}"]).strip()
    print("red/green R147: old %s, new %s" % (old_c, new_c))
    do, dn = clone("old", old_c), clone("new", new_c)
    for rel in NEW_TESTS + ("tests/host/test_a6_matrix.py",):
        data = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (new_c, rel)], capture_output=True, env=env(),
                              check=True).stdout
        if rel == "tests/host/test_a6_matrix.py":
            rel = "tests/host/test_a6_matrix_new.py"     # beside the old one, so the old one stays as it was
        with open(os.path.join(do, rel), "wb") as f:
            f.write(data)
        print("copied into old: %s (%d bytes, from %s)" % (rel, len(data), new_c[:12]))
    so, sn = outcomes(do, "test_t04c_r147.py"), outcomes(dn, "test_t04c_r147.py")
    check(len(so) > 0 and sorted(so) == sorted(sn), "the same %d tests on both sides" % len(sn))
    print("%-80s %-6s %-6s %s" % ("test", "old", "new", "red for its own reason"))
    reds = 0
    for tid in sorted(sn):
        name = tid.split(".")[-1]
        ko, text = so.get(tid, ["missing", "", []])[:2]
        kn = sn[tid][0]
        if name.startswith("test_red_"):
            reds += 1
            own = ko == "fail" and tag_of(tid) in text
            print("%-80s %-6s %-6s %s" % (tid.split(".", 1)[1], ko, kn, ("yes (%s)" % tag_of(tid)) if own else "NO"))
            check(own, "%s: red on old for its own reason (%s)" % (name, tag_of(tid)))
        else:
            print("%-80s %-6s %-6s %s" % (tid.split(".", 1)[1], ko, kn, "(not a red case)"))
            check(ko == "pass", "%s: passes on old (not a red case)" % name)
        check(kn == "pass", "%s: passes on new" % name)
    print("red cases: %d; tests: %d" % (reds, len(sn)))
    mo, mn = outcomes(do, "test_a6_matrix_new.py"), outcomes(dn, "test_a6_matrix.py")
    failed_old = sorted(t.split(".")[-1] for t, v in mo.items() if v[0] != "pass")
    each = [v for t, v in mo.items() if t.endswith(".test_each_manifest_line")]
    failed_subs = each[0][2] if each else []
    new_cases = ("'lab_freeze': '%s'})" % ("f" * 40), "'checker_v5': '%s'})" % ("e" * 40))
    for sub in failed_subs:
        print("new test_a6_matrix.py on old, failing subTest: %s" % sub[-120:])
    check(failed_old == ["test_each_manifest_line"] and len(failed_subs) == 2 and
          all(any(sub.endswith(c) for c in new_cases) for sub in failed_subs),
          "the new test_a6_matrix.py on old: only test_each_manifest_line fails, and in it exactly its two new R147 F-8 "
          "cases (a commit of the right shape with 0 changed files) (failed: %s; failing subTests: %d)" % (
              failed_old or "none", len(failed_subs)))
    check(len(mn) > 0 and all(v[0] == "pass" for v in mn.values()), "test_a6_matrix.py on new: all %d pass" % len(mn))
    if "--full" in argv:
        p = subprocess.run(["make", "host-test"], cwd=dn, capture_output=True, text=True, env=env(), timeout=3000)
        last = [l for l in (p.stdout + p.stderr).splitlines() if l.startswith("host-test")]
        for l in last:
            print("new clone: %s" % l)
        check(p.returncode == 0 and any(l.startswith("host-test: PASS") for l in last), "make host-test in the new "
              "clone passes")
    for d in (do, dn):
        fresh(d)
    fresh(os.path.join(ROOT, "runner.py"))
    print("red/green R147: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

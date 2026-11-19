#!/usr/bin/env python3
"""T-04d R206: the decoder's fix, red then green, both from clean clones.

    redgreen_r206.py NEW_COMMIT [--old OLD_COMMIT]

Two clean clones (`git clone --no-local`, tags included) at fixed paths under build/r206-redgreen/:
  old  OLD_COMMIT (default 2b8f614: the lead's R206 commit, the decoder of milestone 1) with NEW_COMMIT's
       tests/host/test_t04d_r206.py and tests/host/test_t04d_r166_decoder.py (whose real-form line writer the new test
       imports; that module's own tests are not run on old) and the trial's re-decoded timeline files copied in;
  new  NEW_COMMIT.
In each, tests/host/test_t04d_r206.py runs through unittest's own API, every GIT_* variable removed, no bytecode
written. Expected, each a CHECK line:
  - the same tests on both sides;
  - test_red_*: on old an assertion failure (not an error) whose text holds "R206": red for R206's own reason (the
    old decoder refuses every real line, or accepts a form R206 refuses);
  - test_refused_*: on old an assertion failure showing that the old decoder refused the edited line too, with its
    own message ("in no form this program reads"): refused on both, with R206's reason only on new;
  - test_new_*: on old an assertion failure (R204/R206 behaviour that needs the real lines read first);
  - every other test passes on old (a guard);
  - on new, every test passes, and so do the touched modules test_t04d_r166_decoder.py, test_t04d_r167.py and
    test_ktrace.py.
Exit 0 only if every CHECK passes. The clones are removed at the end (paths guarded)."""

import json
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "r206-redgreen")
COPY = ("tests/host/test_t04d_r206.py", "tests/host/test_t04d_r166_decoder.py")
TIMELINE = "docs/evidence/T-04d/trial/lab-20261119T153608Z/timeline"
TOUCHED = ("test_t04d_r166_decoder.py", "test_t04d_r167.py", "test_ktrace.py")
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
    old = "2b8f614"
    if "--old" in argv:
        old = argv[argv.index("--old") + 1]
        args.remove(old)
    if len(args) != 1:
        print(__doc__)
        return 2
    os.makedirs(ROOT, exist_ok=True)
    new_c = sh(["git", "rev-parse", args[0] + "^{commit}"]).strip()
    old_c = sh(["git", "rev-parse", old + "^{commit}"]).strip()
    print("red/green R206: old %s, new %s" % (old_c, new_c))
    do, dn = clone("old", old_c), clone("new", new_c)
    names = [n for n in sh(["git", "-C", REPO, "ls-tree", "--name-only", new_c, TIMELINE + "/"]).split("\n") if n]
    for rel in COPY + tuple(names):
        data = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (new_c, rel)], capture_output=True, env=env(),
                              check=True).stdout
        os.makedirs(os.path.dirname(os.path.join(do, rel)), exist_ok=True)
        with open(os.path.join(do, rel), "wb") as f:
            f.write(data)
        print("copied into old: %s (%d bytes, from %s)" % (rel, len(data), new_c[:12]))
    so, sn = outcomes(do, "test_t04d_r206.py"), outcomes(dn, "test_t04d_r206.py")
    check(len(sn) > 0 and sorted(so) == sorted(sn), "the same %d tests on both sides" % len(sn))
    print("%-86s %-6s %-6s %s" % ("test", "old", "new", "on old"))
    for tid in sorted(sn):
        name = tid.split(".")[-1]
        ko, text = so.get(tid, ["missing", ""])
        kn = sn[tid][0]
        if name.startswith("test_red_"):
            ok, what = ko == "fail" and "R206" in text, "red for R206's own reason"
        elif name.startswith("test_refused_"):
            ok, what = ko == "fail" and "in no form this program reads" in text, \
                "refused on old too (the old decoder's own message), R206's reason only on new"
        elif name.startswith("test_new_"):
            ok, what = ko == "fail" and ("R206" in text or "R204" in text), "fails on old (needs the real lines read)"
        else:
            ok, what = ko == "pass", "passes on old too (a guard)"
        print("%-86s %-6s %-6s %s" % (tid.split(".", 1)[1], ko, kn, "yes" if ok else "NO: " + text[:240]))
        check(ok, "%s: %s" % (name, what))
        check(kn == "pass", "%s: passes on new" % name)
    for pattern in TOUCHED:
        r = outcomes(dn, pattern)
        not_ok = sorted(t for t, v in r.items() if v[0] != "pass")
        check(len(r) > 0 and not not_ok, "%s on new: all %d pass%s" % (pattern, len(r), (
            " (not: %s)" % ", ".join(not_ok)) if not_ok else ""))
    for d in (do, dn):
        fresh(d)
    fresh(os.path.join(ROOT, "runner.py"))
    print("red/green R206: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

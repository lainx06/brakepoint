#!/usr/bin/env python3
"""T-04g A3 (plan.md 2.3, R272): Codex's three t04e-r1 mutations (R1, R3, R4), each run as `./verify.sh
--evidence-only` on the default run list (docs/verify-runs.txt), on a clean clone of each COMMIT.

    a3.py BASE FIX        e.g. a3.py 8b44c09 <the fix commit>

For each COMMIT: a fresh `git clone --no-local` of this repository under build/T-04g/a3/<commit>/, checked out
(detached) at COMMIT. For each mutation: the clone is checked clean (`git status --porcelain` empty), the mutation is
applied in place with the functions of tests/host/test_t04g_verify.py (this checkout's, so this record is made by the
tests' own code), verify.sh runs with a cleared environment (PATH=/usr/bin:/bin, HOME and TMPDIR under
build/T-04g/a3/; R3 with G4's hook first on PATH), then the clone is put back (`git checkout -- .`). It prints each
command, its exit and its whole output, with this checkout's path written <repo>, then one CHECK line per expectation:
- BASE: R1 exit 0 with 7 runs checked; R3 exit 0 (the placed clone used); R4 lines beginning with the inserted text
  (FAKE 1, the summary text 2: verify.sh's own and the forged one).
- FIX: R1 exit 2, the run list named; R3 exit 1, the placed folder named; R4 exit 1, no line beginning with the FAKE
  line and exactly one with the summary text (verify.sh's own: with the default list it is the text Codex inserted).
Exit 0 when every CHECK passes, 1 otherwise."""

import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = subprocess.run(["git", "-C", HERE, "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                      check=True).stdout.strip()
sys.path.insert(0, os.path.join(ROOT, "tests", "host"))
import test_t04g_verify as t  # noqa: E402

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
B = os.path.join(ROOT, "build", "T-04g", "a3")
FAKE, SUMMARY = [l for l in t.R4_TEXT.split("\n") if l]


def git(*args, cwd=None):
    return subprocess.run(["git"] + list(args), cwd=cwd, env=GIT_ENV, capture_output=True, text=True, check=True,
                          timeout=600).stdout


def fresh(p):
    assert p.startswith(B + os.sep)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)
    return p


def verify(clone, hook=None):
    home, tmp = fresh(os.path.join(B, "home")), fresh(os.path.join(B, "tmp"))
    path = (hook + ":" if hook else "") + "/usr/bin:/bin"
    p = subprocess.run(["bash", "./verify.sh", "--evidence-only"], cwd=clone, capture_output=True, timeout=1800,
                       env={"PATH": path, "HOME": home, "TMPDIR": tmp}, stdin=subprocess.DEVNULL)
    out = (p.stdout + p.stderr).decode("utf-8", "surrogateescape")
    left = os.listdir(tmp)
    return p.returncode, out, left


def starts(out, prefix):
    return sum(1 for l in out.split("\n") if l.startswith(prefix))


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    checks = []
    for role, commit in (("BASE", argv[1]), ("FIX", argv[2])):
        full = git("-C", ROOT, "rev-parse", "--verify", commit + "^{commit}").strip()
        top = fresh(os.path.join(B, full[:12]))
        clone = os.path.join(top, "repo")
        git("clone", "--quiet", "--no-local", "--", ROOT, clone)
        git("-C", clone, "-c", "advice.detachedHead=false", "checkout", "--quiet", full)
        print("== %s %s: a clean clone at build/T-04g/a3/%s/repo" % (role, full, full[:12]))
        for key in ("R1", "R3", "R4"):
            st = git("-C", clone, "status", "--porcelain")
            assert st == "", "the clone is not clean before %s: %s" % (key, st)
            hook = None
            if key == "R1":
                what = "R1 Codex: the run list's final newline removed, ai-patch-3's report altered"
                t.mutate_r1_codex(clone)
            elif key == "R3":
                what = "R3 Codex: subjects.json and ai-patch-3's report changed, a prepared clone placed by a hook"
                prep = os.path.join(fresh(os.path.join(B, "prep")), "repo")
                t.r3_codex_setup(clone, prep)
                hook = t.place_hook(fresh(os.path.join(B, "hook")), prep)
            else:
                what = "R4 Codex: newlines in logblock's report.json run.folder"
                t.mutate_r4_codex(clone)
            rc, out, left = verify(clone, hook)
            print("-- %s %s: %s" % (role, key, what))
            print("$ %sbash ./verify.sh --evidence-only   (in the clone; HOME, TMPDIR under build/T-04g/a3/)"
                  % ("PATH=<hook>:/usr/bin:/bin " if hook else "PATH=/usr/bin:/bin "))
            print(out.replace(ROOT, "<repo>").rstrip("\n"))
            print("-- exit %d; TMPDIR entries left %d%s" % (rc, len(left), "; hook fired" if hook and t.fired(hook)
                                                             else ""))
            ran = [l for l in out.split("\n") if l.startswith("verify.sh, evidence-only: ")]
            if role == "BASE":
                exp = {"R1": [("exit 0", rc == 0), ("7 runs checked", any(" 7 committed run(s)" in l for l in ran))],
                       "R3": [("exit 0", rc == 0), ("the hook placed the clone", bool(hook and t.fired(hook)))],
                       "R4": [("lines beginning with the FAKE line: 1", starts(out, FAKE) == 1),
                              ("lines beginning with the summary text: 2", starts(out, SUMMARY) == 2)]}[key]
            else:
                exp = {"R1": [("exit 2", rc == 2), ("the run list named", "verify.sh: bad run list "
                                                    "docs/verify-runs.txt: its last byte is not a newline" in out),
                              ("no run checked", not ran)],
                       "R3": [("exit 1", rc == 1), ("the hook placed the clone", bool(hook and t.fired(hook))),
                              ("the placed folder named", "was there before this check made it" in out)],
                       "R4": [("exit 1", rc == 1), ("lines beginning with the FAKE line: 0", starts(out, FAKE) == 0),
                              ("lines beginning with the summary text: 1", starts(out, SUMMARY) == 1),
                              ("no control character but the line feed", t.CONTROL.search(out) is None)]}[key]
            exp.append(("TMPDIR empty", left == []))
            for label, ok in exp:
                checks.append(ok)
                print("CHECK %s %s %s: %s" % ("PASS" if ok else "FAIL", role, key, label))
            git("-C", clone, "checkout", "--quiet", "--", ".")
        shutil.rmtree(top)
    print("A3: %d of %d CHECK lines PASS" % (sum(checks), len(checks)))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

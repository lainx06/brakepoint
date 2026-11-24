#!/usr/bin/env python3
"""T-04e A3 (plan.md 3.3, R263): the card's mutations of scope item 4 (T1 Codex's report.json mutation, T2 Codex's
report.md FAIL-to-PASS edit, T3 one changed scope sentence), each on a clean clone, with verify.sh's whole output.

    a3.py COMMIT...        e.g. a3.py 0b35958 <fix commit>

For each COMMIT: a fresh `git clone --no-local` of this repository under build/T-04e/a3/, checked out (detached) at
COMMIT. For each mutation: the clone is checked clean (`git status --porcelain` empty), the mutation is applied in
place (the functions of tests/host/test_t04e_verify_reports.py, this checkout's, so this record is made by the tests'
own code), `./verify.sh --evidence-only --runs <list>` runs with a cleared environment (PATH=/usr/bin:/bin, HOME and
TMPDIR in build/T-04e/a3/), the list holding the run's line from the clone's own docs/verify-runs.txt; then the file
is put back (`git checkout -- <path>`). It prints each command, its exit and its whole output, with this checkout's
path written <repo>. Exit 0 when every run on the last COMMIT exits 1 and every run on any earlier one exits 0 (the
red-then-green this record is for), 1 otherwise."""

import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = subprocess.run(["git", "-C", HERE, "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                      check=True).stdout.strip()
sys.path.insert(0, os.path.join(ROOT, "tests", "host"))
import test_t04e_verify_reports as t  # noqa: E402

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
B = os.path.join(ROOT, "build", "T-04e", "a3")
MUTATIONS = (("T1 Codex's report.json mutation (M5 K1, K2, run_scope)", t.mutate_codex_json, "report.json"),
             ("T2 Codex's report.md FAIL-to-PASS edit", t.mutate_md_fail_to_pass, "report.md"),
             ("T3 one changed scope sentence (M5's run_scope)", t.mutate_scope, "report.json"))


def git(*args, cwd=None):
    return subprocess.run(["git"] + list(args), cwd=cwd, env=GIT_ENV, capture_output=True, text=True, check=True,
                          timeout=600).stdout


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    commits = [git("-C", ROOT, "rev-parse", "--verify", c + "^{commit}").strip() for c in argv[1:]]
    ok = True
    for ci, c in enumerate(commits):
        if os.path.isdir(B):
            shutil.rmtree(B)
        os.makedirs(os.path.join(B, "home"))
        os.makedirs(os.path.join(B, "tmp"))
        repo = os.path.join(B, "repo")
        git("clone", "--quiet", "--no-local", "--", ROOT, repo)
        git("-C", repo, "-c", "advice.detachedHead=false", "checkout", "--quiet", c)
        line = t.listed_line(repo, t.ID)
        lst = os.path.join(B, "runs.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.write("# a3: one run\n" + line + "\n")
        want = 1 if ci == len(commits) - 1 else 0
        print("=" * 100)
        print("commit %s (%s): clean clone; the run list's line, from the clone's docs/verify-runs.txt:\n  %s"
              % (c, "the fix: each mutation must give exit 1" if want else "before the fix: exit 0 is the A01 hole",
                 line))
        for title, fn, fname in MUTATIONS:
            st = git("-C", repo, "status", "--porcelain")
            if st.strip():
                print("a3: the clone is not clean before %s:\n%s" % (title, st))
                return 1
            fn(repo)
            changed = git("-C", repo, "status", "--porcelain").strip()
            print("-" * 100)
            print("%s: changed in the clone: %s" % (title, changed))
            cmd = ["bash", "./verify.sh", "--evidence-only", "--runs", lst]
            p = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=1800,
                               env={"PATH": "/usr/bin:/bin", "HOME": os.path.join(B, "home"),
                                    "TMPDIR": os.path.join(B, "tmp")})
            print("$ (in the clone) env -i PATH=/usr/bin:/bin HOME=<a3>/home TMPDIR=<a3>/tmp bash ./verify.sh "
                  "--evidence-only --runs <a3>/runs.txt")
            print((p.stdout + p.stderr).replace(ROOT, "<repo>").rstrip())
            left = os.listdir(os.path.join(B, "tmp"))
            print("verify.sh exit %d (want %d); TMPDIR files left: %d" % (p.returncode, want, len(left)))
            ok = ok and p.returncode == want and not left
            git("-C", repo, "checkout", "--quiet", "--", os.path.join(t.RDIR, fname))
        shutil.rmtree(B)
    print("=" * 100)
    print("a3: %s" % ("every run gave the exit it should" if ok else "a run did not give the exit it should"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

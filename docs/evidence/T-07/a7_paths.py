"""T-07 acceptance A7 (and A3's added-lines check): every builder commit's paths against R326 and the card's "Don't".
Throwaway, not product code; run with `python3 -I -B` from the repository root.

  a7_paths.py [--repo DIR] [--base COMMIT]      default: this repository, base 143d156 (the owner's commit of the card)
  a7_paths.py --staged                          the paths staged for the next commit (git diff --cached), checked alike
  a7_paths.py --seeds                           the seeds: a scratch repository under build/t07/a7-seeds (refused if it
                                                exists) with one planted commit per refused kind; each must be refused

It lists the commits from BASE (exclusive) to HEAD, reading git's own objects (`git rev-list`, `git diff-tree`), never the
working tree. A commit whose subject starts with "lead:" or "owner:" is the owner's and is listed apart; every other
commit is the builder's, and each path it adds, changes or deletes must not be one of:
  checker/ (thresholds included), docs/checker-rules.md, host/evidence.py, host/a6_check.py (the CHECKER_PATHS),
  host/freeze_check.py, tests/baseline/, target/tests/fixtures/, a committed run (docs/evidence/*/runs/), another card's
  evidence (docs/evidence/<X>/ with X not T-07), docs/CONTEXT.md, docs/WORKFLOW.md, docs/spec-v1.md, CLAUDE.md, .claude/.
A3: `git diff --numstat BASE HEAD -- docs/device-contract.md` must show added lines and 0 removed.
The last line is `a7=PASS (<n> builder commits, <m> paths)` or `a7=FAIL`, then `a3=PASS|FAIL`.
"""

import argparse
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
REFUSED = [(re.compile(r"^checker/"), "checker/ (CHECKER_PATHS)"),
           (re.compile(r"^docs/checker-rules\.md$"), "docs/checker-rules.md (CHECKER_PATHS)"),
           (re.compile(r"^host/evidence\.py$"), "host/evidence.py (CHECKER_PATHS)"),
           (re.compile(r"^host/a6_check\.py$"), "host/a6_check.py (CHECKER_PATHS)"),
           (re.compile(r"^host/freeze_check\.py$"), "host/freeze_check.py"),
           (re.compile(r"^tests/baseline/"), "tests/baseline/"),
           (re.compile(r"^target/tests/fixtures/"), "a scenario fixture"),
           (re.compile(r"^docs/evidence/[^/]+/runs/"), "a committed run"),
           (re.compile(r"^docs/evidence/(?!T-07/)[^/]+/"), "another card's evidence"),
           (re.compile(r"^docs/CONTEXT\.md$"), "docs/CONTEXT.md"),
           (re.compile(r"^docs/WORKFLOW\.md$"), "docs/WORKFLOW.md"),
           (re.compile(r"^docs/spec-v1\.md$"), "docs/spec-v1.md"),
           (re.compile(r"^CLAUDE\.md$"), "CLAUDE.md"),
           (re.compile(r"^\.claude/"), ".claude/")]


def git(repo, *args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    return subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True, check=True, timeout=60,
                          env=env).stdout


def refused(path):
    return [why for rx, why in REFUSED if rx.search(path)]


def check(repo, base):
    commits = git(repo, "rev-list", "--reverse", "%s..HEAD" % base).split()
    n_b, n_p, bad = 0, 0, []
    for c in commits:
        subj = git(repo, "log", "-1", "--format=%s", c).strip()
        paths = [p for p in git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", c).splitlines() if p]
        if subj.startswith(("lead:", "owner:")):
            print("owner %s %s (%d paths, not checked)" % (c[:7], subj[:60], len(paths)))
            continue
        n_b += 1
        n_p += len(paths)
        hits = [(p, refused(p)) for p in paths if refused(p)]
        print("builder %s %s: %d paths, %d refused" % (c[:7], subj[:60], len(paths), len(hits)))
        for p, why in hits:
            print("  REFUSED %s (%s)" % (p, "; ".join(why)))
            bad.append((c, p))
    print("a7=%s (%d builder commits, %d paths)" % ("PASS" if not bad else "FAIL", n_b, n_p))
    ns = git(repo, "diff", "--numstat", base, "HEAD", "--", "docs/device-contract.md").split()
    a3 = len(ns) == 3 and ns[1] == "0" and int(ns[0]) > 0
    print("a3=%s (docs/device-contract.md since %s: %s added, %s removed)" % (
        "PASS" if a3 else "FAIL", base[:7], ns[0] if ns else "0", ns[1] if len(ns) > 1 else "0"))
    return 0 if not bad and a3 else 1


def staged(repo):
    paths = [p for p in git(repo, "diff", "--cached", "--name-only").splitlines() if p]
    hits = [(p, refused(p)) for p in paths if refused(p)]
    for p, why in hits:
        print("  REFUSED %s (%s)" % (p, "; ".join(why)))
    print("a7_staged=%s (%d staged paths)" % ("PASS" if not hits and paths else "FAIL", len(paths)))
    return 0 if not hits and paths else 1


def seeds():
    d = os.path.join(REPO, "build", "t07", "a7-seeds")
    if os.path.exists(d):
        sys.exit("a7_paths: %s exists" % d)
    os.makedirs(d)
    git(d, "init", "-q")
    git(d, "config", "user.email", "seed@example.invalid")
    git(d, "config", "user.name", "seed")
    os.makedirs(os.path.join(d, "docs"))
    with open(os.path.join(d, "docs", "device-contract.md"), "w") as f:
        f.write("v4 line\n")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "owner: base")
    base = git(d, "rev-parse", "HEAD").strip()
    planted = ["checker/rules.py", "checker/thresholds.json", "docs/checker-rules.md", "host/evidence.py",
               "host/a6_check.py", "host/freeze_check.py", "tests/baseline/verdicts.json",
               "target/tests/fixtures/f0.scn", "docs/evidence/T-07/runs/x/serial.log", "docs/evidence/S-02/note.md",
               "docs/CONTEXT.md", "docs/WORKFLOW.md", "docs/spec-v1.md", "CLAUDE.md", ".claude/settings.json"]
    ok = True
    for i, p in enumerate(planted):
        full = os.path.join(d, p)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write("seed %d\n" % i)
        git(d, "add", "--", p)
        git(d, "commit", "-q", "-m", "T-07 seed %d" % i)
        out = subprocess.run([sys.executable, "-I", "-B", os.path.realpath(__file__), "--repo", d, "--base", base],
                             capture_output=True, text=True, timeout=120)
        got = "REFUSED %s" % p in out.stdout and "a7=FAIL" in out.stdout
        ok = ok and got
        print("seed %s: %s" % (p, "refused" if got else "NOT REFUSED"))
        git(d, "reset", "-q", "--hard", base)
    # an owner commit touching a refused path is not checked; a builder commit touching T-07's own evidence passes
    with open(os.path.join(d, "CLAUDE.md"), "w") as f:
        f.write("owner\n")
    git(d, "add", "CLAUDE.md")
    git(d, "commit", "-q", "-m", "owner: a lesson")
    os.makedirs(os.path.join(d, "docs", "evidence", "T-07"))
    with open(os.path.join(d, "docs", "evidence", "T-07", "plan.md"), "w") as f:
        f.write("plan\n")
    with open(os.path.join(d, "docs", "device-contract.md"), "a") as f:
        f.write("added\n")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "T-07 plan")
    out = subprocess.run([sys.executable, "-I", "-B", os.path.realpath(__file__), "--repo", d, "--base", base],
                         capture_output=True, text=True, timeout=120).stdout
    good = "a7=PASS (1 builder commits, 2 paths)" in out and "a3=PASS" in out
    print("seed control (owner commit on CLAUDE.md; builder commit on T-07's evidence and an added contract line): %s" % (
        "passes" if good else "DOES NOT PASS: " + out[-300:]))
    ok = ok and good
    with open(os.path.join(d, "docs", "device-contract.md"), "w") as f:
        f.write("changed v4 line\nadded\n")
    git(d, "commit", "-q", "-am", "T-07 a v4 line changed")
    out = subprocess.run([sys.executable, "-I", "-B", os.path.realpath(__file__), "--repo", d, "--base", base],
                         capture_output=True, text=True, timeout=120).stdout
    good = "a3=FAIL" in out
    print("seed a v4 contract line changed: %s" % ("a3 FAILs" if good else "a3 DOES NOT FAIL"))
    ok = ok and good
    print("seeds=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--base", default="143d156")
    ap.add_argument("--seeds", action="store_true")
    ap.add_argument("--staged", action="store_true")
    a = ap.parse_args()
    sys.exit(seeds() if a.seeds else staged(a.repo) if a.staged else check(a.repo, a.base))

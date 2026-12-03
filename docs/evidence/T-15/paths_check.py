#!/usr/bin/env python3
"""T-15 A8 and A1 (R351, R353 item 3): every builder commit's paths on plant-2d against the card's "Don't".

    python3 -I -B docs/evidence/T-15/paths_check.py [--repo DIR] [--base COMMIT]   default: this repository, 2ac2596
    python3 -I -B docs/evidence/T-15/paths_check.py --staged                       the staged paths, checked alike
    python3 -I -B docs/evidence/T-15/paths_check.py --seeds                        the seeds (a scratch repository
                                                                                   under build/t15/paths-seeds,
                                                                                   refused if it exists)

T-07b's docs/evidence/T-07b/a6_paths.py with this card's list. Reads git's objects only (`git rev-list`,
`git diff-tree`, `git show`), never the working tree; git runs with an environment of PATH, HOME and LC_ALL only.
A1: the current branch is plant-2d and `git rev-parse master` is BASE (2ac2596, the owner's commit of this card);
every commit from BASE (exclusive) to HEAD is listed (so on plant-2d). A commit whose subject starts with "lead:" or
"owner:" is the owner's: listed apart with its id, not checked (R353 item 3: f719e42, 8be5c84 and R354's 89cc0ea).
One whose subject starts with "T-15 " is this card's builder commit. Any other is listed apart and refused if it
touches docs/evidence/T-15/.
Each path a T-15 builder commit adds, changes or deletes must not be one of (the card's "Don't"):
  target/ (C, headers, simd, the runner, the policy, the image, the scenario fixtures); tests/host/sim_replay.c; a
  CHECKER_PATHS file (read from host/freeze_check.py at BASE: checker/ with the thresholds, docs/checker-rules.md,
  host/evidence.py, host/a6_check.py); host/freeze_check.py; tests/baseline/; a committed run (docs/evidence/*/runs/);
  another card's evidence (docs/evidence/<X>/, X not T-15); docs/spec-v1.md; docs/device-contract.md;
  docs/trace-format.md; docs/CONTEXT.md; docs/WORKFLOW.md; CLAUDE.md; .claude/.
docs/scenario-format.md (the Don't: no line changed outside the new section) may only be appended to: the file before
the commit is a byte prefix of the file after it, and longer (A2 checks the appended text itself).
Last line: paths_check=PASS (<n> builder commits, <m> paths; <o> owner commits listed apart; ...) or
paths_check=FAIL. Exit 0 PASS, 1 FAIL, 2 bad input."""

import argparse
import ast
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CARD = "T-15"
BRANCH = "plant-2d"
BASE = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
APPEND_ONLY = "docs/scenario-format.md"
FIXED = [(r"^target/", "target/ (the Don't)"),
         (r"^tests/host/sim_replay\.c$", "tests/host/sim_replay.c"),
         (r"^host/freeze_check\.py$", "host/freeze_check.py"),
         (r"^tests/baseline/", "tests/baseline/"),
         (r"^docs/evidence/[^/]+/runs/", "a committed run"),
         (r"^docs/evidence/(?!T-15/)[^/]+/", "another card's evidence"),
         (r"^docs/spec-v1\.md$", "docs/spec-v1.md"),
         (r"^docs/device-contract\.md$", "docs/device-contract.md"),
         (r"^docs/trace-format\.md$", "docs/trace-format.md"),
         (r"^docs/CONTEXT\.md$", "docs/CONTEXT.md"),
         (r"^docs/WORKFLOW\.md$", "docs/WORKFLOW.md"),
         (r"^CLAUDE\.md$", "CLAUDE.md"),
         (r"^\.claude/", ".claude/")]


def git(repo, *args, binary=False, check=True):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    p = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, check=check, timeout=60, env=env,
                       stdin=subprocess.DEVNULL)
    return p if not check else (p.stdout if binary else p.stdout.decode("utf-8"))


def show(repo, rev, path):
    """The file's bytes at rev (rev "" is the index), or None when it does not exist there."""
    p = git(repo, "show", "%s:%s" % (rev, path), binary=True, check=False)
    return p.stdout if p.returncode == 0 else None


def checker_paths(repo, base):
    """CHECKER_PATHS as host/freeze_check.py states it at base (its one assignment, read by ast)."""
    src = show(repo, base, "host/freeze_check.py")
    if src is None:
        raise SystemExit("paths_check: host/freeze_check.py is not at %s" % base[:12])
    for n in ast.parse(src.decode("utf-8")).body:
        if isinstance(n, ast.Assign) and [getattr(t, "id", None) for t in n.targets] == ["CHECKER_PATHS"]:
            return tuple(ast.literal_eval(n.value))
    raise SystemExit("paths_check: no CHECKER_PATHS in host/freeze_check.py at %s" % base[:12])


def rules(cps):
    out = [(re.compile(rx), why) for rx, why in FIXED]
    for p in cps:
        out.append((re.compile("^" + re.escape(p) + ("$" if "." in os.path.basename(p) else "(/|$)")),
                    "%s (CHECKER_PATHS)" % p))
    return out


def refused(path, rl):
    return [why for rx, why in rl if rx.search(path)]


def append_rule(repo, parent, commit, paths):
    if APPEND_ONLY not in paths:
        return []
    old, new = show(repo, parent, APPEND_ONLY), show(repo, commit, APPEND_ONLY)
    if old is None or new is None or len(new) <= len(old) or new[:len(old)] != old:
        return [(APPEND_ONLY, "changed other than by appending (the Don't: no line outside the new section)")]
    return []


def paths_of(repo, c):
    return [p for p in git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", c).splitlines() if p]


def a1(repo, base):
    bad = []
    branch = git(repo, "branch", "--show-current").strip()
    master = git(repo, "rev-parse", "--verify", "master^{commit}", check=False)
    master = master.stdout.decode().strip() if master.returncode == 0 else "(none)"
    print("A1: current branch %s; master %s; base %s" % (branch or "(detached)", master, base))
    if branch != BRANCH:
        bad.append("the current branch is %r, not %s" % (branch, BRANCH))
    if master != base:
        bad.append("master is %s, not the base %s" % (master[:12], base[:12]))
    if git(repo, "merge-base", "--is-ancestor", base, "HEAD", check=False).returncode != 0:
        bad.append("the base is not in HEAD's history")
    return bad


def check(repo, base):
    base = git(repo, "rev-parse", "--verify", base + "^{commit}").strip()
    rl = rules(checker_paths(repo, base))
    bad = ["A1: " + b for b in a1(repo, base)]
    for b in bad:
        print("  REFUSED %s" % b)
    commits = git(repo, "rev-list", "--reverse", "%s..HEAD" % base).split()
    n_b, n_p, n_o, n_x = 0, 0, 0, 0
    for c in commits:
        subj = git(repo, "log", "-1", "--format=%s", c).strip()
        paths = paths_of(repo, c)
        if subj.startswith(("lead:", "owner:")):
            n_o += 1
            print("owner %s %s (%d paths, listed apart, not checked)" % (c[:7], subj[:70], len(paths)))
        elif not subj.startswith(CARD + " "):
            n_x += 1
            mine = [p for p in paths if p.startswith("docs/evidence/%s/" % CARD)]
            print("other %s %s (%d paths; not a %s builder commit; in %s's evidence: %d)" % (
                c[:7], subj[:60], len(paths), CARD, CARD, len(mine)))
            for p in mine:
                print("  REFUSED %s (another card's commit in %s's evidence)" % (p, CARD))
                bad.append((c, p))
        else:
            n_b += 1
            n_p += len(paths)
            hits = [(p, refused(p, rl)) for p in paths if refused(p, rl)]
            hits += [(p, [why]) for p, why in append_rule(repo, c + "^", c, paths)]
            print("builder %s %s: %d paths, %d refused" % (c[:7], subj[:70], len(paths), len(hits)))
            for p in paths:
                print("  path %s" % p)
            for p, why in hits:
                print("  REFUSED %s (%s)" % (p, "; ".join(why)))
                bad.append((c, p))
    print("paths_check=%s (%d builder commits, %d paths; %d owner commits and %d other commits listed apart; "
          "base %s)" % ("PASS" if not bad else "FAIL", n_b, n_p, n_o, n_x, base[:7]))
    return 0 if not bad else 1


def staged(repo, base):
    rl = rules(checker_paths(repo, git(repo, "rev-parse", "--verify", base + "^{commit}").strip()))
    paths = [p for p in git(repo, "diff", "--cached", "--name-only").splitlines() if p]
    hits = [(p, refused(p, rl)) for p in paths if refused(p, rl)]
    hits += [(p, [why]) for p, why in append_rule(repo, "HEAD", "", paths)]
    for p in paths:
        print("  staged %s" % p)
    for p, why in hits:
        print("  REFUSED %s (%s)" % (p, "; ".join(why)))
    print("paths_check_staged=%s (%d staged paths)" % ("PASS" if not hits and paths else "FAIL", len(paths)))
    return 0 if not hits and paths else 1


def seeds():
    d = os.path.join(REPO, "build", "t15", "paths-seeds")
    if os.path.lexists(d):
        sys.exit("paths_check: build/t15/paths-seeds exists")
    os.makedirs(d)
    git(d, "init", "-q", "-b", "master")
    git(d, "config", "user.email", "seed@example.invalid")
    git(d, "config", "user.name", "seed")

    def write(p, text, mode="w"):
        full = os.path.join(d, p)
        os.makedirs(os.path.dirname(full) or d, exist_ok=True)
        with open(full, mode) as f:
            f.write(text)

    def commit(subj, *ps):
        git(d, "add", "--", *ps)
        git(d, "commit", "-q", "-m", subj)
        return git(d, "rev-parse", "HEAD").strip()

    def run(base, *extra):
        return subprocess.run([sys.executable, "-I", "-B", os.path.realpath(__file__), "--repo", d, "--base", base]
                              + list(extra), capture_output=True, text=True, timeout=120,
                              stdin=subprocess.DEVNULL).stdout

    write("host/freeze_check.py", 'CHECKER_PATHS = ("checker", "docs/checker-rules.md", "host/evidence.py", '
                                  '"host/a6_check.py")\n')
    write(APPEND_ONLY, "v line\n")
    base = commit("owner: base", "host/freeze_check.py", APPEND_ONLY)
    git(d, "switch", "-q", "-c", BRANCH)
    ok = True

    def expect(name, out, want, fail=True):
        nonlocal ok
        got = all(w in out for w in want) and (("paths_check=FAIL" in out) if fail else ("paths_check=PASS" in out))
        ok = ok and got
        print("seed %s: %s" % (name, ("refused" if fail else "passes") if got else "NOT AS WANTED: " + out[-400:]))

    planted = ["target/src/simd.c", "target/tests/fixtures/s1.scn", "tests/host/sim_replay.c",
               "checker/thresholds.json", "checker/check.py", "docs/checker-rules.md", "host/evidence.py",
               "host/a6_check.py", "host/freeze_check.py", "tests/baseline/verdicts.json",
               "docs/evidence/T-15/runs/x/serial.log", "docs/evidence/T-07b/note.md", "docs/spec-v1.md",
               "docs/device-contract.md", "docs/trace-format.md", "docs/CONTEXT.md", "docs/WORKFLOW.md", "CLAUDE.md",
               ".claude/settings.json"]
    for i, p in enumerate(planted):
        write(p, "seed %d\n" % i)
        commit("T-15 seed %d" % i, p)
        expect(p, run(base), ["REFUSED %s (" % p])
        git(d, "reset", "-q", "--hard", base)
    # a line of the scenario format changed
    write(APPEND_ONLY, "w line\nadded\n")
    commit("T-15 doc edited", APPEND_ONLY)
    expect("docs/scenario-format.md line changed", run(base), ["REFUSED %s (changed other than by appending" %
                                                               APPEND_ONLY])
    git(d, "reset", "-q", "--hard", base)
    # another commit in T-15's evidence
    write("docs/evidence/T-15/x.md", "x\n")
    commit("T-16 red", "docs/evidence/T-15/x.md")
    expect("another commit in T-15's evidence", run(base),
           ["REFUSED docs/evidence/T-15/x.md (another card's commit in T-15's evidence)"])
    git(d, "reset", "-q", "--hard", base)
    # A1: master moved
    git(d, "switch", "-q", "master")
    write("docs/evidence/T-15/m.md", "m\n")
    commit("T-15 on master", "docs/evidence/T-15/m.md")
    git(d, "switch", "-q", BRANCH)
    expect("master moved (A1)", run(base), ["REFUSED A1: master is"])
    git(d, "switch", "-q", "master")
    git(d, "reset", "-q", "--hard", base)
    # A1: the current branch is not plant-2d
    git(d, "switch", "-q", "-c", "other")
    expect("another branch (A1)", run(base), ["REFUSED A1: the current branch is 'other'"])
    git(d, "switch", "-q", BRANCH)
    git(d, "branch", "-q", "-D", "other")
    # the control: an owner commit anywhere, and T-15 commits with the section appended, the model and evidence
    write("CLAUDE.md", "owner\n")
    commit("lead: a ruling", "CLAUDE.md")
    write(APPEND_ONLY, "added\n", "a")
    write("docs/evidence/T-15/plan.md", "plan\n")
    commit("T-15 step 1", APPEND_ONLY, "docs/evidence/T-15/plan.md")
    write("tests/host/sim_model.py", "m\n")
    write("locks/card", "T-15\n")
    commit("T-15 step 2", "tests/host/sim_model.py", "locks/card")
    expect("control", run(base), ["paths_check=PASS (2 builder commits, 4 paths; 1 owner commits and 0 other commits"],
           fail=False)
    # --staged: a T-15 evidence path passes; docs/WORKFLOW.md staged is refused
    write("docs/evidence/T-15/report.md", "r\n")
    git(d, "add", "--", "docs/evidence/T-15/report.md")
    out = run(base, "--staged")
    good = "paths_check_staged=PASS (1 staged paths)" in out
    write("docs/WORKFLOW.md", "w\n")
    git(d, "add", "--", "docs/WORKFLOW.md")
    out2 = run(base, "--staged")
    good = good and "REFUSED docs/WORKFLOW.md (docs/WORKFLOW.md)" in out2 and "paths_check_staged=FAIL" in out2
    ok = ok and good
    print("seed --staged (a T-15 evidence path passes, docs/WORKFLOW.md staged is refused): %s" % (
        "as wanted" if good else "NOT AS WANTED: " + out[-200:] + " | " + out2[-200:]))
    print("seeds=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--seeds", action="store_true")
    ap.add_argument("--staged", action="store_true")
    a = ap.parse_args()
    sys.exit(seeds() if a.seeds else staged(a.repo, a.base) if a.staged else check(a.repo, a.base))

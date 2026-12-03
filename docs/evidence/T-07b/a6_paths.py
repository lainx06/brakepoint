"""T-07b acceptance A6 (its path part): every builder commit's paths against the card's "Don't". T-07's
docs/evidence/T-07/a7_paths.py with this card's list and two checks the card's scope implies (stricter than the Don't
list). Throwaway, not product code; run with `python3 -I -B` from the repository root.

  a6_paths.py [--repo DIR] [--base COMMIT] [--e3 COMMIT]   default: this repository, base e7654e7 (the owner's commit
                                                         of the card), E3 7741c4d (the readout commit of E3=PASS)
  a6_paths.py --staged                                   the paths staged for the next commit, checked alike
  a6_paths.py --seeds                                    the seeds: a scratch repository under build/t07b/a6-seeds
                                                         (refused if it exists), one planted commit per refused kind

It lists the commits from BASE (exclusive) to HEAD, reading git's own objects (`git rev-list`, `git diff-tree`, `git
show`), never the working tree. A commit whose subject starts with "lead:" or "owner:" is the owner's and is listed
apart. One whose subject starts with "T-07b " is this card's builder commit. Any other is another card's builder commit
(T-07's and P-03's ran inside this card's range): listed apart, and refused only if it touches docs/evidence/T-07b/.
Each path a T-07b builder commit adds, changes or deletes must not be one of (the card's "Don't"):
  checker/ (the thresholds included), docs/checker-rules.md, host/evidence.py, host/a6_check.py (the CHECKER_PATHS,
  host/freeze_check.py line 49), host/freeze_check.py, tests/baseline/, target/tests/fixtures/ (the scenario
  fixtures), a committed run (docs/evidence/*/runs/), another card's evidence (docs/evidence/<X>/ with X not T-07b),
  docs/CONTEXT.md, docs/WORKFLOW.md, CLAUDE.md, .claude/.
docs/spec-v1.md (the Don't: not before E3=PASS, nowhere but its new section): only in a commit after E3's, and only
appended (the file before the commit is a byte prefix of the file after it, and longer after). Stricter, from scope 3
("additions only"): docs/device-contract.md, docs/scenario-format.md and docs/trace-format.md lose no line in a T-07b
commit (`git diff --numstat`: 0 removed).
The last line is `a6_paths=PASS (<n> builder commits, <m> paths; ...)` or `a6_paths=FAIL ...`.
"""

import argparse
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CARD = "T-07b"
REFUSED = [(re.compile(r"^checker/"), "checker/ (CHECKER_PATHS; the thresholds)"),
           (re.compile(r"^docs/checker-rules\.md$"), "docs/checker-rules.md (CHECKER_PATHS)"),
           (re.compile(r"^host/evidence\.py$"), "host/evidence.py (CHECKER_PATHS)"),
           (re.compile(r"^host/a6_check\.py$"), "host/a6_check.py (CHECKER_PATHS)"),
           (re.compile(r"^host/freeze_check\.py$"), "host/freeze_check.py"),
           (re.compile(r"^tests/baseline/"), "tests/baseline/"),
           (re.compile(r"^target/tests/fixtures/"), "a scenario fixture"),
           (re.compile(r"^docs/evidence/[^/]+/runs/"), "a committed run"),
           (re.compile(r"^docs/evidence/(?!T-07b/)[^/]+/"), "another card's evidence"),
           (re.compile(r"^docs/CONTEXT\.md$"), "docs/CONTEXT.md"),
           (re.compile(r"^docs/WORKFLOW\.md$"), "docs/WORKFLOW.md"),
           (re.compile(r"^CLAUDE\.md$"), "CLAUDE.md"),
           (re.compile(r"^\.claude/"), ".claude/")]
ADD_ONLY = ("docs/device-contract.md", "docs/scenario-format.md", "docs/trace-format.md")
SPEC = "docs/spec-v1.md"


def git(repo, *args, binary=False, check=True):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    p = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, check=check, timeout=60, env=env,
                       stdin=subprocess.DEVNULL)
    return p if not check else (p.stdout if binary else p.stdout.decode("utf-8"))


def show(repo, rev, path):
    """The file's bytes at rev (rev "" is the index), or None when it does not exist there."""
    p = git(repo, "show", "%s:%s" % (rev, path), binary=True, check=False)
    return p.stdout if p.returncode == 0 else None


def refused(path):
    return [why for rx, why in REFUSED if rx.search(path)]


def doc_rules(repo, parent, commit, paths, e3_done):
    """[(path, why)] for the spec and the three format docs in one change (commit "" is the index)."""
    out = []
    for p in paths:
        if p in ADD_ONLY:
            args = ["diff", "--numstat", "--cached", parent, "--", p] if commit == "" else \
                ["diff", "--numstat", parent, commit, "--", p]
            ns = git(repo, *args).split()
            if len(ns) != 3 or ns[1] != "0":
                out.append((p, "a line removed or changed (scope 3: additions only; numstat %s)" % " ".join(ns)))
        if p == SPEC:
            old, new = show(repo, parent, p), show(repo, commit, p)
            if not e3_done:
                out.append((p, "docs/spec-v1.md before E3=PASS"))
            elif old is None or new is None or len(new) <= len(old) or new[:len(old)] != old:
                out.append((p, "docs/spec-v1.md changed other than by appending (the Don't: only its new section)"))
    return out


def paths_of(repo, c):
    return [p for p in git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", c).splitlines() if p]


def check(repo, base, e3):
    base = git(repo, "rev-parse", "--verify", base + "^{commit}").strip()
    e3 = git(repo, "rev-parse", "--verify", e3 + "^{commit}").strip()
    e3_done = git(repo, "merge-base", "--is-ancestor", e3, base, check=False).returncode == 0
    commits = git(repo, "rev-list", "--reverse", "%s..HEAD" % base).split()
    n_b, n_p, n_o, n_x, bad = 0, 0, 0, 0, []
    for c in commits:
        subj = git(repo, "log", "-1", "--format=%s", c).strip()
        paths = paths_of(repo, c)
        if subj.startswith(("lead:", "owner:")):
            n_o += 1
            print("owner %s %s (%d paths, not checked)" % (c[:7], subj[:60], len(paths)))
        elif not subj.startswith(CARD + " "):
            n_x += 1
            mine = [p for p in paths if p.startswith("docs/evidence/%s/" % CARD)]
            print("other %s %s (%d paths; another card's builder commit; in %s's evidence: %d)" % (
                c[:7], subj[:60], len(paths), CARD, len(mine)))
            for p in mine:
                print("  REFUSED %s (another card's commit in %s's evidence)" % (p, CARD))
                bad.append((c, p))
        else:
            n_b += 1
            n_p += len(paths)
            hits = [(p, refused(p)) for p in paths if refused(p)]
            hits += [(p, [why]) for p, why in doc_rules(repo, c + "^", c, paths, e3_done)]
            print("builder %s %s: %d paths, %d refused" % (c[:7], subj[:60], len(paths), len(hits)))
            for p, why in hits:
                print("  REFUSED %s (%s)" % (p, "; ".join(why)))
                bad.append((c, p))
        if c == e3:
            e3_done = True
            print("  (E3=PASS's commit: docs/spec-v1.md may be appended from the next commit on)")
    if not git(repo, "merge-base", "--is-ancestor", e3, "HEAD", check=False).returncode == 0:
        print("  REFUSED the E3 commit %s is not in HEAD's history" % e3[:7])
        bad.append(("HEAD", "e3"))
    print("a6_paths=%s (%d builder commits, %d paths; %d owner commits and %d other cards' commits listed apart; "
          "base %s, E3 %s)" % ("PASS" if not bad else "FAIL", n_b, n_p, n_o, n_x, base[:7], e3[:7]))
    return 0 if not bad else 1


def staged(repo, e3):
    paths = [p for p in git(repo, "diff", "--cached", "--name-only").splitlines() if p]
    e3_done = git(repo, "merge-base", "--is-ancestor", e3, "HEAD", check=False).returncode == 0
    hits = [(p, refused(p)) for p in paths if refused(p)]
    hits += [(p, [why]) for p, why in doc_rules(repo, "HEAD", "", paths, e3_done)]
    for p in paths:
        print("  staged %s" % p)
    for p, why in hits:
        print("  REFUSED %s (%s)" % (p, "; ".join(why)))
    print("a6_paths_staged=%s (%d staged paths)" % ("PASS" if not hits and paths else "FAIL", len(paths)))
    return 0 if not hits and paths else 1


def seeds():
    d = os.path.join(REPO, "build", "t07b", "a6-seeds")
    if os.path.exists(d):
        sys.exit("a6_paths: %s exists" % d)
    os.makedirs(d)
    git(d, "init", "-q")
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

    def run(base, e3, *extra):
        return subprocess.run([sys.executable, "-I", "-B", os.path.realpath(__file__), "--repo", d, "--base", base,
                               "--e3", e3] + list(extra), capture_output=True, text=True, timeout=120).stdout

    for p in ADD_ONLY + (SPEC,):
        write(p, "v line\n")
    base = commit("owner: base", *(ADD_ONLY + (SPEC,)))
    ok = True

    def expect(name, out, want, fail=True):
        nonlocal ok
        got = all(w in out for w in want) and (("a6_paths=FAIL" in out) if fail else ("a6_paths=PASS" in out))
        ok = ok and got
        print("seed %s: %s" % (name, ("refused" if fail else "passes") if got else "NOT AS WANTED: " + out[-400:]))

    planted = ["checker/rules.py", "checker/thresholds.json", "docs/checker-rules.md", "host/evidence.py",
               "host/a6_check.py", "host/freeze_check.py", "tests/baseline/verdicts.json",
               "target/tests/fixtures/f0.scn", "docs/evidence/T-07b/runs/x/serial.log", "docs/evidence/T-07/note.md",
               "docs/CONTEXT.md", "docs/WORKFLOW.md", "CLAUDE.md", ".claude/settings.json"]
    for i, p in enumerate(planted):
        write(p, "seed %d\n" % i)
        commit("T-07b seed %d" % i, p)
        expect(p, run(base, base), ["REFUSED %s (" % p])
        git(d, "reset", "-q", "--hard", base)
    # the spec before E3's commit
    write(SPEC, "added\n", "a")
    commit("T-07b spec early", SPEC)
    write("docs/evidence/T-07b/e3.md", "e3\n")
    e3 = commit("T-07b E3 readout", "docs/evidence/T-07b/e3.md")
    expect("spec appended before E3", run(base, e3), ["REFUSED docs/spec-v1.md (docs/spec-v1.md before E3=PASS)"])
    git(d, "reset", "-q", "--hard", base)
    # the spec changed (not appended) after E3's commit
    write("docs/evidence/T-07b/e3.md", "e3\n")
    e3 = commit("T-07b E3 readout", "docs/evidence/T-07b/e3.md")
    write(SPEC, "w line\nadded\n")
    commit("T-07b spec edited", SPEC)
    expect("spec line changed after E3", run(base, e3), ["changed other than by appending"])
    git(d, "reset", "-q", "--hard", base)
    # a format doc loses a line
    for p in ADD_ONLY:
        write(p, "w line\n")
        commit("T-07b doc", p)
        expect("%s line changed" % p, run(base, base), ["REFUSED %s (a line removed or changed" % p])
        git(d, "reset", "-q", "--hard", base)
    # another card's builder commit in T-07b's evidence
    write("docs/evidence/T-07b/x.md", "x\n")
    commit("P-03 red", "docs/evidence/T-07b/x.md")
    expect("another card's commit in T-07b's evidence", run(base, base),
           ["REFUSED docs/evidence/T-07b/x.md (another card's commit in T-07b's evidence)"])
    git(d, "reset", "-q", "--hard", base)
    # E3's commit not in HEAD's history
    write("docs/evidence/T-07b/e3.md", "e3\n")
    e3 = commit("T-07b E3 readout", "docs/evidence/T-07b/e3.md")
    git(d, "reset", "-q", "--hard", base)
    expect("E3 not in HEAD's history", run(base, e3), ["REFUSED the E3 commit"])
    # the control: owner commits anywhere, another card's commit outside T-07b's evidence, and a T-07b commit with its
    # evidence, the spec appended after E3 and an added format-doc line
    write("CLAUDE.md", "owner\n")
    commit("owner: a lesson", "CLAUDE.md")
    write("checker/rules.py", "t07\n")
    commit("T-07 close", "checker/rules.py")
    write("docs/evidence/T-07b/e3.md", "e3\n")
    e3 = commit("T-07b E3 readout", "docs/evidence/T-07b/e3.md")
    write(SPEC, "added\n", "a")
    write("docs/trace-format.md", "added\n", "a")
    write("docs/evidence/T-07b/plan.md", "plan\n")
    commit("T-07b stop 2", SPEC, "docs/trace-format.md", "docs/evidence/T-07b/plan.md")
    expect("control", run(base, e3),
           ["a6_paths=PASS (2 builder commits, 4 paths; 1 owner commits and 1 other cards' commits listed apart"],
           fail=False)
    # --staged: a refused path staged is refused, a T-07b evidence path passes
    write("docs/evidence/T-07b/report.md", "r\n")
    git(d, "add", "--", "docs/evidence/T-07b/report.md")
    out = run(base, e3, "--staged")
    good = "a6_paths_staged=PASS (1 staged paths)" in out
    write("docs/WORKFLOW.md", "w\n")
    git(d, "add", "--", "docs/WORKFLOW.md")
    out2 = run(base, e3, "--staged")
    good = good and "REFUSED docs/WORKFLOW.md (docs/WORKFLOW.md)" in out2 and "a6_paths_staged=FAIL" in out2
    ok = ok and good
    print("seed --staged (a T-07b evidence path passes, docs/WORKFLOW.md staged is refused): %s" % (
        "as wanted" if good else "NOT AS WANTED: " + out[-200:] + " | " + out2[-200:]))
    print("seeds=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--base", default="e7654e7")
    ap.add_argument("--e3", default="7741c4d")
    ap.add_argument("--seeds", action="store_true")
    ap.add_argument("--staged", action="store_true")
    a = ap.parse_args()
    sys.exit(seeds() if a.seeds else staged(a.repo, a.e3) if a.staged else check(a.repo, a.base, a.e3))

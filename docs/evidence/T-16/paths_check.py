#!/usr/bin/env python3
"""T-16 A8 (plan section 6.3): every builder commit's paths on plant-2d against the card's "Don't".

    python3 -I -B docs/evidence/T-16/paths_check.py [--repo DIR] [--base COMMIT] [--from COMMIT]
                                                     defaults: this repository, master at 2ac2596, commits after 0a63816
    python3 -I -B docs/evidence/T-16/paths_check.py --staged      the staged paths, checked alike
    python3 -I -B docs/evidence/T-16/paths_check.py --seeds       the seeds (a scratch repository under
                                                                   build/t16/paths-seeds, refused if it exists)

A copy of docs/evidence/T-15/paths_check.py with this card's list (plan section 6.3). Reads git's objects only
(`git rev-list`, `git diff-tree`, `git show`), never the working tree; git runs with an environment of PATH, HOME and
LC_ALL only. A1: the current branch is plant-2d, `git rev-parse master` is BASE (2ac2596), and BASE and FROM (0a63816,
the owner's commit of this card) are in HEAD's history. Every commit from FROM (exclusive) to HEAD is listed. A commit
whose subject starts with "lead:" or "owner:" is the owner's: listed apart with its id, not checked. One whose subject
starts with "T-16 " is this card's builder commit. Any other is listed apart and refused if it touches
docs/evidence/T-16/.
Each path a T-16 builder commit adds, changes or deletes must not be one of (the plan's list):
  tests/host/sim_replay.c; target/include/lab_judge.h; target/include/sim_trace_read.h; a CHECKER_PATHS file (read
  from host/freeze_check.py at BASE: checker/ with checker/thresholds.json, docs/checker-rules.md, host/evidence.py,
  host/a6_check.py); host/freeze_check.py; tests/baseline/; target/tests/fixtures/; a committed run
  (docs/evidence/*/runs/); another card's evidence (docs/evidence/<X>/, X not T-16); any file under docs/ outside
  docs/evidence/T-16/; CLAUDE.md; .claude/; tests/host/sim_model.py.
  Stricter than the plan's list (added here, with seeds): any other file under target/ but target/include/sim_core.h
  and target/include/sim_scenario.h (the card's scope names only those two; NEXT 87: nothing in target/ changes after
  plan step 1).
The parser's rules: when a builder commit (or the index, --staged) holds target/include/sim_scenario.h, the text of
that file's lines 70-471 at BASE (its functions, from sim_parse_uint's comment to sim_scenario_format's closing brace)
must appear in it byte for byte, as one block; a deleted file is refused.
Last line: paths_check=PASS (<n> builder commits, <m> paths; <o> owner commits and <x> other commits listed apart;
base ..., from ...) or paths_check=FAIL. Exit 0 PASS, 1 FAIL, 2 bad input."""

import argparse
import ast
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CARD = "T-16"
BRANCH = "plant-2d"
BASE = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
FROM = "0a6381631406df7efd10e8938ed3d08e30c6a96f"
PARSER, PARSER_FIRST, PARSER_LAST = "target/include/sim_scenario.h", 70, 471
FIXED = [(r"^tests/host/sim_replay\.c$", "tests/host/sim_replay.c"),
         (r"^target/include/lab_judge\.h$", "target/include/lab_judge.h"),
         (r"^target/include/sim_trace_read\.h$", "target/include/sim_trace_read.h"),
         (r"^host/freeze_check\.py$", "host/freeze_check.py"),
         (r"^tests/baseline/", "tests/baseline/"),
         (r"^checker/thresholds\.json$", "checker/thresholds.json"),
         (r"^target/tests/fixtures/", "target/tests/fixtures/"),
         (r"^docs/evidence/[^/]+/runs/", "a committed run"),
         (r"^docs/evidence/(?!T-16/)[^/]+/", "another card's evidence"),
         (r"^docs/(?!evidence/T-16/)", "a file under docs/ outside docs/evidence/T-16/"),
         (r"^CLAUDE\.md$", "CLAUDE.md"),
         (r"^\.claude/", ".claude/"),
         (r"^tests/host/sim_model\.py$", "tests/host/sim_model.py"),
         (r"^target/(?!include/sim_core\.h$|include/sim_scenario\.h$)",
          "target/ other than sim_core.h and sim_scenario.h (stricter than the plan's list)")]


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


def parser_block(repo, base):
    old = show(repo, base, PARSER)
    if old is None:
        raise SystemExit("paths_check: %s is not at %s" % (PARSER, base[:12]))
    lines = old.split(b"\n")
    if len(lines) <= PARSER_LAST:
        raise SystemExit("paths_check: %s at %s has fewer than %d lines" % (PARSER, base[:12], PARSER_LAST))
    return b"\n".join(lines[PARSER_FIRST - 1:PARSER_LAST]) + b"\n"


def parser_rule(repo, block, rev, paths):
    if PARSER not in paths:
        return []
    new = show(repo, rev, PARSER)
    if new is None:
        return [(PARSER, "deleted (the parser's rules)")]
    if block not in new:
        return [(PARSER, "the parser's rules (lines %d-%d at the base) are not in it byte for byte"
                 % (PARSER_FIRST, PARSER_LAST))]
    return []


def paths_of(repo, c):
    return [p for p in git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", c).splitlines() if p]


def a1(repo, base, frm):
    bad = []
    branch = git(repo, "branch", "--show-current").strip()
    master = git(repo, "rev-parse", "--verify", "master^{commit}", check=False)
    master = master.stdout.decode().strip() if master.returncode == 0 else "(none)"
    print("A1: current branch %s; master %s; base %s; from %s" % (branch or "(detached)", master, base, frm))
    if branch != BRANCH:
        bad.append("the current branch is %r, not %s" % (branch, BRANCH))
    if master != base:
        bad.append("master is %s, not the base %s" % (master[:12], base[:12]))
    for name, c in (("base", base), ("from", frm)):
        if git(repo, "merge-base", "--is-ancestor", c, "HEAD", check=False).returncode != 0:
            bad.append("the %s commit is not in HEAD's history" % name)
    return bad


def check(repo, base, frm):
    base = git(repo, "rev-parse", "--verify", base + "^{commit}").strip()
    frm = git(repo, "rev-parse", "--verify", frm + "^{commit}").strip()
    rl = rules(checker_paths(repo, base))
    block = parser_block(repo, base)
    bad = ["A1: " + b for b in a1(repo, base, frm)]
    for b in bad:
        print("  REFUSED %s" % b)
    commits = git(repo, "rev-list", "--reverse", "%s..HEAD" % frm).split()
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
            hits += [(p, [why]) for p, why in parser_rule(repo, block, c, paths)]
            print("builder %s %s: %d paths, %d refused" % (c[:7], subj[:70], len(paths), len(hits)))
            for p in paths:
                print("  path %s" % p)
            if PARSER in paths and not any(p == PARSER for p, _ in hits):
                print("  parser rules: %s lines %d-%d at the base found byte for byte" % (PARSER, PARSER_FIRST,
                                                                                         PARSER_LAST))
            for p, why in hits:
                print("  REFUSED %s (%s)" % (p, "; ".join(why)))
                bad.append((c, p))
    print("paths_check=%s (%d builder commits, %d paths; %d owner commits and %d other commits listed apart; "
          "base %s, from %s)" % ("PASS" if not bad else "FAIL", n_b, n_p, n_o, n_x, base[:7], frm[:7]))
    return 0 if not bad else 1


def staged(repo, base):
    base = git(repo, "rev-parse", "--verify", base + "^{commit}").strip()
    rl = rules(checker_paths(repo, base))
    paths = [p for p in git(repo, "diff", "--cached", "--name-only").splitlines() if p]
    hits = [(p, refused(p, rl)) for p in paths if refused(p, rl)]
    hits += [(p, [why]) for p, why in parser_rule(repo, parser_block(repo, base), "", paths)]
    for p in paths:
        print("  staged %s" % p)
    for p, why in hits:
        print("  REFUSED %s (%s)" % (p, "; ".join(why)))
    print("paths_check_staged=%s (%d staged paths)" % ("PASS" if not hits and paths else "FAIL", len(paths)))
    return 0 if not hits and paths else 1


def seeds():
    d = os.path.join(REPO, "build", "t16", "paths-seeds")
    if os.path.lexists(d):
        sys.exit("paths_check: build/t16/paths-seeds exists")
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
        return subprocess.run([sys.executable, "-I", "-B", os.path.realpath(__file__), "--repo", d, "--base", base,
                               "--from", base] + list(extra), capture_output=True, text=True, timeout=120,
                              stdin=subprocess.DEVNULL).stdout

    hdr = ["line %d" % i for i in range(1, 481)]
    write("host/freeze_check.py", 'CHECKER_PATHS = ("checker", "docs/checker-rules.md", "host/evidence.py", '
                                  '"host/a6_check.py")\n')
    write(PARSER, "\n".join(hdr) + "\n")
    base = commit("owner: base", "host/freeze_check.py", PARSER)
    git(d, "switch", "-q", "-c", BRANCH)
    ok = True

    def expect(name, out, want, fail=True):
        nonlocal ok
        got = all(w in out for w in want) and (("paths_check=FAIL" in out) if fail else ("paths_check=PASS" in out))
        ok = ok and got
        print("seed %s: %s" % (name, ("refused" if fail else "passes") if got else "NOT AS WANTED: " + out[-400:]))

    planted = ["tests/host/sim_replay.c", "target/include/lab_judge.h", "target/include/sim_trace_read.h",
               "checker/thresholds.json", "checker/check.py", "docs/checker-rules.md", "host/evidence.py",
               "host/a6_check.py", "host/freeze_check.py", "tests/baseline/verdicts.json",
               "target/tests/fixtures/s1.scn", "docs/evidence/T-16/runs/x/serial.log", "docs/evidence/T-15/note.md",
               "docs/scenario-format.md", "docs/spec-v1.md", "docs/CONTEXT.md", "docs/WORKFLOW.md", "CLAUDE.md",
               ".claude/settings.json", "tests/host/sim_model.py", "target/sim/simd.c", "target/include/sim_motor.h"]
    for i, p in enumerate(planted):
        write(p, "seed %d\n" % i)
        commit("T-16 seed %d" % i, p)
        expect(p, run(base), ["REFUSED %s (" % p])
        git(d, "reset", "-q", "--hard", base)
    # a line of the parser's block changed (line 100), and one line deleted (line 471)
    for name, lines in (("line 100 changed", hdr[:99] + ["line 100 changed"] + hdr[100:]),
                        ("line 471 deleted", hdr[:470] + hdr[471:])):
        write(PARSER, "\n".join(lines) + "\n")
        commit("T-16 header edited", PARSER)
        expect("sim_scenario.h " + name, run(base), ["REFUSED %s (the parser's rules" % PARSER])
        git(d, "reset", "-q", "--hard", base)
    # the header deleted
    git(d, "rm", "-q", "--", PARSER)
    git(d, "commit", "-q", "-m", "T-16 header deleted")
    expect("sim_scenario.h deleted", run(base), ["REFUSED %s (deleted" % PARSER])
    git(d, "reset", "-q", "--hard", base)
    # another commit in T-16's evidence
    write("docs/evidence/T-16/x.md", "x\n")
    commit("T-17 red", "docs/evidence/T-16/x.md")
    expect("another commit in T-16's evidence", run(base),
           ["REFUSED docs/evidence/T-16/x.md (another card's commit in T-16's evidence)"])
    git(d, "reset", "-q", "--hard", base)
    # A1: master moved
    git(d, "switch", "-q", "master")
    write("docs/evidence/T-16/m.md", "m\n")
    commit("T-16 on master", "docs/evidence/T-16/m.md")
    git(d, "switch", "-q", BRANCH)
    expect("master moved (A1)", run(base), ["REFUSED A1: master is"])
    git(d, "switch", "-q", "master")
    git(d, "reset", "-q", "--hard", base)
    # A1: the current branch is not plant-2d
    git(d, "switch", "-q", "-c", "other")
    expect("another branch (A1)", run(base), ["REFUSED A1: the current branch is 'other'"])
    git(d, "switch", "-q", BRANCH)
    git(d, "branch", "-q", "-D", "other")
    # the control: an owner commit anywhere, and T-16 commits with the core, lines added around the parser's block,
    # the driver, the tests and the card's evidence
    write("CLAUDE.md", "owner\n")
    commit("lead: a ruling", "CLAUDE.md")
    write(PARSER, "\n".join(hdr[:10] + ["new 1"] + hdr[10:475] + ["new 2"] + hdr[475:]) + "\n")
    write("target/include/sim_core.h", "core\n")
    write("docs/evidence/T-16/plan.md", "plan\n")
    commit("T-16 step 1", PARSER, "target/include/sim_core.h", "docs/evidence/T-16/plan.md")
    write("tests/host/test_sim_core2d.py", "t\n")
    write("tests/host/sim_core2d_host.c", "c\n")
    write("locks/card", "T-16\n")
    commit("T-16 step 2", "tests/host/test_sim_core2d.py", "tests/host/sim_core2d_host.c", "locks/card")
    expect("control", run(base), ["paths_check=PASS (2 builder commits, 6 paths; 1 owner commits and 0 other commits",
                                  "parser rules: %s lines 70-471 at the base found byte for byte" % PARSER],
           fail=False)
    # --staged: a T-16 evidence path passes; docs/WORKFLOW.md staged is refused
    write("docs/evidence/T-16/report.md", "r\n")
    git(d, "add", "--", "docs/evidence/T-16/report.md")
    out = run(base, "--staged")
    good = "paths_check_staged=PASS (1 staged paths)" in out
    write("docs/WORKFLOW.md", "w\n")
    git(d, "add", "--", "docs/WORKFLOW.md")
    out2 = run(base, "--staged")
    good = good and "REFUSED docs/WORKFLOW.md (a file under docs/" in out2 and "paths_check_staged=FAIL" in out2
    ok = ok and good
    print("seed --staged (a T-16 evidence path passes, docs/WORKFLOW.md staged is refused): %s" % (
        "as wanted" if good else "NOT AS WANTED: " + out[-200:] + " | " + out2[-200:]))
    print("seeds=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--from", dest="frm", default=FROM)
    ap.add_argument("--seeds", action="store_true")
    ap.add_argument("--staged", action="store_true")
    a = ap.parse_args()
    sys.exit(seeds() if a.seeds else staged(a.repo, a.base) if a.staged else check(a.repo, a.base, a.frm))

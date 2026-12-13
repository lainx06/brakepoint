#!/usr/bin/env python3
"""throwaway, not product code: T-12b's paths script for the close (plan.md section 8 step 17: "the paths script
(every path the card's Don't names, every guarded and pinned file refused)"; card "Acceptance" A1 and "Don't"; R394
item 1 and R385 item 1: no guarded or pinned file changes before the swap commit). Written from those texts; the git
calls are the kind docs/evidence/T-12/paths_check.py makes.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-12b/paths_check.py
    ... paths_check.py --staged     the index's paths against HEAD, checked alike
    ... paths_check.py --seeds      one made-up path per rule: each must be refused for its own rule's reason, and
                                    with that rule taken out must no longer be refused for it

Reads git's objects and the index only, never the working tree; git runs with PATH, HOME and LC_ALL only.
A1: the current branch is plant-2d, `git rev-parse master` is BASE (2ac2596), BASE and FROM (0ca7599, the lead's
commit of this card, R392) are in HEAD's history, and no commit from FROM to HEAD has more than one parent (the
card's "merge, rebase": the history from FROM is a line). Every commit from FROM (exclusive) to HEAD is listed. One
whose subject starts with "lead:" or "owner:" is the owner's: counted apart, not checked. One whose subject starts
with "T-12b " is this card's builder commit. Any other (S-03's, R412) is listed apart and refused if it touches
docs/evidence/T-12b/. Each path a T-12b builder commit (or the index, --staged) adds, changes or deletes is refused
when one of these names it (each its own rule, its reason printed):
- the card's "Don't": tests/baseline/; a committed fixture (a path under a target/tests/fixtures*/ or
  tests/host/fixtures*/ folder, changed or deleted, or added where FROM already has it; the two changes of
  tests/host/fixtures-t12/EXPECTED.txt that the plan lists and R398 item 2 names are printed as RULED, each for its
  own commit only); a committed run (a path
  under docs/evidence/<X>/runs/, changed or deleted); another card's evidence (docs/evidence/<X>/, X not T-12b);
  docs/CONTEXT.md; docs/WORKFLOW.md; CLAUDE.md; .claude/;
- the card's "change docs/spec-v1.md beyond R392 item 2's section": docs/spec-v1.md in any commit but the three
  SPEC lists, each with the ruling that asked for it and the check that its change lies in the allowed section;
- R394 item 1 (R385 item 1), the guarded files: every path the baseline guards (`tests/baseline/verdicts.json`'s
  "guarded" keys at GATE, fbc7860, read from git's objects), each "<path> (guarded)";
- the pinned checker: every CHECKER_PATHS entry as host/freeze_check.py states it at BASE.
The card's other "Don't" items are not paths (a case the spec does not cover, a tag, a freeze, a published
measurement, push, QEMU, network, sudo): the report covers them.
Last line: paths_check=PASS (<n> builder commits, <m> paths; <o> owner commits and <x> other commits listed apart;
base ..., from ...) or paths_check=FAIL; --staged: paths_check_staged=PASS|FAIL (<n> staged paths); --seeds:
seeds=PASS|FAIL. Exit 0 PASS, 1 FAIL, 2 bad input."""

import ast
import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CARD = "T-12b"
BRANCH = "plant-2d"
BASE = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
FROM = "0ca759958db9cfae3d4644f9cf90ec7492bf52cd"
GATE = "fbc7860d4ed33a72640e1a640c97d865e23f1854"
SPEC = {"2e1d85e47772b1bb68c887403893b41814df1512": "step 2, R392 item 2 (step2_amend_check.py)",
        "e77be9c783fb1b5eef4588310cb83017ad18add2": "R397 items 4-5 (r397_amend_check.py)",
        "d3337a30aaf70daf90a833bc8ceb75b5082152fb": "step 7c, R398's addendum (step7c_amend_check.py)"}
FIXED = [(r"^tests/baseline/", "tests/baseline/"),
         (r"^docs/evidence/(?!T-12b/)[^/]+/", "another card's evidence"),
         (r"^docs/CONTEXT\.md$", "docs/CONTEXT.md"),
         (r"^docs/WORKFLOW\.md$", "docs/WORKFLOW.md"),
         (r"^CLAUDE\.md$", "CLAUDE.md"),
         (r"^\.claude/", ".claude/")]
SPEC_PATH = "docs/spec-v1.md"
SPEC_WHY = "docs/spec-v1.md outside the three ruled commits"
EXPECTED = "tests/host/fixtures-t12/EXPECTED.txt"
# the two changes of T-12's expectations file the plan lists (section 4's table: "`f8-after` and `k5-new` change
# reason (no longer `not yet`)", approved by R394) and R398 item 2 names ("the commit that changed each")
RULED = {("00bcfe0210c0a8b4370b5771983668ace7d83636", EXPECTED): "step 7a: k5-new's reason (step7a.md)",
         ("d3337a30aaf70daf90a833bc8ceb75b5082152fb", EXPECTED): "step 7c: f8-after's K3 (step7c.md)"}
FIXTURE = re.compile(r"^(?:target/tests|tests/host)/fixtures[^/]*/")
FIXTURE_WHY = "a committed fixture"
RUNS = re.compile(r"^docs/evidence/[^/]+/runs/")
RUNS_WHY = "a committed run"


def git(*args, check=True):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    p = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=120, env=env,
                       stdin=subprocess.DEVNULL)
    if check and p.returncode != 0:
        raise SystemExit("paths_check: git %s failed: %s" % (" ".join(args[:2]), p.stderr.decode()[:200]))
    return p


def out(*args):
    return git(*args).stdout.decode("utf-8")


def at_from(path):
    return git("cat-file", "-e", "%s:%s" % (FROM, path), check=False).returncode == 0


def checker_paths():
    for n in ast.parse(out("show", "%s:host/freeze_check.py" % BASE)).body:
        if isinstance(n, ast.Assign) and [getattr(t, "id", None) for t in n.targets] == ["CHECKER_PATHS"]:
            return tuple(ast.literal_eval(n.value))
    raise SystemExit("paths_check: no CHECKER_PATHS in host/freeze_check.py at %s" % BASE[:12])


def guarded():
    g = json.loads(out("show", "%s:tests/baseline/verdicts.json" % GATE)).get("guarded")
    if not isinstance(g, dict) or not g:
        raise SystemExit("paths_check: the baseline at %s has no guarded files" % GATE[:12])
    return tuple(sorted(g))


def rules(drop=None):
    rl = [(re.compile(rx), why) for rx, why in FIXED if why != drop]
    rl += [(re.compile("^" + re.escape(p) + "$"), "%s (guarded)" % p) for p in guarded()
           if "%s (guarded)" % p != drop]
    rl += [(re.compile("^" + re.escape(p) + ("$" if "." in os.path.basename(p) else "(/|$)")),
            "%s (CHECKER_PATHS)" % p) for p in checker_paths() if "%s (CHECKER_PATHS)" % p != drop]
    return rl


def refused(commit, status, path, rl, drop=None, known=at_from):
    """The reasons a path is refused. commit: the full hash, or None for the index or a seed."""
    why = [w for rx, w in rl if rx.search(path)]
    if path == SPEC_PATH and commit not in SPEC and drop != SPEC_WHY:
        why.append(SPEC_WHY)
    if FIXTURE.search(path) and (status != "A" or known(path)) and drop != FIXTURE_WHY:
        why.append("%s (%s)" % (FIXTURE_WHY, status))
    if RUNS.search(path) and status != "A" and drop != RUNS_WHY:
        why.append("%s (%s)" % (RUNS_WHY, status))
    return why


def changes(c):
    if c is None:
        text = out("diff", "--cached", "--name-status", "--no-renames")
    else:
        text = out("diff-tree", "--no-commit-id", "--name-status", "--no-renames", "-r", "--root", c)
    return [(l.split("\t", 1)[0][0], l.split("\t", 1)[1]) for l in text.splitlines() if l]


def seeds():
    g, c = guarded(), checker_paths()
    cases = [("M", "tests/baseline/verdicts.json", "tests/baseline/"),
             ("A", "docs/evidence/T-04d/tools/new.py", "another card's evidence"),
             ("M", "docs/CONTEXT.md", "docs/CONTEXT.md"), ("M", "docs/WORKFLOW.md", "docs/WORKFLOW.md"),
             ("M", "CLAUDE.md", "CLAUDE.md"), ("A", ".claude/x.json", ".claude/"),
             ("M", SPEC_PATH, SPEC_WHY),
             ("M", "target/tests/fixtures/f0.scn", FIXTURE_WHY), ("D", "tests/host/fixtures-t12/x.scn", FIXTURE_WHY),
             ("M", EXPECTED, FIXTURE_WHY),      # in any commit but RULED's two (a seed has no commit)
             ("M", "docs/evidence/T-12b/runs/r/serial.log", RUNS_WHY)]
    cases += [("M", p, "%s (guarded)" % p) for p in g]
    cases += [("M", p if "." in os.path.basename(p) else p + "/x.py", "%s (CHECKER_PATHS)" % p)
              for p in c]
    bad = 0
    for status, path, want in cases:
        with_rule = refused(None, status, path, rules())
        without = refused(None, status, path, rules(drop=want), drop=want)
        hit = any(w == want or w.startswith(want + " (") for w in with_rule)
        gone = not any(w == want or w.startswith(want + " (") for w in without)
        ok = hit and gone
        bad += 0 if ok else 1
        print("SEED %s %s: refused for its rule %s; with the rule taken out %s: %s" % (
            status, path, "YES" if hit else "NO", "not refused for it" if gone else "STILL REFUSED FOR IT",
            "AS WANTED" if ok else "NOT AS WANTED"))
    ok_add = refused(None, "A", "target/tests/fixtures-new/x.scn", rules(), known=lambda p: False) == []
    print("SEED A target/tests/fixtures-new/x.scn (a new fixture FROM does not have): %s" % (
        "not refused: AS WANTED" if ok_add else "REFUSED: NOT AS WANTED"))
    bad += 0 if ok_add else 1
    print("seeds=%s (%d seeds, %d not as wanted)" % ("FAIL" if bad else "PASS", len(cases) + 1, bad))
    return 1 if bad else 0


def main(argv):
    if argv == ["--seeds"]:
        return seeds()
    if argv not in ([], ["--staged"]):
        print(__doc__)
        return 2
    rl = rules()
    print("# guarded at %s: %d files; CHECKER_PATHS at %s: %s" % (GATE[:7], len(guarded()), BASE[:7],
                                                                   ", ".join(checker_paths())))
    if argv == ["--staged"]:
        ch = changes(None)
        bad = [(s, p, w) for s, p in ch for w in [refused(None, s, p, rl)] if w]
        for s, p, w in bad:
            print("REFUSED staged %s %s: %s" % (s, p, "; ".join(w)))
        print("paths_check_staged=%s (%d staged paths)" % ("FAIL" if bad else "PASS", len(ch)))
        return 1 if bad else 0
    fails = []
    branch = out("rev-parse", "--abbrev-ref", "HEAD").strip()
    master = out("rev-parse", "master").strip()
    print("branch=%s master=%s" % (branch, master[:7]))
    if branch != BRANCH:
        fails.append("the branch is %s, not %s" % (branch, BRANCH))
    if master != BASE:
        fails.append("master is %s, not %s" % (master[:12], BASE[:7]))
    for name, rev in (("BASE", BASE), ("FROM", FROM)):
        if git("merge-base", "--is-ancestor", rev, "HEAD", check=False).returncode != 0:
            fails.append("%s %s is not in HEAD's history" % (name, rev[:7]))
    builder = owner = other = paths = 0
    for line in out("log", "--reverse", "--format=%H %P\t%s", "%s..HEAD" % FROM).splitlines():
        ids, subject = line.split("\t", 1)
        c, parents = ids.split(" ")[0], ids.split(" ")[1:]
        if len(parents) != 1:
            fails.append("%s has %d parents" % (c[:7], len(parents)))
        if subject.startswith(("lead:", "owner:")):
            owner += 1
            continue
        ch = changes(c)
        if not subject.startswith(CARD + " "):
            other += 1
            touch = [p for _, p in ch if p.startswith("docs/evidence/%s/" % CARD)]
            print("OTHER %s %s (%d paths; %d under docs/evidence/%s/)" % (c[:7], subject[:60], len(ch), len(touch),
                                                                         CARD))
            if touch:
                fails.append("%s is not this card's and touches docs/evidence/%s/" % (c[:7], CARD))
            continue
        builder += 1
        paths += len(ch)
        for s, p in ch:
            if p == SPEC_PATH and c in SPEC:
                print("SPEC %s %s %s: %s" % (c[:7], s, p, SPEC[c]))
            w = refused(c, s, p, rl)
            if (c, p) in RULED:        # only the fixture rule is lifted, and only for that commit and path
                print("RULED %s %s %s: %s" % (c[:7], s, p, RULED[(c, p)]))
                w = [x for x in w if not x.startswith(FIXTURE_WHY)]
            if w:
                fails.append("%s %s %s: %s" % (c[:7], s, p, "; ".join(w)))
    for f in fails:
        print("REFUSED " + f)
    print("paths_check=%s (%d builder commits, %d paths; %d owner commits and %d other commits listed apart; base "
          "%s, from %s)" % ("FAIL" if fails else "PASS", builder, paths, owner, other, BASE[:7], FROM[:7]))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

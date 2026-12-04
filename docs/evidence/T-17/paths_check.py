#!/usr/bin/env python3
"""T-17 A1 and A8 (card "Acceptance"; plan.md section 6.7: "every builder commit's paths, refused when "Don't" names
one"), written from the card's "Don't" and scope (CLAUDE.md lesson T-16: from the plan's text, not T-16's script).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/paths_check.py [--repo DIR] [--base C]
                                                     [--from C]   defaults: this repository, 2ac2596, 44774f6
    ... paths_check.py --staged      the index's paths against HEAD, checked alike
    ... paths_check.py --seeds       the seeds, in a scratch repository at build/t17/paths-seeds (refused if it exists)
    ... paths_check.py --planted     the seeds run by a copy of this script without the card's docs/spec-v1.md rule
                                     (under build/t17/paths-planted, refused if it exists): that seed alone must be
                                     NOT AS WANTED (T2 still refuses the path; only the own-rule check sees it)

Reads git's objects and the index only (`git rev-list`, `git diff-tree`, `git diff --cached`, `git show`,
`git cat-file`), never the working tree; git runs with PATH, HOME and LC_ALL only. A1: the current branch is plant-2d,
`git rev-parse master` is BASE (2ac2596), and BASE and FROM (44774f6, the owner's commit of this card) are in HEAD's
history. Every commit from FROM (exclusive) to HEAD is listed. A commit whose subject starts with "lead:" or "owner:"
is the owner's: listed apart, not checked. One whose subject starts with "T-17 " is this card's builder commit. Any
other is listed apart and refused if it touches docs/evidence/T-17/.
Each path a T-17 builder commit (or the index, --staged) adds, changes or deletes is refused when it is one of the
card's "Don't" (each item its own rule):
  host/evidence.py; host/a6_check.py; checker/; docs/checker-rules.md; host/freeze_check.py; tests/baseline/; the
  thresholds (checker/thresholds.json); target/include/sim_trace_read.h; target/include/lab_judge.h;
  tests/host/sim_replay.c; a committed fixture (anything under target/tests/fixtures/, and under
  target/tests/fixtures2d/ any change but an added file: R361 item 5); a committed run (docs/evidence/*/runs/);
  another card's evidence (docs/evidence/<X>/, X not T-17); the runner (target/runner/); a device or contract header
  (the target/include/ headers docs/device-contract.md names at BASE); docs/device-contract.md; docs/spec-v1.md;
  docs/CONTEXT.md; docs/WORKFLOW.md; CLAUDE.md; .claude/; and CHECKER_PATHS as host/freeze_check.py states it at BASE.
Stricter than the plan's text (added here, each with a seed), from the card's scope:
  T1 any target/ path but target/include/sim_scenario.h, target/include/sim_core.h, target/sim/simd.c (scope 1-3) and
     an added file under target/tests/fixtures2d/ (R362 item 8);
  T2 any docs/ path but docs/scenario-format.md, docs/trace-format.md (scope 5) and docs/evidence/T-17/;
  T3 any host/ path (the scope names no host file);
  T4 a tests/host/ file that existed at FROM, changed or deleted, but tests/host/sim_model.py (scope 1) and
     tests/host/test_t07_grammar.py (R362 item 10): no older test is changed but the one the ruling names.
Last line: paths_check=PASS (<n> builder commits, <m> paths; <o> owner commits and <x> other commits listed apart;
base ..., from ...) or paths_check=FAIL; --staged: paths_check_staged=PASS|FAIL (<n> staged paths); --seeds:
seeds=PASS|FAIL; --planted: planted=PASS|FAIL. Exit 0 PASS, 1 FAIL, 2 bad input."""

import argparse
import ast
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CARD = "T-17"
BRANCH = "plant-2d"
BASE = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
FROM = "44774f62ca0c7e4c860e80127a752b953cdec10c"
FIX2D = "target/tests/fixtures2d/"
FIXED = [(r"^host/evidence\.py$", "host/evidence.py"),
         (r"^host/a6_check\.py$", "host/a6_check.py"),
         (r"^checker/", "checker/"),
         (r"^docs/checker-rules\.md$", "docs/checker-rules.md"),
         (r"^host/freeze_check\.py$", "host/freeze_check.py"),
         (r"^tests/baseline/", "tests/baseline/"),
         (r"^checker/thresholds\.json$", "the thresholds"),
         (r"^target/include/sim_trace_read\.h$", "target/include/sim_trace_read.h"),
         (r"^target/include/lab_judge\.h$", "target/include/lab_judge.h"),
         (r"^tests/host/sim_replay\.c$", "tests/host/sim_replay.c"),
         (r"^target/tests/fixtures/", "a committed fixture"),
         (r"^docs/evidence/[^/]+/runs/", "a committed run"),
         (r"^docs/evidence/(?!T-17/)[^/]+/", "another card's evidence"),
         (r"^target/runner/", "the runner"),
         (r"^docs/device-contract\.md$", "docs/device-contract.md"),
         (r"^docs/spec-v1\.md$", "docs/spec-v1.md"),
         (r"^docs/CONTEXT\.md$", "docs/CONTEXT.md"),
         (r"^docs/WORKFLOW\.md$", "docs/WORKFLOW.md"),
         (r"^CLAUDE\.md$", "CLAUDE.md"),
         (r"^\.claude/", ".claude/"),
         (r"^target/(?!include/sim_scenario\.h$|include/sim_core\.h$|sim/simd\.c$|tests/fixtures2d/)",
          "T1: target/ but the card's three files and fixtures2d/ (stricter)"),
         (r"^docs/(?!scenario-format\.md$|trace-format\.md$|evidence/T-17/)",
          "T2: docs/ but the two format documents and T-17's evidence (stricter)"),
         (r"^host/", "T3: host/ (stricter)")]
T4_ALLOWED = ("tests/host/sim_model.py", "tests/host/test_t07_grammar.py")


def git(repo, *args, binary=False, check=True):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    p = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, check=check, timeout=60, env=env,
                       stdin=subprocess.DEVNULL)
    return p if not check else (p.stdout if binary else p.stdout.decode("utf-8"))


def show(repo, rev, path):
    p = git(repo, "show", "%s:%s" % (rev, path), binary=True, check=False)
    return p.stdout if p.returncode == 0 else None


def exists(repo, rev, path):
    return git(repo, "cat-file", "-e", "%s:%s" % (rev, path), check=False).returncode == 0


def checker_paths(repo, base):
    src = show(repo, base, "host/freeze_check.py")
    if src is None:
        raise SystemExit("paths_check: host/freeze_check.py is not at %s" % base[:12])
    for n in ast.parse(src.decode("utf-8")).body:
        if isinstance(n, ast.Assign) and [getattr(t, "id", None) for t in n.targets] == ["CHECKER_PATHS"]:
            return tuple(ast.literal_eval(n.value))
    raise SystemExit("paths_check: no CHECKER_PATHS in host/freeze_check.py at %s" % base[:12])


def device_headers(repo, base):
    """The target/include/ headers docs/device-contract.md names at base (a header's name in its text)."""
    doc = show(repo, base, "docs/device-contract.md")
    if doc is None:
        raise SystemExit("paths_check: docs/device-contract.md is not at %s" % base[:12])
    names = sorted(set(re.findall(r"\b([a-z][a-z0-9_]*\.h)\b", doc.decode("utf-8"))))
    return [n for n in names if exists(repo, base, "target/include/" + n)]


def rules(repo, base):
    out = [(re.compile(rx), why) for rx, why in FIXED]
    for p in checker_paths(repo, base):
        out.append((re.compile("^" + re.escape(p) + ("$" if "." in os.path.basename(p) else "(/|$)")),
                    "%s (CHECKER_PATHS)" % p))
    hdrs = device_headers(repo, base)
    for h in hdrs:
        out.append((re.compile("^target/include/" + re.escape(h) + "$"), "a device or contract header"))
    return out, hdrs


def refused(repo, frm, status, path, rl):
    why = [w for rx, w in rl if rx.search(path)]
    if path.startswith(FIX2D) and status != "A":
        why.append("a committed fixture (fixtures2d/: %s, only additions)" % status)
    if path.startswith("tests/host/") and path not in T4_ALLOWED and status != "A" and exists(repo, frm, path):
        why.append("T4: a tests/host/ file of %s %s (stricter)" % (frm[:7], "changed" if status == "M" else status))
    return why


def changes(repo, c):
    """(status, path) pairs of one commit (c) or of the index against HEAD (c is None); no rename detection."""
    if c is None:
        text = git(repo, "diff", "--cached", "--name-status", "--no-renames")
    else:
        text = git(repo, "diff-tree", "--no-commit-id", "--name-status", "--no-renames", "-r", "--root", c)
    out = []
    for line in text.splitlines():
        if line:
            st, path = line.split("\t", 1)
            out.append((st[0], path))
    return out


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
    rl, hdrs = rules(repo, base)
    print("device or contract headers (docs/device-contract.md at %s): %s" % (base[:7], " ".join(hdrs) or "none"))
    bad = ["A1: " + b for b in a1(repo, base, frm)]
    for b in bad:
        print("  REFUSED %s" % b)
    n_b, n_p, n_o, n_x = 0, 0, 0, 0
    for c in git(repo, "rev-list", "--reverse", "%s..HEAD" % frm).split():
        subj = git(repo, "log", "-1", "--format=%s", c).strip()
        ch = changes(repo, c)
        if subj.startswith(("lead:", "owner:")):
            n_o += 1
            print("owner %s %s (%d paths, listed apart, not checked)" % (c[:7], subj[:70], len(ch)))
        elif not subj.startswith(CARD + " "):
            n_x += 1
            mine = [p for _, p in ch if p.startswith("docs/evidence/%s/" % CARD)]
            print("other %s %s (%d paths; not a %s builder commit; in %s's evidence: %d)" % (
                c[:7], subj[:60], len(ch), CARD, CARD, len(mine)))
            for p in mine:
                print("  REFUSED %s (another card's commit in %s's evidence)" % (p, CARD))
                bad.append((c, p))
        else:
            n_b += 1
            n_p += len(ch)
            hits = [(p, refused(repo, frm, st, p, rl)) for st, p in ch]
            hits = [(p, w) for p, w in hits if w]
            print("builder %s %s: %d paths, %d refused" % (c[:7], subj[:70], len(ch), len(hits)))
            for st, p in ch:
                print("  %s %s" % (st, p))
            for p, why in hits:
                print("  REFUSED %s (%s)" % (p, "; ".join(why)))
                bad.append((c, p))
    print("paths_check=%s (%d builder commits, %d paths; %d owner commits and %d other commits listed apart; "
          "base %s, from %s)" % ("PASS" if not bad else "FAIL", n_b, n_p, n_o, n_x, base[:7], frm[:7]))
    return 0 if not bad else 1


def staged(repo, base, frm):
    base = git(repo, "rev-parse", "--verify", base + "^{commit}").strip()
    frm = git(repo, "rev-parse", "--verify", frm + "^{commit}").strip()
    rl, _ = rules(repo, base)
    ch = changes(repo, None)
    hits = [(p, refused(repo, frm, st, p, rl)) for st, p in ch]
    hits = [(p, w) for p, w in hits if w]
    for st, p in ch:
        print("  staged %s %s" % (st, p))
    for p, why in hits:
        print("  REFUSED %s (%s)" % (p, "; ".join(why)))
    good = not hits and ch
    print("paths_check_staged=%s (%d staged paths)" % ("PASS" if good else "FAIL", len(ch)))
    return 0 if good else 1


def seeds():
    d = os.path.join(REPO, "build", "t17", "paths-seeds")
    if os.path.lexists(d):
        sys.exit("paths_check: build/t17/paths-seeds exists")
    os.makedirs(d)
    git(d, "init", "-q", "-b", "master")
    git(d, "config", "user.email", "seed@example.invalid")
    git(d, "config", "user.name", "seed")

    def write(p, text):
        full = os.path.join(d, p)
        os.makedirs(os.path.dirname(full) or d, exist_ok=True)
        with open(full, "w") as f:
            f.write(text)

    def commit(subj, *ps):
        git(d, "add", "-A", "--", *ps)
        git(d, "commit", "-q", "-m", subj)
        return git(d, "rev-parse", "HEAD").strip()

    def run(base, frm, *extra):
        return subprocess.run([sys.executable, "-I", "-B", os.path.realpath(__file__), "--repo", d, "--base", base,
                               "--from", frm] + list(extra), capture_output=True, text=True, timeout=120,
                              stdin=subprocess.DEVNULL).stdout

    write("host/freeze_check.py", 'CHECKER_PATHS = ("checker", "docs/checker-rules.md", "host/evidence.py", '
                                  '"host/a6_check.py")\n')
    write("docs/device-contract.md", "The motor's header is sim_motor.h; fcntl.h is a system header.\n")
    old = ["target/include/sim_motor.h", "target/tests/fixtures/f0.scn", "tests/host/test_sim_core.py",
           "tests/host/sim_model.py", "tests/host/test_t07_grammar.py", "target/include/sim_core.h"]
    for p in old:
        write(p, "old\n")
    base = commit("owner: base", "host/freeze_check.py", "docs/device-contract.md", *old)
    git(d, "switch", "-q", "-c", BRANCH)
    write("docs/tasks/T-17.md", "card\n")
    frm = commit("lead: the card", "docs/tasks/T-17.md")
    write(FIX2D + "a.scn", "a\n")
    start = commit("T-17 fixture", FIX2D + "a.scn")
    ok = True

    def has_reason(out, path, why):
        """The path's REFUSED line names the rule why among its reasons (a reason ending ": " is a prefix)."""
        head = "  REFUSED %s (" % path
        line = next((l for l in out.splitlines() if l.startswith(head) and l.endswith(")")), None)
        reasons = line[len(head):-1].split("; ") if line else []
        return any(r == why or (why.endswith(": ") and r.startswith(why)) for r in reasons)

    def expect(name, out, want, fail=True, cond=True):
        nonlocal ok
        got = cond and all(w in out for w in want) and (("paths_check=FAIL" in out) if fail else
                                                         ("paths_check=PASS" in out))
        ok = ok and got
        print("seed %s: %s" % (name, ("refused" if fail else "passes") if got else "NOT AS WANTED: " + out[-400:]))

    planted = [("host/evidence.py", "host/evidence.py"), ("host/a6_check.py", "host/a6_check.py"),
               ("checker/check.py", "checker/"), ("docs/checker-rules.md", "docs/checker-rules.md"),
               ("host/freeze_check.py", "host/freeze_check.py"), ("tests/baseline/verdicts.json", "tests/baseline/"),
               ("checker/thresholds.json", "the thresholds"),
               ("target/include/sim_trace_read.h", "target/include/sim_trace_read.h"),
               ("target/include/lab_judge.h", "target/include/lab_judge.h"),
               ("tests/host/sim_replay.c", "tests/host/sim_replay.c"),
               ("target/tests/fixtures/f0.scn", "a committed fixture"),
               ("target/tests/fixtures/f9.scn", "a committed fixture"),
               ("docs/evidence/T-17/runs/r1/serial.log", "a committed run"),
               ("docs/evidence/T-16/note.md", "another card's evidence"),
               ("target/runner/runner.c", "the runner"),
               ("target/include/sim_motor.h", "a device or contract header"),
               ("docs/device-contract.md", "docs/device-contract.md"), ("docs/spec-v1.md", "docs/spec-v1.md"),
               ("docs/CONTEXT.md", "docs/CONTEXT.md"), ("docs/WORKFLOW.md", "docs/WORKFLOW.md"),
               ("CLAUDE.md", "CLAUDE.md"), (".claude/settings.json", ".claude/"),
               ("target/include/sim_marks.h", "T1: "), ("docs/hero.md", "T2: "), ("host/replay.py", "T3: "),
               ("tests/host/test_sim_core.py", "T4: ")]
    for i, (p, why) in enumerate(planted):
        write(p, "seed %d\n" % i)
        commit("T-17 seed %d" % i, p)
        out = run(base, frm)
        expect(p, out, ["REFUSED %s (" % p], cond=has_reason(out, p, why))
        git(d, "reset", "-q", "--hard", start)
    # a committed fixtures2d file changed, and deleted; an older tests/host file deleted
    write(FIX2D + "a.scn", "changed\n")
    commit("T-17 fixture changed", FIX2D + "a.scn")
    expect("fixtures2d file changed", run(base, frm), ["REFUSED %sa.scn (a committed fixture (fixtures2d/: M" % FIX2D])
    git(d, "reset", "-q", "--hard", start)
    git(d, "rm", "-q", "--", FIX2D + "a.scn")
    git(d, "commit", "-q", "-m", "T-17 fixture deleted")
    expect("fixtures2d file deleted", run(base, frm), ["REFUSED %sa.scn (a committed fixture (fixtures2d/: D" % FIX2D])
    git(d, "reset", "-q", "--hard", start)
    git(d, "rm", "-q", "--", "tests/host/test_sim_core.py")
    git(d, "commit", "-q", "-m", "T-17 test deleted")
    expect("older test deleted (T4)", run(base, frm), ["REFUSED tests/host/test_sim_core.py (T4: "])
    git(d, "reset", "-q", "--hard", start)
    # another commit in T-17's evidence
    write("docs/evidence/T-17/x.md", "x\n")
    commit("T-18 red", "docs/evidence/T-17/x.md")
    expect("another commit in T-17's evidence", run(base, frm),
           ["REFUSED docs/evidence/T-17/x.md (another card's commit in T-17's evidence)"])
    git(d, "reset", "-q", "--hard", start)
    # A1: master moved; another branch
    git(d, "switch", "-q", "master")
    write("docs/evidence/T-17/m.md", "m\n")
    commit("T-17 on master", "docs/evidence/T-17/m.md")
    git(d, "switch", "-q", BRANCH)
    expect("master moved (A1)", run(base, frm), ["REFUSED A1: master is"])
    git(d, "switch", "-q", "master")
    git(d, "reset", "-q", "--hard", base)
    git(d, "switch", "-q", BRANCH)
    git(d, "switch", "-q", "-c", "other")
    expect("another branch (A1)", run(base, frm), ["REFUSED A1: the current branch is 'other'"])
    git(d, "switch", "-q", BRANCH)
    git(d, "branch", "-q", "-D", "other")
    # the control: the card's own paths (as its commits hold them), an owner commit, a file this card added and then
    # changed, the two older test files the card may change
    write("CLAUDE.md", "owner\n")
    commit("lead: a ruling", "CLAUDE.md")
    for p in ("target/include/sim_core.h", "target/include/sim_scenario.h", "target/sim/simd.c",
              FIX2D + "b.scn", "tests/host/sim_model.py", "tests/host/test_t07_grammar.py",
              "tests/host/test_t17_x.py", "docs/scenario-format.md", "docs/trace-format.md",
              "docs/evidence/T-17/plan.md", "locks/card"):
        write(p, "card\n")
    commit("T-17 step", "target", "tests", "docs", "locks")
    write("tests/host/test_t17_x.py", "changed\n")
    commit("T-17 step 2b", "tests/host/test_t17_x.py")
    expect("control", run(base, frm), ["paths_check=PASS (3 builder commits, 13 paths; 1 owner commits and 0 other",
                                       "device or contract headers (docs/device-contract.md at %s): sim_motor.h"
                                       % base[:7]], fail=False)
    # --staged: T-17 evidence passes; docs/WORKFLOW.md and a changed fixtures2d file are refused
    write("docs/evidence/T-17/report.md", "r\n")
    git(d, "add", "--", "docs/evidence/T-17/report.md")
    out = run(base, frm, "--staged")
    good = "paths_check_staged=PASS (1 staged paths)" in out
    write("docs/WORKFLOW.md", "w\n")
    write(FIX2D + "a.scn", "changed\n")
    git(d, "add", "--", "docs/WORKFLOW.md", FIX2D + "a.scn")
    out2 = run(base, frm, "--staged")
    good = (good and "REFUSED docs/WORKFLOW.md (docs/WORKFLOW.md" in out2
            and "REFUSED %sa.scn (a committed fixture" % FIX2D in out2 and "paths_check_staged=FAIL" in out2)
    ok = ok and good
    print("seed --staged (T-17 evidence passes; docs/WORKFLOW.md and a changed fixtures2d file staged are refused): "
          "%s" % ("as wanted" if good else "NOT AS WANTED: " + out[-200:] + " | " + out2[-300:]))
    print("seeds=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def planted():
    d = os.path.join(REPO, "build", "t17", "paths-planted")
    if os.path.lexists(d):
        sys.exit("paths_check: build/t17/paths-planted exists")
    rule = '         (r"^docs/spec-v1\\.md$", "docs/spec-v1.md"),\n'
    text = open(os.path.realpath(__file__), encoding="utf-8").read()
    if text.count(rule) != 1:
        print("planted: refusing: the rule line occurs %d times" % text.count(rule))
        return 2
    copy = os.path.join(d, "docs", "evidence", "T-17", "paths_check.py")
    os.makedirs(os.path.dirname(copy))
    with open(copy, "w", encoding="utf-8") as f:
        f.write(text.replace(rule, ""))
    print("planted: the copy without the line %r" % rule.strip())
    out = subprocess.run([sys.executable, "-I", "-B", copy, "--seeds"], capture_output=True, text=True, timeout=600,
                         stdin=subprocess.DEVNULL).stdout
    print(out, end="")
    bad = [l for l in out.splitlines() if "NOT AS WANTED" in l]
    good = (len(bad) == 1 and bad[0].startswith("seed docs/spec-v1.md: NOT AS WANTED")
            and out.splitlines()[-1] == "seeds=FAIL")
    print("planted=%s (seeds NOT AS WANTED: %d, %s)" % ("PASS" if good else "FAIL", len(bad),
                                                         ", ".join(l.split(":")[0] for l in bad) or "none"))
    return 0 if good else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--from", dest="frm", default=FROM)
    ap.add_argument("--seeds", action="store_true")
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--planted", action="store_true")
    a = ap.parse_args()
    sys.exit(seeds() if a.seeds else planted() if a.planted else staged(a.repo, a.base, a.frm) if a.staged
             else check(a.repo, a.base, a.frm))

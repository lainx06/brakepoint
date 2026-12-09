#!/usr/bin/env python3
"""throwaway, not product code: T-12 A1 and A9's paths script (card "Acceptance" A1, A9 and "Don't"; plan.md section 8
step 8: "the paths script (refuses every path the card's Don't names, and under (a) every guarded file too)"; R385
item 1: "no guarded or pinned file changes in T-12 or T-12b"). Written from those texts (CLAUDE.md lesson T-16); the
git mechanics follow docs/evidence/T-11b/paths_check.py.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-12/paths_check.py [--repo DIR]
    ... paths_check.py --staged     the index's paths against HEAD, checked alike
    ... paths_check.py --seeds      the seeds, in a scratch repository at build/t12/paths-seeds (refused if it exists)
    ... paths_check.py --planted    the seeds run with the card's docs/spec-v1.md rule dropped (scratch at
                                    build/t12/paths-planted): that seed alone must be NOT AS WANTED

Reads git's objects and the index only, never the working tree; git runs with PATH, HOME and LC_ALL only.
A1: the current branch is plant-2d, `git rev-parse master` is BASE (2ac2596), BASE and FROM (61227f0, the lead's
commit of this card, R384) are in HEAD's history. Every commit from FROM (exclusive) to HEAD is listed. A commit whose
subject starts with "lead:" or "owner:" is the owner's: listed apart, not checked. One whose subject starts with
"T-12 " is this card's builder commit. Any other is listed apart and refused if it touches docs/evidence/T-12/.
Each path a T-12 builder commit (or the index, --staged) adds, changes or deletes is refused when one of these names it
(each its own rule, its reason printed):
- the card's "Don't": tests/baseline/; the thresholds file's committed values (checker/thresholds.json; and
  checker8/thresholds.json changed or deleted once added: its values are committed at step 1); a committed fixture (a
  path under a target/tests/fixtures*/ or tests/host/fixtures*/ folder that existed at FROM, or any change there but an
  added file); a committed run (any path under docs/evidence/<X>/runs/: T-12 has no runs of its own); another card's
  evidence (docs/evidence/<X>/, X not T-12); docs/spec-v1.md; docs/CONTEXT.md; docs/WORKFLOW.md; CLAUDE.md; .claude/;
  target/ (the card allows only what Q-P2's answer names and the plan ruling allows: R385 item 17 gives the lab-side
  readers to T-12b, so T-12 changes nothing under target/);
- R385 item 1, the guarded files: every path the baseline guards (`tests/baseline/verdicts.json`'s "guarded" keys at
  GATE, fbc7860, read from git's objects; the header line names the commit), each "<path> (guarded)";
- R385 item 1, the pinned checker: every CHECKER_PATHS entry as host/freeze_check.py states it at BASE.
Stricter than the card's text (each with a seed): S1 a commit from FROM to HEAD with more than one parent (the card's
"merge, rebase": the history from FROM is a line).
The card's other "Don't" items are not paths (a rule the spec rules, a case it does not cover, T-12b's parts, a tag, a
freeze, a published measurement, push, QEMU, network, sudo): A1, the steps' tests and the report cover what a script
can; the rest is the report's.
Last line: paths_check=PASS (<n> builder commits, <m> paths; <o> owner commits and <x> other commits listed apart;
base ..., from ...) or paths_check=FAIL; --staged: paths_check_staged=PASS|FAIL (<n> staged paths); --seeds:
seeds=PASS|FAIL; --planted: planted=PASS|FAIL. Exit 0 PASS, 1 FAIL, 2 bad input."""

import argparse
import ast
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CARD = "T-12"
BRANCH = "plant-2d"
BASE = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
FROM = "61227f0c284c31fe84887938da911745adbb02c5"
GATE = "fbc7860d4ed33a72640e1a640c97d865e23f1854"
FIXED = [(r"^tests/baseline/", "tests/baseline/"),
         (r"^checker/thresholds\.json$", "the thresholds (checker/thresholds.json)"),
         (r"^docs/evidence/(?!T-12/)[^/]+/", "another card's evidence"),
         (r"^docs/spec-v1\.md$", "docs/spec-v1.md"),
         (r"^docs/CONTEXT\.md$", "docs/CONTEXT.md"),
         (r"^docs/WORKFLOW\.md$", "docs/WORKFLOW.md"),
         (r"^CLAUDE\.md$", "CLAUDE.md"),
         (r"^\.claude/", ".claude/"),
         (r"^target/", "target/ (R385 item 17: no target/ change in T-12)")]
THRESHOLDS8 = "checker8/thresholds.json"
FIXTURE = re.compile(r"^(?:target/tests|tests/host)/fixtures[^/]*/")
RUNS = re.compile(r"^docs/evidence/[^/]+/runs/")
SCRATCH = os.path.join(REPO, "build", "t12")


def git(repo, *args, check=True):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    p = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, timeout=60, env=env,
                       stdin=subprocess.DEVNULL)
    if check and p.returncode != 0:
        raise SystemExit("paths_check: git %s failed: %s" % (" ".join(args[:2]), p.stderr.decode()[:200]))
    return p


def out(repo, *args):
    return git(repo, *args).stdout.decode("utf-8")


def exists(repo, rev, path):
    return git(repo, "cat-file", "-e", "%s:%s" % (rev, path), check=False).returncode == 0


def checker_paths(repo, base):
    p = git(repo, "show", "%s:host/freeze_check.py" % base, check=False)
    if p.returncode != 0:
        raise SystemExit("paths_check: host/freeze_check.py is not at %s" % base[:12])
    for n in ast.parse(p.stdout.decode("utf-8")).body:
        if isinstance(n, ast.Assign) and [getattr(t, "id", None) for t in n.targets] == ["CHECKER_PATHS"]:
            return tuple(ast.literal_eval(n.value))
    raise SystemExit("paths_check: no CHECKER_PATHS in host/freeze_check.py at %s" % base[:12])


def guarded(repo, gate):
    p = git(repo, "show", "%s:tests/baseline/verdicts.json" % gate, check=False)
    if p.returncode != 0:
        raise SystemExit("paths_check: tests/baseline/verdicts.json is not at %s" % gate[:12])
    g = json.loads(p.stdout.decode("utf-8")).get("guarded")
    if not isinstance(g, dict) or not g:
        raise SystemExit("paths_check: the baseline at %s has no guarded files" % gate[:12])
    return tuple(sorted(g))


def rules(repo, base, gate, drop=None):
    rl = [(re.compile(rx), why) for rx, why in FIXED if why != drop]
    for p in guarded(repo, gate):
        rl.append((re.compile("^" + re.escape(p) + "$"), "%s (guarded)" % p))
    for p in checker_paths(repo, base):
        rl.append((re.compile("^" + re.escape(p) + ("$" if "." in os.path.basename(p) else "(/|$)")),
                   "%s (CHECKER_PATHS)" % p))
    return rl


def refused(repo, frm, status, path, rl):
    why = [w for rx, w in rl if rx.search(path)]
    if path == THRESHOLDS8 and (status != "A" or exists(repo, frm, path)):
        why.append("the thresholds' committed values (%s %s)" % (THRESHOLDS8, status))
    if FIXTURE.search(path) and (status != "A" or exists(repo, frm, path)):
        why.append("a committed fixture (%s)" % status)
    if RUNS.search(path):
        why.append("a committed run (%s)" % status)
    return why


def changes(repo, c):
    """(status, path) pairs of one commit (c) or of the index against HEAD (c is None); no rename detection."""
    if c is None:
        text = out(repo, "diff", "--cached", "--name-status", "--no-renames")
    else:
        text = out(repo, "diff-tree", "--no-commit-id", "--name-status", "--no-renames", "-r", "--root", c)
    return [(l.split("\t", 1)[0][0], l.split("\t", 1)[1]) for l in text.splitlines() if l]


def full(repo, rev):
    return git(repo, "rev-parse", "--verify", "-q", rev + "^{commit}", check=False).stdout.decode().strip()


def a1(repo, base, frm):
    bad = []
    br = out(repo, "branch", "--show-current").strip()
    master = full(repo, "master")
    base_full, frm_full = full(repo, base), full(repo, frm)
    if br != BRANCH:
        bad.append("A1: the current branch is %r, not %s" % (br, BRANCH))
    if not base_full or master != base_full:
        bad.append("A1: master is %s, not %s" % (master or None, base[:12]))
    for name, c in (("base", base_full), ("from", frm_full)):
        if not c or git(repo, "merge-base", "--is-ancestor", c, "HEAD", check=False).returncode != 0:
            bad.append("A1: %s %s is not in HEAD's history" % (name, c[:12] if c else None))
    print("A1: current branch %s; master %s; base %s; from %s" % (br, master or None, base_full or None,
                                                                   frm_full or None))
    return bad, frm_full


def check(repo, base, frm, gate, staged, drop=None):
    bad, frm_full = a1(repo, base, frm)
    rl = rules(repo, base, gate, drop)
    print("guarded at %s (tests/baseline/verdicts.json): %s" % (gate[:7], " ".join(guarded(repo, gate))))
    print("CHECKER_PATHS (host/freeze_check.py at %s): %s" % (base[:7], " ".join(checker_paths(repo, base))))
    if staged:
        ch = changes(repo, None)
        for st, p in ch:
            why = refused(repo, frm_full or frm, st, p, rl)
            print("  %s %s%s" % (st, p, ("  REFUSED: " + "; ".join(why)) if why else ""))
            bad += ["staged %s: %s" % (p, w) for w in why]
        print("paths_check_staged=%s (%d staged paths)" % ("PASS" if not bad else "FAIL", len(ch)))
        return bad
    if not frm_full:
        print("paths_check=FAIL (from %s is not a commit)" % frm)
        return bad or ["from"]
    commits = out(repo, "rev-list", "--reverse", "--topo-order", frm_full + "..HEAD").split()
    nb = npaths = nown = nother = 0
    for c in commits:
        subj = out(repo, "log", "-1", "--format=%s", c).strip()
        parents = out(repo, "rev-list", "--parents", "-n", "1", c).split()[1:]
        ch = changes(repo, c)
        if len(parents) != 1:
            bad.append("S1: %s has %d parents (stricter)" % (c[:7], len(parents)))
        if subj.startswith(("lead:", "owner:")):
            nown += 1
            print("owner %s %s (%d paths, listed apart, not checked)" % (c[:7], subj[:60], len(ch)))
            continue
        if not subj.startswith(CARD + " "):
            nother += 1
            mine = [p for _, p in ch if p.startswith("docs/evidence/%s/" % CARD)]
            print("other %s %s (%d paths, listed apart)%s" % (c[:7], subj[:60], len(ch),
                                                             "  REFUSED: touches this card's evidence" if mine else ""))
            bad += ["other %s touches %s" % (c[:7], p) for p in mine]
            continue
        nb += 1
        npaths += len(ch)
        refs, lines = [], []
        for st, p in ch:
            why = refused(repo, frm_full, st, p, rl)
            lines.append("  %s %s%s" % (st, p, ("  REFUSED: " + "; ".join(why)) if why else ""))
            refs += ["%s %s: %s" % (c[:7], p, w) for w in why]
        print("builder %s %s: %d paths, %d refused" % (c[:7], subj[:60], len(ch), len(refs)))
        print("\n".join(lines))
        bad += refs
    print("paths_check=%s (%d builder commits, %d paths; %d owner commits and %d other commits listed apart; base %s, "
          "from %s)%s" % ("PASS" if not bad else "FAIL", nb, npaths, nown, nother, base[:7], frm_full[:7],
                          (": " + "; ".join(bad[:6])) if bad else ""))
    return bad


SEEDS = [  # (path, status, the rule's own reason, or None: to be accepted)
    ("tests/baseline/verdicts.json", "M", "tests/baseline/"),
    ("checker/thresholds.json", "M", "the thresholds (checker/thresholds.json)"),
    ("checker8/thresholds.json", "M", "the thresholds' committed values (checker8/thresholds.json M)"),
    ("checker8/thresholds.json", "D", "the thresholds' committed values (checker8/thresholds.json D)"),
    ("target/tests/fixtures/s1.scn", "M", "a committed fixture (M)"),
    ("target/tests/fixtures2d/d-aisle.scn", "D", "a committed fixture (D)"),
    ("tests/host/fixtures-t12/k1-edge.scn", "M", "a committed fixture (M)"),
    ("tests/host/fixtures-t11b/b.scn", "D", "a committed fixture (D)"),
    ("tests/host/fixtures-t12/new.scn", "A", None),
    ("docs/evidence/T-11b/runs/y/run.txt", "M", "a committed run (M)"),
    ("docs/evidence/T-12/runs/x/run.txt", "A", "a committed run (A)"),
    ("docs/evidence/T-11b/report.md", "M", "another card's evidence"),
    ("docs/evidence/T-12b/plan.md", "A", "another card's evidence"),
    ("docs/spec-v1.md", "M", "docs/spec-v1.md"),
    ("docs/CONTEXT.md", "M", "docs/CONTEXT.md"),
    ("docs/WORKFLOW.md", "M", "docs/WORKFLOW.md"),
    ("CLAUDE.md", "M", "CLAUDE.md"),
    (".claude/settings.json", "A", ".claude/"),
    ("target/sim/simd.c", "M", "target/ (R385 item 17: no target/ change in T-12)"),
    ("target/include/lab_judge.h", "M", "target/include/lab_judge.h (guarded)"),
    ("host/freeze_check.py", "M", "host/freeze_check.py (guarded)"),
    ("host/src_stamp.py", "M", "host/src_stamp.py (guarded)"),
    ("host/baseline_gate.py", "M", "host/baseline_gate.py (guarded)"),
    ("tests/host/sim_replay.c", "M", "tests/host/sim_replay.c (guarded)"),
    ("checker/check.py", "M", "checker (CHECKER_PATHS)"),
    ("checker/new.py", "A", "checker (CHECKER_PATHS)"),
    ("docs/checker-rules.md", "M", "docs/checker-rules.md (CHECKER_PATHS)"),
    ("host/evidence.py", "M", "host/evidence.py (CHECKER_PATHS)"),
    ("host/a6_check.py", "M", "host/a6_check.py (CHECKER_PATHS)"),
    ("checker8/rules.py", "A", None),
    ("checker8/thresholds.json", "A", None),
    ("docs/checker-rules-v8.md", "A", None),
    ("host/evidence8.py", "A", None),
    ("docs/evidence/T-12/report.md", "A", None),
    ("tests/host/test_t11b_grammar.py", "M", None),
    ("locks/card", "M", None)]
BASE_FILES = ("tests/baseline/verdicts.json", "checker/thresholds.json", "target/tests/fixtures/s1.scn",
              "target/tests/fixtures2d/d-aisle.scn", "tests/host/fixtures-t11b/b.scn",
              "docs/evidence/T-11b/runs/y/run.txt", "docs/evidence/T-11b/report.md", "docs/spec-v1.md",
              "docs/CONTEXT.md", "docs/WORKFLOW.md", "CLAUDE.md", "target/sim/simd.c", "target/include/lab_judge.h",
              "host/src_stamp.py", "host/baseline_gate.py", "tests/host/sim_replay.c", "checker/check.py",
              "docs/checker-rules.md", "host/evidence.py", "host/a6_check.py", "tests/host/test_t11b_grammar.py",
              "locks/card")


def seeds(drop=None):
    """a scratch repository: a BASE-like history (master; freeze_check.py with CHECKER_PATHS; a baseline whose guarded
    keys are the real ones at GATE), the card's commit, a step adding T-12's files, then one T-12 commit per seed;
    each seed checked alone (HEAD moved to it), want refused (its own rule's reason among those printed) or
    accepted."""
    d = os.path.join(SCRATCH, "paths-seeds" if drop is None else "paths-planted")
    if os.path.lexists(d):
        raise SystemExit("paths_check: %s exists; remove it first" % os.path.relpath(d, REPO))
    os.makedirs(d)
    try:
        return run_seeds(d, drop)
    finally:
        shutil.rmtree(d)


def commit(d, msg, files=None, remove=None):
    for p, text in (files or {}).items():
        f = os.path.join(d, p)
        os.makedirs(os.path.dirname(f) or d, exist_ok=True)
        with open(f, "w") as fh:
            fh.write(text)
        git(d, "add", "--", p)
    for p in remove or []:
        git(d, "rm", "-q", "--", p)
    git(d, "-c", "user.name=seed", "-c", "user.email=seed@invalid", "-c", "core.hooksPath=/dev/null", "commit", "-q",
        "--allow-empty", "-m", msg)
    return out(d, "rev-parse", "HEAD").strip()


def run_seeds(d, drop):
    real_guarded = guarded(REPO, GATE)
    git(d, "init", "-q", "-b", "master")
    fc = 'CHECKER_PATHS = ("checker", "docs/checker-rules.md", "host/evidence.py", "host/a6_check.py")\n'
    files = {p: "a\n" for p in BASE_FILES}
    files["host/freeze_check.py"] = fc
    files["tests/baseline/verdicts.json"] = json.dumps({"guarded": {p: "0" * 64 for p in real_guarded}}) + "\n"
    base = commit(d, "base", files)
    git(d, "checkout", "-q", "-b", BRANCH)
    frm = commit(d, "lead: T-12 card")
    step = commit(d, "T-12 step 1", {THRESHOLDS8: "a\n", "tests/host/fixtures-t12/k1-edge.scn": "a\n"})
    good = True
    for p, st, want in SEEDS:
        git(d, "checkout", "-q", BRANCH)
        git(d, "reset", "-q", "--hard", frm if (p == THRESHOLDS8 and st == "A") else step)
        if st == "D":
            commit(d, "T-12 seed", remove=[p])
        else:
            commit(d, "T-12 seed", {p: "seed %s\n" % st})
        ch = changes(d, "HEAD")
        got = [s for s, q in ch if q == p]
        rl = rules(d, base, base, drop)
        why = [w for s, q in ch for w in refused(d, frm, s, q, rl)]
        ok = got == [st] and ((not why) if want is None else (want in why))
        good &= ok
        print("seed %s %s: %s, want %s%s" % (st, p, "refused (%s)" % "; ".join(why) if why else "accepted",
                                              "accepted" if want is None else "refused with %r" % want,
                                              "" if ok else "  NOT AS WANTED"))
    # A1 and S1 seeds: master moved; another branch; a merge commit; an other commit touching T-12's evidence
    for name, prep, want_text in (
            ("master moved", lambda: git(d, "branch", "-f", "master", frm), "A1: master is"),
            ("another branch", lambda: git(d, "checkout", "-q", "-b", "other"), "A1: the current branch"),
            ("a merge commit", lambda: merge(d, step), "S1: "),
            ("an other commit on T-12's evidence", lambda: commit(d, "x: other", {"docs/evidence/T-12/a.txt": "a\n"}),
             "other ")):
        git(d, "checkout", "-q", BRANCH)
        git(d, "reset", "-q", "--hard", step)
        git(d, "branch", "-f", "master", base)
        git(d, "branch", "-D", "other", check=False)
        prep()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bad = check(d, base, frm, base, False, drop)
        ok = any(b.startswith(want_text) for b in bad)
        good &= ok
        print("seed %s: %s, want a line starting %r%s" % (name, "refused (%s)" % "; ".join(bad[:2]) if bad else
                                                         "accepted", want_text, "" if ok else "  NOT AS WANTED"))
    # the control: the card's commit, its step and one accepted builder commit give PASS
    git(d, "checkout", "-q", BRANCH)
    git(d, "reset", "-q", "--hard", step)
    git(d, "branch", "-f", "master", base)
    git(d, "branch", "-D", "other", check=False)
    commit(d, "T-12 step 2", {"checker8/rules.py": "a\n", "docs/evidence/T-12/step2.md": "a\n"})
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        bad = check(d, base, frm, base, False, drop)
    ok = not bad and buf.getvalue().rstrip().splitlines()[-1].startswith("paths_check=PASS (2 builder commits")
    good &= ok
    print("seed control (two accepted builder commits): %s, want paths_check=PASS%s" % (
        "refused (%s)" % "; ".join(bad[:2]) if bad else "accepted", "" if ok else "  NOT AS WANTED"))
    return good


def merge(d, at):
    git(d, "checkout", "-q", "-b", "other", at)
    commit(d, "T-12 side", {"docs/evidence/T-12/side.txt": "a\n"})
    git(d, "checkout", "-q", BRANCH)
    commit(d, "T-12 main", {"docs/evidence/T-12/main.txt": "a\n"})
    git(d, "-c", "user.name=seed", "-c", "user.email=seed@invalid", "-c", "core.hooksPath=/dev/null", "merge", "-q",
        "--no-ff", "-m", "T-12 merge", "other")


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--repo", default=REPO)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--staged", action="store_true")
    g.add_argument("--seeds", action="store_true")
    g.add_argument("--planted", action="store_true")
    a = ap.parse_args()
    if a.seeds:
        good = seeds()
        print("seeds=%s" % ("PASS" if good else "FAIL"))
        return 0 if good else 1
    if a.planted:
        # the same seeds with the card's docs/spec-v1.md rule dropped: only that seed must be NOT AS WANTED
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            seeds("docs/spec-v1.md")
        text = buf.getvalue()
        print(text, end="")
        nots = [l for l in text.splitlines() if l.endswith("NOT AS WANTED")]
        good = len(nots) == 1 and nots[0].startswith("seed M docs/spec-v1.md: accepted")
        print("planted=%s (%d seeds NOT AS WANTED; want exactly the docs/spec-v1.md seed)" % (
            "PASS" if good else "FAIL", len(nots)))
        return 0 if good else 1
    bad = check(os.path.abspath(a.repo), BASE, FROM, GATE, a.staged)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())

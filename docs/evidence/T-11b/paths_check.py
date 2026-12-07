#!/usr/bin/env python3
"""throwaway, not product code: T-11b A1 and A8 (card "Acceptance" and "Don't"; plan.md section 10 step 6 ("T-11's
rules with this card's paths") and section 12), from docs/evidence/T-11/paths_check.py with this card's paths, its
card commit and one rule more (S2); the rules were checked against this card's "Don't" text (CLAUDE.md lesson T-16).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/paths_check.py [--repo DIR]
    ... paths_check.py --staged     the index's paths against HEAD, checked alike
    ... paths_check.py --seeds      the seeds, in a scratch repository at build/t11b/paths-seeds (refused if it exists)
    ... paths_check.py --planted    the seeds run by a copy of this script without the card's docs/spec-v1.md rule
                                    (under build/t11b/paths-planted, refused if it exists): that seed alone must be NOT
                                    AS WANTED

Reads git's objects and the index only (`git rev-list`, `git diff-tree`, `git diff --cached`, `git show`,
`git cat-file`, `git rev-parse`, `git branch --show-current`), never the working tree; git runs with PATH, HOME and
LC_ALL only. A1: the current branch is plant-2d, `git rev-parse master` is BASE (2ac2596), BASE and FROM (3db8b75, the
lead's commit of this card, R373) are in HEAD's history. Every commit from FROM (exclusive) to HEAD is listed. A
commit whose subject starts with "lead:" or "owner:" is the owner's: listed apart, not checked. One whose subject
starts with "T-11b " is this card's builder commit. Any other is listed apart and refused if it touches
docs/evidence/T-11b/.
Each path a T-11b builder commit (or the index, --staged) adds, changes or deletes is refused when the card's "Don't"
names it (each item its own rule): every CHECKER_PATHS entry as host/freeze_check.py states it at BASE;
host/freeze_check.py; tests/baseline/; the thresholds (checker/thresholds.json); target/include/lab_judge.h;
target/include/sim_trace_read.h; tests/host/sim_replay.c; a committed fixture (a path under a target/tests/fixtures*/
folder that existed at FROM, or any change there but an added file: step 5 added fixtures-t11b/, none edited); a
committed run (a path under docs/evidence/<X>/runs/ but a file added under docs/evidence/T-11b/runs/, step 6's
copies); another card's evidence (docs/evidence/<X>/, X not T-11b); docs/spec-v1.md; docs/CONTEXT.md;
docs/WORKFLOW.md; CLAUDE.md; .claude/.
Stricter than the card's text (added here, each with a seed): S1 a commit from FROM to HEAD with more than one parent
(the card's "merge, rebase": the history from FROM is a line); S2 a T-11b builder commit after STEP5 (9e61a3c, step 5's
commit) that touches target/ (NEXT 105 item 4: "Do not touch target/ after step 5's commit"); --staged applies S2 too
when STEP5 is in HEAD's history.
The card's other "Don't" items are not paths (a rule of the 2D plant, a v4 behaviour a client can see, a verdict,
master, push, QEMU, network, sudo): A7's identities, the steps' tests and A1 cover what a script can; the rest is the
report's.
Last line: paths_check=PASS (<n> builder commits, <m> paths; <o> owner commits and <x> other commits listed apart;
base ..., from ...) or paths_check=FAIL; --staged: paths_check_staged=PASS|FAIL (<n> staged paths); --seeds:
seeds=PASS|FAIL; --planted: planted=PASS|FAIL. Exit 0 PASS, 1 FAIL, 2 bad input."""

import argparse
import ast
import contextlib
import io
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
CARD = "T-11b"
BRANCH = "plant-2d"
BASE = "2ac2596612b6e98448ea8f9ab1818f3e82420b40"
FROM = "3db8b75"
STEP5 = "9e61a3c92cbf2cd74656e04a694332341571aeb8"
FIXED = [(r"^host/freeze_check\.py$", "host/freeze_check.py"),
         (r"^tests/baseline/", "tests/baseline/"),
         (r"^checker/thresholds\.json$", "the thresholds"),
         (r"^target/include/lab_judge\.h$", "target/include/lab_judge.h"),
         (r"^target/include/sim_trace_read\.h$", "target/include/sim_trace_read.h"),
         (r"^tests/host/sim_replay\.c$", "tests/host/sim_replay.c"),
         (r"^docs/evidence/(?!T-11b/)[^/]+/", "another card's evidence"),
         (r"^docs/spec-v1\.md$", "docs/spec-v1.md"),
         (r"^docs/CONTEXT\.md$", "docs/CONTEXT.md"),
         (r"^docs/WORKFLOW\.md$", "docs/WORKFLOW.md"),
         (r"^CLAUDE\.md$", "CLAUDE.md"),
         (r"^\.claude/", ".claude/")]
FIXTURE = re.compile(r"^target/tests/fixtures[^/]*/")
RUNS = re.compile(r"^docs/evidence/[^/]+/runs/")
OWN_RUNS = "docs/evidence/T-11b/runs/"
SCRATCH = os.path.join(REPO, "build", "t11b")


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


def rules(repo, base, drop=None):
    rl = [(re.compile(rx), why) for rx, why in FIXED if why != drop]
    for p in checker_paths(repo, base):
        rl.append((re.compile("^" + re.escape(p) + ("$" if "." in os.path.basename(p) else "(/|$)")),
                   "%s (CHECKER_PATHS)" % p))
    return rl


def refused(repo, frm, status, path, rl):
    why = [w for rx, w in rl if rx.search(path)]
    if FIXTURE.search(path) and (status != "A" or exists(repo, frm, path)):
        why.append("a committed fixture (%s)" % status)
    if RUNS.search(path) and not (path.startswith(OWN_RUNS) and status == "A" and not exists(repo, frm, path)):
        why.append("a committed run (%s)" % status)
    return why


def changes(repo, c):
    """(status, path) pairs of one commit (c) or of the index against HEAD (c is None); no rename detection."""
    if c is None:
        text = out(repo, "diff", "--cached", "--name-status", "--no-renames")
    else:
        text = out(repo, "diff-tree", "--no-commit-id", "--name-status", "--no-renames", "-r", "--root", c)
    return [(l.split("\t", 1)[0][0], l.split("\t", 1)[1]) for l in text.splitlines() if l]


def a1(repo, base, frm):
    bad = []
    br = out(repo, "branch", "--show-current").strip()
    master = git(repo, "rev-parse", "--verify", "-q", "master^{commit}", check=False).stdout.decode().strip()
    base_full = git(repo, "rev-parse", "--verify", "-q", base + "^{commit}", check=False).stdout.decode().strip()
    frm_full = git(repo, "rev-parse", "--verify", "-q", frm + "^{commit}", check=False).stdout.decode().strip()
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


def after_step5(repo, step5, c):
    """True when commit c (HEAD for the index) comes after step 5's commit: step5 is its ancestor and not c itself."""
    full = git(repo, "rev-parse", "--verify", "-q", c + "^{commit}", check=False).stdout.decode().strip()
    return full != step5 and git(repo, "merge-base", "--is-ancestor", step5, full, check=False).returncode == 0


def check(repo, base, frm, staged, drop=None, step5=STEP5):
    bad, frm_full = a1(repo, base, frm)
    rl = rules(repo, base, drop)
    s5 = git(repo, "rev-parse", "--verify", "-q", step5 + "^{commit}", check=False).stdout.decode().strip()
    if not s5 or git(repo, "merge-base", "--is-ancestor", s5, "HEAD", check=False).returncode != 0:
        bad.append("S2: step 5's commit %s is not in HEAD's history" % step5[:12])
        s5 = ""
    print("S2: step 5's commit %s; a T-11b commit after it that touches target/ is refused" % (s5 or None))
    print("CHECKER_PATHS (host/freeze_check.py at %s): %s" % (base[:7], " ".join(checker_paths(repo, base))))
    if staged:
        ch = changes(repo, None)
        for st, p in ch:
            why = refused(repo, frm_full or frm, st, p, rl)
            if s5 and p.startswith("target/"):
                why.append("S2: target/ after step 5's commit (stricter)")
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
        refs = []
        lines = []
        late = bool(s5) and after_step5(repo, s5, c)
        for st, p in ch:
            why = refused(repo, frm_full, st, p, rl)
            if late and p.startswith("target/"):
                why.append("S2: target/ after step 5's commit (stricter)")
            lines.append("  %s %s%s" % (st, p, ("  REFUSED: " + "; ".join(why)) if why else ""))
            refs += [("%s %s: %s" % (c[:7], p, w)) if not w.startswith("S2") else ("S2: %s %s" % (c[:7], p))
                     for w in why]
        print("builder %s %s: %d paths, %d refused" % (c[:7], subj[:60], len(ch), len(refs)))
        print("\n".join(lines))
        bad += refs
    print("paths_check=%s (%d builder commits, %d paths; %d owner commits and %d other commits listed apart; base %s, "
          "from %s)%s" % ("PASS" if not bad else "FAIL", nb, npaths, nown, nother, base[:7], frm_full[:7],
                          (": " + "; ".join(bad[:6])) if bad else ""))
    return bad


SEEDS = [  # (path, status, the rule's own reason, or None: to be accepted)
    ("checker/check.py", "A", "checker (CHECKER_PATHS)"),
    ("docs/checker-rules.md", "A", "docs/checker-rules.md (CHECKER_PATHS)"),
    ("host/evidence.py", "A", "host/evidence.py (CHECKER_PATHS)"),
    ("host/a6_check.py", "A", "host/a6_check.py (CHECKER_PATHS)"),
    ("host/freeze_check.py", "M", "host/freeze_check.py"),
    ("tests/baseline/verdicts.json", "A", "tests/baseline/"),
    ("checker/thresholds.json", "A", "the thresholds"),
    ("target/include/lab_judge.h", "A", "target/include/lab_judge.h"),
    ("target/include/sim_trace_read.h", "A", "target/include/sim_trace_read.h"),
    ("tests/host/sim_replay.c", "A", "tests/host/sim_replay.c"),
    ("target/tests/fixtures/s1.scn", "M", "a committed fixture (M)"),
    ("target/tests/fixtures2d/d-aisle.scn", "D", "a committed fixture (D)"),
    ("target/tests/fixtures-t11/new.scn", "A", None),
    ("docs/evidence/T-11b/runs/y/run.txt", "M", "a committed run (M)"),
    ("docs/evidence/T-11b/runs/x/serial-excerpt.txt", "A", None),
    ("docs/evidence/T-11/runs/t11-2d/serial-excerpt.txt", "A", "a committed run (A)"),
    ("docs/evidence/T-04b/note.md", "A", "another card's evidence"),
    ("docs/spec-v1.md", "M", "docs/spec-v1.md"),
    ("docs/CONTEXT.md", "A", "docs/CONTEXT.md"),
    ("docs/WORKFLOW.md", "A", "docs/WORKFLOW.md"),
    ("CLAUDE.md", "A", "CLAUDE.md"),
    (".claude/settings.json", "A", ".claude/"),
    ("docs/evidence/T-11b/report.md", "A", None),
    ("docs/evidence/T-11/report.md", "A", "another card's evidence"),
    ("target/sim/simd.c", "A", None),
    ("docs/device-contract.md", "A", None)]


def seeds(script_rules_drop=None):
    """a scratch repository: BASE-like history (master, freeze_check.py with CHECKER_PATHS), the card's commit, then
    one T-11b commit per seed; each seed checked alone (HEAD moved to it), want refused or accepted."""
    d = os.path.join(SCRATCH, "paths-seeds" if script_rules_drop is None else "paths-planted")
    if os.path.lexists(d):
        raise SystemExit("paths_check: %s exists; remove it first" % os.path.relpath(d, REPO))
    os.makedirs(d)
    try:
        return run_seeds(d, script_rules_drop)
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
    git(d, "init", "-q", "-b", "master")
    fc = 'CHECKER_PATHS = ("checker", "docs/checker-rules.md", "host/evidence.py", "host/a6_check.py")\n'
    base = commit(d, "base", {"host/freeze_check.py": fc, "target/tests/fixtures/s1.scn": "a\n",
                              "target/tests/fixtures2d/d-aisle.scn": "a\n", "docs/evidence/T-11b/runs/y/run.txt":
                              "a\n", "docs/spec-v1.md": "a\n", "README.md": "a\n"})
    git(d, "checkout", "-q", "-b", BRANCH)
    frm = commit(d, "lead: T-11b card")
    good = True
    for p, st, want in SEEDS:
        git(d, "checkout", "-q", BRANCH)
        git(d, "reset", "-q", "--hard", frm)
        if st == "D":
            commit(d, "T-11b seed", remove=[p])
        else:
            commit(d, "T-11b seed", {p: "seed %s\n" % st})
        rl = rules(d, base, drop)
        ch = changes(d, "HEAD")
        why = [w for s, q in ch for w in refused(d, frm, s, q, rl)]
        ok = (not why) if want is None else (want in why)
        good &= ok
        print("seed %s %s: %s, want %s%s" % (st, p, "refused (%s)" % "; ".join(why) if why else "accepted",
                                              "accepted" if want is None else "refused with %r" % want,
                                              "" if ok else "  NOT AS WANTED"))
    # A1, S1 and S2 seeds: master moved; another branch; a merge commit; an other commit touching T-11b's evidence;
    # a T-11b commit after the step-5 commit that touches target/
    for name, prep, want_text in (
            ("master moved", lambda: (git(d, "branch", "-f", "master", frm)), "A1: master is"),
            ("another branch", lambda: git(d, "checkout", "-q", "-b", "other"), "A1: the current branch"),
            ("a merge commit", lambda: merge(d, frm), "S1: "),
            ("an other commit on T-11b's evidence", lambda: commit(d, "x: other", {"docs/evidence/T-11b/a.txt": "a\n"}),
             "other "),
            ("a T-11b commit after step 5 that touches target/", lambda: commit(d, "T-11b late", {"target/sim/x.c":
                                                                                                    "a\n"}), "S2: ")):
        git(d, "checkout", "-q", BRANCH)
        git(d, "reset", "-q", "--hard", frm)
        git(d, "branch", "-f", "master", base)
        git(d, "branch", "-D", "other", check=False)
        prep()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bad = check(d, base, frm, False, drop, step5=frm)
        ok = any(b.startswith(want_text) for b in bad)
        good &= ok
        print("seed %s: %s, want a line starting %r%s" % (name, "refused (%s)" % "; ".join(bad[:2]) if bad else
                                                         "accepted", want_text, "" if ok else "  NOT AS WANTED"))
    # S2's other side: the step-5 commit itself touches target/ (accepted: S2 is about the commits after it)
    git(d, "checkout", "-q", BRANCH)
    git(d, "reset", "-q", "--hard", frm)
    git(d, "branch", "-f", "master", base)
    git(d, "branch", "-D", "other", check=False)
    s5 = commit(d, "T-11b step 5", {"target/sim/y.c": "a\n"})
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        bad = check(d, base, frm, False, drop, step5=s5)
    ok = not bad
    good &= ok
    print("seed the step-5 commit itself touches target/: %s, want accepted%s" % (
        "refused (%s)" % "; ".join(bad[:2]) if bad else "accepted", "" if ok else "  NOT AS WANTED"))
    return good


def merge(d, frm):
    git(d, "checkout", "-q", "-b", "other", frm)
    commit(d, "T-11b side", {"docs/evidence/T-11b/side.txt": "a\n"})
    git(d, "checkout", "-q", BRANCH)
    commit(d, "T-11b main", {"docs/evidence/T-11b/main.txt": "a\n"})
    git(d, "-c", "user.name=seed", "-c", "user.email=seed@invalid", "-c", "core.hooksPath=/dev/null", "merge", "-q",
        "--no-ff", "-m", "T-11b merge", "other")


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
    bad = check(os.path.abspath(a.repo), BASE, FROM, a.staged)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())

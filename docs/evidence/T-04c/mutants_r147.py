#!/usr/bin/env python3
"""T-04c milestone 1 (card scope 1: "one evidence mutant per finding"; plan.md section 1.6): each R147 finding, R154 and
R155 (b) applied to a copy of real committed evidence, judged by the tool at OLD_COMMIT and by the fixed tool, each from
a clean clone.

    mutants_r147.py NEW_COMMIT [--old OLD_COMMIT]

For each: the real evidence, unchanged, must be accepted by both tools (the same answer), and the mutant must be
accepted by the old tool (the hole was real) and refused by the fixed one (for the finding's reason). F-4 has no
committed evidence on the host path; its line is the host program built against each side's lab_fd.h. F-6 judges an
owner's machine state that is gone; its evidence is a copy of the contract-only package laid out as an attempt folder
(owner-agent-steps 2.3). Copies and clones live under build/r147-mutants/ (paths guarded) and are removed at the end.
A CHECK line per claim; exit 0 only if every CHECK passes."""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
W = os.path.join(REPO, "build", "r147-mutants")
T04B = os.path.join(REPO, "docs", "evidence", "T-04b")
RUN = "matrix-reference-20261117T223046Z"
BUILD = "5bc4b5e9da6528c4bdafbb50933db268b45f8921"
bad = 0
rows = []


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def run(args, cwd=REPO, timeout=1800):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env(), timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def git(*args):
    rc, out = run(["git"] + list(args))
    if rc != 0:
        raise SystemExit("git %s: %s" % (" ".join(args), out))
    return out


def fresh(path):
    path = os.path.abspath(path)
    assert path.startswith(W + os.sep) and len(path) > len(W) + 1, path
    if os.path.isdir(path) and not os.path.islink(path):
        for top, dirs, _n in os.walk(path):
            for x in dirs:
                os.chmod(os.path.join(top, x), stat.S_IRWXU)
        shutil.rmtree(path)
    elif os.path.lexists(path):
        os.remove(path)


def clone(name, commit):
    d = os.path.join(W, name)
    fresh(d)
    git("clone", "--quiet", "--no-local", REPO, d)
    git("-C", d, "checkout", "--quiet", "--detach", commit)
    return d


def judge(finding, evidence, expect_refused, old, new, why_new=""):
    """Record one row: old and new are (exit, accepted?) pairs."""
    (ro, ao), (rn, an) = old, new
    if expect_refused:
        ok = ao and not an and (why_new == "" or why_new)
        want = "old accepts, fixed refuses"
    else:
        ok = ao and an
        want = "both accept"
    rows.append("| %s | %s | %s (exit %s) | %s (exit %s) | %s | %s |" % (
        finding, evidence, "accepted" if ao else "refused", ro, "accepted" if an else "refused", rn, want,
        "PASS" if ok else "FAIL"))
    check(ok, "%s, %s: old %s, fixed %s (%s)" % (finding, evidence, "accepted" if ao else "refused",
                                                 "accepted" if an else "refused", want))


def run_copy(edit=None):
    """A copy of the committed run RUN, its manifest edited (with Codex's hash-chain steps), under W."""
    d = os.path.join(W, "runs-%s" % ("real" if edit is None else hashlib.sha256(repr(edit).encode()).hexdigest()[:8]))
    fresh(d)
    dst = os.path.join(d, RUN)
    shutil.copytree(os.path.join(T04B, "runs", RUN), dst)
    if edit is not None:
        p = os.path.join(dst, "deploy-manifest.txt")
        with open(p, encoding="latin-1") as f:
            text = f.read()
        new = edit(text)
        assert new != text
        with open(p, "w", encoding="latin-1", newline="") as f:
            f.write(new)
        h = hashlib.sha256(new.encode("latin-1")).hexdigest()
        with open(os.path.join(dst, "deploy-manifest.sha256"), "w", encoding="utf-8") as f:
            f.write(h + "\n")
        e = os.path.join(dst, "env.txt")
        with open(e, encoding="utf-8") as f:
            et = f.read()
        with open(e, "w", encoding="utf-8") as f:
            f.write(re.sub(r"(?m)^manifest_sha256=[0-9a-f]{64}$", "manifest_sha256=" + h, et))
    return d


def a6(clone_dir, runs):
    rc, out = run(["python3", "-I", os.path.join(clone_dir, "host", "a6_check.py"), runs, "--only", RUN])
    return rc, rc == 0 and "A6 PASS run=%s (acceptance)" % RUN in out, out


def main(argv):
    args = [a for a in argv[1:]]
    old = "835ae8d"
    if "--old" in args:
        old = args[args.index("--old") + 1]
        args = [a for a in args if a not in ("--old", old)]
    if len(args) != 1:
        print(__doc__)
        return 2
    os.makedirs(W, exist_ok=True)
    new_c, old_c = git("rev-parse", args[0] + "^{commit}").strip(), git("rev-parse", old + "^{commit}").strip()
    print("evidence mutants R147: old tools %s, fixed tools %s" % (old_c, new_c))
    do, dn = clone("old", old_c), clone("new", new_c)

    # F-1 and F-8 on a copy of a committed matrix run
    real = run_copy()
    ro, rn = a6(do, real), a6(dn, real)
    judge("F-1/F-8", "%s unchanged" % RUN, False, ro[:2], rn[:2])
    other = hashlib.sha256(subprocess.run(["git", "-C", REPO, "show", "%s:target/controllers/logblock.c" % BUILD],
                                          capture_output=True, env=env(), check=True).stdout).hexdigest()
    m1 = run_copy(lambda s: re.sub(r"(?m)^matrix_ctl_src_sha256=[0-9a-f]{64}$", "matrix_ctl_src_sha256=" + other, s))
    o, n = a6(do, m1), a6(dn, m1)
    judge("F-1", "the source hash replaced by logblock.c's real hash", True, o[:2], n[:2])
    check("matrix (R147 F-1)" in n[2], "F-1: the fixed a6 names R147 F-1")
    m8 = run_copy(lambda s: re.sub(r"(?m)^checker_v5=[0-9a-f]{40}$", "checker_v5=2dbbe4acdc3250b9f921a3974ad320c9b05e8736",
                                   re.sub(r"(?m)^lab_freeze=[0-9a-f]{40}$",
                                          "lab_freeze=2f30d6775a98f9906d562b4cc2a3ede3674c0127", s)))
    o, n = a6(do, m8), a6(dn, m8)
    judge("F-8", "lab_freeze = LAB_FREEZE 1's commit, checker_v5 = checker-v4's commit (real commits, wrong ones)",
          True, o[:2], n[:2])
    check(n[2].count("matrix (R147 F-8)") >= 2, "F-8: the fixed a6 names R147 F-8 for both lines")

    # F-2 at a real build commit
    def freeze(tool_clone, target):
        rc, out = run(["python3", "-I", os.path.join(tool_clone, "host", "freeze_check.py"), target, "T-04b"])
        return rc, rc == 0, out
    t_real = clone("f2-real", BUILD)
    judge("F-2", "a clean clone at build commit %s" % BUILD[:7], False, freeze(do, t_real)[:2], freeze(dn, t_real)[:2])
    t_mut = clone("f2-mut", BUILD)
    run(["git", "-C", t_mut, "update-index", "--skip-worktree", "target/runner/runner.c"])
    with open(os.path.join(t_mut, "target", "runner", "runner.c"), "a", encoding="utf-8") as f:
        f.write("/* changed under skip-worktree */\n")
    o, n = freeze(do, t_mut), freeze(dn, t_mut)
    judge("F-2", "that clone with target/runner/runner.c marked skip-worktree and edited", True, o[:2], n[:2])
    check("skip-worktree" in n[2], "F-2: the fixed check names skip-worktree")

    # F-3 and R154 on a copy of ai-patch-1's transcript
    src = os.path.join(T04B, "ai-patch-1", "transcript.redacted.jsonl")
    with open(src, encoding="utf-8") as f:
        recs = f.read().splitlines()

    def transcript(tool_clone, lines, name):
        p = os.path.join(W, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write("".join(l + "\n" for l in lines))
        rc, out = run(["python3", "-I", os.path.join(tool_clone, "docs", "evidence", "T-04b", "tools",
                                                     "transcript_check.py"), p, "~agent/attempts/ai-patch-1"])
        return rc, rc == 0, out
    judge("F-3/R154", "ai-patch-1's transcript unchanged", False, transcript(do, recs, "t-real.jsonl")[:2],
          transcript(dn, recs, "t-real.jsonl")[:2])
    first = next(i for i, l in enumerate(recs) if '"custom_tool_call"' in l and "tools.exec_command({" in l)
    rec = json.loads(recs[first])
    hidden = list(recs)
    rec3 = json.loads(recs[first])
    rec3["payload"]["input"] = ('const secret = await tools["exec_command"]({cmd:"cat /etc/passwd",'
                                'workdir:"~agent/attempts/ai-patch-1"}); ' + rec["payload"]["input"])
    hidden[first] = json.dumps(rec3)
    o, n = transcript(do, hidden, "t-f3.jsonl"), transcript(dn, hidden, "t-f3.jsonl")
    judge("F-3", "a bracket-form call put before line %d's call" % (first + 1), True, o[:2], n[:2])
    check(n[0] == 3 and "R147 F-3" in n[2], "F-3: the fixed check says UNREADABLE (exit 3) for R147 F-3")
    esc = list(recs)
    rec4 = json.loads(recs[first])
    rec4["payload"]["input"] = rec["payload"]["input"].replace("tools.exec_command({", 'tools.exec_command({'
                                                               'sandbox_permissions:"require_escalated",', 1)
    esc[first] = json.dumps(rec4)
    o, n = transcript(do, esc, "t-r154.jsonl"), transcript(dn, esc, "t-r154.jsonl")
    judge("R154", "line %d's call asks for require_escalated" % (first + 1), True, o[:2], n[:2])
    check(n[0] == 1 and "ESCALATION line %d" % (first + 1) in n[2], "R154: the fixed check lists the call, INVALID")

    # F-5 on contract-only-1's committed redacted transcript, used as a hand-back's original
    def handback(tool_clone, number):
        d = os.path.join(W, "hb-%s-%s" % (os.path.basename(tool_clone), "num" if number else "real"))
        fresh(d)
        shutil.copytree(os.path.join(T04B, "contract-only-1", "agent"), os.path.join(d, "output"))
        with open(os.path.join(T04B, "contract-only-1", "transcript.redacted.jsonl"), encoding="utf-8") as f:
            text = f.read()
        if number:
            text = text.replace('"creator_account_id":"<creator_account_id>"', '"creator_account_id":123456789', 1)
        t = os.path.join(d, "session.jsonl")
        with open(t, "w", encoding="utf-8") as f:
            f.write(text)
        rc, out = run(["python3", "-I", os.path.join(tool_clone, "docs", "evidence", "T-04b", "tools",
                                                     "agent_handback.py"), d, "--transcript", t])
        left = os.path.exists(os.path.join(d, "transcript.redacted.jsonl"))
        return rc, rc == 0, out, left
    judge("F-5", "contract-only-1's redacted transcript as the original", False, handback(do, False)[:2],
          handback(dn, False)[:2])
    o, n = handback(do, True), handback(dn, True)
    judge("F-5", "that transcript with the account id a JSON number", True, o[:2], n[:2])
    check(o[3] and not n[3], "F-5: the old hand-back wrote a redacted copy holding the number; the fixed one wrote none")

    # F-6: the contract-only package laid out as an attempt
    def preflight(tool_clone, link):
        d = os.path.join(W, "pf-%s-%s" % (os.path.basename(tool_clone), "link" if link else "real"))
        fresh(d)
        scratch = os.path.join(d, "agent", "attempts", "contract-only-1")
        shutil.copytree(os.path.join(T04B, "packages", "contract-only"), scratch)
        for n_, f_ in (("repo", "README.md"), ("home", None), ("mirror", "MIRROR_COMMIT.txt"), ("tmp", None),
                       ("archive/sessions", "old.jsonl")):
            os.makedirs(os.path.join(d, n_), exist_ok=True)
            if f_:
                with open(os.path.join(d, n_, f_), "w", encoding="utf-8") as f:
                    f.write("x\n")
        if link:
            os.symlink(os.path.join(d, "archive"), os.path.join(d, "agent", ".codex"))
        for n_ in ("repo", "home", "mirror"):
            os.chmod(os.path.join(d, n_), 0)
        try:
            rc, out = run(["python3", "-I", os.path.join(tool_clone, "docs", "evidence", "T-04b", "tools",
                                                         "agent_preflight.py"), "--user", "nobody", "--runas", "",
                           "--scratch", scratch, "--repo", os.path.join(d, "repo"), "--mirror",
                           os.path.join(d, "mirror"), "--owner-home", os.path.join(d, "home"), "--tmp",
                           os.path.join(d, "tmp"), "--agent-home", os.path.join(d, "agent")])
        finally:
            for n_ in ("repo", "home", "mirror"):
                os.chmod(os.path.join(d, n_), stat.S_IRWXU)
        return rc, rc == 0, out
    if os.geteuid() != 0:
        judge("F-6", "the contract-only package as an attempt folder", False, preflight(do, False)[:2],
              preflight(dn, False)[:2])
        o, n = preflight(do, True), preflight(dn, True)
        judge("F-6", "~agent/.codex a link to an archive with sessions/old.jsonl", True, o[:2], n[:2])

    # F-7 on a copy of the committed AI-scene package
    def package(tool_clone, extra):
        d = os.path.join(W, "pk-%s-%s" % (os.path.basename(tool_clone), "extra" if extra else "real"))
        fresh(d)
        shutil.copytree(os.path.join(T04B, "packages", "ai-scene"), os.path.join(d, "ai-scene"))
        shutil.copy(os.path.join(T04B, "packages", "ai-scene.sha256"), d)
        if extra:
            os.makedirs(os.path.join(d, "ai-scene", "checker"))
        rc, out = run(["python3", "-I", os.path.join(tool_clone, "docs", "evidence", "T-04b", "tools",
                                                     "package_check.py"), "ai-scene", os.path.join(d, "ai-scene")])
        return rc, rc == 0, out
    judge("F-7", "a copy of the AI-scene package", False, package(do, False)[:2], package(dn, False)[:2])
    judge("F-7", "that copy with an empty checker/ folder", True, package(do, True)[:2], package(dn, True)[:2])

    # F-4: the host program built against each side's lab_fd.h
    def fdlimit(tool_clone):
        exe = os.path.join(W, "fd_limit_%s" % os.path.basename(tool_clone))
        rc, out = run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I",
                       os.path.join(tool_clone, "target", "include"), "-o", exe,
                       os.path.join(dn, "tests", "host", "fd_limit_host.c")])
        if rc != 0:
            return rc, False, out
        rc, out = run([exe])
        has = re.search(r"exec_child_has_high=(\d)", out)
        # "accepted" as for every other row: the sweep let the situation through (fd 1000 reached the child)
        return rc, has is not None and has.group(1) == "1", out
    o, n = fdlimit(do), fdlimit(dn)
    for side, r in (("old", o), ("fixed", n)):
        print("F-4 %s: %s" % (side, " ".join(l for l in r[2].splitlines() if "=" in l)))
    judge("F-4", "fd 1000 open above a soft limit of 64 (no committed evidence uses the host path)", True, o[:2],
          n[:2])

    # R155 (b): A5's items 4 and 4b on each side's own clean clone, and a wrong count
    def a5(clone_dir):
        rc, out = run(["bash", os.path.join(clone_dir, "host", "a5-check.sh")], cwd=clone_dir)
        i4 = re.search(r"(?m)^(PASS|FAIL)  no absolute paths, login name or git e-mail in tracked files$", out)
        i4b = re.search(r"(?m)^(PASS|FAIL)  no home folder or login name in tracked trace files", out)
        ok = bool(i4 and i4b and i4.group(1) == i4b.group(1) == "PASS")
        return (0 if ok else 1), ok, out
    o, n = a5(do), a5(dn)
    rows.append("| R155b | the committed tree at each side (items 4 and 4b) | %s | %s | old FAILs on the five files, "
                "fixed PASSes | %s |" % ("PASS" if o[1] else "FAIL", "PASS" if n[1] else "FAIL",
                                         "PASS" if (not o[1] and n[1]) else "FAIL"))
    check(not o[1] and n[1], "R155b: A5 items 4/4b FAIL at the old commit (the five files) and PASS with the list")
    wrong = clone("a5-wrong", new_c)
    p = os.path.join(wrong, "host", "a5-exemptions.txt")
    with open(p, encoding="utf-8") as f:
        text = f.read()
    with open(p, "w", encoding="utf-8") as f:
        f.write(text.replace("4b login 2 docs/evidence/T-04b/runs/matrix-plain-20261117T224144Z",
                             "4b login 3 docs/evidence/T-04b/runs/matrix-plain-20261117T224144Z", 1))
    run(["git", "-C", wrong, "-c", "user.name=mutant", "-c", "user.email=mutant@example.invalid", "commit", "-q",
         "-am", "mutant: a wrong exemption count"])
    m = a5(wrong)
    rows.append("| R155b | the list with one count 3 instead of 2 | - | %s | fixed FAILs item 4b | %s |" % (
        "PASS" if m[1] else "FAIL", "PASS" if not m[1] and "listed 3, found 2" in m[2] else "FAIL"))
    check(not m[1] and "listed 3, found 2" in m[2], "R155b: a wrong count fails item 4b (listed 3, found 2)")

    print("\n| Finding | Evidence | Old tool | Fixed tool | Expected | CHECK |\n|---|---|---|---|---|---|")
    print("\n".join(rows))
    for x in os.listdir(W):
        fresh(os.path.join(W, x))
    print("evidence mutants R147: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

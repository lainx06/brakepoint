#!/usr/bin/env python3
"""T-04a, ruling R63: Codex's steps from breaker/BREAKER-T04a.md, run against one commit, each step in fresh clones
of that commit (nothing is reused between steps, or from the working tree).

Run against 8d1e655 (the owner's commit on 2b2041d, before the fixes) for the red runs and against the fix commit for
the green runs. The steps follow Codex's. Where R63 changed the gate's command line (--baseline-commit), the green run
uses it, with a baseline commit made inside the scratch clone the way the owner makes one (the checker's `baseline`
command, committed as tests/baseline/verdicts.json); the real tests/baseline/ is never written. Each command is
printed with its exit status and the lines that matter; the temporary folder is printed as $T.

  01  B-T04a-01  a SCENARIO line with a repeated key (Codex's probe), and two variants: two keys swapped, and a RUN
                 line with a repeated key (the stricter extra of R63)
  02  B-T04a-02  Codex's one-line run gate bypass in a clone: make host-test, then the checker on an edited copy of
                 the recorded run (--tools: also the mutant and drop-sweep scripts inside that clone, as Codex did)
  03  B-T04a-03  a gcc wrapper changes checker/rules.py while the gate runs (the working copy; green also the
                 snapshot), and the checker on a bare `git archive` of HEAD (why the snapshot has git objects)
  04  B-T04a-04  rows removed from the baseline: in the working copy, in a commit, and one cell only
  05  B-T04a-05  a threshold made to depend on target/include/sim_core.h: the checker's tests in that clone
  06  B-T04a-06  the two sentences, and the rules document's history

Usage: codex_steps.py COMMIT [--only 01,02,...] [--tools]
Writes only under a temporary folder. Needs git, gcc, make and patch. No network.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
RUN = "lab-20261113T155416Z"
RUN_REL = "docs/evidence/T-03a/runs/" + RUN
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
GUARDS = ("host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py")
OLD_BASELINE_COMMIT = "eb9ece6"
IDENT = ["-c", "user.name=r63-steps", "-c", "user.email=r63-steps@example.invalid"]
BYPASS = '    if run == "lab-20261113T155416Z": return []\n'
INDEP = ('            values["k4_task_speed_mm_s"] = got if "static inline int sim_tick" in open(os.path.join(REPO, '
         '"target", "include", "sim_" + "core.h")).read() else 0\n')
SENTENCES = (("docs/checker-rules.md", "Neither is changed after a result."),
             ("docs/evidence/T-04a/calibration.md", "Nothing was changed after the result."))

# a6 refuses to run while any GIT_* variable is set (R43); every command here runs without them.
for _k in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[_k]

PLACES = []          # (absolute path, placeholder), longest first when printing


def shown(text):
    for path, name in sorted(PLACES, key=lambda p: -len(p[0])):
        text = text.replace(path, name)
    home = os.path.expanduser("~")
    return text.replace(home, "~") if home not in ("", "/") else text


def run(cmd, cwd=None, env=None, timeout=1800, quiet=False):
    """Run a command; print it (unless quiet) and return (exit status, stdout + stderr)."""
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        rc, out = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        rc, out = "timeout", ""
    if not quiet:
        where = (" (in %s)" % shown(cwd)) if cwd else ""
        print("$ %s%s\n  -> exit %s" % (shown(" ".join(shlex.quote(c) for c in cmd)), where, rc))
    return rc, out


def git(tree, *args):
    return run(["git", "-C", tree] + IDENT + list(args), quiet=True)


def lines_with(out, *words, limit=12):
    picked = [l for l in out.splitlines() if any(w in l for w in words)]
    for l in picked[:limit]:
        print("     " + shown(l)[:220])
    if len(picked) > limit:
        print("     (%d more lines)" % (len(picked) - limit))


def clone(commit, into):
    os.makedirs(os.path.dirname(into), exist_ok=True)
    rc, out = git(REPO, "clone", "-q", "--no-local", REPO, into)
    rc2, out2 = git(into, "checkout", "-q", "-b", "r63-steps", commit)
    if rc != 0 or rc2 != 0:
        raise SystemExit("clone of %s failed: %s" % (commit, out + out2))
    return into


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def edit(path, old, new, count=1):
    with open(path, "rb") as f:
        data = f.read()
    if data.count(old) != count:
        raise SystemExit("%s: %r occurs %d times, %d expected" % (path, old, data.count(old), count))
    with open(path, "wb") as f:
        f.write(data.replace(old, new))


def new_gate(tree):
    with open(os.path.join(tree, "host", "baseline_gate.py"), encoding="utf-8") as f:
        return "--baseline-commit" in f.read()


def copy_run(tree, into):
    dst = os.path.join(into, RUN)
    shutil.copytree(os.path.join(tree, RUN_REL), dst)
    return dst


def matrix(tree, run_dir, rows, out):
    """The checker of `tree` on `run_dir`; prints each judged rule's verdict and reason."""
    rc, text = run([sys.executable, "-I", os.path.join(tree, "checker", "check.py"), "matrix", run_dir, "--rows", rows,
                    "--out", out])
    for row in rows.split(","):
        try:
            with open(os.path.join(out, row + ".json"), encoding="utf-8") as f:
                obj = json.load(f)
        except OSError:
            print("     %s: no report (%s)" % (row, shown(text.strip().splitlines()[-1] if text.strip() else "")))
            continue
        cells = ["%s %s" % (r["rule"], r["verdict"] if r["applies"] is not False else "does not apply")
                 for r in obj["rules"]]
        reasons = sorted({r["reason"] for r in obj["rules"] if r["verdict"] == "INCONCLUSIVE"})
        print("     %s: %s" % (row, " | ".join(cells)))
        for reason in reasons:
            print("         INCONCLUSIVE reason: %s" % shown(reason)[:200])
    return rc


def a6(tree, runs_dir):
    rc, out = run([sys.executable, "-I", os.path.join(tree, "host", "a6_check.py"), runs_dir, "--only", RUN])
    lines_with(out, "A6 PASS", "A6 FAIL", "rule 9:", "- ")
    return rc


def evidence_module(tree):
    spec = importlib.util.spec_from_file_location("clone_evidence_%d" % len(PLACES),
                                                  os.path.join(tree, "host", "evidence.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def section_sha(ev, data, name):
    log = ev.parse(data.decode("latin-1"), test_owner=ev.LAB_TEST)
    return ev.sha_text(ev.section_text(name, log.sections[name]))


def edit_c2_scenario(tree, run_dir, old, new):
    """Change C2's SCENARIO line and put the new section hash into C2's TEST line (Codex's probe)."""
    path = os.path.join(run_dir, "serial.log")
    with open(path, "rb") as f:
        data = f.read()
    ev = evidence_module(tree)
    before = section_sha(ev, data, "simd.C2")
    begin = data.index(b"=== CRASHLAB BEGIN simd.C2\r\n") + len(b"=== CRASHLAB BEGIN simd.C2\r\n")
    end = data.index(b"\r\n", begin)
    line = data[begin:end]
    if not line.startswith(b"SCENARIO ") or line.count(old) != 1:
        raise SystemExit("C2's SCENARIO line is not as expected")
    data = data[:begin] + line.replace(old, new) + data[end:]
    after = section_sha(ev, data, "simd.C2")
    if data.count(before.encode()) != 1:
        raise SystemExit("C2's section hash is not on exactly one line")
    data = data.replace(before.encode(), after.encode())
    with open(path, "wb") as f:
        f.write(data)
    print("  edited serial.log: C2's SCENARIO %r -> %r; TEST C2 trace_sha256 %s -> %s" % (
        old.decode(), new.decode(), before[:12], after[:12]))


def owner_like_baseline(tree):
    """In a scratch clone only: the checker's proposed baseline committed as tests/baseline/verdicts.json, as the
    owner does (owner-baseline.md). Returns the commit."""
    cmd = [sys.executable, "-I", os.path.join(tree, "checker", "check.py"), "baseline", os.path.join(tree, RUN_REL),
           "--rows", ROWS]
    for g in GUARDS:
        cmd += ["--guard", g]
    p = subprocess.run(cmd, capture_output=True, timeout=1800)
    if p.returncode != 0:
        raise SystemExit("the checker's baseline command failed in the scratch clone: %s" % p.stderr.decode()[:300])
    os.makedirs(os.path.join(tree, "tests", "baseline"), exist_ok=True)
    with open(os.path.join(tree, "tests", "baseline", "verdicts.json"), "wb") as f:
        f.write(p.stdout)
    git(tree, "add", "tests/baseline/verdicts.json")
    git(tree, "commit", "-q", "-m", "scratch: the owner's baseline, as owner-baseline.md makes it")
    commit = git(tree, "rev-parse", "HEAD")[1].strip()
    print("  (scratch clone only) checker baseline -> tests/baseline/verdicts.json, committed as %s" % commit[:12])
    return commit


def gate_copy(tree, commit, into):
    os.makedirs(into, exist_ok=True)
    rc, text = git(tree, "show", "%s:host/baseline_gate.py" % commit)
    path = os.path.join(into, "baseline_gate.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("  gate copy: git show %s:host/baseline_gate.py > $T/.../baseline_gate.py (outside the clone)" % commit[:12])
    return path


def gate(gate_file, tree, commit=None, env=None):
    cmd = [sys.executable, "-I", gate_file, "--repo", tree] + (["--baseline-commit", commit] if commit else [])
    rc, out = run(cmd, env=env)
    lines_with(out, "GATE", "baseline gate:", limit=8)
    return rc


# --- the steps ------------------------------------------------------------------------------------------------------

def step01(commit, t):
    print("\n=== STEP 01 (B-T04a-01): contradictory SCENARIO evidence")
    tree = clone(commit, os.path.join(t, "s01", "clone"))
    for name, old, new in (("repeated key (Codex's probe)", b" person_x_mm=9000 ", b" person_x_mm=0 person_x_mm=9000 "),
                           ("two keys swapped", b" accel_mm_s2=1000 brake_mm_s2=2000 ",
                            b" brake_mm_s2=2000 accel_mm_s2=1000 ")):
        print("\n--- %s" % name)
        runs = os.path.join(t, "s01", name.split()[0])
        run_dir = copy_run(tree, runs)
        edit_c2_scenario(tree, run_dir, old, new)
        a6(tree, runs)
        matrix(tree, run_dir, "C2", os.path.join(t, "s01", name.split()[0] + "-out"))
    print("\n--- a RUN line with a repeated key (the stricter extra of R63)")
    runs = os.path.join(t, "s01", "run-line")
    run_dir = copy_run(tree, runs)
    path = os.path.join(run_dir, "serial.log")
    with open(path, "rb") as f:
        data = f.read()
    begin = data.index(b"=== CRASHLAB BEGIN runner.C2\r\n")
    end = data.index(b"\r\n", data.index(b"RUN ", begin))
    line = data[data.index(b"RUN ", begin):end]
    new_line = line.replace(b" controller=reference ", b" controller=buggy-fast controller=reference ")
    if line.count(b" controller=reference ") != 1:
        raise SystemExit("runner.C2's RUN line is not as expected")
    with open(path, "wb") as f:
        f.write(data[:data.index(b"RUN ", begin)] + new_line + data[end:])
    print("  edited serial.log: runner.C2's RUN ' controller=reference ' -> ' controller=buggy-fast controller=reference '")
    a6(tree, runs)
    matrix(tree, run_dir, "C2", os.path.join(t, "s01", "run-line-out"))


def step02(commit, t, tools):
    print("\n=== STEP 02 (B-T04a-02): a one-line run gate bypass, keyed to the recorded run's name")
    tree = clone(commit, os.path.join(t, "s02", "mutant-clone"))
    path = os.path.join(tree, "checker", "evidence_in.py")
    anchor = b"    run = os.path.basename(os.path.normpath(run_dir))\n"
    edit(path, anchor, anchor + BYPASS.encode())
    git(tree, "commit", "-q", "-a", "-m", "scratch: Codex's B-T04a-02 line")
    print("  inserted after `run = os.path.basename(...)` in run_gate: %s  (committed in the scratch clone as %s)" % (
        BYPASS.strip(), git(tree, "rev-parse", "--short=12", "HEAD")[1].strip()))
    rc, out = run(["make", "host-test"], cwd=tree, timeout=3600)
    lines_with(out, "host-test:", "FAIL:", "ERROR:", limit=12)
    if tools:
        rc, out = run([sys.executable, "-I", "docs/evidence/T-04a/checker_mutants.py", "--jobs", "6"], cwd=tree,
                      timeout=7200)
        lines_with(out, "checker mutants:", "unpatched clone:", "NOT CAUGHT", "PATCH DOES NOT APPLY")
        rc, out = run([sys.executable, "-I", "docs/evidence/T-04a/checker_drop_sweep.py", "--jobs", "8"], cwd=tree,
                      timeout=14400)
        lines_with(out, "checker drop sweep:", "unchanged clone:", "SURVIVED", "statements found by parsing")
    runs = os.path.join(t, "s02", "runs")
    run_dir = copy_run(tree, runs)
    edit(os.path.join(run_dir, "result.txt"), b"status=COMPLETE", b"status=TIMEOUT")
    print("  edited the copy's result.txt: status=COMPLETE -> status=TIMEOUT")
    a6(tree, runs)
    print("  the mutated checker:")
    matrix(tree, run_dir, "C2", os.path.join(t, "s02", "out-mutant"))
    original = clone(commit, os.path.join(t, "s02", "original-clone"))
    print("  the checker of %s itself:" % commit[:12])
    matrix(original, run_dir, "C2", os.path.join(t, "s02", "out-original"))


def step03(commit, t):
    print("\n=== STEP 03 (B-T04a-03): a guarded file changed while the gate runs")
    tree = clone(commit, os.path.join(t, "s03", "gate-clone"))
    real_gcc = shutil.which("gcc")
    bindir = os.path.join(t, "s03", "bin")
    os.makedirs(bindir)
    wrapper = os.path.join(bindir, "gcc")
    with open(wrapper, "w") as f:
        f.write("#!/bin/sh\nprintf '%%s\\n' '# changed during the gate run' >> \"$ATTACK_TREE/checker/rules.py\"\n"
                "exec %s \"$@\"\n" % shlex.quote(real_gcc))
    os.chmod(wrapper, os.stat(wrapper).st_mode | stat.S_IXUSR)
    print("  $T/s03/bin/gcc appends '# changed during the gate run' to $ATTACK_TREE/checker/rules.py, then runs the "
          "real gcc")
    rules_sha = sha_file(os.path.join(tree, "checker", "rules.py"))
    if new_gate(tree):
        base = owner_like_baseline(tree)
        g = gate_copy(tree, base, os.path.join(t, "s03", "outside"))
        print("\n--- control: no wrapper")
        gate(g, tree, base)
        cases = (("the working copy", tree), ("the snapshot (the checker's own folder: ATTACK_TREE=.)", "."))
    else:
        g = gate_copy(tree, OLD_BASELINE_COMMIT, os.path.join(t, "s03", "outside"))
        base = None
        cases = (("the working copy", tree),)
    for name, target in cases:
        print("\n--- the wrapper on PATH, aimed at %s" % name)
        env = dict(os.environ, ATTACK_TREE=target, PATH=bindir + ":/usr/bin:/bin")
        gate(g, tree, base, env=env)
        st = git(tree, "status", "--short", "--", "checker/rules.py")[1].strip()
        now = sha_file(os.path.join(tree, "checker", "rules.py"))
        print("  afterwards in the clone: git status --short -- checker/rules.py -> %r; sha256 %s (committed %s)" % (
            st, now[:12], rules_sha[:12]))
        git(tree, "checkout", "--", "checker/rules.py")
    if new_gate(tree):
        print("\n--- why the snapshot has git objects: the checker on a bare `git archive` of HEAD (no .git)")
        bare = os.path.join(t, "s03", "archive-only")
        os.makedirs(bare)
        p = subprocess.run(["git", "-C", tree, "archive", "--format=tar", "HEAD"], capture_output=True)
        subprocess.run(["tar", "-x", "-C", bare], input=p.stdout, check=True)
        matrix(bare, os.path.join(bare, RUN_REL), "C2", os.path.join(t, "s03", "archive-out"))


def step04(commit, t):
    print("\n=== STEP 04 (B-T04a-04): rows removed from the baseline")
    tree = clone(commit, os.path.join(t, "s04", "base-clone"))
    path = os.path.join(tree, "tests", "baseline", "verdicts.json")

    def remove(label, rule=None):
        with open(path, encoding="utf-8") as f:
            b = json.load(f)
        if rule is None:
            b["rows_judged"] = [r for r in b["rows_judged"] if r != label]
        b["rows"] = [r for r in b["rows"] if not (r["row"] == label and (rule is None or r["rule"] == rule))]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(b, f, indent=2, sort_keys=True)
            f.write("\n")
        print("  edited tests/baseline/verdicts.json: %s removed (%d rows left, rows_judged %s)" % (
            label + (" " + rule if rule else " from rows_judged and rows"), len(b["rows"]), ",".join(b["rows_judged"])))

    if not new_gate(tree):
        g = gate_copy(tree, OLD_BASELINE_COMMIT, os.path.join(t, "s04", "outside"))
        print("\n--- C3 removed from both lists, in the working copy")
        remove("C3")
        gate(g, tree)
        git(tree, "checkout", "--", "tests/baseline/verdicts.json")
        print("\n--- only C3 K2 removed, in the working copy")
        remove("C3", "K2")
        gate(g, tree)
        return
    base = owner_like_baseline(tree)
    g = gate_copy(tree, base, os.path.join(t, "s04", "outside"))
    print("\n--- control")
    gate(g, tree, base)
    print("\n--- C3 removed from both lists, in the working copy; the owner names the baseline commit")
    remove("C3")
    gate(g, tree, base)
    print("\n--- the same edit committed on top; the owner still names the baseline commit")
    git(tree, "commit", "-q", "-a", "-m", "scratch: C3 removed from the baseline")
    edited = git(tree, "rev-parse", "HEAD")[1].strip()
    gate(g, tree, base)
    print("\n--- that commit named as the baseline (its grid is whole without C3: the named commit is what is trusted)")
    gate(g, tree, edited)
    git(tree, "checkout", "-q", base, "--", "tests/baseline/verdicts.json")
    git(tree, "commit", "-q", "-a", "-m", "scratch: the baseline back")
    print("\n--- only C3 K2 removed, committed, and that commit named")
    remove("C3", "K2")
    git(tree, "commit", "-q", "-a", "-m", "scratch: C3 K2 removed from the baseline")
    gate(g, tree, git(tree, "rev-parse", "HEAD")[1].strip())


def step05(commit, t):
    print("\n=== STEP 05 (B-T04a-05): a threshold made to depend on simulator source")
    tree = clone(commit, os.path.join(t, "s05", "indep-clone"))
    path = os.path.join(tree, "checker", "evidence_in.py")
    anchor = b"            values[name] = got\n"
    edit(path, anchor, anchor + INDEP.encode())
    print("  inserted after `values[name] = got` in load_thresholds:\n    %s" % INDEP.strip())
    rc, out = run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests/host", "-t",
                   "tests/host", "-p", "test_checker_*.py"], cwd=tree, timeout=3600)
    lines_with(out, "Ran ", "OK", "FAILED", "FAIL:", "ERROR:", "opened", limit=14)
    rc, out = run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests/host", "-t",
                   "tests/host", "-p", "test_checker_independence.py"], cwd=tree, timeout=600)
    lines_with(out, "Ran ", "OK", "FAILED", "FAIL:", "ERROR:", "opened", limit=8)
    probe = ("import sys; sys.path.insert(0, %r); import evidence_in; "
             "print('k4_task_speed_mm_s', evidence_in.load_thresholds()['values']['k4_task_speed_mm_s'])"
             % os.path.join(tree, "checker"))
    rc, out = run([sys.executable, "-I", "-c", probe])
    lines_with(out, "k4_task_speed_mm_s")
    edit(os.path.join(tree, "target", "include", "sim_core.h"), b"static inline int sim_tick",
         b"static inline int renamed_tick")
    print("  then, in that clone only: target/include/sim_core.h 'static inline int sim_tick' -> "
          "'static inline int renamed_tick'")
    rc, out = run([sys.executable, "-I", "-c", probe])
    lines_with(out, "k4_task_speed_mm_s")


def step06(commit, t):
    print("\n=== STEP 06 (B-T04a-06): the two sentences against the history")
    tree = clone(commit, os.path.join(t, "s06", "clone"))
    rc, out = git(tree, "log", "--oneline", "--", "docs/checker-rules.md")
    print("$ git log --oneline -- docs/checker-rules.md\n" + "".join("     %s\n" % l for l in out.splitlines()))
    for path, sentence in SENTENCES:
        with open(os.path.join(tree, path), encoding="utf-8") as f:
            text = f.read()
        print("  %s holds %r: %s" % (path, sentence, "yes" if sentence in " ".join(text.split()) else "no"))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("commit")
    ap.add_argument("--only", default="01,02,03,04,05,06")
    ap.add_argument("--tools", action="store_true")
    a = ap.parse_args(argv)
    commit = git(REPO, "rev-parse", "--verify", a.commit + "^{commit}")[1].strip()
    print("codex_steps: commit %s; steps %s%s" % (commit, a.only, "; with the mutant and sweep tools" if a.tools else ""))
    print("tools: %s; %s; %s" % (sys.version.split()[0], run(["git", "--version"], quiet=True)[1].strip(),
                                 run(["gcc", "--version"], quiet=True)[1].splitlines()[0]))
    with tempfile.TemporaryDirectory() as t:
        PLACES.append((t, "$T"))
        for step in a.only.split(","):
            {"01": lambda: step01(commit, t), "02": lambda: step02(commit, t, a.tools),
             "03": lambda: step03(commit, t), "04": lambda: step04(commit, t), "05": lambda: step05(commit, t),
             "06": lambda: step06(commit, t)}[step]()
            sys.stdout.flush()
    print("\ncodex_steps: done (commit %s)" % commit[:12])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

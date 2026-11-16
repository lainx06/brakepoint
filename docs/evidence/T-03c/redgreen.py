#!/usr/bin/env python3
"""T-03c red/green record (card A1; plan section 5): every ruling's host tests red on the code before its fix, green
on the fix, from a fresh clone (the C harnesses are compiled fresh inside it, so every build is clean).

    python3 -I docs/evidence/T-03c/redgreen.py m1 FIX            # milestone 1 (R113, R116-R123, R126)
    python3 -I docs/evidence/T-03c/redgreen.py m1 FIX --survey   # print what fails on the old code, check nothing

A fresh clone of FIX, run with the GIT_* variables removed (R43). Green: every test of the milestone's modules passes
on FIX as committed. Red: the same clone with the milestone's fixed files taken from before the fix -- the code from
the refactor commit (R125 Q4: 8ea3992 holds 7f0e136's behaviour, with the two moved pieces), the documents from the
commit before the docs-first commit, a file the fix created removed -- and the tests kept as in FIX: exactly the tests
listed below fail, each for its own stated reason (a text its failure output must contain), and every other test of
those modules passes. A CHECK line per claim; exit 0 only if every CHECK passes. Nothing in the repository is written;
the clone is deleted at the end.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

M1 = {
    "old_code": "8ea3992",   # the refactor commit: 7f0e136's behaviour
    "code": ("host/a6_check.py", "host/baseline_gate.py", "checker/evidence_in.py", "checker/rules.py",
             "target/include/lab_judge.h", "target/include/sim_core.h", "target/include/sim_trace_read.h",
             "target/sim/simd.c", "target/tests/lab_test.c"),
    "old_docs": "29fc94e",   # the commit before the docs-first commit 77e09f7
    "docs": ("docs/trace-format.md", "docs/checker-rules.md", "docs/device-contract.md",
             "target/controllers/forking_controller.c", "target/runner/runner.c", "target/controllers/boundary_probe.c"),
    "created": ("docs/isolation.md",),
    "modules": ("test_t03c_docs", "test_lab_judge", "test_a6_lab", "test_checker_rules", "test_checker_gates",
                "test_checker_recorded_t03b", "test_checker_baseline_gate", "test_t03b_r103", "test_fixtures",
                "test_simd_source", "test_sim_core"),
    "red": {},   # filled from the survey: test id -> (ruling, the text its red failure must show)
}
MILESTONES = {"m1": M1}

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def run(cmd, cwd, env=None, timeout=3000):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def unittests(clone, env, modules):
    """{test id: 'ok'|'FAIL'|'ERROR'} and {test id: failure text} for the modules, run in the clone (one unittest
    discover per module: python3 -I keeps the current folder off sys.path, discover -s puts tests/host on it)."""
    status, texts, outs = {}, {}, []
    for mod in modules:
        p = run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-v", "-s", "tests/host", "-t",
                 "tests/host", "-p", mod + ".py"], clone, env)
        out = p.stdout + p.stderr
        outs.append(out)
        for m in re.finditer(r"(?m)^(\w+) \(([\w.]+)\)", out):   # the verbose line of every test that ran
            status.setdefault(m.group(2), "ok")
        for m in re.finditer(r"(?ms)^(FAIL|ERROR): \w+ \(([\w.]+)\)[^\n]*\n-+\n(.*?)(?=^={20,}|^-{20,}\nRan )", out):
            if status.get(m.group(2)) != "ERROR":
                status[m.group(2)] = m.group(1)
            texts[m.group(2)] = texts.get(m.group(2), "") + m.group(3)
        if "Ran " not in out:
            status["%s (did not run)" % mod] = "ERROR"
    return status, texts, "\n".join(outs)


def main(argv):
    if len(argv) not in (3, 4) or argv[1] not in MILESTONES or (len(argv) == 4 and argv[3] != "--survey"):
        print(__doc__)
        return 2
    ms, fix, survey = MILESTONES[argv[1]], argv[2], len(argv) == 4
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    tmp = tempfile.mkdtemp()
    clone = os.path.join(tmp, "repo")
    try:
        for c in (ms["old_code"], ms["old_docs"], fix):
            print("%s = %s" % (c, run(["git", "-C", REPO, "rev-parse", c], REPO, env).stdout.strip()))
        r = run(["git", "clone", "--quiet", "--no-hardlinks", REPO, clone], tmp, env)
        check(r.returncode == 0, "fresh clone made")
        r = run(["git", "-C", clone, "checkout", "--quiet", fix], clone, env)
        check(r.returncode == 0, "the clone is at %s" % fix)
        for old, files in ((ms["old_code"], ms["code"]), (ms["old_docs"], ms["docs"])):
            for f in files:
                d = run(["git", "-C", clone, "diff", "--quiet", old, fix, "--", f], clone, env)
                check(d.returncode == 1, "%s differs between %s and %s" % (f, old, fix))
        for f in ms["created"]:
            check(run(["git", "-C", clone, "cat-file", "-e", "%s:%s" % (ms["old_docs"], f)], clone, env).returncode != 0,
                  "%s does not exist at %s (the fix created it)" % (f, ms["old_docs"]))
        if not survey:
            status, texts, out = unittests(clone, env, ms["modules"])
            print("green: %d tests run, %d ok" % (len(status), sum(v == "ok" for v in status.values())))
            check(len(status) > 0 and all(v == "ok" for v in status.values()),
                  "green: every test of %s passes on %s" % (", ".join(ms["modules"]), fix))
            check(set(ms["red"]) <= set(status), "green: every red test named here exists and ran (%d)" % len(ms["red"]))
        for old, files in ((ms["old_code"], ms["code"]), (ms["old_docs"], ms["docs"])):
            r = run(["git", "-C", clone, "checkout", "--quiet", old, "--"] + list(files), clone, env)
            check(r.returncode == 0, "red: %d file(s) taken from %s" % (len(files), old))
        for f in ms["created"]:
            os.remove(os.path.join(clone, f))
        status, texts, out = unittests(clone, env, ms["modules"])
        failed = {t for t, v in status.items() if v in ("FAIL", "ERROR")}
        print("red: %d tests run, %d failed or errored" % (len(status), len(failed)))
        if survey:
            for t in sorted(failed):
                lines = [l for l in texts.get(t, "").splitlines() if l.strip()]
                print("SURVEY %s %s | %s" % (status[t], t, " / ".join(l.strip() for l in lines[-3:])[:400]))
            return 0
        check(failed == set(ms["red"]), "red: exactly the %d named tests fail, no other (extra: %s; missing: %s)" % (
            len(ms["red"]), sorted(failed - set(ms["red"])), sorted(set(ms["red"]) - failed)))
        for t, (ruling, needle) in sorted(ms["red"].items()):
            txt = texts.get(t, "")
            check(t in failed and needle in txt, "red, %s, %s: %s for its reason (%r)" % (
                ruling, t.split(".", 1)[1], status.get(t, "not run"), needle))
        if bad:
            print(out[-6000:])
    finally:
        shutil.rmtree(tmp)
    print("T-03c %s red/green: %s" % (argv[1], "every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

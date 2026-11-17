#!/usr/bin/env python3
"""T-04b red/green record (CLAUDE.md: every fix red first, then green, both from clean builds): each ruling's host tests
red on the code before its fix, green on the fix, from a fresh clone (any C harness is compiled fresh inside it).

    python3 -I docs/evidence/T-04b/redgreen.py r134 FIX            # R134 #1-#3 (the Codex re-check of T-03c)
    python3 -I docs/evidence/T-04b/redgreen.py r134 FIX --survey   # print what fails on the old code, check nothing

The form of docs/evidence/T-03c/redgreen.py. A fresh clone of FIX, run with the GIT_* variables removed (R43). Green:
every test of the milestone's modules passes on FIX as committed. Red: the same clone with the milestone's fixed files
taken from before the fix (R134: host/a6_check.py and docs/trace-format.md from 4419905, the commit R134 names) and the
tests kept as in FIX: exactly the tests listed below fail, each for its own stated reason (a text its failure output
must contain), and every other test of those modules passes. A CHECK line per claim; exit 0 only if every CHECK passes.
Nothing in the repository is written; the clone is deleted at the end.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

A6PASS = "0 != 1 : A6 PASS run=lab-20261116T222413Z (acceptance)"
NOFN = "has no attribute 'writer_client_problems'"

R134 = {
    "old_code": "4419905",   # the T-03c close: the a6 the Codex re-check ran (R134: "red on 4419905")
    "code": ("host/a6_check.py",),
    "old_docs": "4419905",
    "docs": ("docs/trace-format.md",),
    "created": (),
    "modules": ("test_t04b_r134", "test_a6_lab", "test_a6_check", "test_checker_gates", "test_t03b_r103",
                "test_t03b_r104"),
    # test id -> (ruling, a text its red failure must show), from the survey of 5c9cdeb (every failing test listed)
    "red": {
        "test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_1_a_motor_write_client_without_a_writer":
            ("R134 #1", A6PASS),
        "test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_1_a_motor_writer_without_its_client_line":
            ("R134 #1", A6PASS),
        "test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_1_the_checker_withholds_k5s_pass_on_the_second_reproducer":
            ("R134 #1", "['does not apply', 'does not apply', 'does not apply', 'PASS', 'PASS']"),
        "test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_2_a_ctl_refusal_with_writer_held_1":
            ("R134 #2", A6PASS),
        "test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_3_a_client_line_in_the_replay_section":
            ("R134 #3", A6PASS),
        "test_t04b_r134.R134IsDocumented.test_the_three_rules":
            ("R134", "'The evidence check also pairs every live motor WRITER open with the CLIENT line right after it' "
                     "not found"),
        "test_t04b_r134.R134OnePairingRule.test_a_pair_as_simd_writes_it": ("R134 #1", NOFN),
        "test_t04b_r134.R134OnePairingRule.test_a_write_client_with_no_writer": ("R134 #1", NOFN),
        "test_t04b_r134.R134OnePairingRule.test_another_tick": ("R134 #1", NOFN),
        "test_t04b_r134.R134OnePairingRule.test_each_witness_field": ("R134 #1", NOFN),
        "test_t04b_r134.R134OnePairingRule.test_the_client_line_missing_or_not_right_after": ("R134 #1", NOFN),
        "test_t04b_r134.R134OnePairingRule.test_the_pid_is_the_controllers": ("R134 #1", NOFN),
        "test_t04b_r134.R134OnePairingRule.test_two_writers_each_with_its_line": ("R134 #1", NOFN),
        "test_t04b_r134.R134TwoAndThreeOnLines.test_2_a_ctl_refusal_has_writer_held_0":
            ("R134 #2", "Lists differ: [] != ['simd.X: DENIED at tick 3 device=ctl has"),
        "test_t04b_r134.R134TwoAndThreeOnLines.test_3_a_client_line_only_in_a_live_section":
            ("R134 #3", "Lists differ: [] != ['simd.X: CLIENT at tick 3 in a section th"),
    },
}
MILESTONES = {"r134": R134}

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
        # A failure block: "FAIL: name (id)[ (subtest)]", the first line of the test's docstring if it has one (a
        # line that is not dashes), then a line of dashes. The docstring line was missed before (T-03c M1's first
        # record dropped a red test that has a docstring); every block is now counted against unittest's own totals.
        blocks = list(re.finditer(r"(?ms)^(FAIL|ERROR): \w+ \(([\w.]+)\)[^\n]*\n(?:(?!-{20,}\n)[^\n]*\n)?-{20,}\n"
                                  r"(.*?)(?=^={20,}|^-{20,}\nRan )", out))
        for m in blocks:
            if status.get(m.group(2)) != "ERROR":
                status[m.group(2)] = m.group(1)
            texts[m.group(2)] = texts.get(m.group(2), "") + m.group(3)
        heads = len(re.findall(r"(?m)^(?:FAIL|ERROR): ", out))
        tot = re.search(r"(?m)^FAILED \((?:failures=(\d+))?(?:, )?(?:errors=(\d+))?\)", out)
        said = (int(tot.group(1) or 0) + int(tot.group(2) or 0)) if tot else 0
        if not (len(blocks) == heads == said):
            status["%s (failure blocks %d, FAIL/ERROR lines %d, unittest's total %d)" % (mod, len(blocks), heads,
                                                                                         said)] = "ERROR"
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
            at_old = ms[ms.get("created_at", "old_docs")]
            check(run(["git", "-C", clone, "cat-file", "-e", "%s:%s" % (at_old, f)], clone, env).returncode != 0,
                  "%s does not exist at %s (the fix created it)" % (f, at_old))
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
                print("SURVEY %s %s\n%s\nEND SURVEY" % (status[t], t, texts.get(t, "")))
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
    print("T-04b %s red/green: %s" % (argv[1], "every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

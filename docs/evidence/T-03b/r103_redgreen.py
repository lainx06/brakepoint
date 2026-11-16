#!/usr/bin/env python3
"""T-03b, ruling R103: the host tests for F-C1 to F-C4, red on the code before R103, then green.

    python3 -I docs/evidence/T-03b/r103_redgreen.py OLD_COMMIT FIX_COMMIT

A fresh clone of FIX_COMMIT, run with the GIT_* variables removed (a6's replay refuses them, R43). Green: the five
test modules that read or run the changed code pass on FIX_COMMIT as committed. Red: the same clone with the five
changed code files taken from OLD_COMMIT (the commit that recorded R103 and its design, before any code), the tests
kept as in FIX_COMMIT: exactly the R103 tests listed below fail or error, each for its own stated reason (a needle its
failure text must contain), and every other test of those modules passes. A CHECK line is printed for every claim.
Exit 0 only if every CHECK passes. Nothing in the repository is written; the clone is deleted at the end.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SWAP = ("target/tests/lab_test.c", "target/include/lab_judge.h", "target/controllers/boundary_probe.c",
        "target/runner/runner.c", "tests/host/lab_judge_host.c")
MODULES = ("test_t03b_r103", "test_lab_judge", "test_ctrl", "test_runner_source", "test_mutants", "test_lab_ktrace")
# test id -> a text its red failure must show (why it is red on the old code)
RED = {
    "test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_a6_accepts_the_boundary_probe_section_where_lab_test_puts_it":
        "BEGIN boundary_probe.I1 inside open section lab_test",
    "test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_lab_test_prints_no_section_marker_itself": "=== CRASHLAB",
    "test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_the_section_file_cannot_be_missing_silently":
        "write_probe_section",
    "test_t03b_r103.FC2HashesOnEveryReturnAfterTheTrace.test_every_return_after_the_trace_loaded_notes_the_hashes":
        "a return after the trace loaded without the hashes",
    "test_t03b_r103.FC2HashesOnEveryReturnAfterTheTrace.test_the_hash_note_is_the_rows_form": "note_hashes",
    "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_no_proc_scan": "'/proc' unexpectedly found",
    "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_signal_simd_signals_the_pid_the_runner_gave_or_records_not_attempted":
        "simd_pid_from_env",
    "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_write_trace_without_a_trace_is_not_attempted":
        'not_attempted("write_trace");',
    "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_the_report_has_the_two_line_forms_the_judge_reads": "not_attempted",
    "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_the_runner_gives_the_pid_to_row_i1s_controller_only":
        "--give-simd-pid",
    "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_lab_test_asks_for_the_pid_in_row_i1_only": "give_simd_pid",
    "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_row_i1_reads_every_report_line_with_the_judges_parser":
        "probes[16]",
    "test_t03b_r103.FC4TheStatProbe.test_the_probe_stats_both_devices": "stat_log",
    "test_t03b_r103.FC4TheStatProbe.test_the_judges_expected_errnos_are_isolation_mds": "LJ_I1_WANT",
    "test_lab_judge.TestRowI1R103.test_not_attempted_is_inconclusive": "signal_simd_not_reported",
    "test_lab_judge.TestRowI1R103.test_no_target_is_inconclusive": "PASS",
    "test_lab_judge.TestRowI1R103.test_each_action_needs_its_documented_errno": "PASS",
    "test_lab_judge.TestRowI1R103.test_the_stat_reports_are_required": "PASS",
    "test_lab_judge.TestRowI1R103.test_a_repeated_report_fails": "PASS",
    "test_lab_judge.TestRowI1R103.test_the_report_line_parser_is_strict": "ERR usage",
    "test_lab_judge.TestRowI1R103.test_the_section_text": "ERR usage",
    # an existing test whose edit case quotes row_plain's run_runner call: the call gained give_simd_pid (R103 #2), so
    # the case's text changed with the code; on the old code that text is not there
    "test_lab_ktrace.TestLabTestSource.test_each_condition_fails_once": "rw->arg, 0);",
}

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def run(cmd, cwd, env=None, timeout=3000):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def unittests(clone, env):
    """{test id: 'ok'|'FAIL'|'ERROR'} and {test id: failure text} for MODULES, run in the clone (one unittest
    discover per module: python3 -I keeps the current folder off sys.path, discover -s puts tests/host on it)."""
    status, texts, outs = {}, {}, []
    for mod in MODULES:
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
    if len(argv) != 3:
        print(__doc__)
        return 2
    old, fix = argv[1], argv[2]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    tmp = tempfile.mkdtemp()
    clone = os.path.join(tmp, "repo")
    try:
        for c in (old, fix):
            print("%s = %s" % (c, run(["git", "-C", REPO, "rev-parse", c], REPO, env).stdout.strip()))
        r = run(["git", "clone", "--quiet", "--no-hardlinks", REPO, clone], tmp, env)
        check(r.returncode == 0, "fresh clone made")
        r = run(["git", "-C", clone, "checkout", "--quiet", fix], clone, env)
        check(r.returncode == 0, "the clone is at %s" % fix)
        for f in SWAP:
            d = run(["git", "-C", clone, "diff", "--quiet", old, fix, "--", f], clone, env)
            check(d.returncode == 1, "%s differs between %s and %s (a file R103 changes)" % (f, old, fix))
        status, texts, out = unittests(clone, env)
        print("green: %d tests run, %d ok" % (len(status), sum(v == "ok" for v in status.values())))
        check(len(status) > 0 and all(v == "ok" for v in status.values()),
              "green: every test of %s passes on %s" % (", ".join(MODULES), fix))
        check(set(RED) <= set(status), "green: every R103 test named here exists and ran (%d)" % len(RED))
        r = run(["git", "-C", clone, "checkout", "--quiet", old, "--"] + list(SWAP), clone, env)
        check(r.returncode == 0, "red: the five code files taken from %s" % old)
        status, texts, out = unittests(clone, env)
        failed = {t for t, v in status.items() if v in ("FAIL", "ERROR")}
        print("red: %d tests run, %d failed or errored" % (len(status), len(failed)))
        check(failed == set(RED), "red: exactly the %d R103 tests fail, no other (extra: %s; missing: %s)" % (
            len(RED), sorted(failed - set(RED)), sorted(set(RED) - failed)))
        for t, needle in sorted(RED.items()):
            txt = texts.get(t, "")
            check(t in failed and needle in txt, "red, %s: %s for its reason (%r)" % (
                t.split(".", 1)[1], status.get(t, "not run"), needle))
        if bad:
            print(out[-6000:])
    finally:
        shutil.rmtree(tmp)
    print("r103 red/green: %s" % ("every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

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

A6PASS = "0 != 1 : A6 PASS run=lab-20261116T155030Z (acceptance)"
NOFILE = "No such file or directory: "
K5PASS = "('K5', True, 'PASS'"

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
    # test id -> (ruling, a text its red failure must show), from the survey of 0a6f58a and, with the parser fixed
    # for tests with a docstring, of ceef7fc (every failing test listed)
    "red": {
        "test_a6_lab.TestLabRules.test_rule_11_t03b_rows": ("R117", "'DENIED 40 device=motor pid=1778 type=unapproved_t result=EPERM writer_held=1\\n' not found"),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_c2_an_action_missing": ("R113", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_c2_open_ctl_succeeded": ("R113", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_c2_the_probe_section_removed": ("R113", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_c4_two_lines_left_at_tick_999": ("R118", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_r116_a_witness_stripped": ("R116", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_r117_a_device_in_a_t03b_run": ("R117", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_r118_a_line_out_of_tick_order": ("R118", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_r118_lines_deleted": ("R118", A6PASS),
        "test_a6_lab.TestT03cOnTheFinalT03bRun.test_r126_the_ctl_refusal_removed": ("R126", A6PASS),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r113_a_disagreement_with_test_i1": ("R113", "TEST I1 says FAIL (R113)' not found in []"),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r113_each_wrong_result": ("R113", "False is not true : []"),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r113_no_probe_section": ("R113", "is not in the evidence (R113)\" not found in []"),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r113_the_table_is_the_judges": ("R113", "has no attribute 'i1_table'"),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r117_a_ctl_refusal_is_not_counted": ("R117", "are not present' not found in []"),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r117_the_t03b_form_in_a_new_run": ("R117", "in a run made after T-03b (R117)' not found in []"),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r118_the_counts_must_be_test_c9s": ("R118", "(R118)\" not found in []"),
        "test_a6_lab.TestT03cRulesOnANewRun.test_r126_the_ctl_refusal_must_be_the_controllers": ("R126", "result=EPERM; R126)\" not found in []"),
        "test_checker_baseline_gate.Previous.test_r122_the_whole_run_folder_is_the_records_commits": ("R122", "0 != 1 : ['baseline gate: the baseline of commit"),
        "test_checker_gates.SectionReader.test_the_motor_lines_are_kept_in_their_order": ("R117, R118", "'device': None, 'block': 0"),
        "test_checker_recorded_t03b.CodexC4OnTheFinalRun.test_two_lines_at_tick_999": ("R118", "'PASS' != 'INCONCLUSIVE'"),
        "test_checker_rules.K5.test_pass": ("R117", "'denied_ctl': 0"),
        "test_checker_rules.K5CheckerV3.test_r117_a_ctl_refusal_is_not_a_motor_refusal": ("R117", K5PASS),
        "test_checker_rules.K5CheckerV3.test_r117_a_section_in_both_forms_is_refused": ("R117", "Refused not raised"),
        "test_checker_rules.K5CheckerV3.test_r118j_a_tick_outside_the_run": ("R118", K5PASS),
        "test_checker_rules.K5CheckerV3.test_r118k_a_line_outside_its_tick": ("R118", K5PASS),
        "test_checker_rules.K5CheckerV3.test_r118l_counts_unlike_lab_tests": ("R118", K5PASS),
        "test_lab_judge.TestMovedToTheJudgeT03c.test_another_identity_is_inconclusive": ("R116", "INCONCLUSIVE simd_witness_not_uid_1000 uid=0 type=default__ctl"),
        "test_lab_judge.TestR116EveryMotorOpenWitnessed.test_a_plain_open_in_an_enforcing_run": ("R116", "False is not true : PASS"),
        "test_lab_judge.TestR116EveryMotorOpenWitnessed.test_a_second_open_is_checked_too": ("R116", "False is not true : PASS"),
        "test_lab_judge.TestR116EveryMotorOpenWitnessed.test_the_gid_is_checked": ("R116", "False is not true : PASS"),
        "test_lab_judge.TestR117DeniedNamesItsDevice.test_a_ctl_refusal_is_not_a_motor_refusal": ("R117", "PASS cruise_tick=200 f4_tick=40 denied=2 held0=1 held1=1"),
        "test_lab_judge.TestR117DeniedNamesItsDevice.test_a_line_without_its_device_is_inconclusive": ("R117", "False is not true : PASS cruise_tick=200"),
        "test_lab_judge.TestR117DeniedNamesItsDevice.test_a_section_mixing_the_two_forms_is_refused": ("R117", "0 != 2 : PASS"),
        "test_lab_judge.TestR117DeniedNamesItsDevice.test_the_counts_are_motor_refusals": ("R117", "denied=3 held0=2 held1=1"),
        "test_lab_judge.TestR117DeniedNamesItsDevice.test_the_line_names_the_device": ("R117", "type=default__ctl result=EPERM writer_held=0\\n' not found"),
        "test_lab_judge.TestR119FailOutranksInconclusive.test_codex_c3_reproducer": ("R119", "INCONCLUSIVE signal_simd_not_attempted open_ctl_not_refused rc=3 errno=0"),
        "test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_c9_with_a_window_missing": ("R120", "FAIL no_denied_with_no_writer_held"),
        "test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_c9_with_no_denied_line": ("R120", "FAIL no_denied_lines"),
        "test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_i1_with_an_action_missing": ("R120", "FAIL signal_simd_not_reported"),
        "test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_the_reader_refuses_a_report_it_cannot_hold": ("R120", "PASS expired_tick=15 probes=16"),
        "test_lab_judge.TestR126OpenCtlNeedsSimdsRecord.test_a_line_that_is_not_the_controllers_ctl_refusal": ("R126", "False is not true : PASS expired_tick=15 probes=8"),
        "test_lab_judge.TestR126OpenCtlNeedsSimdsRecord.test_the_line_missing": ("R126", "False is not true : PASS expired_tick=15 probes=8"),
        "test_lab_judge.TestR126OpenCtlNeedsSimdsRecord.test_the_line_present": ("R126", "'ctl_denied=1' not found"),
        "test_lab_judge.TestRowI1R103.test_not_attempted_is_inconclusive": ("R119", "INCONCLUSIVE signal_simd_not_attempted open_ctl_not_refused"),
        "test_lab_judge.TestRowI1R103.test_the_stat_reports_are_required": ("R120", "FAIL stat_ctl_not_reported"),
        "test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_a6_accepts_the_boundary_probe_section_where_lab_test_puts_it": ("R113", "Lists differ: [] != ['I1: signal_simd errno=3"),
        "test_t03b_r103.FC3TheProbeGetsSimdsPid.test_row_i1_reads_every_report_line_with_the_judges_parser": ("R120", "'lj_probe_line(l, np < max ? &probes[np] : &extra)' not found"),
        "test_t03c_docs.R117TheDeniedLineNamesItsDevice.test_the_denied_row_no_longer_says_the_section_tells_the_device": ("R117", "'The device is told apart by the simd section the line is in' unexpectedly found"),
        "test_t03c_docs.R117TheDeniedLineNamesItsDevice.test_the_documented_form_has_the_device": ("R117", "DENIED <tick> device=<motor|ctl> pid=<n>"),
        "test_t03c_docs.R118K5CrossCheckIsStated.test_k5_names_the_three_record_checks": ("R118", "(j) a DENIED line's tick is outside"),
        "test_t03c_docs.R118K5CrossCheckIsStated.test_what_a_rule_reads_lists_the_test_line_as_a_cross_check_only": ("R118, R125 Q5", "\"From lab_test's section, for K5 only\" not found"),
        "test_t03c_docs.R121UserGoneMeansWhatItDoes.test_isolation_md_states_the_meaning_and_the_pid_checks": ("R121", NOFILE),
        "test_t03c_docs.R121UserGoneMeansWhatItDoes.test_no_document_or_comment_keeps_the_old_claim": ("R121", "'so no process of that user is left' unexpectedly found"),
        "test_t03c_docs.R121UserGoneMeansWhatItDoes.test_the_exit_row_of_user_gone_states_the_meaning": ("R121", "the cleanup helper ran as the controller's user and sent the signal\" not found"),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_forking_controller_comment": ("R123", "'redefined by R87' unexpectedly found"),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_group_gone_keeps_its_old_meaning": ("R123", NOFILE),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_no_proc_scan_and_the_helper_described": ("R123", NOFILE),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_open_ctl_needs_the_denied_line_r126": ("R123, R126", NOFILE),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_abilities_listed_are_the_policys": ("R123", NOFILE),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_action_count_is_the_tables": ("R123", NOFILE),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_expected_results_are_the_judges": ("R123", NOFILE),
        "test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_maintained_doc_is_cited_not_t03bs_copy": ("R123", "'docs/evidence/T-03b/isolation.md' unexpectedly found"),
},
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
    print("T-03c %s red/green: %s" % (argv[1], "every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""T-03c red/green record (card A1; plan section 5): every ruling's host tests red on the code before its fix, green
on the fix, from a fresh clone (the C harnesses are compiled fresh inside it, so every build is clean).

    python3 -I docs/evidence/T-03c/redgreen.py m1 FIX            # milestone 1 (R113, R116-R123, R126)
    python3 -I docs/evidence/T-03c/redgreen.py m2 FIX            # milestone 2 (R114, R115, R125 Q3, R128 #1-#6)
    python3 -I docs/evidence/T-03c/redgreen.py r131 FIX          # R131 #1 (CLIENT access=none) and #2 (docs)
    python3 -I docs/evidence/T-03c/redgreen.py r132 FIX          # R132 #4 (the card from locks/card; the v3 paragraph)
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
M2 = {
    "old_code": "b680b76",   # milestone 1's code (the R128 record changed only plan.md)
    "code": ("checker/evidence_in.py", "host/a6_check.py", "host/baseline_gate.py", "host/evidence.py",
             "target/controllers/forking_controller.c", "target/controllers/unapproved_client.c",
             "target/include/lab_judge.h", "target/include/sim_core.h", "target/include/sim_trace_read.h",
             "target/runner/runner.c", "target/sim/simd.c", "target/tests/lab_test.c"),
    "old_docs": "b680b76",   # the commit before milestone 2's docs-first commit 6d74eed
    "docs": ("docs/trace-format.md", "docs/checker-rules.md", "docs/device-contract.md", "docs/isolation.md"),
    "created": ("target/include/lab_f4.h",),
    "created_at": "old_code",
    "modules": ("test_t03c_docs", "test_lab_judge", "test_a6_lab", "test_checker_gates", "test_checker_baseline_gate",
                "test_fixtures", "test_t03c_m2_source", "test_runner_source", "test_t03b_r103", "test_checker_rules",
                "test_checker_recorded_t03b", "test_simd_source", "test_sim_core", "test_mutants"),
    # test id -> (ruling, a text its red failure must show), from the survey of 514e950 (every failing test listed)
    "red": {
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_q3a_an_unknown_client': ('R125 Q3a', 'False is not true : []'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_q3b_the_escaped_childs_witness': ('R125 Q3b', 'False is not true : []'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r114_the_controllers_group_seen_by_the_kernel': ('R114', 'False is not true : []'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r114_the_escape_is_the_runners': ('R114', 'False is not true : []'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r114_the_forking_section': ('R114', 'False is not true : []'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r115_client_lines_in_their_block': ('R115', "'=== CRASHLAB BEGIN simd.C1\\nSCENARIO sha256=5ca5b3775400acb8a8b07571e"),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r115_each_row_needs_its_controllers_witness': ('R115', 'False is not true : []'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r128_2_the_sections_are_bound_by_hash': ('R128 #2', 'False is not true : []'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r128_6_the_user_probe_is_recorded': ('R128 #6', 'False is not true : []'),
        'test_a6_lab.TestT03cOnTheFinalT03bRun.test_a_client_line_in_a_t03b_run': ('R115', "'simd.C1: a CLIENT line in a committed run made before T-03c (R115)' n"),
        'test_checker_baseline_gate.Gate.test_baseline_must_guard_each_required_file': ('R128 #1', "0 != 1 : ['baseline gate: the baseline of commit "),
        'test_checker_gates.SectionReader.test_client_lines_are_read_for_their_form_only': ('R115', 'an unknown line'),
        'test_fixtures.TestTraceReaderClientLines.test_read_and_not_an_accept_log_input': ('R115', "'\\nCLIENT 0 device=lidar access=r pid=1001 uid=1000 gid=1000 type=defa"),
        'test_fixtures.TestTraceReaderClientLines.test_refused_out_of_its_block_or_form': ('R115', "'type=default\\n' not found in '=== CRASHLAB BEGIN simd.script\\nSCENARI"),
        'test_lab_judge.TestR114TheRunnerShowsTheEscape.test_a_report_it_cannot_hold': ('R114', 'False is not true : ERR usage'),
        'test_lab_judge.TestR114TheRunnerShowsTheEscape.test_the_groups': ('R114', 'False is not true : PASS'),
        'test_lab_judge.TestR114TheRunnerShowsTheEscape.test_the_line_forms_are_strict': ('R114', "'unparsed_lines=1\\n' not found in 'ERR usage\\n'"),
        'test_lab_judge.TestR114TheRunnerShowsTheEscape.test_the_section': ('R114', "'ERR usage\\n' != '=== CRASHLAB BEGIN forking_controller.I2\\[288 chars]"),
        'test_lab_judge.TestR115ClientWitness.test_a_witness_that_is_not_the_controllers_user': ('R115', 'False is not true : PASS'),
        'test_lab_judge.TestR115ClientWitness.test_no_witness_of_the_controller': ('R115', 'False is not true : PASS'),
        'test_lab_judge.TestR115ClientWitness.test_q3a_an_unknown_client': ('R125 Q3a', 'False is not true : PASS'),
        'test_lab_judge.TestR115ClientWitness.test_q3b_the_escaped_childs_own_witness': ('R125 Q3b', 'False is not true : PASS'),
        'test_lab_judge.TestR128ExactlyAttemptsPerWindow.test_one_shared_constant': ('R128 #3', "No such file or directory: "),
        'test_lab_judge.TestR128ExactlyAttemptsPerWindow.test_one_too_few_or_too_many': ('R128 #3', 'False is not true : PASS cruise_tick=200 f4_tick=40 denied=2 held0=1 h'),
        'test_lab_judge.TestR128LineCountsAreEvidence.test_f4_fault_lines': ('R128 #5', 'False is not true : FAIL f4_fault_lines=0_not_1 cruise_tick=200 f4_tic'),
        'test_lab_judge.TestR128LineCountsAreEvidence.test_fault_lines': ('R128 #5', 'False is not true : FAIL fault_lines=0_not_1 fault_tick=250 disconnect'),
        'test_lab_judge.TestR128LineCountsAreEvidence.test_log_and_f3_lines': ('R128 #5', 'False is not true : FAIL log_lines=4_below_100 log_lines=4 blocked_tic'),
        'test_runner_source.TestRunnerSource.test_t03b_f4_launch_isolation_and_user_containment': ('R128 #4', '0 != 2'),
        'test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_a6_accepts_the_boundary_probe_section_where_lab_test_puts_it': ('R128 #2', 'substring not found'),
        'test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_lab_test_prints_no_section_marker_itself': ('R128 #2', 'substring not found'),
        'test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_the_section_file_cannot_be_missing_silently': ('R128 #2', 'substring not found'),
        'test_t03b_r103.FC3TheProbeGetsSimdsPid.test_the_runner_gives_the_pid_to_row_i1s_controller_only': ('R128 #4', 'substring not found'),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_isolation_md': ('R114, R115, R128 #6', "'That the child escaped is shown by the runner, not by the controller "),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_checker_reads_client_lines_for_their_form_only': ('R115', '"CLIENT lines (T-03c, R115: simd\'s record of each granted device open)'),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_client_line': ('R115', "'\\nCLIENT <tick> device=<motor|lidar|log> access=<r|w|rw> pid=<n> uid="),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_contract_mentions_the_client_line': ('R115', '"as a `CLIENT` line with the kernel\'s view of the client" not found in'),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_exit_line_keys': ('R114, R128 #6', "' escaped_pgid=<n|none> ' not found in 'EXIT simd_rc=<n> controller=<e"),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_f4_deadline': ('R128 #4', "'armed before the F4 windows' not found in '# Plant trace and accept l"),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_section_hashes_and_the_forking_section': ('R114, R128 #2', "'`probe_section_sha256=<hex>`' not found in '# Plant trace and accept "),
        'test_t03c_m2_source.R114R115R128LabTest.test_r114_row_i2': ('R114', "'if (write_fork_section(rw->id) != 0) {' not found"),
        'test_t03c_m2_source.R114R115R128LabTest.test_r115_the_witness_check_after_the_motor_witness': ('R115', "'if (lj_client_check(&cx, t, r->pgid, r->escaped_pid, !policy_gen) != "),
        'test_t03c_m2_source.R114R115R128LabTest.test_r128_2_the_probe_section_is_bound': ('R128 #2', '\'note("probe_section_sha256=%s", section_sha);\' not found'),
        'test_t03c_m2_source.R114R115TheForkingController.test_every_print_is_a_documented_form': ('R114, R115', "Lists differ: ['forking_controller: %s running, pid=%d pgid=%d\\\\n', 'f"),
        'test_t03c_m2_source.R114R115TheForkingController.test_the_child_checks_and_prints_setpgid_then_opens_the_lidar': ('R114, R115', "'int rc = setpgid(0, 0);' not found"),
        'test_t03c_m2_source.R114R115TheForkingController.test_the_parent_opens_the_lidar_before_it_forks': ('R114, R115', '\'open_lidar("parent");\' not found'),
        'test_t03c_m2_source.R114R128TheRunner.test_r114_the_childs_group_before_any_cleanup_signal': ('R114', "'escaped_pgid = getpgid(escaped_pid);' not found"),
        'test_t03c_m2_source.R114R128TheRunner.test_r114_the_controllers_group_right_after_the_spawn': ('R114', "'ctl_pgid_seen = getpgid(ctl_pid);' not found"),
        'test_t03c_m2_source.R114R128TheRunner.test_r128_4_the_deadline_before_the_f4_windows': ('R128 #4', "'run_unapproved(simd, deadline)' not found"),
        'test_t03c_m2_source.R114R128TheRunner.test_r128_6_the_user_probe_after_the_cleanup': ('R128 #6', "'probe_user(ctl_uid, &user_probe_rc, &user_probe_errno);' not found"),
        'test_t03c_m2_source.R115SimdWitnessesEveryGrantedOpen.test_each_handler_witnesses_its_granted_opens': ('R115', "Regex didn't match: 'if \\\\(status == EOK && !wants_write\\\\) \\\\{\\\\s*wit"),
        'test_t03c_m2_source.R115SimdWitnessesEveryGrantedOpen.test_the_witness_reads_the_kernel': ('R115', 'substring not found'),
    },
}
R131 = {
    "old_code": "13ff590",   # R131's docs-first commit: the code of run 1 (d0792ed)
    "code": ("target/include/sim_core.h", "target/include/sim_trace_read.h", "host/a6_check.py", "checker/evidence_in.py"),
    "old_docs": "152c1f8",   # the commit before R131's docs-first commit 13ff590
    "docs": ("docs/trace-format.md", "docs/checker-rules.md", "docs/isolation.md"),
    "created": (),
    "modules": ("test_t03c_docs", "test_fixtures", "test_checker_gates", "test_a6_lab", "test_lab_judge",
                "test_t03c_m2_source", "test_sim_core"),
    # test id -> (ruling, a text its red failure must show), from the survey of 38e41ef (every failing test listed)
    "red": {
        'test_a6_lab.TestR131NoAccessOpen.test_access_none_is_accepted': ('R131 #1', "'CLIENT 4 device=log access=none pid=1001' not found in '=== CRASHLAB "),
        'test_a6_lab.TestR131NoAccessOpen.test_an_undocumented_access_value_is_refused': ('R131 #1', 'False is not true : ["simd.I1: CLIENT line \'CLIENT 4 device=log access'),
        'test_checker_gates.SectionReader.test_r131_access_none_and_no_other_value': ('R131 #1', 'a CLIENT line'),
        'test_fixtures.TestR131NoAccessOpen.test_a_stat_is_recorded_as_access_none_and_read': ('R131 #1', "'\\nCLIENT 1 device=log access=none pid=1001 uid=1000 gid=1000 type=def"),
        'test_lab_judge.TestR131NoAccessOpen.test_i1_with_its_stat_witnessed': ('R131 #1', 'ERR script_trace_malformed_line_10'),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_checker_reads_client_lines_for_their_form_only': ('R131 #1', "'every CLIENT line has exactly `device` (`motor`, `lidar` or `log`), `"),
        'test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_client_line': ('R131 #1', "'\\nCLIENT <tick> device=<motor|lidar|log> access=<r|w|rw|none> pid=<n>"),
        'test_t03c_docs.R131NoAccessAndTheUserProbe.test_access_none_is_documented': ('R131 #1', '"or `none` for a connect that asks for neither, such as a `stat()`, wh'),
        'test_t03c_docs.R131NoAccessAndTheUserProbe.test_the_user_probe_is_stated_uninformative': ('R131 #2', "'uninformative' not found in '# Controller isolation and containment T"),
    },
}
R132 = {
    "old_code": "0270f31",   # R132's docs-first commit: the checker as checker-v2 wrote the card (the constant T-03b)
    "code": ("checker/check.py", "checker/report.py"),
    "old_docs": "eb1de6c",   # the commit before R132's docs-first commit 0270f31
    "docs": ("docs/checker-rules.md",),
    "created": (),
    "modules": ("test_t03c_docs", "test_checker_baseline_gate", "test_checker_independence", "test_checker_report"),
    # test id -> (ruling, a text its red failure must show), from the survey of f35a3bc (every failing test listed)
    "red": {
        'test_checker_baseline_gate.RealTree.test_r132_a_missing_or_malformed_card_lock_refuses': ('R132 #4', '"card": "T-03b"'),
        'test_checker_baseline_gate.RealTree.test_r132_the_card_is_the_trees_locks_card': ('R132 #4', "'T-03b' != 'T-99z'"),
        'test_checker_baseline_gate.RealTree.test_the_proposed_baseline': ('R132 #4', "(1, 'T-03b', 'runs/lab-20261114T000000Z'"),
        'test_checker_independence.FilesRead.test_baseline_opens_only_its_inputs': ('R132 #4', "/locks/card' not found in"),
        'test_t03c_docs.R132TheCheckerV3Paragraph.test_the_card_from_locks': ('R132 #4', "`check.py baseline` writes the record's `card` from `locks/card`"),
        'test_t03c_docs.R132TheCheckerV3Paragraph.test_the_client_form': ('R132 #4', "the row gate knows both DENIED forms and the CLIENT line's form"),
        'test_t03c_docs.R132TheCheckerV3Paragraph.test_the_rulings_and_what_changed': ('R132 #4', 'checker-v3 (T-03c, rulings R117, R118, R125 Q5, R115 with R125 Q3, R131 #1 and R132 #4)'),
    },
}
MILESTONES = {"m1": M1, "m2": M2, "r131": R131, "r132": R132}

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
    print("T-03c %s red/green: %s" % (argv[1], "every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""T-04b red/green record (CLAUDE.md: every fix red first, then green, both from clean builds): each ruling's host tests
red on the code before its fix, green on the fix, from a fresh clone (any C harness is compiled fresh inside it).

    python3 -I docs/evidence/T-04b/redgreen.py r134 FIX            # R134 #1-#3 (the Codex re-check of T-03c)
    python3 -I docs/evidence/T-04b/redgreen.py matrix FIX          # R135: the controller matrix (scope 1)
    python3 -I docs/evidence/T-04b/redgreen.py split FIX           # R135 Q3: the ctrl_rule.h split, plain.c (scope 2)
    python3 -I docs/evidence/T-04b/redgreen.py r141fix FIX         # R141 #1: lab_test.c and runner.c (F-3's fix)
    python3 -I docs/evidence/T-04b/redgreen.py r141guard FIX       # R141 #2, #3: the probe's report, its judges, the
                                                                   # freeze check (the guard of the fix)
    python3 -I docs/evidence/T-04b/redgreen.py r142 FIX            # R142: lab_test.c's other children (F-3's fix)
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
MATRIX = {
    "old_code": "f940800",   # R134's records commit: the lab before any matrix code
    "code": ("host/a6_check.py", "host/evidence.py", "host/qemu-run.sh", "Makefile", "target/tests/lab_test.c",
             "target/image/autorun.sh"),
    "old_docs": "f940800",
    "docs": ("docs/trace-format.md", "docs/checker-rules.md"),
    "created": ("host/matrix_input.py", "host/freeze_check.py", "host/matrix_compare.py", "locks/ktrace-matrix"),
    "created_at": "old_code",
    "modules": ("test_a6_matrix", "test_matrix_target", "test_matrix_compare", "test_t04b_matrix_source",
                "test_qemu_run", "test_lab_ktrace", "test_a6_lab", "test_a6_check", "test_t04b_r134"),
    # test id -> (ruling, a text its red failure must show), from the survey of b3c211b (every failing test listed)
    "red": {
        'test_a6_check.TestA6.test_only_selects_and_rejects_unknown':
            ('R135', "'a6_check: not found or not a target-test, sim, lab or matrix run: tar"),
        'test_a6_matrix.MatrixNames.test_the_folder_name':
            ('R135', 'None != {\'suite\': \'matrix-ai-patch-1\', \'profile\':[128 chars]h-1"}'),
        'test_a6_matrix.MatrixNames.test_the_source_path':
            ('R135', "has no attribute 'MATRIX_SRC_RE'"),
        'test_a6_matrix.MatrixRulesOnSections.test_a_controller_that_keeps_every_fact_passes':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_a_fail_row_is_accepted_when_its_test_line_says_fail':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_no_lab_only_rule_fires':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_r134_applies_to_a_matrix_run':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_rule_11_each_verdict_is_the_one_a6_reads':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_the_controller_is_the_one_the_folder_names':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_the_controller_runs_as_the_dedicated_user':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_the_sections_are_exactly_m1_to_m5':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRulesOnSections.test_the_structure':
            ('R135', "has no attribute 'matrix_version'"),
        'test_a6_matrix.MatrixRunFolder.test_a6_accepts_a_complete_matrix_run_with_a_fail_row':
            ('R135', '1 != 0 : a6_check: not found or not a target-test, sim or lab run: mat'),
        'test_a6_matrix.MatrixRunFolder.test_an_inconclusive_row_is_refused':
            ('R135', "'matrix run needs TESTS total=5 inconclusive=0, has total=5 pass=4 fai"),
        'test_a6_matrix.MatrixRunFolder.test_each_manifest_line':
            ('R135', '1 != 0 : a6_check: not found or not a target-test, sim or lab run: mat'),
        'test_a6_matrix.MatrixRunFolder.test_the_checker_judges_a_matrix_run':
            ('R135', "Lists differ: ['not read', 'not read', 'not read'] != ['ctl-under-test"),
        'test_a6_matrix.MatrixRunFolder.test_the_make_line_names_the_manifests_source':
            ('R135', '"commands.txt make line(s) [\'make matrix CTRL=target/controllers/x.c N'),
        'test_lab_ktrace.TestAutorunSource.test_each_condition_fails_once':
            ('R135', '\' "$D/ktrace-rows" --matrix "$ctl"\\n\' not found in \'#!/bin/sh\\n# /data'),
        'test_lab_ktrace.TestAutorunSource.test_real_source':
            ('R135', "Lists differ: ['lab_test does not get the staged rows fi[319 chars]ONE"),
        'test_matrix_compare.MatrixCompare.test_against':
            ('R135', '2 != 0 : '),
        'test_matrix_compare.MatrixCompare.test_bad_arguments':
            ('R135', "'matrix_compare.py baseline BASELINE_JSON MATRIX_JSON' not found in ''"),
        'test_matrix_compare.MatrixCompare.test_logblock_equal_and_its_unmapped_rows_recorded':
            ('R135', '2 != 0 : '),
        'test_matrix_compare.MatrixCompare.test_red_one_cell_changed':
            ('R135', '2 != 1 : '),
        'test_matrix_compare.MatrixCompare.test_reference_equal':
            ('R135', '2 != 0 : '),
        'test_matrix_compare.MatrixCompare.test_refusals':
            ('R135', '2 != 1 : '),
        'test_matrix_target.FreezeCheck.test_a_freeze_with_nothing_changed':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.FreezeCheck.test_a_malformed_record_refuses':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.FreezeCheck.test_a_record_that_is_not_an_ancestor':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.FreezeCheck.test_make_matrix_ctl_refuses_after_a_lab_edit':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.FreezeCheck.test_nothing_recorded':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.FreezeCheck.test_red_a_checker_file_edited_after_the_checker_v4_tag':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.FreezeCheck.test_red_a_lab_file_edited_after_the_freeze':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.FreezeCheck.test_red_each_kind_of_lab_path':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_a_source_that_changes_during_the_build':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_a_symlinked_source':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_an_untracked_or_uncommitted_source':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_make_matrix_refuses_before_it_builds':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_refusals':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_the_build_and_its_stamp_lines':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_the_calibration_name_is_the_programs_own_source':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MakeMatrixCtl.test_twice_on_one_build':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MatrixImage.test_a_malformed_matrix_trace_lock':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MatrixImage.test_a_matrix_image_needs_a_matrix_build':
            ('R135', "repo/host/matrix_input.py'"),
        'test_matrix_target.MatrixImage.test_the_image':
            ('R135', "repo/host/matrix_input.py'"),
        'test_qemu_run.TestT04bMatrixSuite.test_a_lab_image_is_not_a_matrix_image':
            ('R135', '"suite matrix-ctl-x needs an image built with PROFILE=matrix, found \'l'),
        'test_qemu_run.TestT04bMatrixSuite.test_a_malformed_name':
            ('R135', "'suite matrix-aaaaaaaaaaaaaaaaaaaaaaaaa: NAME must be [a-z][a-z0-9-]{0"),
        'test_qemu_run.TestT04bMatrixSuite.test_a_matrix_run':
            ('R135', '1 != 0 : qemu-run: unknown suite matrix-ctl-x (boot-test features sim '),
        'test_qemu_run.TestT04bMatrixSuite.test_the_manifest_must_name_the_controller':
            ('R135', '"suite matrix-ctl-x needs the manifest\'s one matrix_ctl_name=ctl-x" no'),
        'test_t04b_matrix_source.AutorunMatrixProfile.test_the_case':
            ('R135', 'ValueError: substring not found'),
        'test_t04b_matrix_source.CheckerV4IsCheckerV3sRules.test_the_rules_document_names_checker_v4':
            ('R135', "'checker-v4 (T-04b, rulings R134 and R135) changed the run gate only' "),
        'test_t04b_matrix_source.LabTestMatrixMode.test_each_row_is_judged_as_its_situation':
            ('R135', "'row_plain(rw, matrix != NULL ? MATRIX_SITU[i] : rw->id);' not found i"),
        'test_t04b_matrix_source.LabTestMatrixMode.test_the_exit_rule':
            ('R135', "'return counts[V_INC] == 0 && ran == n ? 0 : 1;' not found in ' \\n#inc"),
        'test_t04b_matrix_source.LabTestMatrixMode.test_the_lab_line_names_the_controller':
            ('R135', '\'printf("LAB runner_sha256=%s simd_sha256=%s controller=%s controller_'),
        'test_t04b_matrix_source.LabTestMatrixMode.test_the_matrix_is_refused_in_the_policy_generation_pass':
            ('R135', "Regex didn't match: 'if \\\\(policy_gen\\\\) \\\\{[^}]*refused --matrix[^}]*"),
        'test_t04b_matrix_source.LabTestMatrixMode.test_the_name_rule_is_the_folders':
            ('R135', "has no attribute 'MATRIX_RUN_RE'"),
        'test_t04b_matrix_source.LabTestMatrixMode.test_the_rows_are_the_evidence_checks':
            ('R135', 'unexpectedly None'),
        'test_t04b_matrix_source.MakefileMatrix.test_ctrl_and_name_are_never_shell_text':
            ('R135', "'\\nexport CTRL NAME\\n' not found in '# Crash-Test Lab (working name): "),
        'test_t04b_matrix_source.MakefileMatrix.test_the_compile_is_the_labs':
            ('R135', 'ValueError: substring not found'),
        'test_t04b_matrix_source.MakefileMatrix.test_the_image_stages_four_programs':
            ('R135', '\'for b in simd runner lab_test "$$ctl"; do\' not found in \'# Crash-Test'),
        'test_t04b_matrix_source.MakefileMatrix.test_the_inputs_and_the_freeze_are_checked_before_the_build':
            ('R135', 'ValueError: substring not found'),
        'test_t04b_matrix_source.TheTraceLock.test_m5':
            ('R135', "repo/locks/ktrace-matrix'"),
    },
}
SPLIT = {
    "old_code": "21a33a9",   # the matrix records commit: ctrl_core.h before the split, no plain controller
    "code": ("target/include/ctrl_core.h",),
    "old_docs": "21a33a9",
    "docs": (),
    "created": ("target/include/ctrl_rule.h", "target/controllers/plain.c"),
    "created_at": "old_code",
    "modules": ("test_plain", "test_ctrl", "test_checker_independence"),
    # test id -> (ruling, a text its red failure must show), from the survey of eb0d7b6 (every failing test listed)
    "red": {
        'test_ctrl.TestFrozen.test_constants':
            ('R135 Q3', "repo/target/include/ctrl_rule.h'"),
        'test_ctrl.TestIncludes.test_controllers_use_only_the_contract':
            ('R135 Q3', 'Items in the first set but not the second:'),
        'test_ctrl.TestIncludes.test_no_deprecated_qnx_macro_in_new_code':
            ('R135 Q3', "repo/target/controllers/plain.c'"),
        'test_plain.PlainIsReferenceWithoutItsLogging.test_its_code_lines_are_references_in_order':
            ('R135 Q3', "repo/target/controllers/plain.c'"),
        'test_plain.PlainIsReferenceWithoutItsLogging.test_nothing_of_the_logging_is_left':
            ('R135 Q3', "repo/target/controllers/plain.c'"),
        'test_plain.TheLabel.test_one_block_first_and_the_rest_neutral':
            ('R135 Q3', "repo/target/controllers/plain.c'"),
        'test_plain.TheSplit.test_every_user_of_ctrl_core_preprocesses_to_the_same_code':
            ('R135 Q3', "old/ctrl_rule.h'"),
        'test_plain.TheSplit.test_the_rule_header_holds_the_rule_and_no_ring':
            ('R135 Q3', "repo/target/include/ctrl_rule.h'"),
        'test_plain.UnitTests.test_green_on_a_log_line_written_inside_the_loop':
            ('R135 Q3', "repo/target/controllers/plain.c'"),
        'test_plain.UnitTests.test_red_on_seeded_faults':
            ('R135 Q3', "repo/target/controllers/plain.c'"),
        'test_plain.UnitTests.test_they_pass_on_plain_and_on_the_package_copy':
            ('R135 Q3', "repo/target/controllers/plain.c'"),
    },
}
# R141 #1 (F-3's fix): lab_test.c and runner.c from the F-3 record (0d9df1c), everything else as fixed, the new guard
# included, so the old code is judged by the new probe and judges. lab_fd.h stays: no old file includes it.
R141FIX = {
    "old_code": "0d9df1c",
    "code": ("target/tests/lab_test.c", "target/runner/runner.c"),
    "old_docs": "0d9df1c",
    "docs": (),
    "created": (),
    "modules": ("test_t04b_r141", "test_runner_source", "test_lab_judge"),
    # test id -> (ruling, a text its red failure must show), from the survey of d5aceed (every failing test listed)
    "red": {
        'test_lab_judge.TestDeviceWaitSource.test_each_condition_fails_once':
            ('R141 #1', "'lj_runner_rc_reason(r->rc));' not found"),
        'test_lab_judge.TestDeviceWaitSource.test_real_source':
            ('R141 #1', 'a missing SPAWN line is not reported first'),
        'test_runner_source.TestRunnerSource.test_each_condition_fails_once':
            ('R141 #1', "'            rc = 7;\\n            goto stop;' not found"),
        'test_runner_source.TestRunnerSource.test_real_source':
            ('R141 #1', 'the descriptors are not made close-on-ex'),
        'test_t04b_r141.Chain.test_green_both':
            ('R141 #1', "'RUNNER sweep found=1 marked=0\\n' not found in 'RUNNER sweep found=2 marked=1 fds=3"),
        'test_t04b_r141.Chain.test_green_r141s_lab_test_alone':
            ('R141 #1', "'boundary_probe: fd_open rc=3 errno=0\\nboundary_probe: fd_sca"),
        'test_t04b_r141.Chain.test_mutants_of_lab_tests_two_layers':
            ('R141 #1', 'AssertionError: O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644'),
        'test_t04b_r141.Chain.test_mutants_of_the_probes_scan':
            ('R141 #1', 'AssertionError: False is not true'),
        'test_t04b_r141.LabTestSource.test_each_condition_fails_once':
            ('R141 #1', 'AssertionError:         if (fd != STDOUT_FILENO) {'),
        'test_t04b_r141.LabTestSource.test_real_source':
            ('R141 #1', '["the runner\'s output file is not opened c'),
    },
}
# R141 #2 and #3 (the guard): the probe, lab_judge.h, a6, the freeze check and the Makefile's stamp line from the F-3
# record, with the three lab documents, against the fixed lab_test.c and runner.c and the new tests.
R141GUARD = {
    "old_code": "0d9df1c",
    "code": ("target/controllers/boundary_probe.c", "target/include/lab_judge.h", "host/a6_check.py",
             "host/freeze_check.py", "Makefile"),
    "old_docs": "0d9df1c",
    "docs": ("docs/isolation.md", "docs/trace-format.md", "docs/checker-rules.md"),
    "created": (),
    "modules": ("test_t04b_r141", "test_a6_lab", "test_a6_matrix", "test_matrix_target", "test_lab_judge"),
    # test id -> (ruling, a text its red failure must show), from the survey of d5aceed (every failing test listed)
    "red": {
        'test_a6_lab.TestLabRules.test_b_t03a_02_runner_pid_args_and_repeated_keys':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_a6_lab.TestLabRules.test_b_t03a_02_runner_sha_required_on_new_runs_except_legacy':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_a6_lab.TestLabRules.test_the_made_up_run_passes':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_a6_lab.TestR131NoAccessOpen.test_access_none_is_accepted':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_r128_6_the_user_probe_is_recorded':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_a6_lab.TestT03cM2RulesOnANewRun.test_the_made_up_run_passes':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_a6_lab.TestT03cRulesOnANewRun.test_the_made_up_run_passes':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_a6_matrix.MatrixRunFolder.test_a6_accepts_a_complete_matrix_run_with_a_fail_row':
            ('R141 #3', 'A6 FAIL run=matrix-ctl-under-test-20261120T000000Z (acceptance)'),
        'test_a6_matrix.MatrixRunFolder.test_each_manifest_line':
            ('R141 #3', 'A6 FAIL run=matrix-ctl-under-test-20261120T000000Z (acceptance)'),
        'test_a6_matrix.MatrixRunFolder.test_the_checker_judges_a_matrix_run':
            ('R141 #3', "['not read', 'not read', 'not read', 'INCONCLUSIVE'"),
        'test_lab_judge.TestRowI1R103.test_r141_the_descriptor_report_inside_row_i1':
            ('R141 #2', 'PASS expired_tick=15 probes=11'),
        'test_matrix_target.FreezeCheck.test_r141_a_later_freeze_record_is_the_freeze':
            ('R141 #3', 'freeze check: FAIL, 1 file(s) changed'),
        'test_matrix_target.FreezeCheck.test_r141_freeze_records_must_be_numbered_without_a_gap':
            ('R141 #3', '0 != 1 : lab_freeze='),
        'test_matrix_target.FreezeCheck.test_r141_the_checker_v5_tag_is_checked_once_it_exists':
            ('R141 #3', '1 != 0 : lab_freeze=none'),
        'test_t04b_r141.A6TheDescriptorReport.test_a_new_run_without_the_report_and_the_pre_r141_runs':
            ('R141 #2', "'I1: action fd_scan missing in the probe section' not found in []"),
        'test_t04b_r141.A6TheDescriptorReport.test_a_run_whose_probe_found_a_descriptor':
            ('R141 #2', '"I1: inherited descriptor 3 open at the probe\'s start (R141 #2)" not found'),
        'test_t04b_r141.A6TheDescriptorReport.test_each_case_as_lab_test_judges_it':
            ('R141 #2', "unexpected keyword argument 'fds'"),
        'test_t04b_r141.A6TheDescriptorReport.test_the_made_up_new_run_passes_with_the_report':
            ('R141 #2', 'boundary_probe.I1: an action the I1 tabl'),
        'test_t04b_r141.A6TheDescriptorReport.test_the_two_lists_are_the_committed_runs':
            ('R141 #2', "has no attribute 'PRE_R141_I1_RUNS'"),
        'test_t04b_r141.Chain.test_green_both':
            ('R141 #2', 'error: implicit declaration of function ‘probe_fds’'),
        'test_t04b_r141.Chain.test_green_r141s_lab_test_alone':
            ('R141 #2', 'error: implicit declaration of function ‘probe_fds’'),
        'test_t04b_r141.Chain.test_green_the_runners_sweep_alone':
            ('R141 #2', 'error: implicit declaration of function ‘probe_fds’'),
        'test_t04b_r141.Chain.test_mutants_of_lab_tests_two_layers':
            ('R141 #2', 'error: implicit declaration of function ‘probe_fds’'),
        'test_t04b_r141.Chain.test_mutants_of_the_probes_scan':
            ('R141 #2', 'AssertionError:     long max = sysconf(_SC_OPEN_MAX);'),
        'test_t04b_r141.Chain.test_mutants_of_the_sweep':
            ('R141 #2', 'error: implicit declaration of function ‘probe_fds’'),
        'test_t04b_r141.Chain.test_red_f3_reproduced_with_the_old_lab_test_and_no_sweep':
            ('R141 #2', 'error: implicit declaration of function ‘probe_fds’'),
        'test_t04b_r141.SweepAndJudge':
            ('R141 #2', 'error: implicit declaration of function ‘probe_fds’'),
    },
}
# R142 (F-3's fix for lab_test's other children): lab_test.c and docs/isolation.md from the owner's checker-v5 baseline
# commit 60132b2 (lab_test.c as R141 left it), against R142's tests.
R142 = {
    "old_code": "60132b2",
    "code": ("target/tests/lab_test.c",),
    "old_docs": "60132b2",
    "docs": ("docs/isolation.md",),
    "created": (),
    "modules": ("test_t04b_r142", "test_t04b_r141", "test_lab_judge", "test_lab_ktrace"),
    # test id -> (ruling, a text its red failure must show), from the survey of e72e3f6 (every failing test listed); the
    # record is made on the commit after it, which names close-on-exec in test_lab_judge's two l1_wait messages
    "red": {
        'test_lab_judge.TestDeviceWaitSource.test_each_condition_fails_once':
            ('R142', "'        fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);' not found"),
        'test_lab_judge.TestDeviceWaitSource.test_real_source':
            ('R142', 'L1 does not wait by retrying a write-only, close-on-exec open of /dev/sim/ctl'),
        'test_t04b_r142.Children.test_green_r142s_lab_test':
            ('R142', "{'l1simd': 'FAIL inherited_descriptor fd=3 fds_open=1'} != {'l1simd': 'PASS fds_open=0'}"),
        'test_t04b_r142.Children.test_mutants_of_l1s_opens':
            ('R142', 'AssertionError: fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);'),
        'test_t04b_r142.Children.test_mutants_of_the_simd_launches':
            ('R142', 'AssertionError: O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644'),
        'test_t04b_r142.Children.test_mutants_of_the_tracelogger_launch':
            ('R142', 'AssertionError: O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600'),
        'test_t04b_r142.LabTestSource.test_each_condition_fails_once':
            ('R142', 'AssertionError: *motor = open(SIM_MOTOR_PATH, O_RDONLY | O_CLOEXEC);'),
        'test_t04b_r142.LabTestSource.test_real_source':
            ('R142', "'a kept descriptor is not close-on-exec: fd = open(k->log, O_WRONLY | O_CREAT | O_TRUNC, 0600);'"),
    },
}
MILESTONES = {"r134": R134, "matrix": MATRIX, "split": SPLIT, "r141fix": R141FIX, "r141guard": R141GUARD,
              "r142": R142}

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
            # a class whose setUpClass errors on the old code is one id there ("module.Class"); on green it ran as its
            # tests ("module.Class.test_..."): it exists if any of them ran (T-04b R141, SweepAndJudge's harness build)
            check(all(t in status or any(k.startswith(t + ".") for k in status) for t in ms["red"]),
                  "green: every red test named here exists and ran (%d)" % len(ms["red"]))
        for old, files in ((ms["old_code"], ms["code"]), (ms["old_docs"], ms["docs"])):
            if not files:   # T-04b: `git checkout OLD --` with no path would move the whole clone to OLD
                continue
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

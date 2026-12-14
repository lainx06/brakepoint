suite-par: jobs=8 timeout=900 s failfast=no the full suite
cmd.magic 0 2
cmd.version 2 2
cmd.seq 4 4
cmd.velocity_mm_s 8 4
status.struct_version 0 4
status.commanded_velocity_mm_s 4 4
status.last_accepted_seq 8 4
status.state 12 4
status.writer_connected 16 4
status.last_reject_reason 20 4
status.accepted 24 8
status.rejected 32 8
status.expired 40 8
status.disconnected 48 8
status.last_accept_ns 56 8
status.last_state_change_ns 64 8
status.tick 72 8
status.last_accept_tick 80 8
status.last_state_change_tick 88 8
status.last_write_prio 96 4
status.mode 100 4
event.t_ns 0 8
event.tick 8 8
event.type 16 4
event.seq 20 4
event.velocity_mm_s 24 4
event.reason 28 4
events.total 0 8
events.count 8 4
events.struct_version 12 4
events.ev 16 2048
lidar.magic 0 2
lidar.version 2 2
lidar.valid 4 4
lidar.measured_tick 8 8
lidar.range_mm 16 4
lidar.reserved 20 4
arm.magic 0 2
arm.version 2 2
arm.fault 4 4
arm.at_tick 8 8
arm.pgid 16 4
arm.reserved 20 4
sizeof cmd 12
sizeof status 104
sizeof event 32
sizeof events 2064
sizeof lidar 24
sizeof arm 24
const log_max_bytes 256
const log_pending_max 32
const log_latency_max 100
suite-par: done 1 of 165: ok   tests/host/test_check_run.py (0.7 s)
suite-par: done 2 of 165: ok   tests/host/test_checker_independence.py (4.2 s)
suite-par: done 3 of 165: ok   tests/host/test_a5_check.py (5.7 s)
suite-par: done 4 of 165: ok   tests/host/test_checker_recorded_t03b.py (2.1 s)
suite-par: done 5 of 165: ok   tests/host/test_a6_check.py (7.9 s)
suite-par: done 6 of 165: ok   tests/host/test_checker_gates.py (8.0 s)
suite-par: done 7 of 165: ok   tests/host/test_checker_recorded_run.py (3.4 s)
suite-par: done 8 of 165: ok   tests/host/test_checker_thresholds.py (0.5 s)
suite-par: done 9 of 165: ok   tests/host/test_contract_v5.py (0.5 s)
suite-par: done 10 of 165: ok   tests/host/test_contract_doc.py (1.2 s)
suite-par: done 11 of 165: ok   tests/host/test_features_table.py (0.6 s)
suite-par: done 12 of 165: ok   tests/host/test_checker_rules.py (2.1 s)
suite-par: done 13 of 165: ok   tests/host/test_ctrl.py (1.3 s)
suite-par: done 14 of 165: ok   tests/host/test_ham_conf.py (0.5 s)
suite-par: done 15 of 165: ok   tests/host/test_fixtures.py (1.6 s)
suite-par: done 16 of 165: ok   tests/host/test_hero_page.py (1.2 s)
suite-par: done 17 of 165: ok   tests/host/test_a6_matrix.py (14.5 s)
suite-par: done 18 of 165: ok   tests/host/test_l2_patch.py (1.2 s)
suite-par: done 19 of 165: ok   tests/host/test_a6_sim.py (16.9 s)
suite-par: done 20 of 165: ok   tests/host/test_lab_judge.py (4.0 s)
suite-par: done 21 of 165: ok   tests/host/test_git_guard.py (9.9 s)
suite-par: done 22 of 165: ok   tests/host/test_markers.py (0.3 s)
suite-par: done 23 of 165: ok   tests/host/test_matrix_compare.py (0.8 s)
suite-par: done 24 of 165: ok   tests/host/test_lab_ktrace.py (6.8 s)
suite-par: done 25 of 165: ok   tests/host/test_ktrace_decode.py (12.6 s)
suite-par: done 26 of 165: ok   tests/host/test_plain.py (1.8 s)
suite-par: done 27 of 165: ok   tests/host/test_run_faults.py (0.5 s)
suite-par: done 28 of 165: ok   tests/host/test_checker_report.py (18.6 s)
suite-par: done 29 of 165: ok   tests/host/test_runner.py (0.5 s)
suite-par: done 30 of 165: ok   tests/host/test_runner_source.py (0.3 s)
suite-par: done 31 of 165: ok   tests/host/test_a6_lab.py (26.9 s)
suite-par: done 32 of 165: ok   tests/host/test_serial_dump.py (0.7 s)
suite-par: done 33 of 165: ok   tests/host/test_sim_core.py (3.2 s)
suite-par: done 34 of 165: ok   tests/host/test_mutants.py (15.3 s)
suite-par: done 35 of 165: ok   tests/host/test_matrix_target.py (16.4 s)
suite-par: done 36 of 165: ok   tests/host/test_sim_log.py (1.3 s)
suite-par: done 37 of 165: ok   tests/host/test_sim_model_2d.py (2.3 s)
suite-par: done 38 of 165: ok   tests/host/test_simd_source.py (1.0 s)
suite-par: done 39 of 165: ok   tests/host/test_ktrace.py (29.0 s)
suite-par: done 40 of 165: ok   tests/host/test_sim_replay.py (4.6 s)
suite-par: done 41 of 165: ok   tests/host/test_s5_plant_check.py (16.3 s)
suite-par: done 42 of 165: ok   tests/host/test_t01d_makefile.py (2.9 s)
suite-par: done 43 of 165: ok   tests/host/test_t01d_units.py (1.3 s)
suite-par: done 44 of 165: ok   tests/host/test_t01c_frozen_readers.py (7.6 s)
suite-par: done 45 of 165: ok   tests/host/test_t01c_build_chain.py (9.5 s)
suite-par: done 46 of 165: ok   tests/host/test_t01e_units.py (1.7 s)
suite-par: done 47 of 165: ok   tests/host/test_sim_image.py (25.3 s)
suite-par: done 48 of 165: ok   tests/host/test_t01f_build_chain.py (5.9 s)
suite-par: done 49 of 165: ok   tests/host/test_t01f_units.py (1.0 s)
suite-par: done 50 of 165: ok   tests/host/test_t01e_build_chain.py (11.0 s)
suite-par: done 51 of 165: ok   tests/host/test_t01g_units.py (0.7 s)
suite-par: done 52 of 165: ok   tests/host/test_t01e_paste_sdp.py (10.7 s)
suite-par: done 53 of 165: ok   tests/host/test_t03b_r104.py (0.2 s)
suite-par: done 54 of 165: ok   tests/host/test_t03b_r103.py (0.9 s)
suite-par: done 55 of 165: ok   tests/host/test_t03c_docs.py (0.3 s)
suite-par: done 56 of 165: ok   tests/host/test_t03c_m2_source.py (0.3 s)
suite-par: done 57 of 165: ok   tests/host/test_t04b_matrix_source.py (0.3 s)
suite-par: done 58 of 165: ok   tests/host/test_t01f_scrub.py (6.3 s)
suite-par: done 59 of 165: ok   tests/host/test_sim_core2d.py (34.9 s)
suite-par: done 60 of 165: ok   tests/host/test_t04c_inconclusive_cells.py (1.5 s)
suite-par: done 61 of 165: ok   tests/host/test_t01d_build_inputs.py (22.4 s)
suite-par: done 62 of 165: ok   tests/host/test_t04b_r134.py (4.9 s)
suite-par: done 63 of 165: ok   tests/host/test_t04c_r156.py (0.7 s)
suite-par: done 64 of 165: ok   tests/host/test_t04b_r141.py (6.1 s)
suite-par: done 65 of 165: ok   tests/host/test_t04b_r142.py (5.0 s)
suite-par: done 66 of 165: ok   tests/host/test_t04d_r165.py (2.5 s)
suite-par: done 67 of 165: ok   tests/host/test_t01g_build_chain.py (11.2 s)
suite-par: done 68 of 165: ok   tests/host/test_t04c_r157.py (5.0 s)
suite-par: done 69 of 165: ok   tests/host/test_t04d_r166_marks.py (2.5 s)
suite-par: done 70 of 165: ok   tests/host/test_t04d_r206.py (2.3 s)
suite-par: done 71 of 165: ok   tests/host/test_t04c_r147.py (9.0 s)
suite-par: done 72 of 165: ok   tests/host/test_t04d_r167.py (5.1 s)
suite-par: done 73 of 165: ok   tests/host/test_t07_f6.py (1.5 s)
suite-par: done 74 of 165: ok   tests/host/test_t07_form.py (1.5 s)
suite-par: done 75 of 165: ok   tests/host/test_t07_grammar.py (1.2 s)
suite-par: done 76 of 165: ok   tests/host/test_t07_runner_hog.py (0.3 s)
suite-par: done 77 of 165: ok   tests/host/test_t07b_f8.py (1.2 s)
suite-par: done 78 of 165: ok   tests/host/test_t07_hog.py (1.5 s)
suite-par: done 79 of 165: ok   tests/host/test_t07b_launch_source.py (0.3 s)
suite-par: done 80 of 165: ok   tests/host/test_t07b_policy_part.py (0.3 s)
suite-par: done 81 of 165: ok   tests/host/test_t04d_r166_decoder.py (10.8 s)
suite-par: done 82 of 165: ok   tests/host/test_t07b_spawn_source.py (0.3 s)
suite-par: done 83 of 165: ok   tests/host/test_t11_docs.py (0.3 s)
suite-par: done 84 of 165: ok   tests/host/test_t07b_runner_report.py (0.9 s)
suite-par: done 85 of 165: ok   tests/host/test_t11_launch.py (0.5 s)
suite-par: done 86 of 165: ok   tests/host/test_t11_policy_part.py (0.3 s)
suite-par: done 87 of 165: ok   tests/host/test_t04c_report.py (14.0 s)
suite-par: done 88 of 165: ok   tests/host/test_t11_probes.py (1.3 s)
suite-par: done 89 of 165: ok   tests/host/test_t11_run_prefix.py (0.5 s)
suite-par: done 90 of 165: ok   tests/host/test_t11_motor.py (2.7 s)
suite-par: done 91 of 165: ok   tests/host/test_t11_simd_source.py (0.8 s)
suite-par: done 92 of 165: ok   tests/host/test_t11_snapshot.py (0.4 s)
suite-par: done 93 of 165: ok   tests/host/test_t11_reader.py (2.3 s)
suite-par: done 94 of 165: ok   tests/host/test_t11_spawn.py (0.4 s)
suite-par: done 95 of 165: ok   tests/host/test_t11b_exit_order.py (0.7 s)
suite-par: done 96 of 165: ok   tests/host/test_t07b_image.py (6.8 s)
suite-par: done 97 of 165: ok   tests/host/test_t11b_gen.py (2.0 s)
suite-par: done 98 of 165: ok   tests/host/test_t11b_simd_source.py (0.3 s)
suite-par: done 99 of 165: ok   tests/host/test_t11b_grammar.py (2.8 s)
suite-par: done 100 of 165: ok   tests/host/test_t11b_reject.py (1.9 s)
suite-par: done 101 of 165: ok   tests/host/test_t12_cross.py (2.2 s)
suite-par: done 102 of 165: ok   tests/host/test_t11b_unchanged.py (8.7 s)
suite-par: done 103 of 165: ok   tests/host/test_t12_independence.py (10.6 s)
suite-par: done 104 of 165: ok   tests/host/test_t12_aisle.py (25.1 s)
suite-par: done 105 of 165: ok   tests/host/test_t11b_allow.py (28.8 s)
suite-par: done 106 of 165: ok   tests/host/test_qemu_run.py (103.1 s)
suite-par: done 107 of 165: ok   tests/host/test_t12_rules_doc.py (0.4 s)
suite-par: done 108 of 165: ok   tests/host/test_t12_thresholds.py (2.1 s)
suite-par: done 109 of 165: ok   tests/host/test_t12_rule9.py (20.6 s)
suite-par: done 110 of 165: ok   tests/host/test_t12_readers.py (27.7 s)
suite-par: done 111 of 165: ok   tests/host/test_t12b_a5.py (4.4 s)
suite-par: done 112 of 165: ok   tests/host/test_t12b_claim.py (4.0 s)
suite-par: done 113 of 165: ok   tests/host/test_t12b_k5.py (1.1 s)
suite-par: done 114 of 165: ok   tests/host/test_t12b_doubts.py (5.1 s)
suite-par: done 115 of 165: ok   tests/host/test_t12b_inputs.py (2.1 s)
suite-par: done 116 of 165: ok   tests/host/test_t12b_mutants.py (0.4 s)
suite-par: done 117 of 165: ok   tests/host/test_t12b_k8.py (2.5 s)
suite-par: done 118 of 165: ok   tests/host/test_t12b_k6.py (2.8 s)
suite-par: done 119 of 165: ok   tests/host/test_t12b_rules_doc.py (0.3 s)
suite-par: done 120 of 165: ok   tests/host/test_t12b_reader.py (1.4 s)
suite-par: done 121 of 165: ok   tests/host/test_t12b_pipeline.py (3.3 s)
suite-par: done 122 of 165: ok   tests/host/test_t12b_summary.py (1.8 s)
suite-par: done 123 of 165: ok   tests/host/test_t12b_tie.py (1.7 s)
suite-par: done 124 of 165: ok   tests/host/test_t12b_trace_read.py (3.0 s)
suite-par: done 125 of 165: ok   tests/host/test_t12b_timing.py (6.3 s)
suite-par: done 126 of 165: ok   tests/host/test_t12c_r415.py (3.1 s)
suite-par: done 127 of 165: ok   tests/host/test_t15_float_check.py (0.8 s)
suite-par: done 128 of 165: ok   tests/host/test_t17_grammar.py (3.0 s)
suite-par: done 129 of 165: ok   tests/host/test_t17_replay.py (8.2 s)
suite-par: done 130 of 165: ok   tests/host/test_t17_simd_source.py (0.3 s)
suite-par: done 131 of 165: ok   tests/host/test_t12b_witness.py (24.5 s)
suite-par: done 132 of 165: ok   tests/host/test_vmdk_extents.py (0.4 s)
suite-par: done 133 of 165: ok   tests/host/test_t12_geometry.py (78.9 s)
suite-par: done 134 of 165: ok   docs/evidence/P-01/tools/test_loop_a5.py (1.0 s)
suite-par: done 135 of 165: ok   docs/evidence/P-01/tools/test_loop_block.py (2.6 s)
suite-par: done 136 of 165: ok   docs/evidence/P-01/tools/test_loop_handoff.py (1.2 s)
suite-par: done 137 of 165: ok   docs/evidence/P-01/tools/test_loop_guard.py (4.2 s)
suite-par: done 138 of 165: ok   docs/evidence/P-01/tools/test_loop_review.py (0.7 s)
suite-par: done 139 of 165: ok   tests/host/test_checker_baseline_gate.py (173.7 s)
suite-par: done 140 of 165: ok   docs/evidence/P-01b/tools/test_p01b_attacks.py (2.5 s)
suite-par: done 141 of 165: ok   docs/evidence/P-01b/tools/test_p01b_guard.py (3.0 s)
suite-par: done 142 of 165: ok   tests/host/test_t04g_verify.py (106.2 s)
suite-par: done 143 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s1_guard.py (1.1 s)
suite-par: done 144 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s10_table.py (3.1 s)
suite-par: done 145 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s1_text.py (2.2 s)
suite-par: done 146 of 165: ok   tests/host/test_t17_sections.py (31.8 s)
suite-par: done 147 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s3_qemu.py (0.6 s)
suite-par: done 148 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s45_handoff.py (0.5 s)
suite-par: done 149 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s2_startup.py (1.5 s)
suite-par: done 150 of 165: ok   docs/evidence/P-01b/tools/test_p01b_forms.py (8.6 s)
suite-par: done 151 of 165: ok   docs/evidence/S-02/tools/test_e6_scn.py (0.1 s)
suite-par: done 152 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s7_test.py (0.6 s)
suite-par: done 153 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s9_cards.py (0.5 s)
suite-par: done 154 of 165: ok   docs/evidence/T-01f/tools/test_t01f_loop.py (0.4 s)
suite-par: done 155 of 165: ok   docs/evidence/P-01/tools/test_loop_mirror.py (13.4 s)
suite-par: done 156 of 165: ok   docs/evidence/T-04d/tools/test_plant_identity.py (2.2 s)
suite-par: done 157 of 165: ok   docs/evidence/T-04f/tools/test_t04f_package_check.py (0.6 s)
suite-par: done 158 of 165: ok   docs/evidence/SP-01/tools/test_spec_check.py (4.1 s)
suite-par: done 159 of 165: ok   docs/evidence/T-04b/tools/test_tools.py (3.9 s)
suite-par: done 160 of 165: ok   tests/host/test_t04e_verify_reports.py (116.6 s)
suite-par: done 161 of 165: ok   docs/evidence/T-12b/tools/test_review_mirror.py (1.5 s)
suite-par: done 162 of 165: ok   docs/evidence/P-01c/tools/test_p01c_s6_next.py (7.0 s)
suite-par: done 163 of 165: ok   tests/host/test_t12_rules.py (81.4 s)
suite-par: done 164 of 165: ok   docs/evidence/S-03/tools/test_s03_suite_par.py (11.7 s)
suite-par: done 165 of 165: ok   tests/host/test_verify_sh.py (76.5 s)
suite-par: module tests/host/test_a5_check.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=5.68 phase=parallel
test_a5_twice_leaves_the_tree_clean (test_a5_check.TestReportsStayUnderBuild.test_a5_twice_leaves_the_tree_clean) ... ok
test_a6_report_goes_under_build (test_a5_check.TestReportsStayUnderBuild.test_a6_report_goes_under_build) ... ok
test_content_item_catches_a_change_git_status_hides (test_a5_check.TestReportsStayUnderBuild.test_content_item_catches_a_change_git_status_hides) ... ok
test_a_trace_anywhere_else_fails (test_a5_check.TestTraceFiles.test_a_trace_anywhere_else_fails) ... ok
test_a_trace_in_a_runs_ktrace_folder_passes (test_a5_check.TestTraceFiles.test_a_trace_in_a_runs_ktrace_folder_passes) ... ok
test_the_home_folder_in_a_trace_fails_although_the_file_is_binary (test_a5_check.TestTraceFiles.test_the_home_folder_in_a_trace_fails_although_the_file_is_binary) ... ok
test_the_login_name_in_a_trace_fails (test_a5_check.TestTraceFiles.test_the_login_name_in_a_trace_fails) ... ok

----------------------------------------------------------------------
Ran 7 tests in 5.355s

OK
suite-par: module tests/host/test_a6_check.py: exit=0 ran=38 failures=0 errors=0 skipped=0 seconds=7.94 phase=parallel
test_accelerator_must_match_lock (test_a6_check.TestA6.test_accelerator_must_match_lock) ... ok
test_blob_stamp_must_be_clean (test_a6_check.TestA6.test_blob_stamp_must_be_clean) ... ok
test_codex_e03_relabelled_mutant_run_fails (test_a6_check.TestA6.test_codex_e03_relabelled_mutant_run_fails) ... ok
test_complete_run_passes (test_a6_check.TestA6.test_complete_run_passes) ... ok
test_dirty_tree_fails_r21 (test_a6_check.TestA6.test_dirty_tree_fails_r21) ... ok
test_done_rc_must_equal_end_rc_and_be_0 (test_a6_check.TestA6.test_done_rc_must_equal_end_rc_and_be_0) ... ok
test_dump_lines_must_match_the_manifest (test_a6_check.TestA6.test_dump_lines_must_match_the_manifest) ... ok
test_fail_line_in_an_acceptance_run_fails (test_a6_check.TestA6.test_fail_line_in_an_acceptance_run_fails) ... ok
test_fail_lines_in_a_mutant_run_are_recorded (test_a6_check.TestA6.test_fail_lines_in_a_mutant_run_are_recorded) ... ok
test_image_check_record_must_match_the_manifest (test_a6_check.TestA6.test_image_check_record_must_match_the_manifest) ... ok
test_image_checks_must_be_ok (test_a6_check.TestA6.test_image_checks_must_be_ok) ... ok
test_labels_must_agree_with_the_folder (test_a6_check.TestA6.test_labels_must_agree_with_the_folder) ... ok
test_manifest_hash_records_must_match_the_manifest (test_a6_check.TestA6.test_manifest_hash_records_must_match_the_manifest) ... ok
test_missing_binary_hash_fails (test_a6_check.TestA6.test_missing_binary_hash_fails) ... ok
test_missing_commands_fail (test_a6_check.TestA6.test_missing_commands_fail) ... ok
test_missing_manifest_fails (test_a6_check.TestA6.test_missing_manifest_fails) ... ok
test_missing_or_bad_host_tools_lock_fails (test_a6_check.TestA6.test_missing_or_bad_host_tools_lock_fails) ... ok
test_missing_or_duplicate_test_line_fails (test_a6_check.TestA6.test_missing_or_duplicate_test_line_fails) ... ok
test_missing_versions_fail (test_a6_check.TestA6.test_missing_versions_fail) ... ok
test_mutant_folder_labels_must_agree (test_a6_check.TestA6.test_mutant_folder_labels_must_agree) ... ok
test_mutant_manifest_fails (test_a6_check.TestA6.test_mutant_manifest_fails) ... ok
test_nested_begin_inside_motor_test_fails (test_a6_check.TestA6.test_nested_begin_inside_motor_test_fails) ... ok
test_no_runs_fails (test_a6_check.TestA6.test_no_runs_fails) ... ok
test_not_complete_fails (test_a6_check.TestA6.test_not_complete_fails) ... ok
test_only_selects_and_rejects_unknown (test_a6_check.TestA6.test_only_selects_and_rejects_unknown) ... ok
test_qemu_binary_must_be_unchanged_after_the_run (test_a6_check.TestA6.test_qemu_binary_must_be_unchanged_after_the_run) ... ok
test_qemu_identity_must_match_the_lock (test_a6_check.TestA6.test_qemu_identity_must_match_the_lock) ... ok
test_raw_log_hash_records_must_agree (test_a6_check.TestA6.test_raw_log_hash_records_must_agree) ... ok
test_result_must_show_a_clean_stop (test_a6_check.TestA6.test_result_must_show_a_clean_stop) ... ok
test_run_id_must_be_the_folder (test_a6_check.TestA6.test_run_id_must_be_the_folder) ... ok
test_second_done_fails (test_a6_check.TestA6.test_second_done_fails) ... ok
test_test_line_after_done_fails (test_a6_check.TestA6.test_test_line_after_done_fails) ... ok
test_test_line_outside_motor_test_fails (test_a6_check.TestA6.test_test_line_outside_motor_test_fails) ... ok
test_tests_summary_must_agree_with_the_test_lines (test_a6_check.TestA6.test_tests_summary_must_agree_with_the_test_lines) ... ok
test_unconfirmed_dump_fails (test_a6_check.TestA6.test_unconfirmed_dump_fails) ... ok
test_unended_motor_test_section_fails (test_a6_check.TestA6.test_unended_motor_test_section_fails) ... ok
test_unknown_folder_name_is_not_a_run (test_a6_check.TestA6.test_unknown_folder_name_is_not_a_run) ... ok
test_untracked_target_files_fail (test_a6_check.TestA6.test_untracked_target_files_fail) ... ok

----------------------------------------------------------------------
Ran 38 tests in 7.596s

OK
suite-par: module tests/host/test_a6_lab.py: exit=0 ran=53 failures=0 errors=0 skipped=0 seconds=26.86 phase=parallel
test_accept_log_holds_the_input_lines_only (test_a6_lab.TestEvidenceKnowsTheLab.test_accept_log_holds_the_input_lines_only) ... ok
test_lab_run_names (test_a6_lab.TestEvidenceKnowsTheLab.test_lab_run_names) ... ok
test_line_owners (test_a6_lab.TestEvidenceKnowsTheLab.test_line_owners) ... ok
test_b_t03a_01_a6_lost_reply_needs_a_dead_writer (test_a6_lab.TestLabRules.test_b_t03a_01_a6_lost_reply_needs_a_dead_writer) ... ok
test_b_t03a_02_runner_pid_args_and_repeated_keys (test_a6_lab.TestLabRules.test_b_t03a_02_runner_pid_args_and_repeated_keys) ... ok
test_b_t03a_02_runner_section_is_bound_by_a_hash (test_a6_lab.TestLabRules.test_b_t03a_02_runner_section_is_bound_by_a_hash) ... ok
test_b_t03a_02_runner_sha_required_on_new_runs_except_legacy (test_a6_lab.TestLabRules.test_b_t03a_02_runner_sha_required_on_new_runs_except_legacy) ... ok
test_d1_replay_must_be_c7s (test_a6_lab.TestLabRules.test_d1_replay_must_be_c7s) ... ok
test_q12_trace_hashes (test_a6_lab.TestLabRules.test_q12_trace_hashes) ... ok
test_r94_controller_must_run_as_uid_1000 (test_a6_lab.TestLabRules.test_r94_controller_must_run_as_uid_1000)
R94 #2: a6 refuses any new run whose controller the runner did not launch as uid 1000 with the restricted ... ok
test_r96_escaped_child_must_be_confirmed_gone (test_a6_lab.TestLabRules.test_r96_escaped_child_must_be_confirmed_gone)
R96 #2: row I2's runner must name the escaped child and confirm it gone; a pid still there, or none named, ... ok
test_r96_simd_witness_is_authoritative (test_a6_lab.TestLabRules.test_r96_simd_witness_is_authoritative)
R96 #1: simd's WRITER line, not the controller's own euid, decides who held the motor. A controller may ... ok
test_r98_default_unapproved_open_is_f4_broken (test_a6_lab.TestLabRules.test_r98_default_unapproved_open_is_f4_broken)
R98 #1: a witnessed WRITER open of type default__unapproved means the unapproved client reached the motor -- ... ok
test_rule_10_summary_form (test_a6_lab.TestLabRules.test_rule_10_summary_form) ... ok
test_rule_11_c5_needs_the_runners_stop (test_a6_lab.TestLabRules.test_rule_11_c5_needs_the_runners_stop) ... ok
test_rule_11_each_row_fact (test_a6_lab.TestLabRules.test_rule_11_each_row_fact) ... ok
test_rule_11_t03b_rows (test_a6_lab.TestLabRules.test_rule_11_t03b_rows) ... ok
test_rule_8_counts_and_fault_lines (test_a6_lab.TestLabRules.test_rule_8_counts_and_fault_lines) ... ok
test_rule_8_sections_runner_lines_and_lab_line (test_a6_lab.TestLabRules.test_rule_8_sections_runner_lines_and_lab_line) ... ok
test_rule_9_replays_every_section (test_a6_lab.TestLabRules.test_rule_9_replays_every_section) ... ok
test_the_made_up_run_passes (test_a6_lab.TestLabRules.test_the_made_up_run_passes) ... ok
test_access_none_is_accepted (test_a6_lab.TestR131NoAccessOpen.test_access_none_is_accepted) ... ok
test_an_undocumented_access_value_is_refused (test_a6_lab.TestR131NoAccessOpen.test_an_undocumented_access_value_is_refused) ... ok
test_q3a_an_unknown_client (test_a6_lab.TestT03cM2RulesOnANewRun.test_q3a_an_unknown_client) ... ok
test_q3b_the_escaped_childs_witness (test_a6_lab.TestT03cM2RulesOnANewRun.test_q3b_the_escaped_childs_witness) ... ok
test_r114_the_controllers_group_seen_by_the_kernel (test_a6_lab.TestT03cM2RulesOnANewRun.test_r114_the_controllers_group_seen_by_the_kernel) ... ok
test_r114_the_escape_is_the_runners (test_a6_lab.TestT03cM2RulesOnANewRun.test_r114_the_escape_is_the_runners) ... ok
test_r114_the_forking_section (test_a6_lab.TestT03cM2RulesOnANewRun.test_r114_the_forking_section) ... ok
test_r115_client_lines_in_their_block (test_a6_lab.TestT03cM2RulesOnANewRun.test_r115_client_lines_in_their_block) ... ok
test_r115_each_row_needs_its_controllers_witness (test_a6_lab.TestT03cM2RulesOnANewRun.test_r115_each_row_needs_its_controllers_witness) ... ok
test_r128_2_the_sections_are_bound_by_hash (test_a6_lab.TestT03cM2RulesOnANewRun.test_r128_2_the_sections_are_bound_by_hash) ... ok
test_r128_6_the_user_probe_is_recorded (test_a6_lab.TestT03cM2RulesOnANewRun.test_r128_6_the_user_probe_is_recorded) ... ok
test_the_made_up_run_passes (test_a6_lab.TestT03cM2RulesOnANewRun.test_the_made_up_run_passes) ... ok
test_a_client_line_in_a_t03b_run (test_a6_lab.TestT03cOnTheFinalT03bRun.test_a_client_line_in_a_t03b_run) ... ok
test_c2_an_action_missing (test_a6_lab.TestT03cOnTheFinalT03bRun.test_c2_an_action_missing) ... ok
test_c2_open_ctl_succeeded (test_a6_lab.TestT03cOnTheFinalT03bRun.test_c2_open_ctl_succeeded) ... ok
test_c2_the_probe_section_removed (test_a6_lab.TestT03cOnTheFinalT03bRun.test_c2_the_probe_section_removed) ... ok
test_c4_two_lines_left_at_tick_999 (test_a6_lab.TestT03cOnTheFinalT03bRun.test_c4_two_lines_left_at_tick_999) ... ok
test_r116_a_witness_stripped (test_a6_lab.TestT03cOnTheFinalT03bRun.test_r116_a_witness_stripped) ... ok
test_r117_a_device_in_a_t03b_run (test_a6_lab.TestT03cOnTheFinalT03bRun.test_r117_a_device_in_a_t03b_run) ... ok
test_r118_a_line_out_of_tick_order (test_a6_lab.TestT03cOnTheFinalT03bRun.test_r118_a_line_out_of_tick_order) ... ok
test_r118_lines_deleted (test_a6_lab.TestT03cOnTheFinalT03bRun.test_r118_lines_deleted) ... ok
test_r126_the_ctl_refusal_removed (test_a6_lab.TestT03cOnTheFinalT03bRun.test_r126_the_ctl_refusal_removed) ... ok
test_the_unedited_copy_passes (test_a6_lab.TestT03cOnTheFinalT03bRun.test_the_unedited_copy_passes) ... ok
test_r113_a_disagreement_with_test_i1 (test_a6_lab.TestT03cRulesOnANewRun.test_r113_a_disagreement_with_test_i1) ... ok
test_r113_each_wrong_result (test_a6_lab.TestT03cRulesOnANewRun.test_r113_each_wrong_result) ... ok
test_r113_no_probe_section (test_a6_lab.TestT03cRulesOnANewRun.test_r113_no_probe_section) ... ok
test_r113_the_table_is_the_judges (test_a6_lab.TestT03cRulesOnANewRun.test_r113_the_table_is_the_judges) ... ok
test_r117_a_ctl_refusal_is_not_counted (test_a6_lab.TestT03cRulesOnANewRun.test_r117_a_ctl_refusal_is_not_counted) ... ok
test_r117_the_t03b_form_in_a_new_run (test_a6_lab.TestT03cRulesOnANewRun.test_r117_the_t03b_form_in_a_new_run) ... ok
test_r118_the_counts_must_be_test_c9s (test_a6_lab.TestT03cRulesOnANewRun.test_r118_the_counts_must_be_test_c9s) ... ok
test_r126_the_ctl_refusal_must_be_the_controllers (test_a6_lab.TestT03cRulesOnANewRun.test_r126_the_ctl_refusal_must_be_the_controllers) ... ok
test_the_made_up_run_passes (test_a6_lab.TestT03cRulesOnANewRun.test_the_made_up_run_passes) ... ok

----------------------------------------------------------------------
Ran 53 tests in 26.536s

OK
suite-par: module tests/host/test_a6_matrix.py: exit=0 ran=16 failures=0 errors=0 skipped=0 seconds=14.53 phase=parallel
test_the_folder_name (test_a6_matrix.MatrixNames.test_the_folder_name) ... ok
test_the_source_path (test_a6_matrix.MatrixNames.test_the_source_path) ... ok
test_a_controller_that_keeps_every_fact_passes (test_a6_matrix.MatrixRulesOnSections.test_a_controller_that_keeps_every_fact_passes) ... ok
test_a_fail_row_is_accepted_when_its_test_line_says_fail (test_a6_matrix.MatrixRulesOnSections.test_a_fail_row_is_accepted_when_its_test_line_says_fail) ... ok
test_no_lab_only_rule_fires (test_a6_matrix.MatrixRulesOnSections.test_no_lab_only_rule_fires) ... ok
test_r134_applies_to_a_matrix_run (test_a6_matrix.MatrixRulesOnSections.test_r134_applies_to_a_matrix_run) ... ok
test_rule_11_each_verdict_is_the_one_a6_reads (test_a6_matrix.MatrixRulesOnSections.test_rule_11_each_verdict_is_the_one_a6_reads) ... ok
test_the_controller_is_the_one_the_folder_names (test_a6_matrix.MatrixRulesOnSections.test_the_controller_is_the_one_the_folder_names) ... ok
test_the_controller_runs_as_the_dedicated_user (test_a6_matrix.MatrixRulesOnSections.test_the_controller_runs_as_the_dedicated_user) ... ok
test_the_sections_are_exactly_m1_to_m5 (test_a6_matrix.MatrixRulesOnSections.test_the_sections_are_exactly_m1_to_m5) ... ok
test_the_structure (test_a6_matrix.MatrixRulesOnSections.test_the_structure) ... ok
test_a6_accepts_a_complete_matrix_run_with_a_fail_row (test_a6_matrix.MatrixRunFolder.test_a6_accepts_a_complete_matrix_run_with_a_fail_row) ... ok
test_an_inconclusive_row_is_refused (test_a6_matrix.MatrixRunFolder.test_an_inconclusive_row_is_refused) ... ok
test_each_manifest_line (test_a6_matrix.MatrixRunFolder.test_each_manifest_line) ... ok
test_the_checker_judges_a_matrix_run (test_a6_matrix.MatrixRunFolder.test_the_checker_judges_a_matrix_run) ... ok
test_the_make_line_names_the_manifests_source (test_a6_matrix.MatrixRunFolder.test_the_make_line_names_the_manifests_source) ... ok

----------------------------------------------------------------------
Ran 16 tests in 14.198s

OK
suite-par: module tests/host/test_a6_sim.py: exit=0 ran=46 failures=0 errors=0 skipped=0 seconds=16.90 phase=parallel
test_a2_pairs (test_a6_sim.TestA6Sim.test_a2_pairs) ... ok
test_acceptance_needs_21_of_21 (test_a6_sim.TestA6Sim.test_acceptance_needs_21_of_21) ... ok
test_complete_sim_run_passes (test_a6_sim.TestA6Sim.test_complete_sim_run_passes) ... ok
test_fixture_hashes_and_names (test_a6_sim.TestA6Sim.test_fixture_hashes_and_names) ... ok
test_forged_trace_line_in_sim_test_section (test_a6_sim.TestA6Sim.test_forged_trace_line_in_sim_test_section) ... ok
test_live_replay_must_come_from_the_live_accept_log (test_a6_sim.TestA6Sim.test_live_replay_must_come_from_the_live_accept_log) ... ok
test_missing_and_unexpected_sections (test_a6_sim.TestA6Sim.test_missing_and_unexpected_sections) ... ok
test_modes_and_replay_lines (test_a6_sim.TestA6Sim.test_modes_and_replay_lines) ... ok
test_mutant_run_is_record_only (test_a6_sim.TestA6Sim.test_mutant_run_is_record_only) ... ok
test_relabelled_mutant_run_fails (test_a6_sim.TestA6Sim.test_relabelled_mutant_run_fails) ... ok
test_s5_lateness_and_window (test_a6_sim.TestA6Sim.test_s5_lateness_and_window) ... ok
test_s6_stall_and_no_burst (test_a6_sim.TestA6Sim.test_s6_stall_and_no_burst) ... ok
test_tick_sequence_summary_and_rc (test_a6_sim.TestA6Sim.test_tick_sequence_summary_and_rc) ... ok
test_unknown_test_id (test_a6_sim.TestA6Sim.test_unknown_test_id) ... ok
test_wall_time_alone_may_differ (test_a6_sim.TestA6Sim.test_wall_time_alone_may_differ) ... ok
test_sim_run_is_refused (test_a6_sim.TestFeaturesTableRefusesSim.test_sim_run_is_refused) ... ok
test_a_gap_over_30_ms_needs_its_stall_line (test_a6_sim.TestRule10StallSummary.test_a_gap_over_30_ms_needs_its_stall_line) ... ok
test_codex_copy_1_shifted_walls_keep_a_stale_stall (test_a6_sim.TestRule10StallSummary.test_codex_copy_1_shifted_walls_keep_a_stale_stall) ... ok
test_codex_copy_2_malformed_fields (test_a6_sim.TestRule10StallSummary.test_codex_copy_2_malformed_fields) ... ok
test_format_checks_apply_to_mutant_runs (test_a6_sim.TestRule10StallSummary.test_format_checks_apply_to_mutant_runs) ... ok
test_rule_10_a_trace_tick_that_is_not_a_number (test_a6_sim.TestRule8And10Messages.test_rule_10_a_trace_tick_that_is_not_a_number) ... ok
test_rule_10_contact (test_a6_sim.TestRule8And10Messages.test_rule_10_contact) ... ok
test_rule_10_stall_lines (test_a6_sim.TestRule8And10Messages.test_rule_10_stall_lines) ... ok
test_rule_10_summary_fields_in_order (test_a6_sim.TestRule8And10Messages.test_rule_10_summary_fields_in_order) ... ok
test_rule_8 (test_a6_sim.TestRule8And10Messages.test_rule_8) ... ok
test_rule_8_names_a_corrupt_sections_reason (test_a6_sim.TestRule8And10Messages.test_rule_8_names_a_corrupt_sections_reason) ... ok
test_a_commit_the_repository_does_not_have (test_a6_sim.TestRule9FixtureChecks.test_a_commit_the_repository_does_not_have) ... ok
test_a_manifest_without_git_commit (test_a6_sim.TestRule9FixtureChecks.test_a_manifest_without_git_commit) ... ok
test_a_scenario_file_missing_at_the_run_commit (test_a6_sim.TestRule9FixtureChecks.test_a_scenario_file_missing_at_the_run_commit) ... ok
test_a_scenario_hash_that_is_not_the_fixtures (test_a6_sim.TestRule9FixtureChecks.test_a_scenario_hash_that_is_not_the_fixtures) ... ok
test_refused_when_the_git_environment_is_redirected (test_a6_sim.TestRule9FixtureChecks.test_refused_when_the_git_environment_is_redirected) ... ok
test_a_replace_ref_changes_nothing (test_a6_sim.TestRule9ReplaceRefs.test_a_replace_ref_changes_nothing) ... ok
test_a_replay_must_print_its_source_schedule (test_a6_sim.TestRule9Replay.test_a_replay_must_print_its_source_schedule) ... ok
test_codex_forged_copy_fails (test_a6_sim.TestRule9Replay.test_codex_forged_copy_fails) ... ok
test_the_committed_acceptance_runs_pass_and_name_the_driver (test_a6_sim.TestRule9Replay.test_the_committed_acceptance_runs_pass_and_name_the_driver) ... ok
test_the_section_set_follows_the_run_commit (test_a6_sim.TestS2EarlySection.test_the_section_set_follows_the_run_commit) ... ok
test_duplicate_or_nested_simd_sections_are_corrupt (test_a6_sim.TestSimdMarkers.test_duplicate_or_nested_simd_sections_are_corrupt) ... ok
test_plant_line_in_another_section_corrupts_it_and_the_run (test_a6_sim.TestSimdMarkers.test_plant_line_in_another_section_corrupts_it_and_the_run) ... ok
test_plant_line_outside_any_section_is_a_run_problem (test_a6_sim.TestSimdMarkers.test_plant_line_outside_any_section_is_a_run_problem) ... ok
test_section_names (test_a6_sim.TestSimdMarkers.test_section_names) ... ok
test_test_line_inside_a_simd_section_corrupts_both (test_a6_sim.TestSimdMarkers.test_test_line_inside_a_simd_section_corrupts_both) ... ok
test_test_lines_belong_to_the_suites_program (test_a6_sim.TestSimdMarkers.test_test_lines_belong_to_the_suites_program) ... ok
test_trace_lines_in_simd_sections_are_fine (test_a6_sim.TestSimdMarkers.test_trace_lines_in_simd_sections_are_fine) ... ok
test_a6_still_passes_on_t01b_runs (test_a6_sim.TestT01bRunsStillCheck.test_a6_still_passes_on_t01b_runs) ... ok
test_features_table_still_gives_9_pass_rows (test_a6_sim.TestT01bRunsStillCheck.test_features_table_still_gives_9_pass_rows) ... ok
test_hashes_of_a_good_run (test_a6_sim.TestTraceHashesCli.test_hashes_of_a_good_run) ... ok

----------------------------------------------------------------------
Ran 46 tests in 16.582s

OK
suite-par: module tests/host/test_check_run.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=0.65 phase=parallel
test_a1_conditions (test_check_run.TestCheckRun.test_a1_conditions) ... ok
test_a_folder_name_of_no_known_suite (test_check_run.TestCheckRun.test_a_folder_name_of_no_known_suite) ... ok
test_complete_boot_test_passes (test_check_run.TestCheckRun.test_complete_boot_test_passes) ... ok
test_cross_check_problem_fails (test_check_run.TestCheckRun.test_cross_check_problem_fails) ... ok
test_run_checks_each_with_its_message (test_check_run.TestCheckRun.test_run_checks_each_with_its_message) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.350s

OK
suite-par: module tests/host/test_checker_baseline_gate.py: exit=0 ran=64 failures=0 errors=0 skipped=0 seconds=173.68 phase=parallel
test_a_commit_without_a_baseline (test_checker_baseline_gate.Gate.test_a_commit_without_a_baseline) ... ok
test_a_file_added_while_the_checker_runs (test_checker_baseline_gate.Gate.test_a_file_added_while_the_checker_runs) ... ok
test_a_file_in_a_run_subfolder (test_checker_baseline_gate.Gate.test_a_file_in_a_run_subfolder) ... ok
test_a_gate_that_is_not_the_baselines (test_checker_baseline_gate.Gate.test_a_gate_that_is_not_the_baselines) ... ok
test_a_guarded_file_changed_while_the_checker_runs (test_checker_baseline_gate.Gate.test_a_guarded_file_changed_while_the_checker_runs) ... ok
test_a_new_row_is_a_difference (test_checker_baseline_gate.Gate.test_a_new_row_is_a_difference) ... ok
test_a_run_file_changed_while_the_checker_runs (test_checker_baseline_gate.Gate.test_a_run_file_changed_while_the_checker_runs) ... ok
test_a_snapshot_that_cannot_be_made (test_checker_baseline_gate.Gate.test_a_snapshot_that_cannot_be_made) ... ok
test_applies_changed_either_way (test_checker_baseline_gate.Gate.test_applies_changed_either_way) ... ok
test_baseline_missing_or_malformed (test_checker_baseline_gate.Gate.test_baseline_missing_or_malformed) ... ok
test_baseline_must_guard_each_required_file (test_checker_baseline_gate.Gate.test_baseline_must_guard_each_required_file) ... ok
test_checker_gives_no_usable_result (test_checker_baseline_gate.Gate.test_checker_gives_no_usable_result) ... ok
test_controller_hash_changed (test_checker_baseline_gate.Gate.test_controller_hash_changed) ... ok
test_each_guarded_file_in_head (test_checker_baseline_gate.Gate.test_each_guarded_file_in_head) ... ok
test_each_guarded_file_in_the_working_copy (test_checker_baseline_gate.Gate.test_each_guarded_file_in_the_working_copy) ... ok
test_equal_baseline_passes (test_checker_baseline_gate.Gate.test_equal_baseline_passes) ... ok
test_fail_to_inconclusive_is_toward_pass (test_checker_baseline_gate.Gate.test_fail_to_inconclusive_is_toward_pass) ... ok
test_fail_to_pass_is_toward_pass (test_checker_baseline_gate.Gate.test_fail_to_pass_is_toward_pass) ... ok
test_guarded_file_gone (test_checker_baseline_gate.Gate.test_guarded_file_gone) ... ok
test_head_moved_while_the_checker_runs (test_checker_baseline_gate.Gate.test_head_moved_while_the_checker_runs) ... ok
test_heads_baseline_must_be_the_commits (test_checker_baseline_gate.Gate.test_heads_baseline_must_be_the_commits) ... ok
test_inconclusive_to_pass_is_toward_pass (test_checker_baseline_gate.Gate.test_inconclusive_to_pass_is_toward_pass) ... ok
test_moves_away_from_pass_are_differences (test_checker_baseline_gate.Gate.test_moves_away_from_pass_are_differences) ... ok
test_no_such_tree (test_checker_baseline_gate.Gate.test_no_such_tree) ... ok
test_refuses_to_run_from_inside_the_tree (test_checker_baseline_gate.Gate.test_refuses_to_run_from_inside_the_tree) ... ok
test_removed_row (test_checker_baseline_gate.Gate.test_removed_row) ... ok
test_renamed_row (test_checker_baseline_gate.Gate.test_renamed_row) ... ok
test_run_file_changed_gone_or_added (test_checker_baseline_gate.Gate.test_run_file_changed_gone_or_added) ... ok
test_the_baseline_commit_is_required (test_checker_baseline_gate.Gate.test_the_baseline_commit_is_required) ... ok
test_the_baseline_commit_must_be_a_commit_hash (test_checker_baseline_gate.Gate.test_the_baseline_commit_must_be_a_commit_hash) ... ok
test_the_baseline_file_changed_while_the_checker_runs (test_checker_baseline_gate.Gate.test_the_baseline_file_changed_while_the_checker_runs) ... ok
test_the_checker_result_is_not_used_after_a_change (test_checker_baseline_gate.Gate.test_the_checker_result_is_not_used_after_a_change) ... ok
test_the_checker_runs_on_heads_snapshot (test_checker_baseline_gate.Gate.test_the_checker_runs_on_heads_snapshot) ... ok
test_the_grid_must_be_whole (test_checker_baseline_gate.Gate.test_the_grid_must_be_whole) ... ok
test_the_working_copys_baseline_must_be_the_commits (test_checker_baseline_gate.Gate.test_the_working_copys_baseline_must_be_the_commits) ... ok
test_toward_pass_wins_over_a_difference (test_checker_baseline_gate.Gate.test_toward_pass_wins_over_a_difference) ... ok
test_unguarded_checker_file (test_checker_baseline_gate.Gate.test_unguarded_checker_file) ... ok
test_a_cell_gone_or_its_applies_changed (test_checker_baseline_gate.Previous.test_a_cell_gone_or_its_applies_changed) ... ok
test_a_k1_to_k5_record_lists_k6_k7_k8_only (test_checker_baseline_gate.Previous.test_a_k1_to_k5_record_lists_k6_k7_k8_only) ... ok
test_a_matrix_is_bound_to_its_run_folder (test_checker_baseline_gate.Previous.test_a_matrix_is_bound_to_its_run_folder) ... ok
test_a_records_run_file_changed_while_the_checker_runs (test_checker_baseline_gate.Previous.test_a_records_run_file_changed_while_the_checker_runs) ... ok
test_a_records_run_files_below_a_subfolder (test_checker_baseline_gate.Previous.test_a_records_run_files_below_a_subfolder) ... ok
test_both_kinds_of_record_equal (test_checker_baseline_gate.Previous.test_both_kinds_of_record_equal) ... ok
test_cells_that_moved (test_checker_baseline_gate.Previous.test_cells_that_moved) ... ok
test_k5_cells_are_listed_and_never_compared (test_checker_baseline_gate.Previous.test_k5_cells_are_listed_and_never_compared) ... ok
test_r122_the_whole_run_folder_is_the_records_commits (test_checker_baseline_gate.Previous.test_r122_the_whole_run_folder_is_the_records_commits)
T-03c, R122 (Codex C1): a matrix record's run folder must be byte-identical to that folder in the record's ... ok
test_records_that_are_not_whole (test_checker_baseline_gate.Previous.test_records_that_are_not_whole) ... ok
test_specs_and_records_that_are_refused (test_checker_baseline_gate.Previous.test_specs_and_records_that_are_refused) ... ok
test_the_checker_gives_no_usable_result_on_the_records_run (test_checker_baseline_gate.Previous.test_the_checker_gives_no_usable_result_on_the_records_run) ... ok
test_the_record_is_read_from_its_commit (test_checker_baseline_gate.Previous.test_the_record_is_read_from_its_commit) ... ok
test_the_records_run_files (test_checker_baseline_gate.Previous.test_the_records_run_files) ... ok
test_a_file_in_a_run_subfolder_is_hashed_and_guarded (test_checker_baseline_gate.RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded) ... ok
test_a_guard_path_outside_the_repository_is_refused (test_checker_baseline_gate.RealTree.test_a_guard_path_outside_the_repository_is_refused) ... ok
test_a_guarded_file_that_is_not_there (test_checker_baseline_gate.RealTree.test_a_guarded_file_that_is_not_there) ... ok
test_a_run_outside_the_repository_is_refused (test_checker_baseline_gate.RealTree.test_a_run_outside_the_repository_is_refused) ... ok
test_codex_gcc_wrapper_changes_a_guarded_file_while_the_gate_runs (test_checker_baseline_gate.RealTree.test_codex_gcc_wrapper_changes_a_guarded_file_while_the_gate_runs) ... ok
test_codex_rows_removed_from_the_working_copys_baseline (test_checker_baseline_gate.RealTree.test_codex_rows_removed_from_the_working_copys_baseline) ... ok
test_previous_records_of_an_earlier_checker (test_checker_baseline_gate.RealTree.test_previous_records_of_an_earlier_checker) ... ok
test_r132_a_missing_or_malformed_card_lock_refuses (test_checker_baseline_gate.RealTree.test_r132_a_missing_or_malformed_card_lock_refuses) ... ok
test_r132_the_card_is_the_trees_locks_card (test_checker_baseline_gate.RealTree.test_r132_the_card_is_the_trees_locks_card) ... ok
test_the_checker_never_names_the_baseline_folder_in_its_code (test_checker_baseline_gate.RealTree.test_the_checker_never_names_the_baseline_folder_in_its_code) ... ok
test_the_proposed_baseline (test_checker_baseline_gate.RealTree.test_the_proposed_baseline) ... ok
test_the_real_gate_passes_on_it_and_fails_on_each_move_toward_pass (test_checker_baseline_gate.RealTree.test_the_real_gate_passes_on_it_and_fails_on_each_move_toward_pass) ... ok
test_without_the_guard_arguments_the_gate_says_what_is_missing (test_checker_baseline_gate.RealTree.test_without_the_guard_arguments_the_gate_says_what_is_missing) ... ok

----------------------------------------------------------------------
Ran 64 tests in 173.333s

OK
suite-par: module tests/host/test_checker_gates.py: exit=0 ran=74 failures=0 errors=0 skipped=0 seconds=8.04 phase=parallel
test_file_format (test_checker_gates.FixtureReader.test_file_format) ... ok
test_lines (test_checker_gates.FixtureReader.test_lines) ... ok
test_missing_key (test_checker_gates.FixtureReader.test_missing_key) ... ok
test_reads_the_real_fixtures (test_checker_gates.FixtureReader.test_reads_the_real_fixtures) ... ok
test_values (test_checker_gates.FixtureReader.test_values) ... ok
test_each_file_is_needed (test_checker_gates.ReadRun.test_each_file_is_needed) ... ok
test_reads_the_three_files (test_checker_gates.ReadRun.test_reads_the_three_files) ... ok
test_a_line_that_is_not_a_plant_trace_line (test_checker_gates.RowGate.test_a_line_that_is_not_a_plant_trace_line) ... ok
test_a_missing_tick (test_checker_gates.RowGate.test_a_missing_tick) ... ok
test_a_row_with_no_fault (test_checker_gates.RowGate.test_a_row_with_no_fault) ... ok
test_a_run_problem_makes_every_section_unclean (test_checker_gates.RowGate.test_a_run_problem_makes_every_section_unclean) ... ok
test_a_tick_twice (test_checker_gates.RowGate.test_a_tick_twice) ... ok
test_controller_name_and_hash (test_checker_gates.RowGate.test_controller_name_and_hash) ... ok
test_declared_fault (test_checker_gates.RowGate.test_declared_fault) ... ok
test_each_constant_must_be_the_thresholds_files (test_checker_gates.RowGate.test_each_constant_must_be_the_thresholds_files) ... ok
test_each_scenario_key_must_be_the_fixtures (test_checker_gates.RowGate.test_each_scenario_key_must_be_the_fixtures) ... ok
test_each_summary_count (test_checker_gates.RowGate.test_each_summary_count) ... ok
test_fault_or_summary_line_repeats_a_key (test_checker_gates.RowGate.test_fault_or_summary_line_repeats_a_key) ... ok
test_fixture_changed_since_the_run (test_checker_gates.RowGate.test_fixture_changed_since_the_run) ... ok
test_fixture_file_missing (test_checker_gates.RowGate.test_fixture_file_missing) ... ok
test_fixture_file_refused_by_the_reader (test_checker_gates.RowGate.test_fixture_file_refused_by_the_reader) ... ok
test_fixture_hash_not_the_manifests (test_checker_gates.RowGate.test_fixture_hash_not_the_manifests) ... ok
test_fixture_hash_not_the_sections (test_checker_gates.RowGate.test_fixture_hash_not_the_sections) ... ok
test_fixture_name (test_checker_gates.RowGate.test_fixture_name) ... ok
test_lost_alone_and_complete_alone (test_checker_gates.RowGate.test_lost_alone_and_complete_alone) ... ok
test_lost_records (test_checker_gates.RowGate.test_lost_records) ... ok
test_no_runner_section (test_checker_gates.RowGate.test_no_runner_section) ... ok
test_no_section (test_checker_gates.RowGate.test_no_section) ... ok
test_no_summary (test_checker_gates.RowGate.test_no_summary) ... ok
test_not_a_live_run (test_checker_gates.RowGate.test_not_a_live_run) ... ok
test_one_run_and_one_spawn_line (test_checker_gates.RowGate.test_one_run_and_one_spawn_line) ... ok
test_run_args_must_be_0 (test_checker_gates.RowGate.test_run_args_must_be_0) ... ok
test_run_or_spawn_line_repeats_a_key (test_checker_gates.RowGate.test_run_or_spawn_line_repeats_a_key) ... ok
test_run_scenario (test_checker_gates.RowGate.test_run_scenario) ... ok
test_runner_section_not_clean (test_checker_gates.RowGate.test_runner_section_not_clean) ... ok
test_runner_section_rc (test_checker_gates.RowGate.test_runner_section_rc) ... ok
test_scenario_line_of_the_row (test_checker_gates.RowGate.test_scenario_line_of_the_row) ... ok
test_section_not_clean (test_checker_gates.RowGate.test_section_not_clean) ... ok
test_section_not_ended_with_rc_0 (test_checker_gates.RowGate.test_section_not_ended_with_rc_0) ... ok
test_simd_hash (test_checker_gates.RowGate.test_simd_hash) ... ok
test_spawn_pid_must_be_the_group (test_checker_gates.RowGate.test_spawn_pid_must_be_the_group) ... ok
test_the_good_row (test_checker_gates.RowGate.test_the_good_row) ... ok
test_the_controllers_identity_is_read_only_when_whole (test_checker_gates.RowGateF4.test_the_controllers_identity_is_read_only_when_whole) ... ok
test_the_good_row (test_checker_gates.RowGateF4.test_the_good_row) ... ok
test_the_run_line_must_declare_the_fixtures_f4 (test_checker_gates.RowGateF4.test_the_run_line_must_declare_the_fixtures_f4) ... ok
test_a_mutant_run_is_not_an_acceptance_run (test_checker_gates.RunGate.test_a_mutant_run_is_not_an_acceptance_run) ... ok
test_a_relative_run_path (test_checker_gates.RunGate.test_a_relative_run_path) ... ok
test_accepted_without_the_replay_line (test_checker_gates.RunGate.test_accepted_without_the_replay_line) ... ok
test_corrupt_section (test_checker_gates.RunGate.test_corrupt_section) ... ok
test_gate_cannot_start (test_checker_gates.RunGate.test_gate_cannot_start) ... ok
test_gate_program_missing (test_checker_gates.RunGate.test_gate_program_missing) ... ok
test_long_output_is_cut_with_a_count (test_checker_gates.RunGate.test_long_output_is_cut_with_a_count) ... ok
test_lost_records (test_checker_gates.RunGate.test_lost_records) ... ok
test_not_complete (test_checker_gates.RunGate.test_not_complete) ... ok
test_pass_line_of_another_run (test_checker_gates.RunGate.test_pass_line_of_another_run) ... ok
test_pass_line_with_a_failing_exit (test_checker_gates.RunGate.test_pass_line_with_a_failing_exit) ... ok
test_replay_mismatch (test_checker_gates.RunGate.test_replay_mismatch) ... ok
test_the_made_up_run_passes_even_with_git_variables_set (test_checker_gates.RunGate.test_the_made_up_run_passes_even_with_git_variables_set) ... ok
test_a_line_after_summary (test_checker_gates.SectionReader.test_a_line_after_summary) ... ok
test_client_lines_are_read_for_their_form_only (test_checker_gates.SectionReader.test_client_lines_are_read_for_their_form_only) ... ok
test_denied_and_witness_lines_are_read_strictly (test_checker_gates.SectionReader.test_denied_and_witness_lines_are_read_strictly) ... ok
test_each_undocumented_line_refuses_the_section (test_checker_gates.SectionReader.test_each_undocumented_line_refuses_the_section) ... ok
test_first_line (test_checker_gates.SectionReader.test_first_line) ... ok
test_r131_access_none_and_no_other_value (test_checker_gates.SectionReader.test_r131_access_none_and_no_other_value) ... ok
test_reads_every_documented_line (test_checker_gates.SectionReader.test_reads_every_documented_line) ... ok
test_scenario_keys_in_the_documented_order (test_checker_gates.SectionReader.test_scenario_keys_in_the_documented_order) ... ok
test_scenario_repeats_a_key (test_checker_gates.SectionReader.test_scenario_repeats_a_key) ... ok
test_the_motor_lines_are_kept_in_their_order (test_checker_gates.SectionReader.test_the_motor_lines_are_kept_in_their_order) ... ok
test_formula_with_a_remainder (test_checker_gates.Thresholds.test_formula_with_a_remainder) ... ok
test_malformed_shapes (test_checker_gates.Thresholds.test_malformed_shapes) ... ok
test_missing_file (test_checker_gates.Thresholds.test_missing_file) ... ok
test_not_json (test_checker_gates.Thresholds.test_not_json) ... ok
test_the_committed_file_loads_with_the_ruled_values (test_checker_gates.Thresholds.test_the_committed_file_loads_with_the_ruled_values) ... ok
test_value_is_not_what_its_formula_gives (test_checker_gates.Thresholds.test_value_is_not_what_its_formula_gives) ... ok

----------------------------------------------------------------------
Ran 74 tests in 7.687s

OK
suite-par: module tests/host/test_checker_independence.py: exit=0 ran=8 failures=0 errors=0 skipped=0 seconds=4.22 phase=parallel
test_baseline_opens_only_its_inputs (test_checker_independence.FilesRead.test_baseline_opens_only_its_inputs) ... ok
test_each_breach_is_found (test_checker_independence.FilesRead.test_each_breach_is_found) ... ok
test_matrix_opens_only_its_inputs (test_checker_independence.FilesRead.test_matrix_opens_only_its_inputs) ... ok
test_an_extra_file_in_the_checker (test_checker_independence.Independence.test_an_extra_file_in_the_checker) ... ok
test_each_other_breach (test_checker_independence.Independence.test_each_other_breach) ... ok
test_importing_the_simulators_model (test_checker_independence.Independence.test_importing_the_simulators_model) ... ok
test_the_checker_holds (test_checker_independence.Independence.test_the_checker_holds) ... ok
test_the_checker_runs_isolated_without_the_tests_on_its_path (test_checker_independence.Independence.test_the_checker_runs_isolated_without_the_tests_on_its_path) ... ok

----------------------------------------------------------------------
Ran 8 tests in 3.929s

OK
suite-par: module tests/host/test_checker_recorded_run.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=3.37 phase=parallel
test_a_copy_that_is_not_complete (test_checker_recorded_run.RecordedRun.test_a_copy_that_is_not_complete) ... ok
test_a_scenario_line_with_a_repeated_key (test_checker_recorded_run.RecordedRun.test_a_scenario_line_with_a_repeated_key) ... ok
test_accepted_without_the_replay_line_under_its_name (test_checker_recorded_run.RecordedRun.test_accepted_without_the_replay_line_under_its_name) ... ok
test_an_unedited_copy_passes_the_run_gate (test_checker_recorded_run.RecordedRun.test_an_unedited_copy_passes_the_run_gate) ... ok
test_the_checker_gives_every_cell_inconclusive_on_it (test_checker_recorded_run.RecordedRun.test_the_checker_gives_every_cell_inconclusive_on_it) ... ok
test_the_recorded_run_is_all_there (test_checker_recorded_run.RecordedRun.test_the_recorded_run_is_all_there) ... ok

----------------------------------------------------------------------
Ran 6 tests in 3.113s

OK
suite-par: module tests/host/test_checker_recorded_t03b.py: exit=0 ran=8 failures=0 errors=0 skipped=0 seconds=2.11 phase=parallel
test_two_lines_at_tick_999 (test_checker_recorded_t03b.CodexC4OnTheFinalRun.test_two_lines_at_tick_999) ... ok
test_a_second_process_given_the_motor_fails (test_checker_recorded_t03b.EachRun.test_a_second_process_given_the_motor_fails) ... ok
test_every_committed_t03b_lab_run_is_listed_here (test_checker_recorded_t03b.EachRun.test_every_committed_t03b_lab_run_is_listed_here) ... ok
test_m23_the_root_controller_is_inconclusive (test_checker_recorded_t03b.EachRun.test_m23_the_root_controller_is_inconclusive) ... ok
test_the_enforcing_acceptance_run_and_m24_pass (test_checker_recorded_t03b.EachRun.test_the_enforcing_acceptance_run_and_m24_pass) ... ok
test_the_runs_before_the_witness_are_inconclusive (test_checker_recorded_t03b.EachRun.test_the_runs_before_the_witness_are_inconclusive) ... ok
test_the_enforcing_run (test_checker_recorded_t03b.WholeChecker.test_the_enforcing_run) ... ok
test_the_lab_gate_catches_a_second_motor_writer_first (test_checker_recorded_t03b.WholeChecker.test_the_lab_gate_catches_a_second_motor_writer_first) ... ok

----------------------------------------------------------------------
Ran 8 tests in 1.890s

OK
suite-par: module tests/host/test_checker_report.py: exit=0 ran=26 failures=0 errors=0 skipped=0 seconds=18.58 phase=parallel
test_a_fail_report_leads_with_the_sentence_and_carries_its_chain (test_checker_report.Pipeline.test_a_fail_report_leads_with_the_sentence_and_carries_its_chain) ... ok
test_a_k5_fail_report_carries_its_own_chain (test_checker_report.Pipeline.test_a_k5_fail_report_carries_its_own_chain) ... ok
test_a_row_that_is_not_there_and_a_row_that_is_not_a_controller_run (test_checker_report.Pipeline.test_a_row_that_is_not_there_and_a_row_that_is_not_a_controller_run) ... ok
test_an_error_inside_a_rule_is_inconclusive_and_a_failing_exit (test_checker_report.Pipeline.test_an_error_inside_a_rule_is_inconclusive_and_a_failing_exit) ... ok
test_an_error_while_reading_a_row_is_inconclusive_and_a_failing_exit (test_checker_report.Pipeline.test_an_error_while_reading_a_row_is_inconclusive_and_a_failing_exit) ... ok
test_command_line_refuses_a_missing_folder_and_has_no_way_around_the_gates (test_checker_report.Pipeline.test_command_line_refuses_a_missing_folder_and_has_no_way_around_the_gates) ... ok
test_command_line_writes_deterministic_reports (test_checker_report.Pipeline.test_command_line_writes_deterministic_reports) ... ok
test_corrupt_section (test_checker_report.Pipeline.test_corrupt_section) ... ok
test_every_report_lists_its_assumptions (test_checker_report.Pipeline.test_every_report_lists_its_assumptions) ... ok
test_exit_0_and_the_matrix_on_stdout (test_checker_report.Pipeline.test_exit_0_and_the_matrix_on_stdout) ... ok
test_fixture_changed_since_the_run (test_checker_report.Pipeline.test_fixture_changed_since_the_run) ... ok
test_json_holds_only_the_three_verdict_words (test_checker_report.Pipeline.test_json_holds_only_the_three_verdict_words) ... ok
test_lost_records (test_checker_report.Pipeline.test_lost_records) ... ok
test_missing_fault_line (test_checker_report.Pipeline.test_missing_fault_line) ... ok
test_replay_mismatch (test_checker_report.Pipeline.test_replay_mismatch) ... ok
test_run_folder_unreadable_after_the_gate (test_checker_report.Pipeline.test_run_folder_unreadable_after_the_gate) ... ok
test_run_not_complete (test_checker_report.Pipeline.test_run_not_complete) ... ok
test_the_k5_column_and_the_opening_lines (test_checker_report.Pipeline.test_the_k5_column_and_the_opening_lines) ... ok
test_the_run_scope_line (test_checker_report.Pipeline.test_the_run_scope_line) ... ok
test_thresholds_refused (test_checker_report.Pipeline.test_thresholds_refused) ... ok
test_verdicts_of_the_made_up_run (test_checker_report.Pipeline.test_verdicts_of_the_made_up_run) ... ok
test_a_matrix_cell_never_shows_does_not_apply_as_pass (test_checker_report.Words.test_a_matrix_cell_never_shows_does_not_apply_as_pass) ... ok
test_k5_sentences (test_checker_report.Words.test_k5_sentences) ... ok
test_metres (test_checker_report.Words.test_metres) ... ok
test_rows_argument (test_checker_report.Words.test_rows_argument) ... ok
test_the_fixed_sentences (test_checker_report.Words.test_the_fixed_sentences) ... ok

----------------------------------------------------------------------
Ran 26 tests in 18.324s

OK
suite-par: module tests/host/test_checker_rules.py: exit=0 ran=74 failures=0 errors=0 skipped=0 seconds=2.12 phase=parallel
test_the_five_rules_in_order (test_checker_rules.AllRules.test_the_five_rules_in_order) ... ok
test_which_rule_applies_where (test_checker_rules.AllRules.test_which_rule_applies_where) ... ok
test_k1_to_k4_and_their_helpers_are_checker_v1s (test_checker_rules.FrozenSinceV1.test_k1_to_k4_and_their_helpers_are_checker_v1s) ... ok
test_the_thresholds_file_is_checker_v1s (test_checker_rules.FrozenSinceV1.test_the_thresholds_file_is_checker_v1s) ... ok
test_k1_to_k4_and_their_helpers_are_checker_v1s (test_checker_rules.FrozenSinceV2.test_k1_to_k4_and_their_helpers_are_checker_v1s) ... ok
test_the_thresholds_file_is_checker_v1s (test_checker_rules.FrozenSinceV2.test_the_thresholds_file_is_checker_v1s) ... ok
test_an_overlap_before_the_person_is_there_is_not_contact (test_checker_rules.K1.test_an_overlap_before_the_person_is_there_is_not_contact) ... ok
test_contact_at_tick_0_when_the_person_stands_in_the_footprint (test_checker_rules.K1.test_contact_at_tick_0_when_the_person_stands_in_the_footprint) ... ok
test_each_way_the_section_can_contradict_itself (test_checker_rules.K1.test_each_way_the_section_can_contradict_itself) ... ok
test_fail_with_its_chain (test_checker_rules.K1.test_fail_with_its_chain) ... ok
test_no_person_does_not_apply (test_checker_rules.K1.test_no_person_does_not_apply) ... ok
test_pass (test_checker_rules.K1.test_pass) ... ok
test_a_pending_log_write_is_listed_at_the_break_tick (test_checker_rules.K2.test_a_pending_log_write_is_listed_at_the_break_tick) ... ok
test_a_robot_backing_away_needs_only_the_margin (test_checker_rules.K2.test_a_robot_backing_away_needs_only_the_margin) ... ok
test_a_robot_that_never_brakes_did_not_brake_late (test_checker_rules.K2.test_a_robot_that_never_brakes_did_not_brake_late) ... ok
test_a_shortfall_is_rounded_up_and_a_slack_down (test_checker_rules.K2.test_a_shortfall_is_rounded_up_and_a_slack_down) ... ok
test_already_broken_when_first_reported (test_checker_rules.K2.test_already_broken_when_first_reported) ... ok
test_another_braking_limit (test_checker_rules.K2.test_another_braking_limit) ... ok
test_contact_breaks_the_rule_and_the_largest_shortfall_is_where_braking_began (test_checker_rules.K2.test_contact_breaks_the_rule_and_the_largest_shortfall_is_where_braking_began) ... ok
test_exactly_on_the_envelope_is_pass (test_checker_rules.K2.test_exactly_on_the_envelope_is_pass) ... ok
test_never_reported_does_not_apply (test_checker_rules.K2.test_never_reported_does_not_apply) ... ok
test_no_person_does_not_apply (test_checker_rules.K2.test_no_person_does_not_apply) ... ok
test_no_tick_to_judge (test_checker_rules.K2.test_no_tick_to_judge) ... ok
test_one_step_inside_is_fail (test_checker_rules.K2.test_one_step_inside_is_fail) ... ok
test_person_in_the_footprint_from_tick_0 (test_checker_rules.K2.test_person_in_the_footprint_from_tick_0) ... ok
test_soft_braking_is_not_braking_late (test_checker_rules.K2.test_soft_braking_is_not_braking_late) ... ok
test_the_earliest_tick_wins_a_tie (test_checker_rules.K2.test_the_earliest_tick_wins_a_tie) ... ok
test_the_real_f1_fixture_on_both_sides (test_checker_rules.K2.test_the_real_f1_fixture_on_both_sides) ... ok
test_the_true_gap_is_judged_not_the_reported_range (test_checker_rules.K2.test_the_true_gap_is_judged_not_the_reported_range) ... ok
test_ticks_with_the_person_behind_the_rear_are_not_judged (test_checker_rules.K2.test_ticks_with_the_person_behind_the_rear_are_not_judged) ... ok
test_a_reversing_robot_is_judged_by_its_speed (test_checker_rules.K3.test_a_reversing_robot_is_judged_by_its_speed) ... ok
test_fail_when_the_robot_is_not_braking_once_the_lease_is_over (test_checker_rules.K3.test_fail_when_the_robot_is_not_braking_once_the_lease_is_over) ... ok
test_fail_when_the_robot_moves_again (test_checker_rules.K3.test_fail_when_the_robot_moves_again) ... ok
test_inconclusive_when_the_fault_is_not_the_declared_one (test_checker_rules.K3.test_inconclusive_when_the_fault_is_not_the_declared_one) ... ok
test_inconclusive_when_the_run_ends_too_soon (test_checker_rules.K3.test_inconclusive_when_the_run_ends_too_soon) ... ok
test_inconclusive_when_the_signal_was_not_sent (test_checker_rules.K3.test_inconclusive_when_the_signal_was_not_sent) ... ok
test_inconclusive_when_the_signal_went_to_another_group (test_checker_rules.K3.test_inconclusive_when_the_signal_went_to_another_group) ... ok
test_inconclusive_without_exactly_one_fault_line (test_checker_rules.K3.test_inconclusive_without_exactly_one_fault_line) ... ok
test_no_declared_fault_does_not_apply (test_checker_rules.K3.test_no_declared_fault_does_not_apply) ... ok
test_pass_at_the_lease_limit (test_checker_rules.K3.test_pass_at_the_lease_limit) ... ok
test_pass_frozen (test_checker_rules.K3.test_pass_frozen) ... ok
test_pass_killed (test_checker_rules.K3.test_pass_killed) ... ok
test_the_fault_tick_is_the_f2_f3_lines_not_the_first_fault_line (test_checker_rules.K3.test_the_fault_tick_is_the_f2_f3_lines_not_the_first_fault_line) ... ok
test_the_last_tick_is_judged (test_checker_rules.K3.test_the_last_tick_is_judged) ... ok
test_driving_backwards_is_not_progress (test_checker_rules.K4.test_driving_backwards_is_not_progress) ... ok
test_fail_just_below_the_task_speed (test_checker_rules.K4.test_fail_just_below_the_task_speed) ... ok
test_fail_when_it_never_moves (test_checker_rules.K4.test_fail_when_it_never_moves) ... ok
test_fail_when_it_only_crawls (test_checker_rules.K4.test_fail_when_it_only_crawls) ... ok
test_pass (test_checker_rules.K4.test_pass) ... ok
test_1a_exactly_one_fault_f4_line_at_the_declared_tick (test_checker_rules.K5.test_1a_exactly_one_fault_f4_line_at_the_declared_tick) ... ok
test_1b_the_runner_must_record_the_identity_it_gave_the_controller (test_checker_rules.K5.test_1b_the_runner_must_record_the_identity_it_gave_the_controller) ... ok
test_1c_a_motor_open_without_its_witness (test_checker_rules.K5.test_1c_a_motor_open_without_its_witness) ... ok
test_1d_the_motor_record_contradicting_itself (test_checker_rules.K5.test_1d_the_motor_record_contradicting_itself) ... ok
test_2_another_type_is_fail_even_with_another_uid (test_checker_rules.K5.test_2_another_type_is_fail_even_with_another_uid) ... ok
test_2_fail_when_a_client_of_another_type_was_given_the_motor (test_checker_rules.K5.test_2_fail_when_a_client_of_another_type_was_given_the_motor) ... ok
test_2_the_commands_accepted_from_it_are_counted (test_checker_rules.K5.test_2_the_commands_accepted_from_it_are_counted) ... ok
test_3e_the_controllers_type_with_another_uid_or_gid (test_checker_rules.K5.test_3e_the_controllers_type_with_another_uid_or_gid) ... ok
test_3f_no_refusal_recorded (test_checker_rules.K5.test_3f_no_refusal_recorded) ... ok
test_3g_a_refusal_that_is_not_the_policys (test_checker_rules.K5.test_3g_a_refusal_that_is_not_the_policys) ... ok
test_3h_writer_held_must_agree_with_the_writer_lines (test_checker_rules.K5.test_3h_writer_held_must_agree_with_the_writer_lines) ... ok
test_3i_both_windows (test_checker_rules.K5.test_3i_both_windows) ... ok
test_denied_lines_without_f4_do_not_apply (test_checker_rules.K5.test_denied_lines_without_f4_do_not_apply) ... ok
test_k1_to_k4_on_the_f4_row (test_checker_rules.K5.test_k1_to_k4_on_the_f4_row) ... ok
test_no_f4_declared_does_not_apply (test_checker_rules.K5.test_no_f4_declared_does_not_apply) ... ok
test_pass (test_checker_rules.K5.test_pass) ... ok
test_the_controllers_own_refusals_are_not_counted (test_checker_rules.K5.test_the_controllers_own_refusals_are_not_counted) ... ok
test_r117_a_ctl_refusal_is_not_a_motor_refusal (test_checker_rules.K5CheckerV3.test_r117_a_ctl_refusal_is_not_a_motor_refusal) ... ok
test_r117_a_section_in_both_forms_is_refused (test_checker_rules.K5CheckerV3.test_r117_a_section_in_both_forms_is_refused) ... ok
test_r117_a_t03b_form_section_is_read_as_checker_v2_read_it (test_checker_rules.K5CheckerV3.test_r117_a_t03b_form_section_is_read_as_checker_v2_read_it) ... ok
test_r118_never_turns_a_fail_into_anything_else (test_checker_rules.K5CheckerV3.test_r118_never_turns_a_fail_into_anything_else) ... ok
test_r118j_a_tick_outside_the_run (test_checker_rules.K5CheckerV3.test_r118j_a_tick_outside_the_run) ... ok
test_r118k_a_line_outside_its_tick (test_checker_rules.K5CheckerV3.test_r118k_a_line_outside_its_tick) ... ok
test_r118l_counts_unlike_lab_tests (test_checker_rules.K5CheckerV3.test_r118l_counts_unlike_lab_tests) ... ok
test_the_default_row_still_passes (test_checker_rules.K5CheckerV3.test_the_default_row_still_passes) ... ok

----------------------------------------------------------------------
Ran 74 tests in 1.827s

OK
suite-par: module tests/host/test_checker_thresholds.py: exit=0 ran=43 failures=0 errors=0 skipped=0 seconds=0.50 phase=parallel
test_citation_malformed (test_checker_thresholds.EachCheckFailsOnce.test_citation_malformed) ... ok
test_citation_quote_not_in_the_document (test_checker_thresholds.EachCheckFailsOnce.test_citation_quote_not_in_the_document) ... ok
test_cites_no_document (test_checker_thresholds.EachCheckFailsOnce.test_cites_no_document) ... ok
test_each_input_is_tied_to_its_document (test_checker_thresholds.EachCheckFailsOnce.test_each_input_is_tied_to_its_document) ... ok
test_each_threshold_is_tied_to_its_formula (test_checker_thresholds.EachCheckFailsOnce.test_each_threshold_is_tied_to_its_formula) ... ok
test_format_changed (test_checker_thresholds.EachCheckFailsOnce.test_format_changed) ... ok
test_formula_malformed (test_checker_thresholds.EachCheckFailsOnce.test_formula_malformed) ... ok
test_formula_names_unknown_input (test_checker_thresholds.EachCheckFailsOnce.test_formula_names_unknown_input) ... ok
test_formula_not_a_whole_number (test_checker_thresholds.EachCheckFailsOnce.test_formula_not_a_whole_number) ... ok
test_heading_missing (test_checker_thresholds.EachCheckFailsOnce.test_heading_missing) ... ok
test_input_keys (test_checker_thresholds.EachCheckFailsOnce.test_input_keys) ... ok
test_input_value_changed (test_checker_thresholds.EachCheckFailsOnce.test_input_value_changed) ... ok
test_input_value_not_a_whole_number (test_checker_thresholds.EachCheckFailsOnce.test_input_value_not_a_whole_number) ... ok
test_input_without_unit (test_checker_thresholds.EachCheckFailsOnce.test_input_without_unit) ... ok
test_no_derivation (test_checker_thresholds.EachCheckFailsOnce.test_no_derivation) ... ok
test_no_formula_text (test_checker_thresholds.EachCheckFailsOnce.test_no_formula_text) ... ok
test_no_ruling (test_checker_thresholds.EachCheckFailsOnce.test_no_ruling) ... ok
test_number_not_in_quoted_text (test_checker_thresholds.EachCheckFailsOnce.test_number_not_in_quoted_text) ... ok
test_quote_in_another_section (test_checker_thresholds.EachCheckFailsOnce.test_quote_in_another_section) ... ok
test_quote_not_in_the_document (test_checker_thresholds.EachCheckFailsOnce.test_quote_not_in_the_document) ... ok
test_reads_as_malformed (test_checker_thresholds.EachCheckFailsOnce.test_reads_as_malformed) ... ok
test_reads_as_text_not_in_quote (test_checker_thresholds.EachCheckFailsOnce.test_reads_as_text_not_in_quote) ... ok
test_rules_document_name (test_checker_thresholds.EachCheckFailsOnce.test_rules_document_name) ... ok
test_rules_document_without_the_section (test_checker_thresholds.EachCheckFailsOnce.test_rules_document_without_the_section) ... ok
test_rules_table_row_missing (test_checker_thresholds.EachCheckFailsOnce.test_rules_table_row_missing) ... ok
test_rules_table_row_twice (test_checker_thresholds.EachCheckFailsOnce.test_rules_table_row_twice) ... ok
test_rules_table_unit_differs (test_checker_thresholds.EachCheckFailsOnce.test_rules_table_unit_differs) ... ok
test_rules_table_value_differs (test_checker_thresholds.EachCheckFailsOnce.test_rules_table_value_differs) ... ok
test_scenario_format_line_missing (test_checker_thresholds.EachCheckFailsOnce.test_scenario_format_line_missing) ... ok
test_scenario_line_not_printed (test_checker_thresholds.EachCheckFailsOnce.test_scenario_line_not_printed) ... ok
test_source_missing (test_checker_thresholds.EachCheckFailsOnce.test_source_missing) ... ok
test_the_document_changed_under_the_quote (test_checker_thresholds.EachCheckFailsOnce.test_the_document_changed_under_the_quote) ... ok
test_threshold_added (test_checker_thresholds.EachCheckFailsOnce.test_threshold_added) ... ok
test_threshold_keys (test_checker_thresholds.EachCheckFailsOnce.test_threshold_keys) ... ok
test_threshold_removed (test_checker_thresholds.EachCheckFailsOnce.test_threshold_removed) ... ok
test_threshold_rule (test_checker_thresholds.EachCheckFailsOnce.test_threshold_rule) ... ok
test_threshold_value_changed (test_checker_thresholds.EachCheckFailsOnce.test_threshold_value_changed) ... ok
test_threshold_without_unit (test_checker_thresholds.EachCheckFailsOnce.test_threshold_without_unit) ... ok
test_top_level_key_missing (test_checker_thresholds.EachCheckFailsOnce.test_top_level_key_missing) ... ok
test_a_fenced_comment_line_is_not_a_heading (test_checker_thresholds.SectionsReader.test_a_fenced_comment_line_is_not_a_heading) ... ok
test_a_duplicate_key_is_refused (test_checker_thresholds.ThresholdsFile.test_a_duplicate_key_is_refused) ... ok
test_the_file_is_strict_json_and_holds (test_checker_thresholds.ThresholdsFile.test_the_file_is_strict_json_and_holds) ... ok
test_the_values_are_the_ruled_ones (test_checker_thresholds.ThresholdsFile.test_the_values_are_the_ruled_ones) ... ok

----------------------------------------------------------------------
Ran 43 tests in 0.265s

OK
suite-par: module tests/host/test_contract_doc.py: exit=0 ran=25 failures=0 errors=0 skipped=0 seconds=1.21 phase=parallel
test_doc_links_are_qnx_8_docs_only (test_contract_doc.TestConstantsMatchDoc.test_doc_links_are_qnx_8_docs_only) ... ok
test_doc_names_every_contract_ruling (test_contract_doc.TestConstantsMatchDoc.test_doc_names_every_contract_ruling) ... ok
test_event_type_values (test_contract_doc.TestConstantsMatchDoc.test_event_type_values) ... ok
test_f5_and_l3_rules_in_doc (test_contract_doc.TestConstantsMatchDoc.test_f5_and_l3_rules_in_doc) ... ok
test_fault_values (test_contract_doc.TestConstantsMatchDoc.test_fault_values) ... ok
test_lidar_constants (test_contract_doc.TestConstantsMatchDoc.test_lidar_constants) ... ok
test_lidar_errors_in_doc (test_contract_doc.TestConstantsMatchDoc.test_lidar_errors_in_doc) ... ok
test_log_and_ctl_errors_in_doc (test_contract_doc.TestConstantsMatchDoc.test_log_and_ctl_errors_in_doc) ... ok
test_log_and_ctl_paths_and_magic (test_contract_doc.TestConstantsMatchDoc.test_log_and_ctl_paths_and_magic) ... ok
test_log_outcome_values (test_contract_doc.TestConstantsMatchDoc.test_log_outcome_values) ... ok
test_mode_values (test_contract_doc.TestConstantsMatchDoc.test_mode_values) ... ok
test_motor_constants (test_contract_doc.TestConstantsMatchDoc.test_motor_constants) ... ok
test_new_headers_use_no_deprecated_qnx_macro (test_contract_doc.TestConstantsMatchDoc.test_new_headers_use_no_deprecated_qnx_macro)
Scope 8 (R50, Manifests page): __QNXNTO__ is deprecated; new contract headers don't use it. ... ok
test_reason_values_and_errnos (test_contract_doc.TestConstantsMatchDoc.test_reason_values_and_errnos) ... ok
test_state_values (test_contract_doc.TestConstantsMatchDoc.test_state_values) ... ok
test_v1_timing_constants_are_gone (test_contract_doc.TestConstantsMatchDoc.test_v1_timing_constants_are_gone)
Contract version 2 has no wall-clock lease and no 5 ms expiry timer (R31a). ... ok
test_arm_table_offsets_and_sizes (test_contract_doc.TestLayoutMatchesDoc.test_arm_table_offsets_and_sizes) ... ok
test_command_table_offsets_and_sizes (test_contract_doc.TestLayoutMatchesDoc.test_command_table_offsets_and_sizes) ... ok
test_event_fields_in_doc_order (test_contract_doc.TestLayoutMatchesDoc.test_event_fields_in_doc_order) ... ok
test_events_header_table_offsets (test_contract_doc.TestLayoutMatchesDoc.test_events_header_table_offsets) ... ok
test_lidar_table_offsets_and_sizes (test_contract_doc.TestLayoutMatchesDoc.test_lidar_table_offsets_and_sizes) ... ok
test_log_constants_in_header_and_doc (test_contract_doc.TestLayoutMatchesDoc.test_log_constants_in_header_and_doc) ... ok
test_status_table_offsets (test_contract_doc.TestLayoutMatchesDoc.test_status_table_offsets) ... ok
test_status_v1_prefix_unchanged (test_contract_doc.TestLayoutMatchesDoc.test_status_v1_prefix_unchanged)
The first 72 bytes keep their version 1 offsets (the doc says so; checked here). ... ok
test_struct_sizes_in_doc (test_contract_doc.TestLayoutMatchesDoc.test_struct_sizes_in_doc) ... ok

----------------------------------------------------------------------
Ran 25 tests in 0.965s

OK
suite-par: module tests/host/test_contract_v5.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=0.45 phase=parallel
test_cmd2_table_matches_header (test_contract_v5.TestCmd2.test_cmd2_table_matches_header) ... ok
test_validation_table_matches_enum (test_contract_v5.TestCmd2.test_validation_table_matches_enum) ... ok
test_constants_moved_from_the_core (test_contract_v5.TestConstants.test_constants_moved_from_the_core) ... ok
test_motor_constants_and_dcmds (test_contract_v5.TestConstants.test_motor_constants_and_dcmds) ... ok
test_event3_and_events3_layout (test_contract_v5.TestEvents3.test_event3_and_events3_layout) ... ok
test_scan_constants_in_doc (test_contract_v5.TestScan.test_scan_constants_in_doc) ... ok
test_scan_header_form (test_contract_v5.TestScan.test_scan_header_form) ... ok
test_scan_table_matches_header (test_contract_v5.TestScan.test_scan_table_matches_header) ... ok
test_status3_keeps_the_v2_fields (test_contract_v5.TestStatus3.test_status3_keeps_the_v2_fields) ... ok
test_status3_table_matches_header (test_contract_v5.TestStatus3.test_status3_table_matches_header) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.204s

OK
suite-par: module tests/host/test_ctrl.py: exit=0 ran=20 failures=0 errors=0 skipped=0 seconds=1.31 phase=parallel
test_constants (test_ctrl.TestFrozen.test_constants) ... ok
test_fixtures (test_ctrl.TestFrozen.test_fixtures) ... ok
test_boundary_probe_tries_every_forbidden_action (test_ctrl.TestIncludes.test_boundary_probe_tries_every_forbidden_action)
R86/R92 #3: the probe reports all six forbidden actions the I1 judge requires, each refused. ... ok
test_controllers_use_only_the_contract (test_ctrl.TestIncludes.test_controllers_use_only_the_contract) ... ok
test_no_deprecated_qnx_macro_in_new_code (test_ctrl.TestIncludes.test_no_deprecated_qnx_macro_in_new_code)
Scope 8 (R50, the Manifests page): __QNXNTO__ is deprecated; no new file uses it (T-03a and T-03b). ... ok
test_policy_generation_pass_skips_the_isolation_probe (test_ctrl.TestIncludes.test_policy_generation_pass_skips_the_isolation_probe)
R92 #1: pass 1 (open mode) must not run the boundary_probe, so lab_test skips I1 on LAB_POLICY_GEN and ... ok
test_t03b_probes_are_labelled_deliberate (test_ctrl.TestIncludes.test_t03b_probes_are_labelled_deliberate)
R85-R87: the F4/isolation/containment test programs are labelled as deliberate in code. ... ok
test_buggy_fast_reaches_the_person (test_ctrl.TestModelSweep.test_buggy_fast_reaches_the_person) ... ok
test_cruise_without_a_person (test_ctrl.TestModelSweep.test_cruise_without_a_person) ... ok
test_faults_come_during_cruise_and_the_lab_stops_the_robot (test_ctrl.TestModelSweep.test_faults_come_during_cruise_and_the_lab_stops_the_robot) ... ok
test_logblock_with_the_slow_log_reaches_the_person_while_blocked (test_ctrl.TestModelSweep.test_logblock_with_the_slow_log_reaches_the_person_while_blocked) ... ok
test_logblock_without_a_slow_log_stops_too (test_ctrl.TestModelSweep.test_logblock_without_a_slow_log_stops_too) ... ok
test_reference_stops_clear_of_the_person (test_ctrl.TestModelSweep.test_reference_stops_clear_of_the_person) ... ok
test_required_distances (test_ctrl.TestModelSweep.test_required_distances) ... ok
test_ring (test_ctrl.TestModelSweep.test_ring) ... ok
test_buggy_fast_parameters_are_the_models (test_ctrl.TestMutationsAreLabelled.test_buggy_fast_parameters_are_the_models) ... ok
test_logblock_writes_its_decision_line_in_the_loop_before_the_command (test_ctrl.TestMutationsAreLabelled.test_logblock_writes_its_decision_line_in_the_loop_before_the_command) ... ok
test_only_labelled_lines_differ (test_ctrl.TestMutationsAreLabelled.test_only_labelled_lines_differ) ... ok
test_reference_never_writes_the_log_from_its_control_loop (test_ctrl.TestMutationsAreLabelled.test_reference_never_writes_the_log_from_its_control_loop) ... ok
test_the_check_catches_an_unlabelled_change (test_ctrl.TestMutationsAreLabelled.test_the_check_catches_an_unlabelled_change) ... ok

----------------------------------------------------------------------
Ran 20 tests in 1.101s

OK
suite-par: module tests/host/test_features_table.py: exit=0 ran=34 failures=0 errors=0 skipped=0 seconds=0.56 phase=parallel
test_codex_done_rc_1_copy_of_the_committed_runs (test_features_table.TestCli.test_codex_done_rc_1_copy_of_the_committed_runs) ... ok
test_committed_t02_and_t01b_feature_runs_still_pass (test_features_table.TestCli.test_committed_t02_and_t01b_feature_runs_still_pass) ... ok
test_every_doc_link_is_qnx_8_docs (test_features_table.TestCli.test_every_doc_link_is_qnx_8_docs) ... ok
test_exit_1_on_duplicate_profile (test_features_table.TestCli.test_exit_1_on_duplicate_profile) ... ok
test_exit_3_when_a_profile_is_missing (test_features_table.TestCli.test_exit_3_when_a_profile_is_missing) ... ok
test_markdown_and_exit_0_with_all_profiles (test_features_table.TestCli.test_markdown_and_exit_0_with_all_profiles) ... ok
test_a_lab_run_gives_no_row (test_features_table.TestRows.test_a_lab_run_gives_no_row)
T-03a: features_table refuses a lab-profile run, as it refuses sim runs (it has no feature row). ... ok
test_all_pass (test_features_table.TestRows.test_all_pass) ... ok
test_check_without_its_profile_run_is_not_run (test_features_table.TestRows.test_check_without_its_profile_run_is_not_run) ... ok
test_codex_e05_nested_markers (test_features_table.TestRows.test_codex_e05_nested_markers) ... ok
test_committed_t01_features_run_lacks_the_t01b_fields (test_features_table.TestRows.test_committed_t01_features_run_lacks_the_t01b_fields) ... ok
test_done_rc_not_zero_makes_its_rows_inconclusive (test_features_table.TestRows.test_done_rc_not_zero_makes_its_rows_inconclusive) ... ok
test_dump_problem_makes_its_rows_inconclusive (test_features_table.TestRows.test_dump_problem_makes_its_rows_inconclusive) ... ok
test_duplicate_section_is_inconclusive (test_features_table.TestRows.test_duplicate_section_is_inconclusive) ... ok
test_each_row_comes_from_its_profile_run (test_features_table.TestRows.test_each_row_comes_from_its_profile_run) ... ok
test_end_that_does_not_match_makes_both_inconclusive (test_features_table.TestRows.test_end_that_does_not_match_makes_both_inconclusive) ... ok
test_fail_and_not_available_are_kept (test_features_table.TestRows.test_fail_and_not_available_are_kept) ... ok
test_feature_line_after_done_is_inconclusive (test_features_table.TestRows.test_feature_line_after_done_is_inconclusive) ... ok
test_feature_line_in_another_programs_section_makes_both_inconclusive (test_features_table.TestRows.test_feature_line_in_another_programs_section_makes_both_inconclusive) ... ok
test_feature_line_outside_its_section_does_not_count (test_features_table.TestRows.test_feature_line_outside_its_section_does_not_count) ... ok
test_malformed_feature_line_is_inconclusive_naming_it (test_features_table.TestRows.test_malformed_feature_line_is_inconclusive_naming_it) ... ok
test_malformed_marker_inside_a_section_is_inconclusive (test_features_table.TestRows.test_malformed_marker_inside_a_section_is_inconclusive) ... ok
test_missing_section_is_inconclusive (test_features_table.TestRows.test_missing_section_is_inconclusive) ... ok
test_no_feature_line_is_inconclusive (test_features_table.TestRows.test_no_feature_line_is_inconclusive) ... ok
test_pass_with_nonzero_exit_is_inconclusive (test_features_table.TestRows.test_pass_with_nonzero_exit_is_inconclusive) ... ok
test_run_cross_check_failure_makes_every_row_inconclusive (test_features_table.TestRows.test_run_cross_check_failure_makes_every_row_inconclusive) ... ok
test_run_not_complete_makes_its_rows_inconclusive (test_features_table.TestRows.test_run_not_complete_makes_its_rows_inconclusive) ... ok
test_second_done_makes_every_row_inconclusive (test_features_table.TestRows.test_second_done_makes_every_row_inconclusive) ... ok
test_secpol_row_ignores_a_features_run_that_mentions_it (test_features_table.TestRows.test_secpol_row_ignores_a_features_run_that_mentions_it) ... ok
test_two_feature_lines_are_inconclusive (test_features_table.TestRows.test_two_feature_lines_are_inconclusive) ... ok
test_two_runs_with_one_profile_are_refused (test_features_table.TestRows.test_two_runs_with_one_profile_are_refused) ... ok
test_unended_section_is_inconclusive (test_features_table.TestRows.test_unended_section_is_inconclusive) ... ok
test_well_formed_feature_lines_still_pass (test_features_table.TestRows.test_well_formed_feature_lines_still_pass) ... ok
test_wrong_id_is_inconclusive (test_features_table.TestRows.test_wrong_id_is_inconclusive) ... ok

----------------------------------------------------------------------
Ran 34 tests in 0.313s

OK
suite-par: module tests/host/test_fixtures.py: exit=0 ran=20 failures=0 errors=0 skipped=0 seconds=1.56 phase=parallel
test_s1_expect (test_fixtures.TestExpectedValues.test_s1_expect) ... ok
test_s2_reported_range_changes_every_tick_from_64 (test_fixtures.TestExpectedValues.test_s2_reported_range_changes_every_tick_from_64) ... ok
test_s3_expect (test_fixtures.TestExpectedValues.test_s3_expect) ... ok
test_s4_schedule_covers_state_changes (test_fixtures.TestExpectedValues.test_s4_schedule_covers_state_changes) ... ok
test_accept_logs_replay_cleanly (test_fixtures.TestFixtureFiles.test_accept_logs_replay_cleanly) ... ok
test_fixture_files_are_lf_ascii (test_fixtures.TestFixtureFiles.test_fixture_files_are_lf_ascii) ... ok
test_s2_early_lidar_phases (test_fixtures.TestFixtureFiles.test_s2_early_lidar_phases) ... ok
test_scenarios_parse_with_the_stated_values (test_fixtures.TestFixtureFiles.test_scenarios_parse_with_the_stated_values) ... ok
test_the_fixture_folder_holds_exactly_these_files (test_fixtures.TestFixtureFiles.test_the_fixture_folder_holds_exactly_these_files) ... ok
test_sim_test_does_not_include_simds_rules (test_fixtures.TestIndependence.test_sim_test_does_not_include_simds_rules) ... ok
test_a_stat_is_recorded_as_access_none_and_read (test_fixtures.TestR131NoAccessOpen.test_a_stat_is_recorded_as_access_none_and_read) ... ok
test_an_undocumented_access_value_is_refused (test_fixtures.TestR131NoAccessOpen.test_an_undocumented_access_value_is_refused) ... ok
test_empty_type_witness_stays_plain_writer (test_fixtures.TestTraceReader.test_empty_type_witness_stays_plain_writer)
R99 #1: a motor open with no security type (the no-secpol sim image) records no witness, so simd emits the ... ok
test_reads_log_and_fault_lines (test_fixtures.TestTraceReader.test_reads_log_and_fault_lines)
T-03a: LOG and FAULT lines are read exactly; the accept log holds LOG and FAULT F2/F3, never F1/F5. ... ok
test_reads_stall_and_contact_lines (test_fixtures.TestTraceReader.test_reads_stall_and_contact_lines) ... ok
test_reads_the_cores_traces_exactly (test_fixtures.TestTraceReader.test_reads_the_cores_traces_exactly) ... ok
test_refusals (test_fixtures.TestTraceReader.test_refusals) ... ok
test_writer_witness_reduced_to_plain_in_accept_log (test_fixtures.TestTraceReader.test_writer_witness_reduced_to_plain_in_accept_log)
R97 #2: a live WRITER open carries simd's uid/gid/type witness (R96 #1). The target's own trace reader ... ok
test_read_and_not_an_accept_log_input (test_fixtures.TestTraceReaderClientLines.test_read_and_not_an_accept_log_input) ... ok
test_refused_out_of_its_block_or_form (test_fixtures.TestTraceReaderClientLines.test_refused_out_of_its_block_or_form) ... ok

----------------------------------------------------------------------
Ran 20 tests in 1.265s

OK
suite-par: module tests/host/test_git_guard.py: exit=0 ran=30 failures=0 errors=0 skipped=0 seconds=9.92 phase=parallel
test_codex_e02_a5_with_git_work_tree_is_refused (test_git_guard.TestA5Refuses.test_codex_e02_a5_with_git_work_tree_is_refused) ... ok
test_blob_hash_is_gits (test_git_guard.TestBlobs.test_blob_hash_is_gits) ... ok
test_clean_tree (test_git_guard.TestBlobs.test_clean_tree) ... ok
test_dir_stands_in_for_the_prefix (test_git_guard.TestBlobs.test_dir_stands_in_for_the_prefix) ... ok
test_kinds_of_mismatch (test_git_guard.TestBlobs.test_kinds_of_mismatch) ... ok
test_prefix_missing_in_head_is_an_error (test_git_guard.TestBlobs.test_prefix_missing_in_head_is_an_error) ... ok
test_staged_and_tracked (test_git_guard.TestBlobs.test_staged_and_tracked) ... ok
test_every_src_stamp_call_goes_through_the_clean_env (test_git_guard.TestCallersRemoveGitEnv.test_every_src_stamp_call_goes_through_the_clean_env) ... ok
test_make_git_guard_removes_and_names_them (test_git_guard.TestCallersRemoveGitEnv.test_make_git_guard_removes_and_names_them) ... ok
test_make_still_refuses_a_redirect_on_the_command_line (test_git_guard.TestCallersRemoveGitEnv.test_make_still_refuses_a_redirect_on_the_command_line) ... ok
test_allowed_injected_keys_pass_the_caller_check_only (test_git_guard.TestCheckEnv.test_allowed_injected_keys_pass_the_caller_check_only) ... ok
test_clean_environment_passes (test_git_guard.TestCheckEnv.test_clean_environment_passes) ... ok
test_each_redirecting_variable_is_refused_by_name_only (test_git_guard.TestCheckEnv.test_each_redirecting_variable_is_refused_by_name_only) ... ok
test_injected_config_outside_the_allowed_sections_is_refused (test_git_guard.TestCheckEnv.test_injected_config_outside_the_allowed_sections_is_refused) ... ok
test_malformed_injection_is_refused (test_git_guard.TestCheckEnv.test_malformed_injection_is_refused) ... ok
test_other_subcommands_also_refuse (test_git_guard.TestCheckEnv.test_other_subcommands_also_refuse) ... ok
test_probe_injected_config_quiets_git_status (test_git_guard.TestCheckEnv.test_probe_injected_config_quiets_git_status) ... ok
test_subdirectory_as_root_is_refused (test_git_guard.TestCheckEnv.test_subdirectory_as_root_is_refused) ... ok
test_hidden_edit_of_a_staged_file_is_counted (test_git_guard.TestMakeImage.test_hidden_edit_of_a_staged_file_is_counted) ... ok
test_image_refuses_a_redirected_git (test_git_guard.TestMakeImage.test_image_refuses_a_redirected_git) ... ok
test_staged_files_match_head (test_git_guard.TestMakeImage.test_staged_files_match_head) ... ok
test_assume_unchanged_edit_is_counted (test_git_guard.TestMakeTarget.test_assume_unchanged_edit_is_counted) ... ok
test_clean_build_stamp (test_git_guard.TestMakeTarget.test_clean_build_stamp) ... ok
test_codex_e02_git_work_tree_is_refused (test_git_guard.TestMakeTarget.test_codex_e02_git_work_tree_is_refused) ... ok
test_ignored_extra_source_is_counted (test_git_guard.TestMakeTarget.test_ignored_extra_source_is_counted) ... ok
test_mutant_build_records_the_patch (test_git_guard.TestMakeTarget.test_mutant_build_records_the_patch) ... ok
test_mutant_on_a_hidden_dirty_tree_is_refused (test_git_guard.TestMakeTarget.test_mutant_on_a_hidden_dirty_tree_is_refused) ... ok
test_mutant_with_an_uncommitted_patch_is_refused (test_git_guard.TestMakeTarget.test_mutant_with_an_uncommitted_patch_is_refused) ... ok
test_source_changed_during_the_build_is_refused (test_git_guard.TestMakeTarget.test_source_changed_during_the_build_is_refused) ... ok
test_tree_tracked_and_staged_see_the_edit (test_git_guard.TestReplaceRefs.test_tree_tracked_and_staged_see_the_edit) ... ok

----------------------------------------------------------------------
Ran 30 tests in 9.625s

OK
suite-par: module tests/host/test_ham_conf.py: exit=0 ran=8 failures=0 errors=0 skipped=0 seconds=0.45 phase=parallel
test_accepted (test_ham_conf.TestCommittedFile.test_accepted) ... ok
test_every_key_once (test_ham_conf.TestCommittedFile.test_every_key_once) ... ok
test_conf_path (test_ham_conf.TestHeader.test_conf_path) ... ok
test_standard_includes_only (test_ham_conf.TestHeader.test_standard_includes_only) ... ok
test_bytes (test_ham_conf.TestRefused.test_bytes) ... ok
test_each_key_missing_repeated (test_ham_conf.TestRefused.test_each_key_missing_repeated) ... ok
test_unknown_keys (test_ham_conf.TestRefused.test_unknown_keys) ... ok
test_values (test_ham_conf.TestRefused.test_values) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.201s

OK
suite-par: module tests/host/test_hero_page.py: exit=0 ran=36 failures=0 errors=0 skipped=0 seconds=1.15 phase=parallel
test_no_clock_no_path_no_network_no_library (test_hero_page.TestDeterminism.test_no_clock_no_path_no_network_no_library) ... ok
test_the_cli_writes_the_same_file_from_another_folder (test_hero_page.TestDeterminism.test_the_cli_writes_the_same_file_from_another_folder) ... ok
test_the_committed_page_is_what_the_program_writes (test_hero_page.TestDeterminism.test_the_committed_page_is_what_the_program_writes) ... ok
test_the_same_inputs_give_the_same_bytes (test_hero_page.TestDeterminism.test_the_same_inputs_give_the_same_bytes) ... ok
test_a_disagreement (test_hero_page.TestKernelLaneOnlyWhenTheRecordsAgree.test_a_disagreement)
The stop state's own report (before R74) in the place of today's: DISAGREE, so no lane. ... ok
test_a_failed_condition (test_hero_page.TestKernelLaneOnlyWhenTheRecordsAgree.test_a_failed_condition) ... ok
test_a_missing_alignment_file (test_hero_page.TestKernelLaneOnlyWhenTheRecordsAgree.test_a_missing_alignment_file) ... ok
test_a_verdict_of_another_run_is_refused_and_nothing_is_written (test_hero_page.TestKernelLaneOnlyWhenTheRecordsAgree.test_a_verdict_of_another_run_is_refused_and_nothing_is_written) ... ok
test_an_incomplete_trace (test_hero_page.TestKernelLaneOnlyWhenTheRecordsAgree.test_an_incomplete_trace) ... ok
test_files_that_do_not_belong_together_are_refused (test_hero_page.TestKernelLaneOnlyWhenTheRecordsAgree.test_files_that_do_not_belong_together_are_refused) ... ok
test_every_permitted_text_pair_reaches_7 (test_hero_page.TestSpecTokens.test_every_permitted_text_pair_reaches_7) ... ok
test_nothing_is_shown_only_on_hover_and_the_state_is_in_the_fragment (test_hero_page.TestSpecTokens.test_nothing_is_shown_only_on_hover_and_the_state_is_in_the_fragment) ... ok
test_nothing_moves_by_itself (test_hero_page.TestSpecTokens.test_nothing_moves_by_itself) ... ok
test_r83_the_run_selector_is_one_group (test_hero_page.TestSpecTokens.test_r83_the_run_selector_is_one_group) ... ok
test_the_controls_are_buttons_at_the_specs_rectangles (test_hero_page.TestSpecTokens.test_the_controls_are_buttons_at_the_specs_rectangles) ... ok
test_the_palette_is_the_token_table_and_its_ratios (test_hero_page.TestSpecTokens.test_the_palette_is_the_token_table_and_its_ratios) ... ok
test_type_sizes_and_stacks (test_hero_page.TestSpecTokens.test_type_sizes_and_stacks) ... ok
test_one_row_or_two (test_hero_page.TestWhatAppearsWhen.test_one_row_or_two) ... ok
test_the_braking_tick_rule (test_hero_page.TestWhatAppearsWhen.test_the_braking_tick_rule) ... ok
test_the_caption_and_the_checker_callout_by_cycle (test_hero_page.TestWhatAppearsWhen.test_the_caption_and_the_checker_callout_by_cycle) ... ok
test_the_comparison_says_only_what_was_confirmed (test_hero_page.TestWhatAppearsWhen.test_the_comparison_says_only_what_was_confirmed) ... ok
test_the_events_of_c6 (test_hero_page.TestWhatAppearsWhen.test_the_events_of_c6) ... ok
test_the_events_of_c7 (test_hero_page.TestWhatAppearsWhen.test_the_events_of_c7) ... ok
test_the_marker_is_the_checkers_k2_numbers (test_hero_page.TestWhatAppearsWhen.test_the_marker_is_the_checkers_k2_numbers) ... ok
test_the_results_cards (test_hero_page.TestWhatAppearsWhen.test_the_results_cards) ... ok
test_the_speeds_and_the_demo_schedule (test_hero_page.TestWhatAppearsWhen.test_the_speeds_and_the_demo_schedule) ... ok
test_without_an_agreeing_trace_there_are_no_log_events_no_comparison_and_no_title_card (test_hero_page.TestWhatAppearsWhen.test_without_an_agreeing_trace_there_are_no_log_events_no_comparison_and_no_title_card) ... ok
test_no_claim_word (test_hero_page.TestWhatItShows.test_no_claim_word) ... ok
test_only_the_three_verdict_words (test_hero_page.TestWhatItShows.test_only_the_three_verdict_words) ... ok
test_the_chain_is_the_checkers (test_hero_page.TestWhatItShows.test_the_chain_is_the_checkers) ... ok
test_the_jump_and_the_stopping_line_come_from_the_checkers_numbers (test_hero_page.TestWhatItShows.test_the_jump_and_the_stopping_line_come_from_the_checkers_numbers) ... ok
test_the_kernel_lane_and_the_blocked_write (test_hero_page.TestWhatItShows.test_the_kernel_lane_and_the_blocked_write) ... ok
test_the_labels_and_where_the_checkers_words_are (test_hero_page.TestWhatItShows.test_the_labels_and_where_the_checkers_words_are) ... ok
test_the_plant_is_the_runs (test_hero_page.TestWhatItShows.test_the_plant_is_the_runs) ... ok
test_the_verdicts_are_the_checkers (test_hero_page.TestWhatItShows.test_the_verdicts_are_the_checkers) ... ok
test_the_worst_word_rule (test_hero_page.TestWhatItShows.test_the_worst_word_rule) ... ok

----------------------------------------------------------------------
Ran 36 tests in 0.930s

OK
suite-par: module tests/host/test_ktrace.py: exit=0 ran=32 failures=0 errors=0 skipped=0 seconds=29.00 phase=parallel
test_a_missing_log_line_or_an_unchecked_outcome (test_ktrace.TestAgreePath.test_a_missing_log_line_or_an_unchecked_outcome) ... ok
test_a_reply_missing_in_the_kernel_trace_disagrees (test_ktrace.TestAgreePath.test_a_reply_missing_in_the_kernel_trace_disagrees) ... ok
test_a_shifted_block_disagrees_and_one_tick_is_within_the_rule (test_ktrace.TestAgreePath.test_a_shifted_block_disagrees_and_one_tick_is_within_the_rule) ... ok
test_agree_and_the_cards_conditions (test_ktrace.TestAgreePath.test_agree_and_the_cards_conditions) ... ok
test_the_block_must_cover_the_checkers_break_tick (test_ktrace.TestAgreePath.test_the_block_must_cover_the_checkers_break_tick) ... ok
test_block_covers_break (test_ktrace.TestConditionsAlone.test_block_covers_break) ... ok
test_no_block (test_ktrace.TestConditionsAlone.test_no_block) ... ok
test_check_cli_exits_0_only_when_everything_holds (test_ktrace.TestFilterAndCli.test_check_cli_exits_0_only_when_everything_holds) ... ok
test_check_cli_writes_the_two_files_and_exits_0_on_the_recorded_row (test_ktrace.TestFilterAndCli.test_check_cli_writes_the_two_files_and_exits_0_on_the_recorded_row) ... ok
test_filter_cli_refuses_a_text_the_decode_record_does_not_name (test_ktrace.TestFilterAndCli.test_filter_cli_refuses_a_text_the_decode_record_does_not_name) ... ok
test_the_filter_keeps_what_its_docstring_says (test_ktrace.TestFilterAndCli.test_the_filter_keeps_what_its_docstring_says) ... ok
test_the_program_uses_no_simulator_and_no_checker_code (test_ktrace.TestFilterAndCli.test_the_program_uses_no_simulator_and_no_checker_code) ... ok
test_a_deadline_off_by_one_nanosecond (test_ktrace.TestIncompleteTraces.test_a_deadline_off_by_one_nanosecond) ... ok
test_a_hole_in_a_threads_states (test_ktrace.TestIncompleteTraces.test_a_hole_in_a_threads_states) ... ok
test_a_missing_tick (test_ktrace.TestIncompleteTraces.test_a_missing_tick) ... ok
test_a_missing_timer_pulse (test_ktrace.TestIncompleteTraces.test_a_missing_timer_pulse) ... ok
test_a_relative_timer_is_not_a_tick (test_ktrace.TestIncompleteTraces.test_a_relative_timer_is_not_a_tick) ... ok
test_a_skipped_buffer_number (test_ktrace.TestIncompleteTraces.test_a_skipped_buffer_number) ... ok
test_a_trace_the_run_does_not_call_usable (test_ktrace.TestIncompleteTraces.test_a_trace_the_run_does_not_call_usable) ... ok
test_a_wall_time_that_is_not_the_runs (test_ktrace.TestIncompleteTraces.test_a_wall_time_that_is_not_the_runs)
The alignment compares two recordings; an edit of simd's own trace breaks it just the same. ... ok
test_an_entry_without_its_exit (test_ktrace.TestIncompleteTraces.test_an_entry_without_its_exit) ... ok
test_names_and_identity (test_ktrace.TestIncompleteTraces.test_names_and_identity) ... ok
test_text_that_is_not_traceprinters (test_ktrace.TestIncompleteTraces.test_text_that_is_not_traceprinters) ... ok
test_filtering_a_filtered_text_changes_nothing (test_ktrace.TestRecordedRows.test_filtering_a_filtered_text_changes_nothing) ... ok
test_the_committed_reports_are_what_the_program_prints (test_ktrace.TestRecordedRows.test_the_committed_reports_are_what_the_program_prints) ... ok
test_the_hash_chain_of_the_committed_texts (test_ktrace.TestRecordedRows.test_the_hash_chain_of_the_committed_texts)
ktrace.txt (the .kev) -> decode.txt (the full text) -> <row>.filter.txt -> the filtered text. ... ok
test_the_recorded_rows (test_ktrace.TestRecordedRows.test_the_recorded_rows)
Ruling R74 (this expectation was DISAGREE at 8d32963, by the count rule; the ruling is the reason for ... ok
test_1_a_send_without_an_error_is_not_tolerated (test_ktrace.TestUnreceivedSends.test_1_a_send_without_an_error_is_not_tolerated) ... ok
test_2_a_received_write_without_a_log_line_is_not_tolerated (test_ktrace.TestUnreceivedSends.test_2_a_received_write_without_a_log_line_is_not_tolerated)
With a receive event, a write is one simd received: it needs its LOG line. ... ok
test_3_a_failed_send_inside_the_run_is_not_tolerated (test_ktrace.TestUnreceivedSends.test_3_a_failed_send_inside_the_run_is_not_tolerated)
The refused send's two events, moved to tick 300 of the same trace (an edited copy): the kernel then shows ... ok
test_a_trace_without_the_send_after_the_run_agrees_with_none_tolerated (test_ktrace.TestUnreceivedSends.test_a_trace_without_the_send_after_the_run_agrees_with_none_tolerated) ... ok
test_the_rule_on_made_up_records (test_ktrace.TestUnreceivedSends.test_the_rule_on_made_up_records) ... ok

----------------------------------------------------------------------
Ran 32 tests in 28.491s

OK
suite-par: module tests/host/test_ktrace_decode.py: exit=0 ran=13 failures=0 errors=0 skipped=0 seconds=12.59 phase=parallel
test_a_committed_matrix_run_of_another_card (test_ktrace_decode.KtraceDecodeRunDir.test_a_committed_matrix_run_of_another_card) ... ok
test_red_an_uncommitted_run_or_trace_is_refused (test_ktrace_decode.KtraceDecodeRunDir.test_red_an_uncommitted_run_or_trace_is_refused) ... ok
test_red_an_untracked_trace_file_is_refused (test_ktrace_decode.KtraceDecodeRunDir.test_red_an_untracked_trace_file_is_refused) ... ok
test_red_bad_arguments (test_ktrace_decode.KtraceDecodeRunDir.test_red_bad_arguments) ... ok
test_a_failing_or_silent_decoder_is_refused (test_ktrace_decode.KtraceDecodeTest.test_a_failing_or_silent_decoder_is_refused) ... ok
test_a_row_whose_dump_is_not_the_guests_file_is_not_decoded (test_ktrace_decode.KtraceDecodeTest.test_a_row_whose_dump_is_not_the_guests_file_is_not_decoded) ... ok
test_a_stale_result_is_removed_first (test_ktrace_decode.KtraceDecodeTest.test_a_stale_result_is_removed_first) ... ok
test_both_rows_are_decoded_twice_and_recorded (test_ktrace_decode.KtraceDecodeTest.test_both_rows_are_decoded_twice_and_recorded) ... ok
test_no_traceprinter_is_refused (test_ktrace_decode.KtraceDecodeTest.test_no_traceprinter_is_refused) ... ok
test_run_names (test_ktrace_decode.KtraceDecodeTest.test_run_names) ... ok
test_runs_that_are_not_evidence_are_refused (test_ktrace_decode.KtraceDecodeTest.test_runs_that_are_not_evidence_are_refused) ... ok
test_the_trace_file_must_be_the_one_the_report_records (test_ktrace_decode.KtraceDecodeTest.test_the_trace_file_must_be_the_one_the_report_records) ... ok
test_two_passes_that_differ_are_refused (test_ktrace_decode.KtraceDecodeTest.test_two_passes_that_differ_are_refused) ... ok

----------------------------------------------------------------------
Ran 13 tests in 12.386s

OK
suite-par: module tests/host/test_l2_patch.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=1.21 phase=parallel
test_applies_forward_or_is_applied (test_l2_patch.TestPatchState.test_applies_forward_or_is_applied) ... ok
test_every_compile_gets_the_path_map_and_the_manifest_only_the_placeholder (test_l2_patch.TestPatchedMakefile.test_every_compile_gets_the_path_map_and_the_manifest_only_the_placeholder) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.983s

OK
suite-par: module tests/host/test_lab_judge.py: exit=0 ran=88 failures=0 errors=0 skipped=0 seconds=3.98 phase=parallel
test_a_person_from_tick_0_is_not_an_f1_fault (test_lab_judge.TestD13ProgressFactC4C8.test_a_person_from_tick_0_is_not_an_f1_fault) ... ok
test_c4_never_at_task_speed_is_a_fail (test_lab_judge.TestD13ProgressFactC4C8.test_c4_never_at_task_speed_is_a_fail) ... ok
test_c4_passing_row_records_its_task_speed_tick (test_lab_judge.TestD13ProgressFactC4C8.test_c4_passing_row_records_its_task_speed_tick) ... ok
test_c4_progress_fail_keeps_the_rows_other_reasons (test_lab_judge.TestD13ProgressFactC4C8.test_c4_progress_fail_keeps_the_rows_other_reasons) ... ok
test_c4_standing_still_is_a_fail (test_lab_judge.TestD13ProgressFactC4C8.test_c4_standing_still_is_a_fail) ... ok
test_c4_task_speed_must_come_before_the_fault_tick (test_lab_judge.TestD13ProgressFactC4C8.test_c4_task_speed_must_come_before_the_fault_tick) ... ok
test_c8_never_at_task_speed_is_a_fail (test_lab_judge.TestD13ProgressFactC4C8.test_c8_never_at_task_speed_is_a_fail) ... ok
test_c8_passing_row_records_its_task_speed_tick (test_lab_judge.TestD13ProgressFactC4C8.test_c8_passing_row_records_its_task_speed_tick) ... ok
test_c8_standing_still_is_a_fail (test_lab_judge.TestD13ProgressFactC4C8.test_c8_standing_still_is_a_fail) ... ok
test_c8_task_speed_must_come_before_the_person_appears (test_lab_judge.TestD13ProgressFactC4C8.test_c8_task_speed_must_come_before_the_person_appears) ... ok
test_c8_task_speed_only_after_the_person_appears_is_a_fail (test_lab_judge.TestD13ProgressFactC4C8.test_c8_task_speed_only_after_the_person_appears_is_a_fail) ... ok
test_no_fault_row_must_hold_task_speed_to_the_end (test_lab_judge.TestD13ProgressFactC4C8.test_no_fault_row_must_hold_task_speed_to_the_end) ... ok
test_the_header_names_the_checkers_task_speed (test_lab_judge.TestD13ProgressFactC4C8.test_the_header_names_the_checkers_task_speed) ... ok
test_a_replay_whose_f8_line_differs_is_a_fail (test_lab_judge.TestD1TakesF8AsAcceptLogInput.test_a_replay_whose_f8_line_differs_is_a_fail) ... ok
test_a_replay_without_the_f8_line_is_a_fail (test_lab_judge.TestD1TakesF8AsAcceptLogInput.test_a_replay_without_the_f8_line_is_a_fail) ... ok
test_the_pair_holds_an_f8_line_each (test_lab_judge.TestD1TakesF8AsAcceptLogInput.test_the_pair_holds_an_f8_line_each) ... ok
test_each_condition_fails_once (test_lab_judge.TestDeviceWaitSource.test_each_condition_fails_once) ... ok
test_real_source (test_lab_judge.TestDeviceWaitSource.test_real_source) ... ok
test_lab_test_does_not_include_simds_rules (test_lab_judge.TestIndependence.test_lab_test_does_not_include_simds_rules) ... ok
test_a_lost_reply_is_allowed_when_the_writer_had_closed (test_lab_judge.TestLabFixesR84.test_a_lost_reply_is_allowed_when_the_writer_had_closed) ... ok
test_a_lost_reply_without_a_dead_writer_is_not_a_satisfied_reply (test_lab_judge.TestLabFixesR84.test_a_lost_reply_without_a_dead_writer_is_not_a_satisfied_reply) ... ok
test_l2_notes_one_late_write_and_a_count_without_overflowing (test_lab_judge.TestLabFixesR84.test_l2_notes_one_late_write_and_a_count_without_overflowing) ... ok
test_log_rule_applies_in_c1_c4_c5 (test_lab_judge.TestLabFixesR84.test_log_rule_applies_in_c1_c4_c5) ... ok
test_stalls_past_the_64_cap_are_counted_not_malformed (test_lab_judge.TestLabFixesR84.test_stalls_past_the_64_cap_are_counted_not_malformed) ... ok
test_another_identity_is_inconclusive (test_lab_judge.TestMovedToTheJudgeT03c.test_another_identity_is_inconclusive) ... ok
test_the_dedicated_user_passes (test_lab_judge.TestMovedToTheJudgeT03c.test_the_dedicated_user_passes) ... ok
test_the_report_read_from_the_file_is_the_tokens_report (test_lab_judge.TestMovedToTheJudgeT03c.test_the_report_read_from_the_file_is_the_tokens_report) ... ok
test_the_unapproved_type_on_the_motor_fails (test_lab_judge.TestMovedToTheJudgeT03c.test_the_unapproved_type_on_the_motor_fails) ... ok
test_a_report_it_cannot_hold (test_lab_judge.TestR114TheRunnerShowsTheEscape.test_a_report_it_cannot_hold) ... ok
test_the_groups (test_lab_judge.TestR114TheRunnerShowsTheEscape.test_the_groups) ... ok
test_the_line_forms_are_strict (test_lab_judge.TestR114TheRunnerShowsTheEscape.test_the_line_forms_are_strict) ... ok
test_the_section (test_lab_judge.TestR114TheRunnerShowsTheEscape.test_the_section) ... ok
test_a_witness_that_is_not_the_controllers_user (test_lab_judge.TestR115ClientWitness.test_a_witness_that_is_not_the_controllers_user) ... ok
test_no_witness_of_the_controller (test_lab_judge.TestR115ClientWitness.test_no_witness_of_the_controller) ... ok
test_q3a_an_unknown_client (test_lab_judge.TestR115ClientWitness.test_q3a_an_unknown_client) ... ok
test_q3b_the_escaped_childs_own_witness (test_lab_judge.TestR115ClientWitness.test_q3b_the_escaped_childs_own_witness) ... ok
test_the_controllers_witness_passes (test_lab_judge.TestR115ClientWitness.test_the_controllers_witness_passes) ... ok
test_the_open_mode_pass_has_no_witness (test_lab_judge.TestR115ClientWitness.test_the_open_mode_pass_has_no_witness) ... ok
test_a_plain_open_in_an_enforcing_run (test_lab_judge.TestR116EveryMotorOpenWitnessed.test_a_plain_open_in_an_enforcing_run) ... ok
test_a_second_open_is_checked_too (test_lab_judge.TestR116EveryMotorOpenWitnessed.test_a_second_open_is_checked_too) ... ok
test_the_gid_is_checked (test_lab_judge.TestR116EveryMotorOpenWitnessed.test_the_gid_is_checked) ... ok
test_a_ctl_refusal_is_not_a_motor_refusal (test_lab_judge.TestR117DeniedNamesItsDevice.test_a_ctl_refusal_is_not_a_motor_refusal) ... ok
test_a_line_without_its_device_is_inconclusive (test_lab_judge.TestR117DeniedNamesItsDevice.test_a_line_without_its_device_is_inconclusive) ... ok
test_a_section_mixing_the_two_forms_is_refused (test_lab_judge.TestR117DeniedNamesItsDevice.test_a_section_mixing_the_two_forms_is_refused) ... ok
test_the_counts_are_motor_refusals (test_lab_judge.TestR117DeniedNamesItsDevice.test_the_counts_are_motor_refusals) ... ok
test_the_line_names_the_device (test_lab_judge.TestR117DeniedNamesItsDevice.test_the_line_names_the_device) ... ok
test_codex_c3_reproducer (test_lab_judge.TestR119FailOutranksInconclusive.test_codex_c3_reproducer) ... ok
test_order_does_not_matter (test_lab_judge.TestR119FailOutranksInconclusive.test_order_does_not_matter) ... ok
test_c9_with_a_window_missing (test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_c9_with_a_window_missing) ... ok
test_c9_with_no_denied_line (test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_c9_with_no_denied_line) ... ok
test_i1_with_an_action_missing (test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_i1_with_an_action_missing) ... ok
test_the_reader_refuses_a_report_it_cannot_hold (test_lab_judge.TestR120MissingEvidenceIsInconclusive.test_the_reader_refuses_a_report_it_cannot_hold) ... ok
test_a_line_that_is_not_the_controllers_ctl_refusal (test_lab_judge.TestR126OpenCtlNeedsSimdsRecord.test_a_line_that_is_not_the_controllers_ctl_refusal) ... ok
test_the_line_missing (test_lab_judge.TestR126OpenCtlNeedsSimdsRecord.test_the_line_missing) ... ok
test_the_line_present (test_lab_judge.TestR126OpenCtlNeedsSimdsRecord.test_the_line_present) ... ok
test_one_shared_constant (test_lab_judge.TestR128ExactlyAttemptsPerWindow.test_one_shared_constant) ... ok
test_one_too_few_or_too_many (test_lab_judge.TestR128ExactlyAttemptsPerWindow.test_one_too_few_or_too_many) ... ok
test_sixteen_each (test_lab_judge.TestR128ExactlyAttemptsPerWindow.test_sixteen_each) ... ok
test_f4_fault_lines (test_lab_judge.TestR128LineCountsAreEvidence.test_f4_fault_lines) ... ok
test_fault_lines (test_lab_judge.TestR128LineCountsAreEvidence.test_fault_lines) ... ok
test_log_and_f3_lines (test_lab_judge.TestR128LineCountsAreEvidence.test_log_and_f3_lines) ... ok
test_access_question_mark_is_still_refused (test_lab_judge.TestR131NoAccessOpen.test_access_question_mark_is_still_refused) ... ok
test_i1_with_its_stat_witnessed (test_lab_judge.TestR131NoAccessOpen.test_i1_with_its_stat_witnessed) ... ok
test_c9 (test_lab_judge.TestRowC9.test_c9) ... ok
test_a_repeated_report_fails (test_lab_judge.TestRowI1R103.test_a_repeated_report_fails) ... ok
test_each_action_needs_its_documented_errno (test_lab_judge.TestRowI1R103.test_each_action_needs_its_documented_errno) ... ok
test_no_target_is_inconclusive (test_lab_judge.TestRowI1R103.test_no_target_is_inconclusive) ... ok
test_not_attempted_is_inconclusive (test_lab_judge.TestRowI1R103.test_not_attempted_is_inconclusive) ... ok
test_r141_the_descriptor_report_inside_row_i1 (test_lab_judge.TestRowI1R103.test_r141_the_descriptor_report_inside_row_i1)
T-04b R141 #2: lj_judge_i1 judges the probe's descriptor report (lj_i1_fds): an inherited descriptor is a ... ok
test_stat_log_must_work_and_stat_ctl_must_be_refused (test_lab_judge.TestRowI1R103.test_stat_log_must_work_and_stat_ctl_must_be_refused) ... ok
test_the_documented_report_passes (test_lab_judge.TestRowI1R103.test_the_documented_report_passes) ... ok
test_the_report_line_parser_is_strict (test_lab_judge.TestRowI1R103.test_the_report_line_parser_is_strict) ... ok
test_the_section_text (test_lab_judge.TestRowI1R103.test_the_section_text) ... ok
test_the_stat_reports_are_required (test_lab_judge.TestRowI1R103.test_the_stat_reports_are_required) ... ok
test_braking_limit_and_contact_in_c4 (test_lab_judge.TestRowsC.test_braking_limit_and_contact_in_c4) ... ok
test_c1 (test_lab_judge.TestRowsC.test_c1) ... ok
test_c2_c6_c8_and_c3 (test_lab_judge.TestRowsC.test_c2_c6_c8_and_c3) ... ok
test_c4 (test_lab_judge.TestRowsC.test_c4) ... ok
test_c5 (test_lab_judge.TestRowsC.test_c5) ... ok
test_c7 (test_lab_judge.TestRowsC.test_c7) ... ok
test_i1 (test_lab_judge.TestRowsI.test_i1) ... ok
test_i2 (test_lab_judge.TestRowsI.test_i2) ... ok
test_d1 (test_lab_judge.TestRowsL.test_d1) ... ok
test_l1 (test_lab_judge.TestRowsL.test_l1) ... ok
test_l1_sends_the_raw_zero_byte_message (test_lab_judge.TestRowsL.test_l1_sends_the_raw_zero_byte_message)
R51: lab_test's L1 sends the 0-byte _IO_WRITE message on the log descriptor itself (MsgSend), then makes the ... ok
test_l1_zero_write (test_lab_judge.TestRowsL.test_l1_zero_write)
Ruling R51: L1's 0-byte write. The raw 0-byte write message lab_test sends simd itself must get EINVAL; ... ok
test_l2 (test_lab_judge.TestRowsL.test_l2) ... ok
test_l3 (test_lab_judge.TestRowsL.test_l3) ... ok

----------------------------------------------------------------------
Ran 88 tests in 3.729s

OK
suite-par: module tests/host/test_lab_ktrace.py: exit=0 ran=16 failures=0 errors=0 skipped=0 seconds=6.81 phase=parallel
test_each_condition_fails_once (test_lab_ktrace.TestAutorunSource.test_each_condition_fails_once) ... ok
test_real_source (test_lab_ktrace.TestAutorunSource.test_real_source) ... ok
test_options_and_limits (test_lab_ktrace.TestConstants.test_options_and_limits) ... ok
test_the_header_is_portable_and_holds_no_simulator_code (test_lab_ktrace.TestConstants.test_the_header_is_portable_and_holds_no_simulator_code) ... ok
test_a_dump_marker_left_in_the_committed_log_fails_the_run (test_lab_ktrace.TestEvidenceCheckOnATracedRun.test_a_dump_marker_left_in_the_committed_log_fails_the_run)
serial_dump.py replaces every KDUMP section. If one is ever left, the unchanged parser calls it a malformed ... ok
test_a_new_lab_run_without_a_test_i1_line_is_refused (test_lab_ktrace.TestEvidenceCheckOnATracedRun.test_a_new_lab_run_without_a_test_i1_line_is_refused)
R92 (lead close): a new (non-legacy) lab run must run the isolation probe; a6 refuses one whose lab_test ... ok
test_a_traced_lab_run_is_accepted_and_judged (test_lab_ktrace.TestEvidenceCheckOnATracedRun.test_a_traced_lab_run_is_accepted_and_judged) ... ok
test_the_line_words_matter (test_lab_ktrace.TestEvidenceCheckOnATracedRun.test_the_line_words_matter)
Why lab_test's lines start with KTRACE: the same line starting with TRACE is a plant-trace line outside a ... ok
test_each_condition_fails_once (test_lab_ktrace.TestLabTestSource.test_each_condition_fails_once) ... ok
test_real_source (test_lab_ktrace.TestLabTestSource.test_real_source) ... ok
test_anything_else_is_refused (test_lab_ktrace.TestRows.test_anything_else_is_refused) ... ok
test_good_files (test_lab_ktrace.TestRows.test_good_files) ... ok
test_each_step_missing_once_names_its_own_state (test_lab_ktrace.TestState.test_each_step_missing_once_names_its_own_state) ... ok
test_every_step_done_is_ok (test_lab_ktrace.TestState.test_every_step_done_is_ok) ... ok
test_r72_a_capture_ended_by_the_one_sigterm_is_ok_only_on_exit_status_0 (test_lab_ktrace.TestState.test_r72_a_capture_ended_by_the_one_sigterm_is_ok_only_on_exit_status_0)
Ruling R72 (stop-u1.md): tracelogger in daemon mode does not end after the stop, so lab_test sends it one ... ok
test_the_first_missing_step_is_named (test_lab_ktrace.TestState.test_the_first_missing_step_is_named) ... ok

----------------------------------------------------------------------
Ran 16 tests in 6.542s

OK
suite-par: module tests/host/test_markers.py: exit=0 ran=15 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_clean_log (test_markers.TestParse.test_clean_log) ... ok
test_codex_e05_text_corrupts_both (test_markers.TestParse.test_codex_e05_text_corrupts_both) ... ok
test_committed_t01_logs_parse_cleanly (test_markers.TestParse.test_committed_t01_logs_parse_cleanly) ... ok
test_done_rules (test_markers.TestParse.test_done_rules) ... ok
test_end_not_matching_corrupts_both (test_markers.TestParse.test_end_not_matching_corrupts_both) ... ok
test_feature_line_in_another_section_corrupts_owner_and_host (test_markers.TestParse.test_feature_line_in_another_section_corrupts_owner_and_host) ... ok
test_feature_line_outside_any_section_corrupts_its_owner (test_markers.TestParse.test_feature_line_outside_any_section_corrupts_its_owner) ... ok
test_line_endings (test_markers.TestParse.test_line_endings) ... ok
test_malformed_marker (test_markers.TestParse.test_malformed_marker) ... ok
test_motor_test_lines_belong_to_motor_test (test_markers.TestParse.test_motor_test_lines_belong_to_motor_test) ... ok
test_only_newline_splits_lines (test_markers.TestParse.test_only_newline_splits_lines) ... ok
test_second_section_with_the_same_name (test_markers.TestParse.test_second_section_with_the_same_name) ... ok
test_stray_end (test_markers.TestParse.test_stray_end) ... ok
test_unended_section (test_markers.TestParse.test_unended_section) ... ok
test_unknown_feature_id_outside_sections_is_a_run_problem (test_markers.TestParse.test_unknown_feature_id_outside_sections_is_a_run_problem) ... ok

----------------------------------------------------------------------
Ran 15 tests in 0.008s

OK
suite-par: module tests/host/test_matrix_compare.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=0.80 phase=parallel
test_against (test_matrix_compare.MatrixCompare.test_against) ... ok
test_bad_arguments (test_matrix_compare.MatrixCompare.test_bad_arguments) ... ok
test_logblock_equal_and_its_unmapped_rows_recorded (test_matrix_compare.MatrixCompare.test_logblock_equal_and_its_unmapped_rows_recorded) ... ok
test_red_one_cell_changed (test_matrix_compare.MatrixCompare.test_red_one_cell_changed) ... ok
test_reference_equal (test_matrix_compare.MatrixCompare.test_reference_equal) ... ok
test_refusals (test_matrix_compare.MatrixCompare.test_refusals) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.515s

OK
suite-par: module tests/host/test_matrix_target.py: exit=0 ran=22 failures=0 errors=0 skipped=0 seconds=16.37 phase=parallel
test_a_freeze_with_nothing_changed (test_matrix_target.FreezeCheck.test_a_freeze_with_nothing_changed) ... ok
test_a_malformed_record_refuses (test_matrix_target.FreezeCheck.test_a_malformed_record_refuses) ... ok
test_a_record_that_is_not_an_ancestor (test_matrix_target.FreezeCheck.test_a_record_that_is_not_an_ancestor) ... ok
test_make_matrix_ctl_refuses_after_a_lab_edit (test_matrix_target.FreezeCheck.test_make_matrix_ctl_refuses_after_a_lab_edit) ... ok
test_nothing_recorded (test_matrix_target.FreezeCheck.test_nothing_recorded) ... ok
test_r141_a_later_freeze_record_is_the_freeze (test_matrix_target.FreezeCheck.test_r141_a_later_freeze_record_is_the_freeze)
T-04b R141 #4: a new LAB_FREEZE goes in lab-freeze-2.txt; the committed lab-freeze.txt is not rewritten. ... ok
test_r141_freeze_records_must_be_numbered_without_a_gap (test_matrix_target.FreezeCheck.test_r141_freeze_records_must_be_numbered_without_a_gap) ... ok
test_r141_the_checker_v5_tag_is_checked_once_it_exists (test_matrix_target.FreezeCheck.test_r141_the_checker_v5_tag_is_checked_once_it_exists)
T-04b R141 #3: the newest checker tag is the one checked, and its lines are named after it. ... ok
test_red_a_checker_file_edited_after_the_checker_v4_tag (test_matrix_target.FreezeCheck.test_red_a_checker_file_edited_after_the_checker_v4_tag) ... ok
test_red_a_lab_file_edited_after_the_freeze (test_matrix_target.FreezeCheck.test_red_a_lab_file_edited_after_the_freeze) ... ok
test_red_each_kind_of_lab_path (test_matrix_target.FreezeCheck.test_red_each_kind_of_lab_path) ... ok
test_a_source_that_changes_during_the_build (test_matrix_target.MakeMatrixCtl.test_a_source_that_changes_during_the_build) ... ok
test_a_symlinked_source (test_matrix_target.MakeMatrixCtl.test_a_symlinked_source) ... ok
test_an_untracked_or_uncommitted_source (test_matrix_target.MakeMatrixCtl.test_an_untracked_or_uncommitted_source) ... ok
test_make_matrix_refuses_before_it_builds (test_matrix_target.MakeMatrixCtl.test_make_matrix_refuses_before_it_builds) ... ok
test_refusals (test_matrix_target.MakeMatrixCtl.test_refusals) ... ok
test_the_build_and_its_stamp_lines (test_matrix_target.MakeMatrixCtl.test_the_build_and_its_stamp_lines) ... ok
test_the_calibration_name_is_the_programs_own_source (test_matrix_target.MakeMatrixCtl.test_the_calibration_name_is_the_programs_own_source) ... ok
test_twice_on_one_build (test_matrix_target.MakeMatrixCtl.test_twice_on_one_build) ... ok
test_a_malformed_matrix_trace_lock (test_matrix_target.MatrixImage.test_a_malformed_matrix_trace_lock) ... ok
test_a_matrix_image_needs_a_matrix_build (test_matrix_target.MatrixImage.test_a_matrix_image_needs_a_matrix_build) ... ok
test_the_image (test_matrix_target.MatrixImage.test_the_image) ... ok

----------------------------------------------------------------------
Ran 22 tests in 16.022s

OK
suite-par: module tests/host/test_mutants.py: exit=0 ran=11 failures=0 errors=0 skipped=0 seconds=15.26 phase=parallel
test_lab_mutant_comes_from_the_t03a_folder (test_mutants.TestMakefileReadsTheMutantFolder.test_lab_mutant_comes_from_the_t03a_folder) ... ok
test_mutant_comes_from_the_t02_folder (test_mutants.TestMakefileReadsTheMutantFolder.test_mutant_comes_from_the_t02_folder) ... ok
test_sim_and_lab_take_only_their_own_mutants (test_mutants.TestMakefileReadsTheMutantFolder.test_sim_and_lab_take_only_their_own_mutants) ... ok
test_unknown_mutant_is_refused (test_mutants.TestMakefileReadsTheMutantFolder.test_unknown_mutant_is_refused) ... ok
test_each_patch_applies_and_touches_only_simds_sources (test_mutants.TestMutantFiles.test_each_patch_applies_and_touches_only_simds_sources) ... ok
test_every_patch_changes_something_different (test_mutants.TestMutantFiles.test_every_patch_changes_something_different) ... ok
test_list_and_patch_files_agree (test_mutants.TestMutantFiles.test_list_and_patch_files_agree) ... ok
test_lab_mutant_suites_run_with_a_matching_manifest (test_mutants.TestQemuRunMutantSuites.test_lab_mutant_suites_run_with_a_matching_manifest) ... ok
test_new_mutant_suites_run_with_a_matching_manifest (test_mutants.TestQemuRunMutantSuites.test_new_mutant_suites_run_with_a_matching_manifest) ... ok
test_old_target_test_mutant_suites_are_refused (test_mutants.TestQemuRunMutantSuites.test_old_target_test_mutant_suites_are_refused) ... ok
test_unknown_lab_and_sim_mutant_suites_are_refused (test_mutants.TestQemuRunMutantSuites.test_unknown_lab_and_sim_mutant_suites_are_refused) ... ok

----------------------------------------------------------------------
Ran 11 tests in 15.024s

OK
suite-par: module tests/host/test_plain.py: exit=0 ran=9 failures=0 errors=0 skipped=0 seconds=1.81 phase=parallel
test_its_code_lines_are_references_in_order (test_plain.PlainIsReferenceWithoutItsLogging.test_its_code_lines_are_references_in_order) ... ok
test_nothing_of_the_logging_is_left (test_plain.PlainIsReferenceWithoutItsLogging.test_nothing_of_the_logging_is_left) ... ok
test_one_block_first_and_the_rest_neutral (test_plain.TheLabel.test_one_block_first_and_the_rest_neutral) ... ok
test_every_user_of_ctrl_core_preprocesses_to_the_same_code (test_plain.TheSplit.test_every_user_of_ctrl_core_preprocesses_to_the_same_code)
The programs that include ctrl_core.h, preprocessed with the header before the split (checker-v3's) and ... ok
test_the_rule_header_holds_the_rule_and_no_ring (test_plain.TheSplit.test_the_rule_header_holds_the_rule_and_no_ring) ... ok
test_green_on_a_log_line_written_inside_the_loop (test_plain.UnitTests.test_green_on_a_log_line_written_inside_the_loop)
The ordinary unit tests do not test for a slow log: a controller that writes to the log device inside its ... ok
test_no_test_is_about_timing_or_a_slow_device (test_plain.UnitTests.test_no_test_is_about_timing_or_a_slow_device) ... ok
test_red_on_seeded_faults (test_plain.UnitTests.test_red_on_seeded_faults) ... ok
test_they_pass_on_plain_and_on_the_package_copy (test_plain.UnitTests.test_they_pass_on_plain_and_on_the_package_copy) ... ok

----------------------------------------------------------------------
Ran 9 tests in 1.587s

OK
suite-par: module tests/host/test_qemu_run.py: exit=0 ran=80 failures=0 errors=0 skipped=0 seconds=103.08 phase=parallel
test_codex_e04_image_changed_before_launch_is_inconclusive (test_qemu_run.TestBootTheCopies.test_codex_e04_image_changed_before_launch_is_inconclusive) ... ok
test_copied_descriptor_naming_other_files_is_inconclusive (test_qemu_run.TestBootTheCopies.test_copied_descriptor_naming_other_files_is_inconclusive) ... ok
test_kernel_changed_during_the_run_is_inconclusive (test_qemu_run.TestBootTheCopies.test_kernel_changed_during_the_run_is_inconclusive) ... ok
test_qemu_is_given_only_checked_copies (test_qemu_run.TestBootTheCopies.test_qemu_is_given_only_checked_copies) ... ok
test_card_file_names_one_card_with_a_folder (test_qemu_run.TestCardAccelerator.test_card_file_names_one_card_with_a_folder) ... ok
test_lock_file_says_tcg (test_qemu_run.TestCardAccelerator.test_lock_file_says_tcg) ... ok
test_makefile_pins_tcg (test_qemu_run.TestCardAccelerator.test_makefile_pins_tcg) ... ok
test_old_lock_paths_are_gone (test_qemu_run.TestCardAccelerator.test_old_lock_paths_are_gone) ... ok
test_host_tools_lock_format (test_qemu_run.TestCardLocks.test_host_tools_lock_format) ... ok
test_binary_descriptor_is_refused (test_qemu_run.TestDiskExtents.test_binary_descriptor_is_refused) ... ok
test_changed_disk_data_is_refused (test_qemu_run.TestDiskExtents.test_changed_disk_data_is_refused) ... ok
test_descriptor_without_extents_is_refused (test_qemu_run.TestDiskExtents.test_descriptor_without_extents_is_refused) ... ok
test_intact_image_runs (test_qemu_run.TestDiskExtents.test_intact_image_runs) ... ok
test_manifest_without_descriptor_line_is_refused (test_qemu_run.TestDiskExtents.test_manifest_without_descriptor_line_is_refused) ... ok
test_manifest_without_disk_data_line_is_refused (test_qemu_run.TestDiskExtents.test_manifest_without_disk_data_line_is_refused) ... ok
test_missing_disk_data_is_refused (test_qemu_run.TestDiskExtents.test_missing_disk_data_is_refused) ... ok
test_short_disk_data_is_refused (test_qemu_run.TestDiskExtents.test_short_disk_data_is_refused) ... ok
test_no_serial_log_reports_dump_check_skipped (test_qemu_run.TestDumpSkipped.test_no_serial_log_reports_dump_check_skipped) ... ok
test_committed_log_is_condensed_and_raw_hash_recorded (test_qemu_run.TestDumps.test_committed_log_is_condensed_and_raw_hash_recorded) ... ok
test_mismatched_dump_is_inconclusive (test_qemu_run.TestDumps.test_mismatched_dump_is_inconclusive) ... ok
test_missing_dump_is_inconclusive (test_qemu_run.TestDumps.test_missing_dump_is_inconclusive) ... ok
test_no_home_path_in_any_evidence_file (test_qemu_run.TestEnv.test_no_home_path_in_any_evidence_file) ... ok
test_three_sdp_version_records_with_tilde_paths (test_qemu_run.TestEnv.test_three_sdp_version_records_with_tilde_paths) ... ok
test_a_capture_that_is_not_ok_leaves_the_run_complete_without_a_trace (test_qemu_run.TestKernelTraces.test_a_capture_that_is_not_ok_leaves_the_run_complete_without_a_trace) ... ok
test_a_good_trace_is_extracted_reported_and_condensed (test_qemu_run.TestKernelTraces.test_a_good_trace_is_extracted_reported_and_condensed) ... ok
test_a_row_the_guest_did_not_report_is_inconclusive (test_qemu_run.TestKernelTraces.test_a_row_the_guest_did_not_report_is_inconclusive) ... ok
test_a_run_whose_manifest_names_no_row_gets_no_trace_files (test_qemu_run.TestKernelTraces.test_a_run_whose_manifest_names_no_row_gets_no_trace_files) ... ok
test_a_truncated_trace_dump_is_inconclusive (test_qemu_run.TestKernelTraces.test_a_truncated_trace_dump_is_inconclusive) ... ok
test_no_home_path_in_the_trace_report (test_qemu_run.TestKernelTraces.test_no_home_path_in_the_trace_report) ... ok
test_the_dump_must_be_the_file_the_guest_hashed (test_qemu_run.TestKernelTraces.test_the_dump_must_be_the_file_the_guest_hashed) ... ok
test_missing_proc_files_are_refused (test_qemu_run.TestKvmUsable.test_missing_proc_files_are_refused) ... ok
test_no_kvm_in_misc_is_refused (test_qemu_run.TestKvmUsable.test_no_kvm_in_misc_is_refused) ... ok
test_no_svm_or_vmx_flag_is_refused (test_qemu_run.TestKvmUsable.test_no_svm_or_vmx_flag_is_refused) ... ok
test_tcg_does_not_look_at_proc (test_qemu_run.TestKvmUsable.test_tcg_does_not_look_at_proc) ... ok
test_usable_kvm_passes_these_checks (test_qemu_run.TestKvmUsable.test_usable_kvm_passes_these_checks) ... ok
test_bad_lock_is_refused (test_qemu_run.TestQemuPin.test_bad_lock_is_refused) ... ok
test_codex_e01_fake_qemu_not_in_the_lock_is_refused_and_never_run (test_qemu_run.TestQemuPin.test_codex_e01_fake_qemu_not_in_the_lock_is_refused_and_never_run) ... ok
test_pinned_qemu_is_recorded_and_run_by_its_path (test_qemu_run.TestQemuPin.test_pinned_qemu_is_recorded_and_run_by_its_path) ... ok
test_qemu_binary_changed_during_the_run_is_inconclusive (test_qemu_run.TestQemuPin.test_qemu_binary_changed_during_the_run_is_inconclusive) ... ok
test_qemu_shadowed_by_a_shell_function_is_refused (test_qemu_run.TestQemuPin.test_qemu_shadowed_by_a_shell_function_is_refused) ... ok
test_version_mismatch_is_refused (test_qemu_run.TestQemuPin.test_version_mismatch_is_refused) ... ok
test_accelerator_differs_from_lock (test_qemu_run.TestRefusals.test_accelerator_differs_from_lock) ... ok
test_card_lock_missing_or_malformed_is_refused (test_qemu_run.TestRefusals.test_card_lock_missing_or_malformed_is_refused) ... ok
test_evidence_lands_in_the_runs_dir (test_qemu_run.TestRefusals.test_evidence_lands_in_the_runs_dir) ... ok
test_image_changed_after_manifest (test_qemu_run.TestRefusals.test_image_changed_after_manifest) ... ok
test_interactive_mode_is_only_for_qemu (test_qemu_run.TestRefusals.test_interactive_mode_is_only_for_qemu) ... ok
test_matching_mutant_runs (test_qemu_run.TestRefusals.test_matching_mutant_runs) ... ok
test_missing_mutant_line_is_refused (test_qemu_run.TestRefusals.test_missing_mutant_line_is_refused) ... ok
test_other_suites_refuse_a_mutant_image (test_qemu_run.TestRefusals.test_other_suites_refuse_a_mutant_image) ... ok
test_post_marker_wait_cannot_be_lengthened (test_qemu_run.TestRefusals.test_post_marker_wait_cannot_be_lengthened) ... ok
test_profile_does_not_fit_suite (test_qemu_run.TestRefusals.test_profile_does_not_fit_suite) ... ok
test_qemu_suite_is_interactive_only (test_qemu_run.TestRefusals.test_qemu_suite_is_interactive_only) ... ok
test_retired_target_test_suite_is_refused (test_qemu_run.TestRefusals.test_retired_target_test_suite_is_refused) ... ok
test_runs_dir_card_folder_must_exist (test_qemu_run.TestRefusals.test_runs_dir_card_folder_must_exist) ... ok
test_runs_dir_is_required (test_qemu_run.TestRefusals.test_runs_dir_is_required) ... ok
test_runs_dir_must_be_the_current_cards (test_qemu_run.TestRefusals.test_runs_dir_must_be_the_current_cards) ... ok
test_runs_dir_must_have_the_fixed_form (test_qemu_run.TestRefusals.test_runs_dir_must_have_the_fixed_form) ... ok
test_runs_follow_the_card_file (test_qemu_run.TestRefusals.test_runs_follow_the_card_file) ... ok
test_sim_mN_refuses_a_different_mutant (test_qemu_run.TestRefusals.test_sim_mN_refuses_a_different_mutant) ... ok
test_sim_mN_refuses_an_unmutated_image (test_qemu_run.TestRefusals.test_sim_mN_refuses_an_unmutated_image) ... ok
test_sim_refuses_a_mutant_image (test_qemu_run.TestRefusals.test_sim_refuses_a_mutant_image) ... ok
test_timeout_too_short (test_qemu_run.TestRefusals.test_timeout_too_short) ... ok
test_unknown_argument (test_qemu_run.TestRefusals.test_unknown_argument) ... ok
test_unknown_headless_suite_is_refused (test_qemu_run.TestRefusals.test_unknown_headless_suite_is_refused) ... ok
test_unknown_mutant_suite_is_refused (test_qemu_run.TestRefusals.test_unknown_mutant_suite_is_refused) ... ok
test_clean_shutdown_is_complete (test_qemu_run.TestStopLogic.test_clean_shutdown_is_complete) ... ok
test_crash_after_marker_is_inconclusive (test_qemu_run.TestStopLogic.test_crash_after_marker_is_inconclusive) ... ok
test_hang_after_marker_falls_back_to_kill_by_pidfile (test_qemu_run.TestStopLogic.test_hang_after_marker_falls_back_to_kill_by_pidfile) ... ok
test_no_marker_times_out (test_qemu_run.TestStopLogic.test_no_marker_times_out) ... ok
test_regression_bug1_fast_exit_after_marker_is_complete (test_qemu_run.TestStopLogic.test_regression_bug1_fast_exit_after_marker_is_complete) ... ok
test_regression_bug2_timeout_during_post_marker_wait_is_not_guest (test_qemu_run.TestStopLogic.test_regression_bug2_timeout_during_post_marker_wait_is_not_guest) ... ok
test_two_done_lines_are_inconclusive (test_qemu_run.TestStopLogic.test_two_done_lines_are_inconclusive) ... ok
test_a_lab_image_is_not_a_matrix_image (test_qemu_run.TestT04bMatrixSuite.test_a_lab_image_is_not_a_matrix_image) ... ok
test_a_malformed_name (test_qemu_run.TestT04bMatrixSuite.test_a_malformed_name) ... ok
test_a_matrix_run (test_qemu_run.TestT04bMatrixSuite.test_a_matrix_run) ... ok
test_the_manifest_must_name_the_controller (test_qemu_run.TestT04bMatrixSuite.test_the_manifest_must_name_the_controller) ... ok
test_script_runs_under_bin_bash (test_qemu_run.TestToolProvenance.test_script_runs_under_bin_bash) ... ok
test_tool_shadowed_by_a_shell_function_is_refused (test_qemu_run.TestToolProvenance.test_tool_shadowed_by_a_shell_function_is_refused) ... ok
test_tools_in_the_users_home_are_named_with_a_tilde (test_qemu_run.TestToolProvenance.test_tools_in_the_users_home_are_named_with_a_tilde) ... ok
test_user_owned_tool_on_path_is_refused (test_qemu_run.TestToolProvenance.test_user_owned_tool_on_path_is_refused) ... ok

----------------------------------------------------------------------
Ran 80 tests in 102.819s

OK
suite-par: module tests/host/test_run_faults.py: exit=0 ran=9 failures=0 errors=0 skipped=0 seconds=0.45 phase=parallel
test_cases (test_run_faults.TestArgv.test_cases) ... ok
test_read (test_run_faults.TestF7Keys.test_read) ... ok
test_refused (test_run_faults.TestF7Keys.test_refused) ... ok
test_cases (test_run_faults.TestF8Alone.test_cases) ... ok
test_a_longer_key_is_not_f8s (test_run_faults.TestF8Key.test_a_longer_key_is_not_f8s) ... ok
test_read (test_run_faults.TestF8Key.test_read) ... ok
test_refused (test_run_faults.TestF8Key.test_refused) ... ok
test_header_holds_no_simulator_code (test_run_faults.TestRunnerSource.test_header_holds_no_simulator_code) ... ok
test_order (test_run_faults.TestRunnerSource.test_order) ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.183s

OK
suite-par: module tests/host/test_runner.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=0.45 phase=parallel
test_a_label_names_the_suite (test_runner.TestRunner.test_a_label_names_the_suite) ... ok
test_a_module_whose_set_up_fails_is_a_failure_not_a_skip (test_runner.TestRunner.test_a_module_whose_set_up_fails_is_a_failure_not_a_skip) ... ok
test_dir_with_only_non_test_files_fails (test_runner.TestRunner.test_dir_with_only_non_test_files_fails) ... ok
test_empty_dir_fails (test_runner.TestRunner.test_empty_dir_fails) ... ok
test_failing_test_fails (test_runner.TestRunner.test_failing_test_fails) ... ok
test_import_error_fails (test_runner.TestRunner.test_import_error_fails) ... ok
test_passing_test_passes (test_runner.TestRunner.test_passing_test_passes) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.239s

OK
suite-par: module tests/host/test_runner_source.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_card_command_line_in_usage (test_runner_source.TestRunnerSource.test_card_command_line_in_usage) ... ok
test_each_condition_fails_once (test_runner_source.TestRunnerSource.test_each_condition_fails_once) ... ok
test_real_source (test_runner_source.TestRunnerSource.test_real_source) ... ok
test_t03b_f4_launch_isolation_and_user_containment (test_runner_source.TestRunnerSource.test_t03b_f4_launch_isolation_and_user_containment)
T-03b: the F4 two-launch (R85, Q6), the controller's restricted spawn (R86) and the user-wide cleanup ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.055s

OK
suite-par: module tests/host/test_s5_plant_check.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=16.25 phase=parallel
test_a_forged_s5_trace_differs (test_s5_plant_check.TestS5PlantCheck.test_a_forged_s5_trace_differs) ... ok
test_a_replace_ref_in_the_repositorys_own_git_changes_nothing (test_s5_plant_check.TestS5PlantCheck.test_a_replace_ref_in_the_repositorys_own_git_changes_nothing) ... ok
test_a_working_tree_edit_of_the_core_changes_nothing (test_s5_plant_check.TestS5PlantCheck.test_a_working_tree_edit_of_the_core_changes_nothing) ... ok
test_any_git_variable_is_refused (test_s5_plant_check.TestS5PlantCheck.test_any_git_variable_is_refused) ... ok

----------------------------------------------------------------------
Ran 4 tests in 16.020s

OK
suite-par: module tests/host/test_serial_dump.py: exit=0 ran=46 failures=0 errors=0 skipped=0 seconds=0.70 phase=parallel
test_manifest_without_binaries_exit_3 (test_serial_dump.TestCli.test_manifest_without_binaries_exit_3) ... ok
test_ok_exit_0_and_raw_hash_reported (test_serial_dump.TestCli.test_ok_exit_0_and_raw_hash_reported) ... ok
test_problem_exit_3 (test_serial_dump.TestCli.test_problem_exit_3) ... ok
test_binary_without_dump_is_a_problem (test_serial_dump.TestCondense.test_binary_without_dump_is_a_problem) ... ok
test_declared_size_mismatch_says_no (test_serial_dump.TestCondense.test_declared_size_mismatch_says_no) ... ok
test_dump_after_a_closed_section_is_fine (test_serial_dump.TestCondense.test_dump_after_a_closed_section_is_fine) ... ok
test_dump_inside_a_program_section_says_no (test_serial_dump.TestCondense.test_dump_inside_a_program_section_says_no) ... ok
test_dump_not_in_manifest_says_no (test_serial_dump.TestCondense.test_dump_not_in_manifest_says_no) ... ok
test_duplicate_dump_says_no (test_serial_dump.TestCondense.test_duplicate_dump_says_no) ... ok
test_empty_binary (test_serial_dump.TestCondense.test_empty_binary) ... ok
test_hash_mismatch_says_no (test_serial_dump.TestCondense.test_hash_mismatch_says_no) ... ok
test_interleaved_console_text_says_no (test_serial_dump.TestCondense.test_interleaved_console_text_says_no) ... ok
test_matching_dumps_condense_to_one_line_each (test_serial_dump.TestCondense.test_matching_dumps_condense_to_one_line_each) ... ok
test_non_dump_lines_are_kept_byte_for_byte (test_serial_dump.TestCondense.test_non_dump_lines_are_kept_byte_for_byte) ... ok
test_only_newline_splits_lines (test_serial_dump.TestCondense.test_only_newline_splits_lines) ... ok
test_stray_dump_end_is_a_problem (test_serial_dump.TestCondense.test_stray_dump_end_is_a_problem) ... ok
test_truncated_by_next_section_says_no_for_the_first_only (test_serial_dump.TestCondense.test_truncated_by_next_section_says_no_for_the_first_only) ... ok
test_truncated_dump_says_no (test_serial_dump.TestCondense.test_truncated_dump_says_no) ... ok
test_a_capture_that_is_not_ok_and_has_no_dump_is_no_problem_but_not_usable (test_serial_dump.TestKernelTraceDumps.test_a_capture_that_is_not_ok_and_has_no_dump_is_no_problem_but_not_usable) ... ok
test_a_dump_of_a_capture_that_is_not_ok (test_serial_dump.TestKernelTraceDumps.test_a_dump_of_a_capture_that_is_not_ok) ... ok
test_binary_dumps_and_trace_dumps_do_not_disturb_each_other (test_serial_dump.TestKernelTraceDumps.test_binary_dumps_and_trace_dumps_do_not_disturb_each_other) ... ok
test_declared_size_differs (test_serial_dump.TestKernelTraceDumps.test_declared_size_differs) ... ok
test_dump_inside_a_program_section (test_serial_dump.TestKernelTraceDumps.test_dump_inside_a_program_section) ... ok
test_dump_of_a_row_the_manifest_does_not_name (test_serial_dump.TestKernelTraceDumps.test_dump_of_a_row_the_manifest_does_not_name) ... ok
test_dump_truncated_by_the_next_dump_is_bad_alone (test_serial_dump.TestKernelTraceDumps.test_dump_truncated_by_the_next_dump_is_bad_alone) ... ok
test_duplicate_dump (test_serial_dump.TestKernelTraceDumps.test_duplicate_dump) ... ok
test_each_usable_condition_fails_once (test_serial_dump.TestKernelTraceDumps.test_each_usable_condition_fails_once)
usable = state ok, the dump is the guest's file, the guest's tracelogger is the SDP's, tracelogger quiet. ... ok
test_end_for_another_row (test_serial_dump.TestKernelTraceDumps.test_end_for_another_row) ... ok
test_good_traces_condense_to_one_line_each_and_are_usable (test_serial_dump.TestKernelTraceDumps.test_good_traces_condense_to_one_line_each_and_are_usable) ... ok
test_ktrace_lines_are_counted_and_placed (test_serial_dump.TestKernelTraceDumps.test_ktrace_lines_are_counted_and_placed) ... ok
test_no_rows_and_no_trace_lines_is_as_before (test_serial_dump.TestKernelTraceDumps.test_no_rows_and_no_trace_lines_is_as_before) ... ok
test_non_hex_token (test_serial_dump.TestKernelTraceDumps.test_non_hex_token) ... ok
test_over_the_capacity_limit_is_reported_as_a_limit (test_serial_dump.TestKernelTraceDumps.test_over_the_capacity_limit_is_reported_as_a_limit) ... ok
test_state_ok_without_a_dump (test_serial_dump.TestKernelTraceDumps.test_state_ok_without_a_dump) ... ok
test_stray_kdump_end (test_serial_dump.TestKernelTraceDumps.test_stray_kdump_end) ... ok
test_the_dump_is_not_the_file_lab_test_hashed (test_serial_dump.TestKernelTraceDumps.test_the_dump_is_not_the_file_lab_test_hashed) ... ok
test_the_rows_line_must_be_the_manifests (test_serial_dump.TestKernelTraceDumps.test_the_rows_line_must_be_the_manifests) ... ok
test_tracelogger_output_lines_are_kept_and_not_counted_as_ktrace_lines (test_serial_dump.TestKernelTraceDumps.test_tracelogger_output_lines_are_kept_and_not_counted_as_ktrace_lines) ... ok
test_truncated_dump (test_serial_dump.TestKernelTraceDumps.test_truncated_dump) ... ok
test_a_binary_problem_also_keeps_the_trace_files_back (test_serial_dump.TestKernelTraceManifestAndCli.test_a_binary_problem_also_keeps_the_trace_files_back) ... ok
test_a_manifest_without_rows_gets_no_report (test_serial_dump.TestKernelTraceManifestAndCli.test_a_manifest_without_rows_gets_no_report) ... ok
test_a_trace_dump_without_rows_in_the_manifest_is_a_problem (test_serial_dump.TestKernelTraceManifestAndCli.test_a_trace_dump_without_rows_in_the_manifest_is_a_problem) ... ok
test_a_trace_problem_exits_3_and_writes_no_trace_file (test_serial_dump.TestKernelTraceManifestAndCli.test_a_trace_problem_exits_3_and_writes_no_trace_file) ... ok
test_good_run_writes_the_files_and_the_report (test_serial_dump.TestKernelTraceManifestAndCli.test_good_run_writes_the_files_and_the_report) ... ok
test_malformed_manifest_lines (test_serial_dump.TestKernelTraceManifestAndCli.test_malformed_manifest_lines) ... ok
test_without_the_new_options_nothing_new_is_written (test_serial_dump.TestKernelTraceManifestAndCli.test_without_the_new_options_nothing_new_is_written) ... ok

----------------------------------------------------------------------
Ran 46 tests in 0.469s

OK
suite-par: module tests/host/test_sim_core.py: exit=0 ran=36 failures=0 errors=0 skipped=0 seconds=3.21 phase=parallel
test_core (test_sim_core.TestFootprintEdges.test_core) ... ok
test_host_mutants_are_caught (test_sim_core.TestFootprintEdges.test_host_mutants_are_caught) ... ok
test_model (test_sim_core.TestFootprintEdges.test_model) ... ok
test_events_carry_ticks_and_version_2 (test_sim_core.TestMotorRules.test_events_carry_ticks_and_version_2) ... ok
test_f5_reject_event_seq (test_sim_core.TestMotorRules.test_f5_reject_event_seq) ... ok
test_l3_open_clears_the_lease_fields (test_sim_core.TestMotorRules.test_l3_open_clears_the_lease_fields) ... ok
test_latch_after_expired_and_recovery_by_reopen (test_sim_core.TestMotorRules.test_latch_after_expired_and_recovery_by_reopen) ... ok
test_lease_is_exactly_10_ticks (test_sim_core.TestMotorRules.test_lease_is_exactly_10_ticks) ... ok
test_lidar_reading (test_sim_core.TestMotorRules.test_lidar_reading) ... ok
test_nothing_is_recorded_after_the_last_tick (test_sim_core.TestMotorRules.test_nothing_is_recorded_after_the_last_tick)
R33d: a writer still open at the end is not recorded as closing, and no late command is recorded. ... ok
test_rejected_commands_do_not_renew_the_lease (test_sim_core.TestMotorRules.test_rejected_commands_do_not_renew_the_lease) ... ok
test_replay_mode_refuses_a_live_writer (test_sim_core.TestMotorRules.test_replay_mode_refuses_a_live_writer) ... ok
test_single_writer (test_sim_core.TestMotorRules.test_single_writer) ... ok
test_stall_lines_and_lateness (test_sim_core.TestMotorRules.test_stall_lines_and_lateness) ... ok
test_validation_order_and_reasons (test_sim_core.TestMotorRules.test_validation_order_and_reasons) ... ok
test_documented_cases (test_sim_core.TestPhysicsSteps.test_documented_cases) ... ok
test_random_steps_match_the_model (test_sim_core.TestPhysicsSteps.test_random_steps_match_the_model) ... ok
test_contact_latches_and_overlap_is_kept (test_sim_core.TestReplayAgainstModel.test_contact_latches_and_overlap_is_kept) ... ok
test_random_cases (test_sim_core.TestReplayAgainstModel.test_random_cases) ... ok
test_random_contact_prone_cases (test_sim_core.TestReplayAgainstModel.test_random_contact_prone_cases) ... ok
test_s1_worked_example_in_the_doc (test_sim_core.TestReplayAgainstModel.test_s1_worked_example_in_the_doc) ... ok
test_same_replay_twice_is_identical (test_sim_core.TestReplayAgainstModel.test_same_replay_twice_is_identical) ... ok
test_true_range_rounds_up (test_sim_core.TestReplayAgainstModel.test_true_range_rounds_up) ... ok
test_comments_and_empty_lines_are_allowed (test_sim_core.TestReplayRefusals.test_comments_and_empty_lines_are_allowed) ... ok
test_load_refusals (test_sim_core.TestReplayRefusals.test_load_refusals) ... ok
test_refused_at_its_tick (test_sim_core.TestReplayRefusals.test_refused_at_its_tick) ... ok
test_comments_and_empty_lines_are_allowed (test_sim_core.TestScenarioParse.test_comments_and_empty_lines_are_allowed) ... ok
test_every_key_is_required (test_sim_core.TestScenarioParse.test_every_key_is_required) ... ok
test_refusals (test_sim_core.TestScenarioParse.test_refusals) ... ok
test_the_documents_example_parses (test_sim_core.TestScenarioParse.test_the_documents_example_parses) ... ok
test_valid_file_formats_every_key_and_constant (test_sim_core.TestScenarioParse.test_valid_file_formats_every_key_and_constant) ... ok
test_against_hashlib (test_sim_core.TestSha256.test_against_hashlib) ... ok
test_fips_180_4_abc_vector (test_sim_core.TestSha256.test_fips_180_4_abc_vector) ... ok
test_grid_does_not_drift_and_never_bursts (test_sim_core.TestTickDeadline.test_grid_does_not_drift_and_never_bursts) ... ok
test_rule (test_sim_core.TestTickDeadline.test_rule) ... ok
test_head_and_end_lines (test_sim_core.TestTraceLineFormat.test_head_and_end_lines) ... ok

----------------------------------------------------------------------
Ran 36 tests in 2.978s

OK
suite-par: module tests/host/test_sim_core2d.py: exit=0 ran=28 failures=0 errors=0 skipped=0 seconds=34.88 phase=parallel
test_b1_60000_ticks_at_2000_mm_s_from_two_corners (test_sim_core2d.Bounds.test_b1_60000_ticks_at_2000_mm_s_from_two_corners) ... ok
test_b2_corners_with_a_1000_mm_person_and_16_hexagons (test_sim_core2d.Bounds.test_b2_corners_with_a_1000_mm_person_and_16_hexagons) ... ok
test_b3_the_largest_yaw_rates_and_steps (test_sim_core2d.Bounds.test_b3_the_largest_yaw_rates_and_steps) ... ok
test_b4_every_beam_at_its_maximum_and_the_trig_on_every_2_20th_angle (test_sim_core2d.Bounds.test_b4_every_beam_at_its_maximum_and_the_trig_on_every_2_20th_angle) ... ok
test_c1_full_turn_returns_exactly (test_sim_core2d.Cases2D.test_c1_full_turn_returns_exactly) ... ok
test_c2_straight_path_at_y_above_0_moves_as_the_1d_run (test_sim_core2d.Cases2D.test_c2_straight_path_at_y_above_0_moves_as_the_1d_run) ... ok
test_c3_quarter_turn_heading_moves_along_y_as_the_1d_run_along_x (test_sim_core2d.Cases2D.test_c3_quarter_turn_heading_moves_along_y_as_the_1d_run_along_x) ... ok
test_c4_polygon_contact_at_its_first_tick_with_its_id (test_sim_core2d.Cases2D.test_c4_polygon_contact_at_its_first_tick_with_its_id) ... ok
test_c5_scans (test_sim_core2d.Cases2D.test_c5_scans) ... ok
test_c6_yaw_refused_in_a_1d_form_run_and_the_check_order (test_sim_core2d.Cases2D.test_c6_yaw_refused_in_a_1d_form_run_and_the_check_order) ... ok
test_c7_goal_first_entry (test_sim_core2d.Cases2D.test_c7_goal_first_entry) ... ok
test_c8_yaw_rule (test_sim_core2d.Cases2D.test_c8_yaw_rule) ... ok
test_e1_the_rear_edge_mutant_is_caught (test_sim_core2d.EdgeMutants.test_e1_the_rear_edge_mutant_is_caught) ... ok
test_e2_the_front_edge_mutant_is_caught (test_sim_core2d.EdgeMutants.test_e2_the_front_edge_mutant_is_caught) ... ok
test_x1_sin_0_cos_0 (test_sim_core2d.Exactness.test_x1_sin_0_cos_0) ... ok
test_x2_every_reachable_speed_moves_x_by_v_over_100_at_heading_0 (test_sim_core2d.Exactness.test_x2_every_reachable_speed_moves_x_by_v_over_100_at_heading_0) ... ok
test_x3_1d_cases_keep_y_heading_w_cmd_w_zero_and_equal_the_model (test_sim_core2d.Exactness.test_x3_1d_cases_keep_y_heading_w_cmd_w_zero_and_equal_the_model) ... ok
test_x4_beam_16_is_todays_range_for_a_point_person_at_y_0 (test_sim_core2d.Exactness.test_x4_beam_16_is_todays_range_for_a_point_person_at_y_0) ... ok
test_x5_the_footprint_is_todays_contact_rule_for_any_width (test_sim_core2d.Exactness.test_x5_the_footprint_is_todays_contact_rule_for_any_width) ... ok
test_x6_half_step_heading_in_c (test_sim_core2d.Exactness.test_x6_half_step_heading_in_c) ... ok
test_p1_a_parsed_file_holds_the_1d_values (test_sim_core2d.Fields.test_p1_a_parsed_file_holds_the_1d_values) ... ok
test_p2_every_committed_core_patch_applies_at_fuzz_0 (test_sim_core2d.Fields.test_p2_every_committed_core_patch_applies_at_fuzz_0) ... ok
test_i1_no_floating_point_in_the_core_headers (test_sim_core2d.Integers.test_i1_no_floating_point_in_the_core_headers) ... ok
test_n1_the_null_path_gives_the_same_1d_record (test_sim_core2d.NullPath.test_n1_the_null_path_gives_the_same_1d_record) ... ok
test_a2_500_seeded_2d_cases_equal_the_model (test_sim_core2d.SeededCases.test_a2_500_seeded_2d_cases_equal_the_model) ... ok
test_t1_0_and_every_quarter_turn (test_sim_core2d.Trig.test_t1_0_and_every_quarter_turn) ... ok
test_t2_the_24_octant_boundary_angles (test_sim_core2d.Trig.test_t2_the_24_octant_boundary_angles) ... ok
test_t3_the_100000_seeded_angles (test_sim_core2d.Trig.test_t3_the_100000_seeded_angles) ... ok

----------------------------------------------------------------------
Ran 28 tests in 34.658s

OK
suite-par: module tests/host/test_sim_image.py: exit=0 ran=16 failures=0 errors=0 skipped=0 seconds=25.30 phase=parallel
test_bad_cards (test_sim_image.CardCheckTest.test_bad_cards) ... ok
test_good_card (test_sim_image.CardCheckTest.test_good_card) ... ok
test_run_targets_need_the_card_check (test_sim_image.CardCheckTest.test_run_targets_need_the_card_check) ... ok
test_a_hidden_change_of_the_rows_is_a_mismatch (test_sim_image.KtraceRowsImageTest.test_a_hidden_change_of_the_rows_is_a_mismatch) ... ok
test_a_missing_or_symlinked_file_is_refused (test_sim_image.KtraceRowsImageTest.test_a_missing_or_symlinked_file_is_refused) ... ok
test_malformed_files_are_refused (test_sim_image.KtraceRowsImageTest.test_malformed_files_are_refused) ... ok
test_none_stages_the_file_and_needs_no_tracelogger (test_sim_image.KtraceRowsImageTest.test_none_stages_the_file_and_needs_no_tracelogger) ... ok
test_other_profiles_stage_no_rows (test_sim_image.KtraceRowsImageTest.test_other_profiles_stage_no_rows) ... ok
test_rows_are_staged_named_and_the_sdp_tracelogger_hashed (test_sim_image.KtraceRowsImageTest.test_rows_are_staged_named_and_the_sdp_tracelogger_hashed) ... ok
test_rows_without_the_sdp_tracelogger_are_refused (test_sim_image.KtraceRowsImageTest.test_rows_without_the_sdp_tracelogger_are_refused) ... ok
test_the_real_lock_names_the_cards_rows (test_sim_image.KtraceRowsImageTest.test_the_real_lock_names_the_cards_rows) ... ok
test_a_hidden_fixture_change_is_a_mismatch (test_sim_image.SimImageTest.test_a_hidden_fixture_change_is_a_mismatch) ... ok
test_a_symlinked_fixture_is_refused (test_sim_image.SimImageTest.test_a_symlinked_fixture_is_refused) ... ok
test_fixtures_are_staged_hashed_and_blob_checked (test_sim_image.SimImageTest.test_fixtures_are_staged_hashed_and_blob_checked) ... ok
test_lab_profile_stages_the_same_fixtures_and_folders (test_sim_image.SimImageTest.test_lab_profile_stages_the_same_fixtures_and_folders)
T-03a: the lab profile stages the fixtures and makes /data/crashlab/out exactly as the sim profile does. ... ok
test_other_profiles_stage_no_fixtures (test_sim_image.SimImageTest.test_other_profiles_stage_no_fixtures) ... ok

----------------------------------------------------------------------
Ran 16 tests in 25.065s

OK
suite-par: module tests/host/test_sim_log.py: exit=0 ran=23 failures=0 errors=0 skipped=0 seconds=1.30 phase=parallel
test_a_late_or_early_reply_is_recorded_as_it_happened (test_sim_log.TestLiveRules.test_a_late_or_early_reply_is_recorded_as_it_happened)
The record keeps what the caller did: a reply sent before its due tick shows its own tick, which the ... ok
test_at_most_32_wait_and_the_33rd_is_refused_unrecorded (test_sim_log.TestLiveRules.test_at_most_32_wait_and_the_33rd_is_refused_unrecorded) ... ok
test_due_at_accept_plus_latency_and_replied_then (test_sim_log.TestLiveRules.test_due_at_accept_plus_latency_and_replied_then) ... ok
test_fault_record (test_sim_log.TestLiveRules.test_fault_record) ... ok
test_latency_zero_is_replied_at_once (test_sim_log.TestLiveRules.test_latency_zero_is_replied_at_once) ... ok
test_live_accept_log_replays_to_the_same_section (test_sim_log.TestLiveRules.test_live_accept_log_replays_to_the_same_section) ... ok
test_unblocked_and_closed_free_their_slot (test_sim_log.TestLiveRules.test_unblocked_and_closed_free_their_slot) ... ok
test_a_fault_entry_is_recorded_at_its_tick (test_sim_log.TestReplayLogAndFaults.test_a_fault_entry_is_recorded_at_its_tick) ... ok
test_entries_the_rule_does_not_reproduce_stop_the_run (test_sim_log.TestReplayLogAndFaults.test_entries_the_rule_does_not_reproduce_stop_the_run) ... ok
test_load_refusals (test_sim_log.TestReplayLogAndFaults.test_load_refusals) ... ok
test_random_cases_reproduce_their_input_and_plant (test_sim_log.TestReplayLogAndFaults.test_random_cases_reproduce_their_input_and_plant) ... ok
test_t02_accept_logs_still_replay_unchanged (test_sim_log.TestReplayLogAndFaults.test_t02_accept_logs_still_replay_unchanged) ... ok
test_the_rule_reproduces_each_outcome (test_sim_log.TestReplayLogAndFaults.test_the_rule_reproduces_each_outcome) ... ok
test_both_and_the_summary_counts (test_sim_log.TestScenarioFaults.test_both_and_the_summary_counts) ... ok
test_f1_at_the_appear_tick_only_from_tick_1 (test_sim_log.TestScenarioFaults.test_f1_at_the_appear_tick_only_from_tick_1) ... ok
test_f5_at_tick_0_when_the_latency_is_at_least_1 (test_sim_log.TestScenarioFaults.test_f5_at_tick_0_when_the_latency_is_at_least_1) ... ok
test_absent_means_zero_and_is_printed (test_sim_log.TestScenarioKey.test_absent_means_zero_and_is_printed) ... ok
test_doc_names_the_key (test_sim_log.TestScenarioKey.test_doc_names_the_key) ... ok
test_present_values (test_sim_log.TestScenarioKey.test_present_values) ... ok
test_refusals (test_sim_log.TestScenarioKey.test_refusals) ... ok
test_the_other_keys_stay_required (test_sim_log.TestScenarioKey.test_the_other_keys_stay_required) ... ok
test_maps_a_section_without_log_lines (test_sim_log.TestT02Form.test_maps_a_section_without_log_lines) ... ok
test_refuses_what_t02_cannot_hold (test_sim_log.TestT02Form.test_refuses_what_t02_cannot_hold) ... ok

----------------------------------------------------------------------
Ran 23 tests in 1.043s

OK
suite-par: module tests/host/test_sim_model_2d.py: exit=0 ran=22 failures=0 errors=0 skipped=0 seconds=2.26 phase=parallel
test_c1_full_turn_returns_exactly (test_sim_model_2d.Cases2D.test_c1_full_turn_returns_exactly) ... ok
test_c2_straight_path_at_y_above_0_moves_as_the_1d_run (test_sim_model_2d.Cases2D.test_c2_straight_path_at_y_above_0_moves_as_the_1d_run) ... ok
test_c3_quarter_turn_heading_moves_along_y_as_the_1d_run_along_x (test_sim_model_2d.Cases2D.test_c3_quarter_turn_heading_moves_along_y_as_the_1d_run_along_x) ... ok
test_c4_polygon_contact_at_its_first_tick_with_its_id (test_sim_model_2d.Cases2D.test_c4_polygon_contact_at_its_first_tick_with_its_id) ... ok
test_c5_scans (test_sim_model_2d.Cases2D.test_c5_scans) ... ok
test_c6_yaw_refused_in_a_1d_form_run_and_the_check_order (test_sim_model_2d.Cases2D.test_c6_yaw_refused_in_a_1d_form_run_and_the_check_order) ... ok
test_c7_goal_first_entry (test_sim_model_2d.Cases2D.test_c7_goal_first_entry) ... ok
test_c8_yaw_rule (test_sim_model_2d.Cases2D.test_c8_yaw_rule) ... ok
test_c9_a_turns_drift_computed (test_sim_model_2d.Cases2D.test_c9_a_turns_drift_computed) ... ok
test_e1_sin_0_cos_0 (test_sim_model_2d.Exactness.test_e1_sin_0_cos_0) ... ok
test_e2_step_at_heading_0_is_v_over_100 (test_sim_model_2d.Exactness.test_e2_step_at_heading_0_is_v_over_100) ... ok
test_e3_1d_cases_keep_w_heading_y_zero (test_sim_model_2d.Exactness.test_e3_1d_cases_keep_w_heading_y_zero) ... ok
test_e3b_full_scan_gives_the_same_1d_rows (test_sim_model_2d.Exactness.test_e3b_full_scan_gives_the_same_1d_rows) ... ok
test_e4_centre_beam_is_todays_range_for_a_point_person_at_y_0 (test_sim_model_2d.Exactness.test_e4_centre_beam_is_todays_range_for_a_point_person_at_y_0) ... ok
test_e5_footprint_is_todays_contact_rule_for_any_width (test_sim_model_2d.Exactness.test_e5_footprint_is_todays_contact_rule_for_any_width) ... ok
test_e6_half_step_heading (test_sim_model_2d.Exactness.test_e6_half_step_heading) ... ok
test_r1_isqrt_is_the_largest_root (test_sim_model_2d.Rules.test_r1_isqrt_is_the_largest_root) ... ok
test_r2_tdiv_and_ceil_div (test_sim_model_2d.Rules.test_r2_tdiv_and_ceil_div) ... ok
test_r3_heading_conversion (test_sim_model_2d.Rules.test_r3_heading_conversion) ... ok
test_t1_exact_at_0_and_every_quarter_turn (test_sim_model_2d.Trig.test_t1_exact_at_0_and_every_quarter_turn) ... ok
test_t2_octant_boundaries_within_the_bound (test_sim_model_2d.Trig.test_t2_octant_boundaries_within_the_bound) ... ok
test_t3_100000_seeded_angles_within_the_bound (test_sim_model_2d.Trig.test_t3_100000_seeded_angles_within_the_bound) ... ok

----------------------------------------------------------------------
Ran 22 tests in 2.036s

OK
suite-par: module tests/host/test_sim_replay.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=4.62 phase=parallel
test_bad_walls_are_refused (test_sim_replay.TestSimReplay.test_bad_walls_are_refused) ... ok
test_both_forms_are_compared (test_sim_replay.TestSimReplay.test_both_forms_are_compared) ... ok
test_every_build_gives_the_same_section (test_sim_replay.TestSimReplay.test_every_build_gives_the_same_section) ... ok
test_recorded_walls_reproduce_a_committed_section (test_sim_replay.TestSimReplay.test_recorded_walls_reproduce_a_committed_section) ... ok
test_every_fixture_at_every_clock (test_sim_replay.TestWallGapSweep.test_every_fixture_at_every_clock) ... ok

----------------------------------------------------------------------
Ran 5 tests in 4.360s

OK
suite-par: module tests/host/test_simd_source.py: exit=0 ran=19 failures=0 errors=0 skipped=0 seconds=0.95 phase=parallel
test_channel_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_channel_mutations) ... ok
test_clock_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_clock_mutations) ... ok
test_deferral_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_deferral_mutations) ... ok
test_f6_hold_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_f6_hold_mutations)
T-07 M2: each F6 hold condition failing once. ... ok
test_float_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_float_mutations) ... ok
test_io_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_io_mutations) ... ok
test_marker_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_marker_mutations)
T-04d R166: each marker condition failing once. ... ok
test_new_form_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_new_form_mutations)
T-07: each new-form condition failing once. ... ok
test_timer_mutations (test_simd_source.TestGuardsFailOnMutatedSource.test_timer_mutations) ... ok
test_core_headers (test_simd_source.TestRealSource.test_core_headers) ... ok
test_core_rules_are_wall_free (test_simd_source.TestRealSource.test_core_rules_are_wall_free) ... ok
test_simd (test_simd_source.TestRealSource.test_simd) ... ok
test_simd_f6_hold (test_simd_source.TestRealSource.test_simd_f6_hold) ... ok
test_simd_markers (test_simd_source.TestRealSource.test_simd_markers) ... ok
test_simd_new_form (test_simd_source.TestRealSource.test_simd_new_form) ... ok
test_codex_edit_and_its_variants (test_simd_source.TestWallFreeGuardFails.test_codex_edit_and_its_variants) ... ok
test_codex_round_2_statement_and_two_variants (test_simd_source.TestWallFreeGuardFails.test_codex_round_2_statement_and_two_variants) ... ok
test_each_c_rule_fails_on_its_own_edit (test_simd_source.TestWallFreeGuardFails.test_each_c_rule_fails_on_its_own_edit) ... ok
test_only_the_wall_time_mutant_fails_the_guard (test_simd_source.TestWallFreeGuardFails.test_only_the_wall_time_mutant_fails_the_guard)
m10 (the lease counted in wall time) must fail it; every other mutant patch leaves it passing. ... ok

----------------------------------------------------------------------
Ran 19 tests in 0.745s

OK
suite-par: module tests/host/test_t01c_build_chain.py: exit=0 ran=23 failures=0 errors=0 skipped=0 seconds=9.54 phase=parallel
test_t1_a_forging_git_first_on_path_is_never_run (test_t01c_build_chain.T01GitOnPath.test_t1_a_forging_git_first_on_path_is_never_run) ... ok
test_t2_a_bad_lock_stops_the_build (test_t01c_build_chain.T02Lock.test_t2_a_bad_lock_stops_the_build) ... ok
test_t2_each_bad_lock_is_refused_with_its_reason (test_t01c_build_chain.T02Lock.test_t2_each_bad_lock_is_refused_with_its_reason) ... ok
test_t2_the_pinned_git_is_printed (test_t01c_build_chain.T02Lock.test_t2_the_pinned_git_is_printed) ... ok
test_t3_the_stamp_names_the_pinned_git (test_t01c_build_chain.T03Stamp.test_t3_the_stamp_names_the_pinned_git) ... ok
test_t4_a_replace_ref_does_not_hide_a_change_from_a_normal_build (test_t01c_build_chain.T04ReplaceRef.test_t4_a_replace_ref_does_not_hide_a_change_from_a_normal_build) ... ok
test_t5_the_makefiles_git_does_not_follow_a_replace_ref (test_t01c_build_chain.T04ReplaceRef.test_t5_the_makefiles_git_does_not_follow_a_replace_ref) ... ok
test_t6_a_staged_change_to_a_tracked_source_is_refused (test_t01c_build_chain.T06Mismatch.test_t6_a_staged_change_to_a_tracked_source_is_refused) ... ok
test_t6_an_untracked_source_is_refused (test_t01c_build_chain.T06Mismatch.test_t6_an_untracked_source_is_refused) ... ok
test_t7_a_qcc_writing_text_is_refused (test_t01c_build_chain.T07Executables.test_t7_a_qcc_writing_text_is_refused) ... ok
test_t8_a_qcc_writing_a_host_program_is_refused (test_t01c_build_chain.T07Executables.test_t8_a_qcc_writing_a_host_program_is_refused) ... ok
test_t10_command_line_tool_values_are_not_used (test_t01c_build_chain.T09Qcc.test_t10_command_line_tool_values_are_not_used) ... ok
test_t11_a_qcc_no_descriptor_lists_is_refused (test_t01c_build_chain.T09Qcc.test_t11_a_qcc_no_descriptor_lists_is_refused) ... ok
test_t9_a_planted_qcc_is_never_run (test_t01c_build_chain.T09Qcc.test_t9_a_planted_qcc_is_never_run) ... ok
test_t12_a_planted_mkqnximage_is_never_run (test_t01c_build_chain.T12Image.test_t12_a_planted_mkqnximage_is_never_run) ... ok
test_t13_a_planted_mkifs_is_never_run (test_t01c_build_chain.T12Image.test_t13_a_planted_mkifs_is_never_run) ... ok
test_t14_an_honest_build_passes_and_names_its_tools (test_t01c_build_chain.T14Honest.test_t14_an_honest_build_passes_and_names_its_tools) ... ok
test_t15_another_make_is_refused (test_t01c_build_chain.T15Make.test_t15_another_make_is_refused) ... ok
test_t15_the_system_make_is_recorded (test_t01c_build_chain.T15Make.test_t15_the_system_make_is_recorded) ... ok
test_t16_planted_python3_env_and_grep_are_never_run (test_t01c_build_chain.T16FixedPath.test_t16_planted_python3_env_and_grep_are_never_run) ... ok
test_t18_freeze_check_and_matrix_input_never_run_a_planted_git (test_t01c_build_chain.T18Scripts.test_t18_freeze_check_and_matrix_input_never_run_a_planted_git) ... ok
test_t19_path_git_has_one_caller (test_t01c_build_chain.T19PathGit.test_t19_path_git_has_one_caller) ... ok
test_t20_the_committed_git_line_is_this_machines_git (test_t01c_build_chain.T20CommittedLock.test_t20_the_committed_git_line_is_this_machines_git) ... ok

----------------------------------------------------------------------
Ran 23 tests in 9.289s

OK
suite-par: module tests/host/test_t01c_frozen_readers.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=7.64 phase=parallel
test_t17a_evidence_and_execguard_read_the_same_qemu_line (test_t01c_frozen_readers.T17aLockReaders.test_t17a_evidence_and_execguard_read_the_same_qemu_line) ... ok
test_t17a_qemu_run_accepts_a_lock_with_the_git_line (test_t01c_frozen_readers.T17aLockReaders.test_t17a_qemu_run_accepts_a_lock_with_the_git_line) ... ok
test_t17b_run_problems_with_the_new_lock (test_t01c_frozen_readers.T17bRunProblems.test_t17b_run_problems_with_the_new_lock) ... ok
test_t17c_the_frozen_readers_accept_the_new_stamp_lines (test_t01c_frozen_readers.T17cStampLines.test_t17c_the_frozen_readers_accept_the_new_stamp_lines) ... ok

----------------------------------------------------------------------
Ran 4 tests in 7.379s

OK
suite-par: module tests/host/test_t01d_build_inputs.py: exit=0 ran=37 failures=0 errors=0 skipped=0 seconds=22.39 phase=parallel
test_a1g_git_pin_on_the_command_line (test_t01d_build_inputs.A1.test_a1g_git_pin_on_the_command_line) ... ok
test_a1s_stamp_py_on_the_command_line (test_t01d_build_inputs.A1.test_a1s_stamp_py_on_the_command_line) ... ok
test_b1c_groups_on_the_command_line (test_t01d_build_inputs.B1.test_b1c_groups_on_the_command_line) ... ok
test_b1e_groups_from_the_environment_with_e (test_t01d_build_inputs.B1.test_b1e_groups_from_the_environment_with_e) ... ok
test_b1g_a_group_that_is_not_a_plain_name (test_t01d_build_inputs.B1.test_b1g_a_group_that_is_not_a_plain_name) ... ok
test_b1l_a_mutant_patch_adding_a_link_outside_the_tree (test_t01d_build_inputs.B1.test_b1l_a_mutant_patch_adding_a_link_outside_the_tree) ... ok
test_b1m_a_missing_group_folder (test_t01d_build_inputs.B1.test_b1m_a_missing_group_folder) ... ok
test_b1n_a_program_name_that_is_not_plain (test_t01d_build_inputs.B1.test_b1n_a_program_name_that_is_not_plain) ... ok
test_b2_a_name_that_forges_the_count_line (test_t01d_build_inputs.B2E1.test_b2_a_name_that_forges_the_count_line) ... ok
test_e1_a_name_that_forges_a_hash_line (test_t01d_build_inputs.B2E1.test_e1_a_name_that_forges_a_hash_line) ... ok
test_c1i_build_py_for_image (test_t01d_build_inputs.C1.test_c1i_build_py_for_image) ... ok
test_c1t_build_py_for_target (test_t01d_build_inputs.C1.test_c1t_build_py_for_target) ... ok
test_d1b_a_qcc_writing_a_pt_load_beyond_the_file (test_t01d_build_inputs.D1D2.test_d1b_a_qcc_writing_a_pt_load_beyond_the_file) ... ok
test_d2b_bin_on_the_command_line (test_t01d_build_inputs.D1D2.test_d2b_bin_on_the_command_line) ... ok
test_d2s_a_program_swapped_after_make_target (test_t01d_build_inputs.D1D2.test_d2s_a_program_swapped_after_make_target) ... ok
test_s6_the_stamp_lists_every_program (test_t01d_build_inputs.D1D2.test_s6_the_stamp_lists_every_program) ... ok
test_d2m_a_matrix_program_swapped (test_t01d_build_inputs.D2Matrix.test_d2m_a_matrix_program_swapped) ... ok
test_l2m_makefiles_for_matrix_ctl (test_t01d_build_inputs.D2Matrix.test_l2m_makefiles_for_matrix_ctl) ... ok
test_e1h_two_hash_lines_for_one_program (test_t01d_build_inputs.E1Manifest.test_e1h_two_hash_lines_for_one_program) ... ok
test_e1k_a_key_twice_in_the_manifest (test_t01d_build_inputs.E1Manifest.test_e1k_a_key_twice_in_the_manifest) ... ok
test_f1_shell_on_the_command_line (test_t01d_build_inputs.F.test_f1_shell_on_the_command_line) ... ok
test_f2p_bash_env_at_parse_time (test_t01d_build_inputs.F.test_f2p_bash_env_at_parse_time) ... ok
test_f2r_bash_env_in_recipes (test_t01d_build_inputs.F.test_f2r_bash_env_in_recipes) ... ok
test_k4_makeflags_f_from_the_environment (test_t01d_build_inputs.K.test_k4_makeflags_f_from_the_environment) ... ok
test_k5_honest_run_targets_and_the_sdps_makeflags (test_t01d_build_inputs.K.test_k5_honest_run_targets_and_the_sdps_makeflags) ... ok
test_l1_qccflags_on_the_command_line (test_t01d_build_inputs.L.test_l1_qccflags_on_the_command_line) ... ok
test_l2i_makefiles_for_image (test_t01d_build_inputs.L.test_l2i_makefiles_for_image) ... ok
test_l2t_makefiles_for_target (test_t01d_build_inputs.L.test_l2t_makefiles_for_target) ... ok
test_l3_run_on_the_command_line_of_make_lab (test_t01d_build_inputs.L.test_l3_run_on_the_command_line_of_make_lab) ... ok
test_p1_o_skips_no_check (test_t01d_build_inputs.P.test_p1_o_skips_no_check) ... ok
test_p2_eval (test_t01d_build_inputs.P.test_p2_eval) ... ok
test_p3_n_and_i_on_a_run_target (test_t01d_build_inputs.P.test_p3_n_and_i_on_a_run_target) ... ok
test_p4_make_and_shell_text_in_inputs (test_t01d_build_inputs.P.test_p4_make_and_shell_text_in_inputs) ... ok
test_p5_make_from_the_environment (test_t01d_build_inputs.P.test_p5_make_from_the_environment) ... ok
test_p6a_exported_functions (test_t01d_build_inputs.P.test_p6a_exported_functions) ... ok
test_p6b_shellopts_with_a_ps4_command (test_t01d_build_inputs.P.test_p6b_shellopts_with_a_ps4_command) ... ok
test_p6c_cdpath (test_t01d_build_inputs.P.test_p6c_cdpath) ... ok

----------------------------------------------------------------------
Ran 37 tests in 22.149s

OK
suite-par: module tests/host/test_t01d_makefile.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=2.86 phase=parallel
test_m_only_the_inputs_lack_override (test_t01d_makefile.M.test_m_only_the_inputs_lack_override) ... ok
test_m2_the_frozen_readers_skip_the_program_lines (test_t01d_makefile.M2.test_m2_the_frozen_readers_skip_the_program_lines) ... ok
test_m3_every_committed_manifest_passes_the_line_rules (test_t01d_makefile.M3.test_m3_every_committed_manifest_passes_the_line_rules) ... ok
test_mr_the_reader_sees_every_form (test_t01d_makefile.Mr.test_mr_the_reader_sees_every_form) ... ok
test_mx_the_reader_agrees_with_makes_database (test_t01d_makefile.Mx.test_mx_the_reader_agrees_with_makes_database) ... ok

----------------------------------------------------------------------
Ran 5 tests in 2.646s

OK

M: the Makefile's assignments without override (line, name, operator):
M:     93 PROFILE ?=
M:    104 MUTANT ?=
M:    134 SECPOL_MODE :=
M:    651 CTRL ?=
M:    652 NAME ?=
M:    765 RUN ?=
M:    766 RUN_DIR ?=
M: names: CTRL MUTANT NAME PROFILE RUN RUN_DIR SECPOL_MODE

M3: 140 committed deploy-manifest.txt files (git ls-tree HEAD)

Mx: make reports 71 variables set in the Makefile; without override: CTRL MUTANT NAME PROFILE RUN RUN_DIR SECPOL_MODE
suite-par: module tests/host/test_t01d_units.py: exit=0 ran=20 failures=0 errors=0 skipped=0 seconds=1.25 phase=parallel
test_d1_the_control_passes (test_t01d_units.D1.test_d1_the_control_passes) ... ok
test_d1a_a_pt_load_beyond_the_file (test_t01d_units.D1.test_d1a_a_pt_load_beyond_the_file) ... ok
test_d1c_p_filesz_larger_than_p_memsz (test_t01d_units.D1.test_d1c_p_filesz_larger_than_p_memsz) ... ok
test_d1d_an_offset_that_would_wrap (test_t01d_units.D1.test_d1d_an_offset_that_would_wrap) ... ok
test_ld_each_loader_variable_is_refused (test_t01d_units.LD.test_ld_each_loader_variable_is_refused) ... ok
test_mc_a_value_is_never_printed (test_t01d_units.MC.test_mc_a_value_is_never_printed) ... ok
test_mc_each_rule (test_t01d_units.MC.test_mc_each_rule) ... ok
test_mc_the_command (test_t01d_units.MC.test_mc_the_command) ... ok
test_mc_the_honest_environment_passes (test_t01d_units.MC.test_mc_the_honest_environment_passes) ... ok
test_mc_without_the_makefiles_values_it_refuses (test_t01d_units.MC.test_mc_without_the_makefiles_values_it_refuses) ... ok
test_mf_each_refused_flag_is_refused_by_name (test_t01d_units.MF.test_mf_each_refused_flag_is_refused_by_name) ... ok
test_mf_every_allowed_form_passes (test_t01d_units.MF.test_mf_every_allowed_form_passes) ... ok
test_mk_each_rule (test_t01d_units.MK.test_mk_each_rule) ... ok
test_mk_the_control_passes (test_t01d_units.MK.test_mk_the_control_passes) ... ok
test_pg_each_rule (test_t01d_units.PG.test_pg_each_rule) ... ok
test_pg_the_control_passes (test_t01d_units.PG.test_pg_the_control_passes) ... ok
test_s6u_program_lines_from_the_checked_bytes (test_t01d_units.S6u.test_s6u_program_lines_from_the_checked_bytes) ... ok
test_u_staged_and_tracked_refuse (test_t01d_units.U.test_u_staged_and_tracked_refuse) ... ok
test_u_the_control_passes (test_t01d_units.U.test_u_the_control_passes) ... ok
test_u_tree_refuses_each_kind (test_t01d_units.U.test_u_tree_refuses_each_kind) ... ok

----------------------------------------------------------------------
Ran 20 tests in 1.023s

OK
suite-par: module tests/host/test_t01e_build_chain.py: exit=0 ran=14 failures=0 errors=0 skipped=0 seconds=10.95 phase=parallel
test_b1_a_make_planted_first_on_path (test_t01e_build_chain.B1.test_b1_a_make_planted_first_on_path) ... ok
test_b1p_a_parent_identity_that_is_not_this_make (test_t01e_build_chain.B1.test_b1p_a_parent_identity_that_is_not_this_make) ... ok
test_b1r_the_run_targets_with_a_planted_make (test_t01e_build_chain.B1.test_b1r_the_run_targets_with_a_planted_make) ... ok
test_b1s_the_sdps_make_first_on_path (test_t01e_build_chain.B1.test_b1s_the_sdps_make_first_on_path) ... ok
test_b2_a_source_changed_after_make_target (test_t01e_build_chain.B2.test_b2_a_source_changed_after_make_target) ... ok
test_b2a_a_change_marked_assume_unchanged (test_t01e_build_chain.B2.test_b2a_a_change_marked_assume_unchanged) ... ok
test_b2d_a_file_outside_target_changed (test_t01e_build_chain.B2.test_b2d_a_file_outside_target_changed) ... ok
test_c1_a_card_holding_shell_code (test_t01e_build_chain.C1.test_c1_a_card_holding_shell_code) ... ok
test_c1b_the_backtick_form (test_t01e_build_chain.C1.test_c1b_the_backtick_form) ... ok
test_c1o_o_card_check (test_t01e_build_chain.C1.test_c1o_o_card_check) ... ok
test_c1t_each_target_that_uses_the_card (test_t01e_build_chain.C1.test_c1t_each_target_that_uses_the_card) ... ok
test_c1w_a_loop_card_id (test_t01e_build_chain.C1.test_c1w_a_loop_card_id) ... ok
test_c1t_matrix_ctl_after_an_honest_target (test_t01e_build_chain.C1Matrix.test_c1t_matrix_ctl_after_an_honest_target) ... ok
test_nr_a_recipe_reads_no_startup_file (test_t01e_build_chain.NR.test_nr_a_recipe_reads_no_startup_file) ... ok

----------------------------------------------------------------------
Ran 14 tests in 10.734s

OK
suite-par: module tests/host/test_t01e_paste_sdp.py: exit=0 ran=16 failures=0 errors=0 skipped=0 seconds=10.74 phase=parallel
test_d1_curdir_holding_a_command_substitution (test_t01e_paste_sdp.PastedValues.test_d1_curdir_holding_a_command_substitution) ... ok
test_d1b_curdir_holding_backticks (test_t01e_paste_sdp.PastedValues.test_d1b_curdir_holding_backticks) ... ok
test_d1g_a_git_variable_name_holding_code (test_t01e_paste_sdp.PastedValues.test_d1g_a_git_variable_name_holding_code) ... ok
test_d1h_home_holding_a_sed_command (test_t01e_paste_sdp.PastedValues.test_d1h_home_holding_a_sed_command) ... ok
test_d1m_curdir_in_a_prerequisite (test_t01e_paste_sdp.PastedValues.test_d1m_curdir_in_a_prerequisite) ... ok
test_d1q_qnx_host_holding_a_backtick (test_t01e_paste_sdp.PastedValues.test_d1q_qnx_host_holding_a_backtick) ... ok
test_kt_an_unlisted_host_traceprinter (test_t01e_paste_sdp.PastedValues.test_kt_an_unlisted_host_traceprinter) ... ok
test_e1_a_qnx_target_of_another_tree (test_t01e_paste_sdp.SdpTarget.test_e1_a_qnx_target_of_another_tree) ... ok
test_e1c_the_honest_trace_image (test_t01e_paste_sdp.SdpTarget.test_e1c_the_honest_trace_image) ... ok
test_e1l_traceprinter_a_link_to_a_listed_copy (test_t01e_paste_sdp.SdpTarget.test_e1l_traceprinter_a_link_to_a_listed_copy) ... ok
test_e1r_the_manifest_names_traceprinter (test_t01e_paste_sdp.SdpTarget.test_e1r_the_manifest_names_traceprinter) ... ok
test_e1s_the_sdp_through_a_link (test_t01e_paste_sdp.SdpTarget.test_e1s_the_sdp_through_a_link) ... ok
test_e1t_a_qnx_target_of_another_tree_for_make_target (test_t01e_paste_sdp.SdpTarget.test_e1t_a_qnx_target_of_another_tree_for_make_target) ... ok
test_e1u_an_unlisted_traceprinter (test_t01e_paste_sdp.SdpTarget.test_e1u_an_unlisted_traceprinter) ... ok
test_e1x_a_listed_traceprinter_that_is_not_elf (test_t01e_paste_sdp.SdpTarget.test_e1x_a_listed_traceprinter_that_is_not_elf) ... ok
test_e2_an_entry_point_in_no_file_byte (test_t01e_paste_sdp.SdpTarget.test_e2_an_entry_point_in_no_file_byte) ... ok

----------------------------------------------------------------------
Ran 16 tests in 10.513s

OK
suite-par: module tests/host/test_t01e_units.py: exit=0 ran=12 failures=0 errors=0 skipped=0 seconds=1.66 phase=parallel
test_b1u_make_caller_checks_the_parent_make (test_t01e_units.B1u.test_b1u_make_caller_checks_the_parent_make) ... ok
test_b1u_make_identity_checks_the_running_bytes (test_t01e_units.B1u.test_b1u_make_identity_checks_the_running_bytes) ... ok
test_b1u_make_parent_names_the_make_of_the_recipe (test_t01e_units.B1u.test_b1u_make_parent_names_the_make_of_the_recipe) ... ok
test_b1u_make_parent_refuses_a_pid_that_is_not_a_make (test_t01e_units.B1u.test_b1u_make_parent_refuses_a_pid_that_is_not_a_make) ... ok
test_b2s_staged_counts_a_changed_copy (test_t01e_units.B2s.test_b2s_staged_counts_a_changed_copy) ... ok
test_c1i_card_id_accepts_every_loop_id (test_t01e_units.C1i.test_c1i_card_id_accepts_every_loop_id) ... ok
test_c1i_card_id_refuses_each_bad_text (test_t01e_units.C1i.test_c1i_card_id_refuses_each_bad_text) ... ok
test_e1m_each_wrong_traceprinter_line_is_refused (test_t01e_units.E1m.test_e1m_each_wrong_traceprinter_line_is_refused) ... ok
test_e1m_the_equal_traceprinter_line_passes (test_t01e_units.E1m.test_e1m_the_equal_traceprinter_line_passes) ... ok
test_e2u_an_entry_outside_the_file_bytes_of_an_exec_load_is_refused (test_t01e_units.E2u.test_e2u_an_entry_outside_the_file_bytes_of_an_exec_load_is_refused) ... ok
test_e2u_the_entry_inside_passes (test_t01e_units.E2u.test_e2u_the_entry_inside_passes) ... ok
test_e2u_the_wrap_case_meets_e1s_rule (test_t01e_units.E2u.test_e2u_the_wrap_case_meets_e1s_rule) ... ok

----------------------------------------------------------------------
Ran 12 tests in 1.426s

OK
suite-par: module tests/host/test_t01f_build_chain.py: exit=0 ran=15 failures=0 errors=0 skipped=0 seconds=5.87 phase=parallel
test_fa1_ignore_errors (test_t01f_build_chain.FA1.test_fa1_ignore_errors) ... ok
test_fa1c_makeflags_on_the_command_line (test_t01f_build_chain.FA1.test_fa1c_makeflags_on_the_command_line) ... ok
test_fa1e_eval_in_three_forms (test_t01f_build_chain.FA1.test_fa1e_eval_in_three_forms) ... ok
test_fa1f_each_refused_letter_in_four_forms (test_t01f_build_chain.FA1.test_fa1f_each_refused_letter_in_four_forms) ... ok
test_fa1k_honest_flags_pass (test_t01f_build_chain.FA1.test_fa1k_honest_flags_pass) ... ok
test_fa1m_three_refused_letters (test_t01f_build_chain.FA1.test_fa1m_three_refused_letters) ... ok
test_fa1p_p_on_help (test_t01f_build_chain.FA1.test_fa1p_p_on_help) ... ok
test_fa2_no_caller_qemu (test_t01f_build_chain.FA2.test_fa2_no_caller_qemu) ... ok
test_fa2c_qemus_own_recipe (test_t01f_build_chain.FA2.test_fa2c_qemus_own_recipe) ... ok
test_fa2i_ignore_errors_qemu (test_t01f_build_chain.FA2.test_fa2i_ignore_errors_qemu) ... ok
test_fa2r_the_other_recipes (test_t01f_build_chain.FA2.test_fa2r_the_other_recipes) ... ok
test_fc2_traceprinter_link (test_t01f_build_chain.FC2.test_fc2_traceprinter_link) ... ok
test_fc2m_common_bin_a_link_out (test_t01f_build_chain.FC2.test_fc2m_common_bin_a_link_out) ... ok
test_fc2q_qnx_host_usr_bin_a_link_out (test_t01f_build_chain.FC2.test_fc2q_qnx_host_usr_bin_a_link_out) ... ok
test_fe1m_make_target_with_codexs_header (test_t01f_build_chain.FE1.test_fe1m_make_target_with_codexs_header) ... ok

----------------------------------------------------------------------
Ran 15 tests in 5.626s

OK
suite-par: module tests/host/test_t01f_scrub.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=6.27 phase=parallel
test_fb1_qemu_home_sed (test_t01f_scrub.FB1.test_fb1_qemu_home_sed) ... ok
test_fb1c_a_plain_home_is_written_as_tilde (test_t01f_scrub.FB1.test_fb1c_a_plain_home_is_written_as_tilde) ... ok
test_fb1a_home_holding_a_sed_command (test_t01f_scrub.FB1A5.test_fb1a_home_holding_a_sed_command) ... ok
test_fb1l_a_login_holding_a_sed_command (test_t01f_scrub.FB1A5.test_fb1l_a_login_holding_a_sed_command) ... ok
test_fb1lc_a_plain_login_is_shown_as_login (test_t01f_scrub.FB1A5.test_fb1lc_a_plain_login_is_shown_as_login) ... ok
test_fb1w_the_login_is_a_fixed_string (test_t01f_scrub.FB1A5.test_fb1w_the_login_is_a_fixed_string) ... ok
test_fb1v_python3_in_a_folder_holding_shell_code (test_t01f_scrub.FB1V.test_fb1v_python3_in_a_folder_holding_shell_code) ... ok

----------------------------------------------------------------------
Ran 7 tests in 6.004s

OK
suite-par: module tests/host/test_t01f_units.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=0.95 phase=parallel
test_fa1l_the_blocks_letters_and_reasons_are_make_callers (test_t01f_units.FA1l.test_fa1l_the_blocks_letters_and_reasons_are_make_callers) ... ok
test_fa2s_every_recipe_starts_with_make_caller (test_t01f_units.FA2s.test_fa2s_every_recipe_starts_with_make_caller) ... ok
test_fc2i_a_link_that_stays_inside_the_sdp (test_t01f_units.FC2i.test_fc2i_a_link_that_stays_inside_the_sdp) ... ok
test_fc2u_each_usr_bin_tool_through_a_linked_folder (test_t01f_units.FC2u.test_fc2u_each_usr_bin_tool_through_a_linked_folder) ... ok
test_fc2u_make_ids_check_of_the_sdps_make (test_t01f_units.FC2u.test_fc2u_make_ids_check_of_the_sdps_make) ... ok
test_fc2u_mkqnximage_through_a_linked_folder (test_t01f_units.FC2u.test_fc2u_mkqnximage_through_a_linked_folder) ... ok
test_fc2u_the_target_traceprinter_through_a_linked_folder (test_t01f_units.FC2u.test_fc2u_the_target_traceprinter_through_a_linked_folder) ... ok
test_fc2w_the_whole_sdp_behind_a_link (test_t01f_units.FC2w.test_fc2w_the_whole_sdp_behind_a_link) ... ok
test_fe1_elf_overflow (test_t01f_units.FE1.test_fe1_elf_overflow) ... ok
test_fe1b_the_edge_of_the_address_space (test_t01f_units.FE1.test_fe1b_the_edge_of_the_address_space) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.721s

OK
suite-par: module tests/host/test_t01g_build_chain.py: exit=0 ran=8 failures=0 errors=0 skipped=0 seconds=11.15 phase=parallel
test_gc0_the_calibration_build (test_t01g_build_chain.Calibration.test_gc0_the_calibration_build) ... ok
test_gc0m_the_calibration_build_through_make_matrix (test_t01g_build_chain.Calibration.test_gc0m_the_calibration_build_through_make_matrix) ... ok
test_gc1_a_rebuilt_binary_that_differs (test_t01g_build_chain.Calibration.test_gc1_a_rebuilt_binary_that_differs) ... ok
test_gk_the_honest_ctl_x_build (test_t01g_build_chain.Control.test_gk_the_honest_ctl_x_build) ... ok
test_gs2b_name_not_a_lab_program (test_t01g_build_chain.Scope2.test_gs2b_name_not_a_lab_program) ... ok
test_gs2c_ctrl_a_copy_outside_the_source_groups (test_t01g_build_chain.Scope2.test_gs2c_ctrl_a_copy_outside_the_source_groups) ... ok
test_gs2m_a_malformed_program_line (test_t01g_build_chain.Scope2.test_gs2m_a_malformed_program_line) ... ok
test_gs2n_no_program_line (test_t01g_build_chain.Scope2.test_gs2n_no_program_line) ... ok

----------------------------------------------------------------------
Ran 8 tests in 10.924s

OK
suite-par: module tests/host/test_t01g_units.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=0.65 phase=parallel
test_gu1_the_calibration_case_equal_hashes (test_t01g_units.GU.test_gu1_the_calibration_case_equal_hashes) ... ok
test_gu2_the_calibration_case_different_hashes (test_t01g_units.GU.test_gu2_the_calibration_case_different_hashes) ... ok
test_gu3_ctrl_not_the_programs_own_source (test_t01g_units.GU.test_gu3_ctrl_not_the_programs_own_source) ... ok
test_gu4_not_exactly_one_stamp_line_for_name (test_t01g_units.GU.test_gu4_not_exactly_one_stamp_line_for_name) ... ok
test_gu5_a_malformed_line_for_name (test_t01g_units.GU.test_gu5_a_malformed_line_for_name) ... ok
test_gu6_the_elf_check_output_not_one_line_for_name (test_t01g_units.GU.test_gu6_the_elf_check_output_not_one_line_for_name) ... ok
test_gu7_arguments_and_an_unreadable_stamp (test_t01g_units.GU.test_gu7_arguments_and_an_unreadable_stamp) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.407s

OK
suite-par: module tests/host/test_t03b_r103.py: exit=0 ran=14 failures=0 errors=0 skipped=0 seconds=0.90 phase=parallel
test_a6_accepts_the_boundary_probe_section_where_lab_test_puts_it (test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_a6_accepts_the_boundary_probe_section_where_lab_test_puts_it) ... ok
test_lab_test_prints_no_section_marker_itself (test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_lab_test_prints_no_section_marker_itself) ... ok
test_the_section_file_cannot_be_missing_silently (test_t03b_r103.FC1TheProbeSectionIsTopLevel.test_the_section_file_cannot_be_missing_silently) ... ok
test_every_return_after_the_trace_loaded_notes_the_hashes (test_t03b_r103.FC2HashesOnEveryReturnAfterTheTrace.test_every_return_after_the_trace_loaded_notes_the_hashes) ... ok
test_the_hash_note_is_the_rows_form (test_t03b_r103.FC2HashesOnEveryReturnAfterTheTrace.test_the_hash_note_is_the_rows_form) ... ok
test_lab_test_asks_for_the_pid_in_row_i1_only (test_t03b_r103.FC3TheProbeGetsSimdsPid.test_lab_test_asks_for_the_pid_in_row_i1_only) ... ok
test_no_proc_scan (test_t03b_r103.FC3TheProbeGetsSimdsPid.test_no_proc_scan) ... ok
test_row_i1_reads_every_report_line_with_the_judges_parser (test_t03b_r103.FC3TheProbeGetsSimdsPid.test_row_i1_reads_every_report_line_with_the_judges_parser) ... ok
test_signal_simd_signals_the_pid_the_runner_gave_or_records_not_attempted (test_t03b_r103.FC3TheProbeGetsSimdsPid.test_signal_simd_signals_the_pid_the_runner_gave_or_records_not_attempted) ... ok
test_the_report_has_the_two_line_forms_the_judge_reads (test_t03b_r103.FC3TheProbeGetsSimdsPid.test_the_report_has_the_two_line_forms_the_judge_reads) ... ok
test_the_runner_gives_the_pid_to_row_i1s_controller_only (test_t03b_r103.FC3TheProbeGetsSimdsPid.test_the_runner_gives_the_pid_to_row_i1s_controller_only) ... ok
test_write_trace_without_a_trace_is_not_attempted (test_t03b_r103.FC3TheProbeGetsSimdsPid.test_write_trace_without_a_trace_is_not_attempted) ... ok
test_the_judges_expected_errnos_are_isolation_mds (test_t03b_r103.FC4TheStatProbe.test_the_judges_expected_errnos_are_isolation_mds) ... ok
test_the_probe_stats_both_devices (test_t03b_r103.FC4TheStatProbe.test_the_probe_stats_both_devices) ... ok

----------------------------------------------------------------------
Ran 14 tests in 0.700s

OK
suite-par: module tests/host/test_t03b_r104.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=0.20 phase=parallel
test_isolation_md_cites_the_policy_in_both_stat_rows (test_t03b_r104.TheCitationIsBesideTheExpectation.test_isolation_md_cites_the_policy_in_both_stat_rows) ... ok
test_the_judge_cites_the_policy_beside_its_table (test_t03b_r104.TheCitationIsBesideTheExpectation.test_the_judge_cites_the_policy_beside_its_table) ... ok
test_ctl_is_granted_to_the_base_type_only (test_t03b_r104.ThePolicySaysWhatTheCitationClaims.test_ctl_is_granted_to_the_base_type_only) ... ok
test_simd_attaches_the_log_path (test_t03b_r104.ThePolicySaysWhatTheCitationClaims.test_simd_attaches_the_log_path) ... ok
test_the_controller_type_gets_the_motor_and_no_ctl (test_t03b_r104.ThePolicySaysWhatTheCitationClaims.test_the_controller_type_gets_the_motor_and_no_ctl) ... ok
test_two_device_classes_only_and_none_for_the_log (test_t03b_r104.ThePolicySaysWhatTheCitationClaims.test_two_device_classes_only_and_none_for_the_log) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.001s

OK
suite-par: module tests/host/test_t03c_docs.py: exit=0 ran=28 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_isolation_md (test_t03c_docs.M2TheNewRecordsAreDocumented.test_isolation_md) ... ok
test_the_checker_reads_client_lines_for_their_form_only (test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_checker_reads_client_lines_for_their_form_only) ... ok
test_the_client_line (test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_client_line) ... ok
test_the_contract_mentions_the_client_line (test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_contract_mentions_the_client_line) ... ok
test_the_exit_line_keys (test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_exit_line_keys) ... ok
test_the_f4_deadline (test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_f4_deadline) ... ok
test_the_section_hashes_and_the_forking_section (test_t03c_docs.M2TheNewRecordsAreDocumented.test_the_section_hashes_and_the_forking_section) ... ok
test_the_denied_row_no_longer_says_the_section_tells_the_device (test_t03c_docs.R117TheDeniedLineNamesItsDevice.test_the_denied_row_no_longer_says_the_section_tells_the_device) ... ok
test_the_documented_form_has_the_device (test_t03c_docs.R117TheDeniedLineNamesItsDevice.test_the_documented_form_has_the_device) ... ok
test_k5_names_the_three_record_checks (test_t03c_docs.R118K5CrossCheckIsStated.test_k5_names_the_three_record_checks) ... ok
test_what_a_rule_reads_lists_the_test_line_as_a_cross_check_only (test_t03c_docs.R118K5CrossCheckIsStated.test_what_a_rule_reads_lists_the_test_line_as_a_cross_check_only) ... ok
test_isolation_md_states_the_meaning_and_the_pid_checks (test_t03c_docs.R121UserGoneMeansWhatItDoes.test_isolation_md_states_the_meaning_and_the_pid_checks) ... ok
test_no_document_or_comment_keeps_the_old_claim (test_t03c_docs.R121UserGoneMeansWhatItDoes.test_no_document_or_comment_keeps_the_old_claim) ... ok
test_the_exit_row_of_user_gone_states_the_meaning (test_t03c_docs.R121UserGoneMeansWhatItDoes.test_the_exit_row_of_user_gone_states_the_meaning) ... ok
test_forking_controller_comment (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_forking_controller_comment) ... ok
test_group_gone_keeps_its_old_meaning (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_group_gone_keeps_its_old_meaning) ... ok
test_no_proc_scan_and_the_helper_described (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_no_proc_scan_and_the_helper_described) ... ok
test_open_ctl_needs_the_denied_line_r126 (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_open_ctl_needs_the_denied_line_r126) ... ok
test_t03bs_copy_is_still_there (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_t03bs_copy_is_still_there) ... ok
test_the_abilities_listed_are_the_policys (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_abilities_listed_are_the_policys) ... ok
test_the_action_count_is_the_tables (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_action_count_is_the_tables) ... ok
test_the_expected_results_are_the_judges (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_expected_results_are_the_judges) ... ok
test_the_maintained_doc_is_cited_not_t03bs_copy (test_t03c_docs.R123TheIsolationDocMatchesTheCode.test_the_maintained_doc_is_cited_not_t03bs_copy) ... ok
test_access_none_is_documented (test_t03c_docs.R131NoAccessAndTheUserProbe.test_access_none_is_documented) ... ok
test_the_user_probe_is_stated_uninformative (test_t03c_docs.R131NoAccessAndTheUserProbe.test_the_user_probe_is_stated_uninformative) ... ok
test_the_card_from_locks (test_t03c_docs.R132TheCheckerV3Paragraph.test_the_card_from_locks) ... ok
test_the_client_form (test_t03c_docs.R132TheCheckerV3Paragraph.test_the_client_form) ... ok
test_the_rulings_and_what_changed (test_t03c_docs.R132TheCheckerV3Paragraph.test_the_rulings_and_what_changed) ... ok

----------------------------------------------------------------------
Ran 28 tests in 0.043s

OK
suite-par: module tests/host/test_t03c_m2_source.py: exit=0 ran=13 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_r114_row_i2 (test_t03c_m2_source.R114R115R128LabTest.test_r114_row_i2) ... ok
test_r115_the_witness_check_after_the_motor_witness (test_t03c_m2_source.R114R115R128LabTest.test_r115_the_witness_check_after_the_motor_witness) ... ok
test_r128_2_the_probe_section_is_bound (test_t03c_m2_source.R114R115R128LabTest.test_r128_2_the_probe_section_is_bound) ... ok
test_every_print_is_a_documented_form (test_t03c_m2_source.R114R115TheForkingController.test_every_print_is_a_documented_form) ... ok
test_the_child_checks_and_prints_setpgid_then_opens_the_lidar (test_t03c_m2_source.R114R115TheForkingController.test_the_child_checks_and_prints_setpgid_then_opens_the_lidar) ... ok
test_the_parent_opens_the_lidar_before_it_forks (test_t03c_m2_source.R114R115TheForkingController.test_the_parent_opens_the_lidar_before_it_forks) ... ok
test_r114_the_childs_group_before_any_cleanup_signal (test_t03c_m2_source.R114R128TheRunner.test_r114_the_childs_group_before_any_cleanup_signal) ... ok
test_r114_the_controllers_group_right_after_the_spawn (test_t03c_m2_source.R114R128TheRunner.test_r114_the_controllers_group_right_after_the_spawn) ... ok
test_r128_4_the_deadline_before_the_f4_windows (test_t03c_m2_source.R114R128TheRunner.test_r128_4_the_deadline_before_the_f4_windows) ... ok
test_r128_6_the_user_probe_after_the_cleanup (test_t03c_m2_source.R114R128TheRunner.test_r128_6_the_user_probe_after_the_cleanup) ... ok
test_each_handler_witnesses_its_granted_opens (test_t03c_m2_source.R115SimdWitnessesEveryGrantedOpen.test_each_handler_witnesses_its_granted_opens) ... ok
test_r131_a_no_access_open_is_recorded_not_skipped (test_t03c_m2_source.R115SimdWitnessesEveryGrantedOpen.test_r131_a_no_access_open_is_recorded_not_skipped) ... ok
test_the_witness_reads_the_kernel (test_t03c_m2_source.R115SimdWitnessesEveryGrantedOpen.test_the_witness_reads_the_kernel) ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.012s

OK
suite-par: module tests/host/test_t04b_matrix_source.py: exit=0 ran=15 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_the_case (test_t04b_matrix_source.AutorunMatrixProfile.test_the_case) ... ok
test_the_checker_is_the_tags (test_t04b_matrix_source.CheckerV4IsCheckerV3sRules.test_the_checker_is_the_tags) ... ok
test_the_rules_document_names_checker_v4 (test_t04b_matrix_source.CheckerV4IsCheckerV3sRules.test_the_rules_document_names_checker_v4) ... ok
test_each_row_is_judged_as_its_situation (test_t04b_matrix_source.LabTestMatrixMode.test_each_row_is_judged_as_its_situation) ... ok
test_the_exit_rule (test_t04b_matrix_source.LabTestMatrixMode.test_the_exit_rule) ... ok
test_the_lab_line_names_the_controller (test_t04b_matrix_source.LabTestMatrixMode.test_the_lab_line_names_the_controller) ... ok
test_the_matrix_is_refused_in_the_policy_generation_pass (test_t04b_matrix_source.LabTestMatrixMode.test_the_matrix_is_refused_in_the_policy_generation_pass) ... ok
test_the_name_rule_is_the_folders (test_t04b_matrix_source.LabTestMatrixMode.test_the_name_rule_is_the_folders) ... ok
test_the_rows_are_the_evidence_checks (test_t04b_matrix_source.LabTestMatrixMode.test_the_rows_are_the_evidence_checks) ... ok
test_ctrl_and_name_are_never_shell_text (test_t04b_matrix_source.MakefileMatrix.test_ctrl_and_name_are_never_shell_text) ... ok
test_host_test_runs_the_card_tools_tests (test_t04b_matrix_source.MakefileMatrix.test_host_test_runs_the_card_tools_tests)
R136, plan N10: make host-test also runs every docs/evidence/<card>/tools/ folder's tests. ... ok
test_the_compile_is_the_labs (test_t04b_matrix_source.MakefileMatrix.test_the_compile_is_the_labs) ... ok
test_the_image_stages_four_programs (test_t04b_matrix_source.MakefileMatrix.test_the_image_stages_four_programs) ... ok
test_the_inputs_and_the_freeze_are_checked_before_the_build (test_t04b_matrix_source.MakefileMatrix.test_the_inputs_and_the_freeze_are_checked_before_the_build) ... ok
test_m5 (test_t04b_matrix_source.TheTraceLock.test_m5) ... ok

----------------------------------------------------------------------
Ran 15 tests in 0.060s

OK
suite-par: module tests/host/test_t04b_r134.py: exit=0 ran=17 failures=0 errors=0 skipped=0 seconds=4.92 phase=parallel
test_r134_1_a_motor_write_client_without_a_writer (test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_1_a_motor_write_client_without_a_writer)
Finding 1, second reproducer: lab_test's own read-only motor open in C9 (uid 0, type default) made a write ... ok
test_r134_1_a_motor_writer_without_its_client_line (test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_1_a_motor_writer_without_its_client_line)
Finding 1, first reproducer: C9's only motor write CLIENT line removed; its WRITER open and its lidar and ... ok
test_r134_1_the_checker_withholds_k5s_pass_on_the_second_reproducer (test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_1_the_checker_withholds_k5s_pass_on_the_second_reproducer)
Codex: `check.py matrix SCRATCH_RUN --rows C9` printed `K5 PASS` on the second reproducer. Its run gate is ... ok
test_r134_2_a_ctl_refusal_with_writer_held_1 (test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_2_a_ctl_refusal_with_writer_held_1)
Finding 2: I1's ctl refusal says writer_held=1; ctl has no writer. ... ok
test_r134_3_a_client_line_in_the_replay_section (test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_r134_3_a_client_line_in_the_replay_section)
Finding 3: a CLIENT line inserted in simd.C7-replay after its FAULT F5 line (TEST D1 names that section). ... ok
test_the_unedited_copy_passes (test_t04b_r134.CodexReproducersOnTheFinalT03cRun.test_the_unedited_copy_passes) ... ok
test_the_three_rules (test_t04b_r134.R134IsDocumented.test_the_three_rules) ... ok
test_a_pair_as_simd_writes_it (test_t04b_r134.R134OnePairingRule.test_a_pair_as_simd_writes_it) ... ok
test_a_write_client_with_no_writer (test_t04b_r134.R134OnePairingRule.test_a_write_client_with_no_writer) ... ok
test_another_tick (test_t04b_r134.R134OnePairingRule.test_another_tick) ... ok
test_each_witness_field (test_t04b_r134.R134OnePairingRule.test_each_witness_field) ... ok
test_the_client_line_missing_or_not_right_after (test_t04b_r134.R134OnePairingRule.test_the_client_line_missing_or_not_right_after) ... ok
test_the_pid_is_the_controllers (test_t04b_r134.R134OnePairingRule.test_the_pid_is_the_controllers) ... ok
test_two_writers_each_with_its_line (test_t04b_r134.R134OnePairingRule.test_two_writers_each_with_its_line) ... ok
test_2_a_ctl_refusal_has_writer_held_0 (test_t04b_r134.R134TwoAndThreeOnLines.test_2_a_ctl_refusal_has_writer_held_0) ... ok
test_2_a_motor_refusal_may_say_either (test_t04b_r134.R134TwoAndThreeOnLines.test_2_a_motor_refusal_may_say_either) ... ok
test_3_a_client_line_only_in_a_live_section (test_t04b_r134.R134TwoAndThreeOnLines.test_3_a_client_line_only_in_a_live_section) ... ok

----------------------------------------------------------------------
Ran 17 tests in 4.684s

OK
suite-par: module tests/host/test_t04b_r141.py: exit=0 ran=18 failures=0 errors=0 skipped=0 seconds=6.07 phase=parallel
test_a_new_run_without_the_report_and_the_pre_r141_runs (test_t04b_r141.A6TheDescriptorReport.test_a_new_run_without_the_report_and_the_pre_r141_runs) ... ok
test_a_run_whose_probe_found_a_descriptor (test_t04b_r141.A6TheDescriptorReport.test_a_run_whose_probe_found_a_descriptor) ... ok
test_each_case_as_lab_test_judges_it (test_t04b_r141.A6TheDescriptorReport.test_each_case_as_lab_test_judges_it) ... ok
test_the_made_up_new_run_passes_with_the_report (test_t04b_r141.A6TheDescriptorReport.test_the_made_up_new_run_passes_with_the_report) ... ok
test_the_two_lists_are_the_committed_runs (test_t04b_r141.A6TheDescriptorReport.test_the_two_lists_are_the_committed_runs) ... ok
test_green_both (test_t04b_r141.Chain.test_green_both) ... ok
test_green_r141s_lab_test_alone (test_t04b_r141.Chain.test_green_r141s_lab_test_alone) ... ok
test_green_the_runners_sweep_alone (test_t04b_r141.Chain.test_green_the_runners_sweep_alone) ... ok
test_mutants_of_lab_tests_two_layers (test_t04b_r141.Chain.test_mutants_of_lab_tests_two_layers)
R141 #2's mutant: dropping the O_CLOEXEC alone leaves the close after dup2, and dropping the close alone ... ok
test_mutants_of_the_probes_scan (test_t04b_r141.Chain.test_mutants_of_the_probes_scan)
A probe whose scan is blind reports no descriptor even while one leaks; its self-check then finds no ... ok
test_mutants_of_the_sweep (test_t04b_r141.Chain.test_mutants_of_the_sweep)
With the old lab_test (descriptor 3 leaks) and the sweep on: a sweep that cannot set the flag is refused by ... ok
test_red_f3_reproduced_with_the_old_lab_test_and_no_sweep (test_t04b_r141.Chain.test_red_f3_reproduced_with_the_old_lab_test_and_no_sweep) ... ok
test_each_condition_fails_once (test_t04b_r141.LabTestSource.test_each_condition_fails_once) ... ok
test_real_source (test_t04b_r141.LabTestSource.test_real_source) ... ok
test_the_old_source_fails_both (test_t04b_r141.LabTestSource.test_the_old_source_fails_both) ... ok
test_every_case_of_lj_i1_fds (test_t04b_r141.SweepAndJudge.test_every_case_of_lj_i1_fds) ... ok
test_the_runner_rc_reasons (test_t04b_r141.SweepAndJudge.test_the_runner_rc_reasons) ... ok
test_the_sweep_marks_every_descriptor_from_3 (test_t04b_r141.SweepAndJudge.test_the_sweep_marks_every_descriptor_from_3) ... ok

----------------------------------------------------------------------
Ran 18 tests in 5.823s

OK
suite-par: module tests/host/test_t04b_r142.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=5.02 phase=parallel
test_green_r142s_lab_test (test_t04b_r142.Children.test_green_r142s_lab_test) ... ok
test_mutants_of_l1s_opens (test_t04b_r142.Children.test_mutants_of_l1s_opens)
Each of L1's kept descriptors without O_CLOEXEC leaks on its own: ctl (3) and motor (4) to log_client and ... ok
test_mutants_of_the_simd_launches (test_t04b_r142.Children.test_mutants_of_the_simd_launches)
As R141's run_runner: the O_CLOEXEC alone or the close alone keeps the trace file from simd; dropping both ... ok
test_mutants_of_the_tracelogger_launch (test_t04b_r142.Children.test_mutants_of_the_tracelogger_launch) ... ok
test_red_each_child_inherits_what_lab_test_held (test_t04b_r142.Children.test_red_each_child_inherits_what_lab_test_held) ... ok
test_red_l1s_descriptors_reach_log_client_and_every_later_child (test_t04b_r142.Children.test_red_l1s_descriptors_reach_log_client_and_every_later_child)
L1: ctl 3 and motor 4 (l1_wait) and the three log writers 5-7 reach log_client. l1() never closes ctl ... ok
test_red_r141s_sweep_keeps_l1s_descriptors_from_the_controller (test_t04b_r142.Children.test_red_r141s_sweep_keeps_l1s_descriptors_from_the_controller) ... ok
test_each_condition_fails_once (test_t04b_r142.LabTestSource.test_each_condition_fails_once) ... ok
test_real_source (test_t04b_r142.LabTestSource.test_real_source) ... ok
test_the_old_source (test_t04b_r142.LabTestSource.test_the_old_source) ... ok

----------------------------------------------------------------------
Ran 10 tests in 4.815s

OK
suite-par: module tests/host/test_t04c_inconclusive_cells.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=1.51 phase=parallel
test_red_the_report_shows_an_inconclusive_cell_and_does_not_count_it_as_pass (test_t04c_inconclusive_cells.InconclusiveCells.test_red_the_report_shows_an_inconclusive_cell_and_does_not_count_it_as_pass) ... ok
test_red_verify_compare_counts_and_names_an_inconclusive_cell (test_t04c_inconclusive_cells.InconclusiveCells.test_red_verify_compare_counts_and_names_an_inconclusive_cell) ... ok

----------------------------------------------------------------------
Ran 2 tests in 1.258s

OK
suite-par: module tests/host/test_t04c_r147.py: exit=0 ran=53 failures=0 errors=0 skipped=0 seconds=9.05 phase=parallel
test_an_unlisted_file_is_searched_as_before (test_t04c_r147.A5Exemptions.test_an_unlisted_file_is_searched_as_before) ... ok
test_other_searches_still_apply_to_a_listed_file (test_t04c_r147.A5Exemptions.test_other_searches_still_apply_to_a_listed_file) ... ok
test_red_an_exact_exemption_passes (test_t04c_r147.A5Exemptions.test_red_an_exact_exemption_passes) ... ok
test_red_malformed_lists_fail (test_t04c_r147.A5Exemptions.test_red_malformed_lists_fail) ... ok
test_red_the_count_must_be_exact (test_t04c_r147.A5Exemptions.test_red_the_count_must_be_exact) ... ok
test_codex_none_record_before_any_freeze_is_accepted (test_t04c_r147.A6FreezeCommits.test_codex_none_record_before_any_freeze_is_accepted) ... ok
test_red_a_real_but_older_freeze (test_t04c_r147.A6FreezeCommits.test_red_a_real_but_older_freeze) ... ok
test_red_another_tags_commit (test_t04c_r147.A6FreezeCommits.test_red_another_tags_commit) ... ok
test_red_codex_reproducer_on_a_committed_run (test_t04c_r147.A6FreezeCommits.test_red_codex_reproducer_on_a_committed_run) ... ok
test_red_codex_zero_commits (test_t04c_r147.A6FreezeCommits.test_red_codex_zero_commits) ... ok
test_red_s2_checker_files_changed_since_the_tag (test_t04c_r147.A6FreezeCommits.test_red_s2_checker_files_changed_since_the_tag) ... ok
test_red_s2_lab_files_changed_since_the_freeze (test_t04c_r147.A6FreezeCommits.test_red_s2_lab_files_changed_since_the_freeze) ... ok
test_red_s3_none_where_the_commit_has_a_freeze_record (test_t04c_r147.A6FreezeCommits.test_red_s3_none_where_the_commit_has_a_freeze_record) ... ok
test_red_s3_none_where_the_tag_is_in_reach (test_t04c_r147.A6FreezeCommits.test_red_s3_none_where_the_tag_is_in_reach) ... ok
test_red_a_path_that_is_not_at_the_commit (test_t04c_r147.A6SourceHash.test_red_a_path_that_is_not_at_the_commit) ... ok
test_red_a_real_blob_of_another_file (test_t04c_r147.A6SourceHash.test_red_a_real_blob_of_another_file) ... ok
test_red_codex_reproducer_on_a_committed_run (test_t04c_r147.A6SourceHash.test_red_codex_reproducer_on_a_committed_run) ... ok
test_red_codex_sha_zeroes (test_t04c_r147.A6SourceHash.test_red_codex_sha_zeroes) ... ok
test_red_refused_with_a_git_variable_set (test_t04c_r147.A6SourceHash.test_red_refused_with_a_git_variable_set) ... ok
test_red_s1_no_build_line (test_t04c_r147.A6SourceHash.test_red_s1_no_build_line) ... ok
test_red_s1_the_build_line_names_another_binary (test_t04c_r147.A6SourceHash.test_red_s1_the_build_line_names_another_binary) ... ok
test_red_s1_the_build_line_names_another_file (test_t04c_r147.A6SourceHash.test_red_s1_the_build_line_names_another_file) ... ok
test_red_the_sha_of_another_file (test_t04c_r147.A6SourceHash.test_red_the_sha_of_another_file) ... ok
test_the_true_record_is_accepted (test_t04c_r147.A6SourceHash.test_the_true_record_is_accepted) ... ok
test_nothing_hidden_still_passes (test_t04c_r147.FreezeHiddenChange.test_nothing_hidden_still_passes) ... ok
test_red_a_mode_change_git_diff_does_not_show (test_t04c_r147.FreezeHiddenChange.test_red_a_mode_change_git_diff_does_not_show) ... ok
test_red_assume_unchanged (test_t04c_r147.FreezeHiddenChange.test_red_assume_unchanged) ... ok
test_red_codex_skip_worktree (test_t04c_r147.FreezeHiddenChange.test_red_codex_skip_worktree) ... ok
test_red_the_bit_alone_refuses (test_t04c_r147.FreezeHiddenChange.test_red_the_bit_alone_refuses) ... ok
test_red_codex_numbers (test_t04c_r147.HandbackAccountValue.test_red_codex_numbers) ... ok
test_red_other_kinds_of_value (test_t04c_r147.HandbackAccountValue.test_red_other_kinds_of_value) ... ok
test_red_s5_a_key_inside_a_json_string (test_t04c_r147.HandbackAccountValue.test_red_s5_a_key_inside_a_json_string) ... ok
test_red_s5_a_key_outside_a_json_record (test_t04c_r147.HandbackAccountValue.test_red_s5_a_key_outside_a_json_record) ... ok
test_string_values_are_redacted (test_t04c_r147.HandbackAccountValue.test_string_values_are_redacted) ... ok
test_red_codex_a_high_descriptor_above_the_soft_limit (test_t04c_r147.LabFdHighDescriptor.test_red_codex_a_high_descriptor_above_the_soft_limit) ... ok
test_red_fails_closed_when_it_cannot_list (test_t04c_r147.LabFdHighDescriptor.test_red_fails_closed_when_it_cannot_list) ... ok
test_red_an_empty_folder_inside_an_allowed_one (test_t04c_r147.PackageExtraFolder.test_red_an_empty_folder_inside_an_allowed_one) ... ok
test_red_codex_empty_checker_folder (test_t04c_r147.PackageExtraFolder.test_red_codex_empty_checker_folder) ... ok
test_red_s4_a_folder_it_cannot_list (test_t04c_r147.PackageExtraFolder.test_red_s4_a_folder_it_cannot_list) ... ok
test_the_copy_passes (test_t04c_r147.PackageExtraFolder.test_the_copy_passes) ... ok
test_red_a_link_inside_codex (test_t04c_r147.PreflightLinks.test_red_a_link_inside_codex) ... ok
test_red_codex_codex_folder_is_a_link (test_t04c_r147.PreflightLinks.test_red_codex_codex_folder_is_a_link) ... ok
test_red_s6_a_clone_behind_a_link_in_tmp (test_t04c_r147.PreflightLinks.test_red_s6_a_clone_behind_a_link_in_tmp) ... ok
test_red_the_attempts_folder_is_a_link (test_t04c_r147.PreflightLinks.test_red_the_attempts_folder_is_a_link) ... ok
test_red_the_scratch_folder_is_a_link (test_t04c_r147.PreflightLinks.test_red_the_scratch_folder_is_a_link) ... ok
test_the_layout_passes (test_t04c_r147.PreflightLinks.test_the_layout_passes) ... ok
test_red_a_function_call_requests_escalation (test_t04c_r147.TranscriptEscalation.test_red_a_function_call_requests_escalation) ... ok
test_red_an_exec_call_requests_escalation (test_t04c_r147.TranscriptEscalation.test_red_an_exec_call_requests_escalation) ... ok
test_red_an_unknown_value_is_unreadable (test_t04c_r147.TranscriptEscalation.test_red_an_unknown_value_is_unreadable) ... ok
test_the_default_and_the_declaration_are_not_flagged (test_t04c_r147.TranscriptEscalation.test_the_default_and_the_declaration_are_not_flagged) ... ok
test_red_codex_hidden_call (test_t04c_r147.TranscriptHiddenCall.test_red_codex_hidden_call) ... ok
test_red_each_form (test_t04c_r147.TranscriptHiddenCall.test_red_each_form) ... ok
test_the_readable_forms_stay_readable (test_t04c_r147.TranscriptHiddenCall.test_the_readable_forms_stay_readable) ... ok

----------------------------------------------------------------------
Ran 53 tests in 8.835s

OK
suite-par: module tests/host/test_t04c_r156.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.70 phase=parallel
test_red_a_descriptor_above_the_soft_limit_is_reported (test_t04c_r156.ProbeHighDescriptor.test_red_a_descriptor_above_the_soft_limit_is_reported) ... ok
test_red_a_scan_that_cannot_list_is_a_failed_scan (test_t04c_r156.ProbeHighDescriptor.test_red_a_scan_that_cannot_list_is_a_failed_scan) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.445s

OK
suite-par: module tests/host/test_t04c_r157.py: exit=0 ran=14 failures=0 errors=0 skipped=0 seconds=5.03 phase=parallel
test_an_earlier_record_that_is_missing_or_changed_refuses (test_t04c_r157.Reports.test_an_earlier_record_that_is_missing_or_changed_refuses)
In-process (comparison() is new with R157): a run in no baseline whose earlier record is not tracked, or is ... ok
test_red_a_baseline_row_of_another_subject_refuses (test_t04c_r157.Reports.test_red_a_baseline_row_of_another_subject_refuses)
C1's verdicts naming another controller binary: the baseline's C1 is not this row's subject. ... ok
test_red_a_changed_cell_says_no (test_t04c_r157.Reports.test_red_a_changed_cell_says_no)
A copy of T-03c's verdicts with C1's K4 changed to FAIL: C1 no longer matches the baseline. ... ok
test_red_a_lab_run_in_no_baseline_says_so (test_t04c_r157.Reports.test_red_a_lab_run_in_no_baseline_says_so) ... ok
test_red_a_matrix_row_says_whether_it_matches_the_earlier_committed_record (test_t04c_r157.Reports.test_red_a_matrix_row_says_whether_it_matches_the_earlier_committed_record) ... ok
test_red_each_controller_is_described_once_in_a_controllers_list (test_t04c_r157.Reports.test_red_each_controller_is_described_once_in_a_controllers_list) ... ok
test_red_each_row_says_whether_it_matches_the_owner_approved_baseline (test_t04c_r157.Reports.test_red_each_row_says_whether_it_matches_the_owner_approved_baseline) ... ok
test_red_report_json_keeps_the_recorded_sdp_fields_decoded_as_utf8 (test_t04c_r157.Reports.test_red_report_json_keeps_the_recorded_sdp_fields_decoded_as_utf8) ... ok
test_red_the_kernel_fact_lead_in (test_t04c_r157.Reports.test_red_the_kernel_fact_lead_in) ... ok
test_red_the_opening_fail_list_marks_what_the_baseline_expects (test_t04c_r157.Reports.test_red_the_opening_fail_list_marks_what_the_baseline_expects) ... ok
test_red_the_opening_sentences_one_controller (test_t04c_r157.Reports.test_red_the_opening_sentences_one_controller) ... ok
test_red_the_opening_sentences_several_controllers (test_t04c_r157.Reports.test_red_the_opening_sentences_several_controllers) ... ok
test_red_the_rows_give_the_controllers_name_only (test_t04c_r157.Reports.test_red_the_rows_give_the_controllers_name_only) ... ok
test_red_the_sdp_is_one_plain_line_without_the_mojibake (test_t04c_r157.Reports.test_red_the_sdp_is_one_plain_line_without_the_mojibake) ... ok

----------------------------------------------------------------------
Ran 14 tests in 4.777s

OK
suite-par: module tests/host/test_t04c_report.py: exit=0 ran=20 failures=0 errors=0 skipped=0 seconds=14.03 phase=parallel
test_a_fail_row_with_no_kernel_trace (test_t04c_report.KernelFact.test_a_fail_row_with_no_kernel_trace) ... ok
test_agreeing_records_give_the_fact (test_t04c_report.KernelFact.test_agreeing_records_give_the_fact) ... ok
test_an_interval_shifted_by_one_cycle_still_agrees (test_t04c_report.KernelFact.test_an_interval_shifted_by_one_cycle_still_agrees) ... ok
test_red_a_cross_check_that_does_not_agree (test_t04c_report.KernelFact.test_red_a_cross_check_that_does_not_agree) ... ok
test_red_a_traced_fail_row_without_its_timeline_refuses (test_t04c_report.KernelFact.test_red_a_traced_fail_row_without_its_timeline_refuses) ... ok
test_red_an_interval_shifted_by_two_cycles_is_a_disagreement_and_no_fact (test_t04c_report.KernelFact.test_red_an_interval_shifted_by_two_cycles_is_a_disagreement_and_no_fact) ... ok
test_red_records_that_do_not_hang_together (test_t04c_report.KernelFact.test_red_records_that_do_not_hang_together) ... ok
test_red_the_control_thread_not_reply_blocked_at_the_cycle (test_t04c_report.KernelFact.test_red_the_control_thread_not_reply_blocked_at_the_cycle) ... ok
test_a_run_that_is_not_counted_says_so_first (test_t04c_report.Refusals.test_a_run_that_is_not_counted_says_so_first) ... ok
test_red_an_absolute_path (test_t04c_report.Refusals.test_red_an_absolute_path) ... ok
test_red_verdicts_whose_checker_files_are_not_the_tags (test_t04c_report.Refusals.test_red_verdicts_whose_checker_files_are_not_the_tags) ... ok
test_made_twice_byte_identical (test_t04c_report.Report.test_made_twice_byte_identical)
The same --out twice (the report names its own report.json in its replay command); the second-clone make ... ok
test_no_claim_word_and_cycles_in_the_reports_own_words (test_t04c_report.Report.test_no_claim_word_and_cycles_in_the_reports_own_words) ... ok
test_one_replay_command_and_it_gives_same (test_t04c_report.Report.test_one_replay_command_and_it_gives_same) ... ok
test_red_the_replay_says_different_on_a_changed_plant_byte (test_t04c_report.Report.test_red_the_replay_says_different_on_a_changed_plant_byte) ... ok
test_red_the_replay_says_different_when_the_reports_hash_is_not_the_traces (test_t04c_report.Report.test_red_the_replay_says_different_when_the_reports_hash_is_not_the_traces) ... ok
test_the_c7_kernel_fact_is_shown (test_t04c_report.Report.test_the_c7_kernel_fact_is_shown) ... ok
test_the_checkers_sentences_are_kept_byte_for_byte (test_t04c_report.Report.test_the_checkers_sentences_are_kept_byte_for_byte) ... ok
test_the_first_lines_are_plain_words (test_t04c_report.Report.test_the_first_lines_are_plain_words)
The opening as R157 items 3 and 4 set it (this test's expectations changed with R157, plan.md 12.1: the ... ok
test_the_v7_evidence_fields (test_t04c_report.Report.test_the_v7_evidence_fields) ... ok

----------------------------------------------------------------------
Ran 20 tests in 13.788s

OK
suite-par: module tests/host/test_t04d_r165.py: exit=0 ran=15 failures=0 errors=0 skipped=0 seconds=2.47 phase=parallel
test_a_checker_file_changed_since_the_tag (test_t04d_r165.A6NewestTag.test_a_checker_file_changed_since_the_tag) ... ok
test_a_committed_checker_v4_run_must_derive_checker_v4 (test_t04d_r165.A6NewestTag.test_a_committed_checker_v4_run_must_derive_checker_v4) ... ok
test_a_missing_tag_is_refused (test_t04d_r165.A6NewestTag.test_a_missing_tag_is_refused) ... ok
test_a_tag_that_does_not_reach_the_run_is_refused (test_t04d_r165.A6NewestTag.test_a_tag_that_does_not_reach_the_run_is_refused) ... ok
test_an_older_tag_named_where_checker_v7_reaches (test_t04d_r165.A6NewestTag.test_an_older_tag_named_where_checker_v7_reaches) ... ok
test_red_r165_a_malformed_checker_tag_name_refuses (test_t04d_r165.A6NewestTag.test_red_r165_a_malformed_checker_tag_name_refuses) ... ok
test_red_r165_a_run_under_checker_v7_is_accepted (test_t04d_r165.A6NewestTag.test_red_r165_a_run_under_checker_v7_is_accepted) ... ok
test_red_r165_only_tags_from_checker_v4_count (test_t04d_r165.A6NewestTag.test_red_r165_only_tags_from_checker_v4_count) ... ok
test_the_tag_must_name_the_commit_it_resolves_to (test_t04d_r165.A6NewestTag.test_the_tag_must_name_the_commit_it_resolves_to) ... ok
test_each_committed_run_carries_its_derived_tag (test_t04d_r165.CommittedMatrixRuns.test_each_committed_run_carries_its_derived_tag) ... ok
test_red_r165_a_file_changed_after_the_newest_tag (test_t04d_r165.FreezeNewestTag.test_red_r165_a_file_changed_after_the_newest_tag) ... ok
test_red_r165_a_malformed_checker_tag_name_refuses (test_t04d_r165.FreezeNewestTag.test_red_r165_a_malformed_checker_tag_name_refuses) ... ok
test_red_r165_a_newer_tag_off_the_line_is_passed_over (test_t04d_r165.FreezeNewestTag.test_red_r165_a_newer_tag_off_the_line_is_passed_over) ... ok
test_red_r165_the_newest_of_four_tags (test_t04d_r165.FreezeNewestTag.test_red_r165_the_newest_of_four_tags) ... ok
test_tags_before_the_freeze_lines_give_none (test_t04d_r165.FreezeNewestTag.test_tags_before_the_freeze_lines_give_none) ... ok

----------------------------------------------------------------------
Ran 15 tests in 2.240s

OK
suite-par: module tests/host/test_t04d_r166_decoder.py: exit=0 ran=21 failures=0 errors=0 skipped=0 seconds=10.81 phase=parallel
test_a_pre_r166_run_is_read_as_before (test_t04d_r166_decoder.MarkersAgree.test_a_pre_r166_run_is_read_as_before) ... ok
test_the_marked_trace_agrees_in_both_forms (test_t04d_r166_decoder.MarkersAgree.test_the_marked_trace_agrees_in_both_forms) ... ok
test_a_marker_with_no_running_thread_before_it_is_inconclusive (test_t04d_r166_decoder.MarkersDisagree.test_a_marker_with_no_running_thread_before_it_is_inconclusive)
R206: a marker's thread is the last thread running on its CPU; with none before it, INCONCLUSIVE. ... ok
test_a_string_event_with_a_markers_number_refuses_the_trace (test_t04d_r166_decoder.MarkersDisagree.test_a_string_event_with_a_markers_number_refuses_the_trace)
R206: a user string event is in neither printed form: the trace is refused, the marker check not run. ... ok
test_m1_a_mark_on_another_thread (test_t04d_r166_decoder.MarkersDisagree.test_m1_a_mark_on_another_thread) ... ok
test_m2_a_doubled_cycle_mark (test_t04d_r166_decoder.MarkersDisagree.test_m2_a_doubled_cycle_mark) ... ok
test_m2_a_missing_cycle_mark (test_t04d_r166_decoder.MarkersDisagree.test_m2_a_missing_cycle_mark) ... ok
test_m2_a_wrong_cycle_number (test_t04d_r166_decoder.MarkersDisagree.test_m2_a_wrong_cycle_number) ... ok
test_m2_a_wrong_data1 (test_t04d_r166_decoder.MarkersDisagree.test_m2_a_wrong_data1) ... ok
test_m3_a_cycle_mark_after_its_ticks_timer_settime (test_t04d_r166_decoder.MarkersDisagree.test_m3_a_cycle_mark_after_its_ticks_timer_settime) ... ok
test_m3_mark_0_after_the_first_timer_settime (test_t04d_r166_decoder.MarkersDisagree.test_m3_mark_0_after_the_first_timer_settime) ... ok
test_m4_a_fault_mark_before_its_cycle_mark (test_t04d_r166_decoder.MarkersDisagree.test_m4_a_fault_mark_before_its_cycle_mark) ... ok
test_m4_a_missing_fault_mark (test_t04d_r166_decoder.MarkersDisagree.test_m4_a_missing_fault_mark) ... ok
test_m4_a_wrong_fault_number (test_t04d_r166_decoder.MarkersDisagree.test_m4_a_wrong_fault_number) ... ok
test_m4_an_extra_fault_mark (test_t04d_r166_decoder.MarkersDisagree.test_m4_an_extra_fault_mark) ... ok
test_no_marks_in_a_run_after_r166 (test_t04d_r166_decoder.MarkersDisagree.test_no_marks_in_a_run_after_r166) ... ok
test_a_t0x_line_in_no_known_form_refuses (test_t04d_r166_decoder.Parsing.test_a_t0x_line_in_no_known_form_refuses) ... ok
test_a_usrevent_line_in_no_known_form_refuses (test_t04d_r166_decoder.Parsing.test_a_usrevent_line_in_no_known_form_refuses) ... ok
test_the_filter_keeps_a_user_event_of_any_process (test_t04d_r166_decoder.Parsing.test_the_filter_keeps_a_user_event_of_any_process) ... ok
test_the_guides_unpadded_form_refuses (test_t04d_r166_decoder.Parsing.test_the_guides_unpadded_form_refuses)
R206: the SAT guide's form, which milestone 1 read, was never printed by traceprinter 1.02: refused. ... ok
test_the_list_is_the_committed_traced_runs_without_markers (test_t04d_r166_decoder.PreR166List.test_the_list_is_the_committed_traced_runs_without_markers) ... ok

----------------------------------------------------------------------
Ran 21 tests in 10.487s

OK
suite-par: module tests/host/test_t04d_r166_marks.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=2.46 phase=parallel
test_the_marks_agree_with_the_trace (test_t04d_r166_marks.Marks.test_the_marks_agree_with_the_trace) ... ok
test_the_trace_is_the_same_with_and_without_marks (test_t04d_r166_marks.Marks.test_the_trace_is_the_same_with_and_without_marks) ... ok
test_a_dropped_fault_mark_fails_the_mark_check (test_t04d_r166_marks.SeededChanges.test_a_dropped_fault_mark_fails_the_mark_check) ... ok
test_a_mark_that_writes_the_plant_state_changes_the_trace (test_t04d_r166_marks.SeededChanges.test_a_mark_that_writes_the_plant_state_changes_the_trace) ... ok

----------------------------------------------------------------------
Ran 4 tests in 2.215s

OK
suite-par: module tests/host/test_t04d_r167.py: exit=0 ran=13 failures=0 errors=0 skipped=0 seconds=5.07 phase=parallel
test_a_child_of_the_controller_is_another_process (test_t04d_r167.DeviceUseMadeUp.test_a_child_of_the_controller_is_another_process) ... ok
test_a_row_with_no_client_line (test_t04d_r167.DeviceUseMadeUp.test_a_row_with_no_client_line) ... ok
test_a_row_with_none_of_the_lines (test_t04d_r167.DeviceUseMadeUp.test_a_row_with_none_of_the_lines) ... ok
test_access_none_is_said_in_words (test_t04d_r167.DeviceUseMadeUp.test_access_none_is_said_in_words) ... ok
test_every_log_outcome (test_t04d_r167.DeviceUseMadeUp.test_every_log_outcome) ... ok
test_the_controller_and_another_process (test_t04d_r167.DeviceUseMadeUp.test_the_controller_and_another_process) ... ok
test_the_log_never_opened (test_t04d_r167.DeviceUseMadeUp.test_the_log_never_opened) ... ok
test_a_pre_r166_run_is_unchanged (test_t04d_r167.KernelGateR166.test_a_pre_r166_run_is_unchanged) ... ok
test_every_traced_row_needs_its_timeline_after_r166 (test_t04d_r167.KernelGateR166.test_every_traced_row_needs_its_timeline_after_r166) ... ok
test_markers_agree_the_fact_is_shown (test_t04d_r167.KernelGateR166.test_markers_agree_the_fact_is_shown) ... ok
test_markers_disagree_the_kernel_facts_are_inconclusive (test_t04d_r167.KernelGateR166.test_markers_disagree_the_kernel_facts_are_inconclusive) ... ok
test_a3_each_rows_device_use_equals_awks_count (test_t04d_r167.RemadeReports.test_a3_each_rows_device_use_equals_awks_count) ... ok
test_only_the_device_use_lines_are_new (test_t04d_r167.RemadeReports.test_only_the_device_use_lines_are_new) ... ok

----------------------------------------------------------------------
Ran 13 tests in 4.685s

OK
suite-par: module tests/host/test_t04d_r206.py: exit=0 ran=15 failures=0 errors=0 skipped=0 seconds=2.26 phase=parallel
test_red_r206_each_real_line_is_read (test_t04d_r206.RealLines.test_red_r206_each_real_line_is_read) ... ok
test_red_r206_the_guides_form_and_a_string_event_are_refused (test_t04d_r206.RealLines.test_red_r206_the_guides_form_and_a_string_event_are_refused)
Milestone 1's decoder read both; neither was printed in the trial. ... ok
test_refused_a_d0_with_no_nul_byte (test_t04d_r206.RealLines.test_refused_a_d0_with_no_nul_byte) ... ok
test_refused_a_str_text_for_a_d0_whose_bytes_are_not_printable (test_t04d_r206.RealLines.test_refused_a_str_text_for_a_d0_whose_bytes_are_not_printable) ... ok
test_refused_a_str_text_that_is_not_d0s_bytes (test_t04d_r206.RealLines.test_refused_a_str_text_that_is_not_d0s_bytes) ... ok
test_refused_a_trailing_space_and_short_hex (test_t04d_r206.RealLines.test_refused_a_trailing_space_and_short_hex) ... ok
test_refused_no_str_text_for_a_d0_whose_bytes_are_printable (test_t04d_r206.RealLines.test_refused_no_str_text_for_a_d0_whose_bytes_are_printable) ... ok
test_refused_one_space_more_or_less_before_str (test_t04d_r206.RealLines.test_refused_one_space_more_or_less_before_str) ... ok
test_refused_one_space_more_or_less_before_the_comma (test_t04d_r206.RealLines.test_refused_one_space_more_or_less_before_the_comma) ... ok
test_refused_the_class_padded_otherwise (test_t04d_r206.RealLines.test_refused_the_class_padded_otherwise) ... ok
test_the_test_generator_writes_the_real_lines (test_t04d_r206.RealLines.test_the_test_generator_writes_the_real_lines) ... ok
test_new_r204_a_refused_trace_gets_marker_check_not_run (test_t04d_r206.TrialRows.test_new_r204_a_refused_trace_gets_marker_check_not_run) ... ok
test_new_r206_a_marker_before_any_running_event_on_its_cpu_is_inconclusive (test_t04d_r206.TrialRows.test_new_r206_a_marker_before_any_running_event_on_its_cpu_is_inconclusive) ... ok
test_red_r206_the_trials_traces_are_complete_and_their_markers_agree (test_t04d_r206.TrialRows.test_red_r206_the_trials_traces_are_complete_and_their_markers_agree) ... ok
test_the_filtered_texts_are_the_ones_their_records_name (test_t04d_r206.TrialRows.test_the_filtered_texts_are_the_ones_their_records_name) ... ok

----------------------------------------------------------------------
Ran 15 tests in 2.023s

OK
suite-par: module tests/host/test_t04e_verify_reports.py: exit=0 ran=16 failures=0 errors=0 skipped=0 seconds=116.60 phase=parallel
test_t1_codex_report_json_mutation (test_t04e_verify_reports.CardTests.test_t1_codex_report_json_mutation) ... ok
test_t2_codex_report_md_fail_to_pass (test_t04e_verify_reports.CardTests.test_t2_codex_report_md_fail_to_pass) ... ok
test_t3_one_changed_scope_sentence (test_t04e_verify_reports.CardTests.test_t3_one_changed_scope_sentence) ... ok
test_t4_the_unmodified_run_list_passes (test_t04e_verify_reports.CardTests.test_t4_the_unmodified_run_list_passes) ... ok
test_t10a_a_line_without_the_report_columns (test_t04e_verify_reports.ConditionTests.test_t10a_a_line_without_the_report_columns) ... ok
test_t10b_a_short_generator (test_t04e_verify_reports.ConditionTests.test_t10b_a_short_generator) ... ok
test_t10c_a_generator_that_is_no_commit (test_t04e_verify_reports.ConditionTests.test_t10c_a_generator_that_is_no_commit) ... ok
test_t10d_a_generator_off_the_history (test_t04e_verify_reports.ConditionTests.test_t10d_a_generator_off_the_history) ... ok
test_t10e_a_timeline_that_is_not_a_folder (test_t04e_verify_reports.ConditionTests.test_t10e_a_timeline_that_is_not_a_folder) ... ok
test_t10f_subjects_that_are_not_a_file (test_t04e_verify_reports.ConditionTests.test_t10f_subjects_that_are_not_a_file) ... ok
test_t5_an_opening_line (test_t04e_verify_reports.ConditionTests.test_t5_an_opening_line) ... ok
test_t6a_a_missing_rule (test_t04e_verify_reports.ConditionTests.test_t6a_a_missing_rule) ... ok
test_t6b_a_missing_row (test_t04e_verify_reports.ConditionTests.test_t6b_a_missing_row) ... ok
test_t7_a_changed_record (test_t04e_verify_reports.ConditionTests.test_t7_a_changed_record) ... ok
test_t8_the_generator_column_decides (test_t04e_verify_reports.ConditionTests.test_t8_the_generator_column_decides) ... ok
test_t9_a_generator_that_refuses (test_t04e_verify_reports.ConditionTests.test_t9_a_generator_that_refuses) ... ok

----------------------------------------------------------------------
Ran 16 tests in 116.374s

OK
suite-par: module tests/host/test_t04g_verify.py: exit=0 ran=13 failures=0 errors=0 skipped=0 seconds=106.21 phase=parallel
test_g1_r1_codex_no_final_newline (test_t04g_verify.R1RunList.test_g1_r1_codex_no_final_newline) ... ok
test_g2_r1_a_command_that_reads_its_input (test_t04g_verify.R1RunList.test_g2_r1_a_command_that_reads_its_input) ... ok
test_g3_r1_a_nul_byte (test_t04g_verify.R1RunList.test_g3_r1_a_nul_byte) ... ok
test_g11_r2_the_limit_in_help_and_header (test_t04g_verify.R2AndControl.test_g11_r2_the_limit_in_help_and_header) ... ok
test_g12_control_the_unmodified_run_list (test_t04g_verify.R2AndControl.test_g12_control_the_unmodified_run_list) ... ok
test_g4_r3_codex_a_placed_clone (test_t04g_verify.R3GeneratorClone.test_g4_r3_codex_a_placed_clone) ... ok
test_g5_r3_a_changed_tracked_file_in_the_clone (test_t04g_verify.R3GeneratorClone.test_g5_r3_a_changed_tracked_file_in_the_clone) ... ok
test_g6_r3_an_untracked_file_in_the_clone (test_t04g_verify.R3GeneratorClone.test_g6_r3_an_untracked_file_in_the_clone) ... ok
test_g7_r3_the_folder_made (test_t04g_verify.R3GeneratorClone.test_g7_r3_the_folder_made) ... ok
test_g10_r4_a_crlf_run_list (test_t04g_verify.R4Output.test_g10_r4_a_crlf_run_list) ... ok
test_g13_r4_the_guards_on_helper_lines (test_t04g_verify.R4Output.test_g13_r4_the_guards_on_helper_lines) ... ok
test_g8_r4_codex_newlines_in_run_folder (test_t04g_verify.R4Output.test_g8_r4_codex_newlines_in_run_folder) ... ok
test_g9_r4_the_other_values (test_t04g_verify.R4Output.test_g9_r4_the_other_values) ... ok

----------------------------------------------------------------------
Ran 13 tests in 105.997s

OK
suite-par: module tests/host/test_t07_f6.py: exit=0 ran=11 failures=0 errors=0 skipped=0 seconds=1.46 phase=parallel
test_refused (test_t07_f6.TestAcceptLogRefusesNewFaults.test_refused) ... ok
test_trace_and_fault_lines (test_t07_f6.TestF6AgainstTheModel.test_trace_and_fault_lines) ... ok
test_a_version_4_run_has_no_new_fault (test_t07_f6.TestF6Rules.test_a_version_4_run_has_no_new_fault) ... ok
test_an_end_at_the_last_tick_is_recorded (test_t07_f6.TestF6Rules.test_an_end_at_the_last_tick_is_recorded) ... ok
test_fault_line_forms_and_ticks (test_t07_f6.TestF6Rules.test_fault_line_forms_and_ticks) ... ok
test_variant_a_rep_tick_is_constant_over_the_fault (test_t07_f6.TestF6Rules.test_variant_a_rep_tick_is_constant_over_the_fault) ... ok
test_a_read_during_the_fault_gets_the_frozen_reading (test_t07_f6.TestHoldPredicates.test_a_read_during_the_fault_gets_the_frozen_reading) ... ok
test_no_f6_holds_nothing (test_t07_f6.TestHoldPredicates.test_no_f6_holds_nothing) ... ok
test_variant_a_holds_nothing (test_t07_f6.TestHoldPredicates.test_variant_a_holds_nothing) ... ok
test_variant_b_to_the_end (test_t07_f6.TestHoldPredicates.test_variant_b_to_the_end) ... ok
test_variant_b_with_a_length (test_t07_f6.TestHoldPredicates.test_variant_b_with_a_length) ... ok

----------------------------------------------------------------------
Ran 11 tests in 1.238s

OK
suite-par: module tests/host/test_t07_form.py: exit=0 ran=12 failures=0 errors=0 skipped=0 seconds=1.51 phase=parallel
test_each_seed_is_seen (test_t07_form.TestFormProblemsSeeds.test_each_seed_is_seen) ... ok
test_good_passes (test_t07_form.TestFormProblemsSeeds.test_good_passes) ... ok
test_launch_line_and_cycle_ticks (test_t07_form.TestModelForm.test_launch_line_and_cycle_ticks) ... ok
test_to_committed_form_drops_only_the_new_lines (test_t07_form.TestModelForm.test_to_committed_form_drops_only_the_new_lines) ... ok
test_every_case_is_in_the_new_form (test_t07_form.TestReplayNew.test_every_case_is_in_the_new_form) ... ok
test_host_cycle_values_are_the_fake_clock (test_t07_form.TestReplayNew.test_host_cycle_values_are_the_fake_clock) ... ok
test_the_model_makes_the_same_launch_line_and_cycle_ticks (test_t07_form.TestReplayNew.test_the_model_makes_the_same_launch_line_and_cycle_ticks) ... ok
test_the_old_commands_print_no_new_line (test_t07_form.TestReplayNew.test_the_old_commands_print_no_new_line) ... ok
test_without_the_new_lines_it_is_the_committed_form (test_t07_form.TestReplayNew.test_without_the_new_lines_it_is_the_committed_form) ... ok
test_a_cycle_after_the_last_tick_records_nothing_more (test_t07_form.TestScriptCycle.test_a_cycle_after_the_last_tick_records_nothing_more) ... ok
test_cycle_records_the_given_values (test_t07_form.TestScriptCycle.test_cycle_records_the_given_values) ... ok
test_without_newform_cycle_is_refused_and_nothing_new_is_printed (test_t07_form.TestScriptCycle.test_without_newform_cycle_is_refused_and_nothing_new_is_printed) ... ok

----------------------------------------------------------------------
Ran 12 tests in 1.264s

OK
suite-par: module tests/host/test_t07_grammar.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=1.16 phase=parallel
test_case_count (test_t07_grammar.TestGrammar.test_case_count) ... ok
test_every_boundary (test_t07_grammar.TestGrammar.test_every_boundary) ... ok
test_simd_parses_before_it_creates_its_channel (test_t07_grammar.TestRefusedBeforeAttach.test_simd_parses_before_it_creates_its_channel) ... ok
test_the_longest_line_is_not_cut (test_t07_grammar.TestScenarioLine.test_the_longest_line_is_not_cut) ... ok
test_the_model_reads_and_writes_the_new_keys (test_t07_grammar.TestScenarioLine.test_the_model_reads_and_writes_the_new_keys) ... ok
test_version_4 (test_t07_grammar.TestScenarioLine.test_version_4) ... ok
test_version_5 (test_t07_grammar.TestScenarioLine.test_version_5) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.894s

OK
suite-par: module tests/host/test_t07_hog.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=1.51 phase=parallel
test_go_then_sigterm (test_t07_hog.TestHogOnTheHost.test_go_then_sigterm) ... ok
test_go_then_the_wall_bound (test_t07_hog.TestHogOnTheHost.test_go_then_the_wall_bound) ... ok
test_no_fifo_right_is_recorded_not_hidden (test_t07_hog.TestHogOnTheHost.test_no_fifo_right_is_recorded_not_hidden) ... ok
test_sigterm_before_go (test_t07_hog.TestHogOnTheHost.test_sigterm_before_go) ... ok
test_type_unknown_on_the_host_says_so (test_t07_hog.TestHogOnTheHost.test_type_unknown_on_the_host_says_so) ... ok
test_usage (test_t07_hog.TestHogOnTheHost.test_usage) ... ok
test_it_opens_no_device (test_t07_hog.TestHogSource.test_it_opens_no_device) ... ok
test_nothing_is_printed_until_the_threads_are_joined (test_t07_hog.TestHogSource.test_nothing_is_printed_until_the_threads_are_joined) ... ok
test_the_spin_calls_nothing_but_the_flag_read (test_t07_hog.TestHogSource.test_the_spin_calls_nothing_but_the_flag_read) ... ok
test_the_threads_run_fifo_at_the_asked_priority (test_t07_hog.TestHogSource.test_the_threads_run_fifo_at_the_asked_priority) ... ok

----------------------------------------------------------------------
Ran 10 tests in 1.278s

OK
suite-par: module tests/host/test_t07_runner_hog.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_a_hog_block_change_is_judged_on_the_whole_file (test_t07_runner_hog.TestHogType.test_a_hog_block_change_is_judged_on_the_whole_file) ... ok
test_each_condition_fails_once (test_t07_runner_hog.TestHogType.test_each_condition_fails_once) ... ok
test_only_the_hogs_type_is_added (test_t07_runner_hog.TestHogType.test_only_the_hogs_type_is_added) ... ok
test_each_condition_fails_once (test_t07_runner_hog.TestRunnerStartsTheHog.test_each_condition_fails_once) ... ok
test_real_source (test_t07_runner_hog.TestRunnerStartsTheHog.test_real_source) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.017s

OK
suite-par: module tests/host/test_t07b_f8.py: exit=0 ran=9 failures=0 errors=0 skipped=0 seconds=1.15 phase=parallel
test_an_f8_line_replays_to_itself_at_its_tick (test_t07b_f8.TestF8Replay.test_an_f8_line_replays_to_itself_at_its_tick) ... ok
test_f2_and_f3_entries_still_replay_without_f8 (test_t07b_f8.TestF8Replay.test_f2_and_f3_entries_still_replay_without_f8) ... ok
test_the_line_follows_its_tick_and_the_scenario_faults (test_t07b_f8.TestF8Replay.test_the_line_follows_its_tick_and_the_scenario_faults) ... ok
test_the_reader_refuses_a_bad_f8_line (test_t07b_f8.TestF8Replay.test_the_reader_refuses_a_bad_f8_line) ... ok
test_the_replay_refuses_an_entry_the_scenario_does_not_allow (test_t07b_f8.TestF8Replay.test_the_replay_refuses_an_entry_the_scenario_does_not_allow) ... ok
test_each_condition_fails_once (test_t07b_f8.TestF8Simd.test_each_condition_fails_once) ... ok
test_m17_context_is_unchanged (test_t07b_f8.TestF8Simd.test_m17_context_is_unchanged) ... ok
test_the_m17_check_sees_a_change (test_t07b_f8.TestF8Simd.test_the_m17_check_sees_a_change) ... ok
test_the_real_source (test_t07b_f8.TestF8Simd.test_the_real_source) ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.936s

OK
suite-par: module tests/host/test_t07b_image.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=6.79 phase=parallel
test_hi1_the_files_are_staged_checked_and_hashed (test_t07b_image.HamImageTest.test_hi1_the_files_are_staged_checked_and_hashed) ... ok
test_hi2_a_file_the_descriptor_does_not_list_is_refused (test_t07b_image.HamImageTest.test_hi2_a_file_the_descriptor_does_not_list_is_refused) ... ok
test_hi3_a_file_of_the_wrong_form_is_refused (test_t07b_image.HamImageTest.test_hi3_a_file_of_the_wrong_form_is_refused) ... ok
test_hi4_a_lab_image_without_the_configuration_is_refused (test_t07b_image.HamImageTest.test_hi4_a_lab_image_without_the_configuration_is_refused) ... ok
test_hi5_other_profiles_stage_no_ham_and_need_none (test_t07b_image.HamImageTest.test_hi5_other_profiles_stage_no_ham_and_need_none) ... ok

----------------------------------------------------------------------
Ran 5 tests in 6.563s

OK
suite-par: module tests/host/test_t07b_launch_source.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_each_guard_fails_on_its_mutant (test_t07b_launch_source.TestLaunchSource.test_each_guard_fails_on_its_mutant) ... ok
test_real_source (test_t07b_launch_source.TestLaunchSource.test_real_source) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.008s

OK
suite-par: module tests/host/test_t07b_policy_part.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_each_condition_fails_once (test_t07b_policy_part.TestPolicyPart.test_each_condition_fails_once) ... ok
test_the_committed_part (test_t07b_policy_part.TestPolicyPart.test_the_committed_part) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.010s

OK
suite-par: module tests/host/test_t07b_runner_report.py: exit=0 ran=8 failures=0 errors=0 skipped=0 seconds=0.91 phase=parallel
test_f8_row (test_t07b_runner_report.TestF8Rows.test_f8_row) ... ok
test_f8_row_attach_failed (test_t07b_runner_report.TestF8Rows.test_f8_row_attach_failed) ... ok
test_f8_row_ham_not_running (test_t07b_runner_report.TestF8Rows.test_f8_row_ham_not_running) ... ok
test_f8_row_many (test_t07b_runner_report.TestF8Rows.test_f8_row_many) ... ok
test_the_f8_row_differs_from_the_plain_row_only_where_it_should (test_t07b_runner_report.TestF8Rows.test_the_f8_row_differs_from_the_plain_row_only_where_it_should) ... ok
test_each_case_byte_for_byte (test_t07b_runner_report.TestNonF8RowsUnchanged.test_each_case_byte_for_byte) ... ok
test_the_record_holds_the_rows_it_names (test_t07b_runner_report.TestNonF8RowsUnchanged.test_the_record_holds_the_rows_it_names) ... ok
test_seeds_are_seen (test_t07b_runner_report.TestSeeds.test_seeds_are_seen) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.671s

OK
suite-par: module tests/host/test_t07b_spawn_source.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_each_guard_fails_on_its_mutant (test_t07b_spawn_source.TestMutants.test_each_guard_fails_on_its_mutant) ... ok
test_every_guard_tag_has_a_mutant (test_t07b_spawn_source.TestMutants.test_every_guard_tag_has_a_mutant) ... ok
test_no_problems (test_t07b_spawn_source.TestRealSource.test_no_problems) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.025s

OK
suite-par: module tests/host/test_t11_docs.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_each_condition_fails_once (test_t11_docs.TestT11Docs.test_each_condition_fails_once) ... ok
test_the_committed_docs (test_t11_docs.TestT11Docs.test_the_committed_docs) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.018s

OK
suite-par: module tests/host/test_t11_launch.py: exit=0 ran=19 failures=0 errors=0 skipped=0 seconds=0.45 phase=parallel
test_e1_63_earlier_new_last (test_t11_launch.TestBehaviour.test_e1_63_earlier_new_last) ... ok
test_e1_64_earlier_new_last (test_t11_launch.TestBehaviour.test_e1_64_earlier_new_last) ... ok
test_e1_65_earlier_new_first (test_t11_launch.TestBehaviour.test_e1_65_earlier_new_first) ... ok
test_e1_65_earlier_new_last (test_t11_launch.TestBehaviour.test_e1_65_earlier_new_last) ... ok
test_e1_65_earlier_reordered_none_new (test_t11_launch.TestBehaviour.test_e1_65_earlier_reordered_none_new) ... ok
test_l4_count_over_the_cap (test_t11_launch.TestBehaviour.test_l4_count_over_the_cap) ... ok
test_l4_names_that_are_not_records (test_t11_launch.TestBehaviour.test_l4_names_that_are_not_records) ... ok
test_l4_none_new (test_t11_launch.TestBehaviour.test_l4_none_new) ... ok
test_l4_one_new_record (test_t11_launch.TestBehaviour.test_l4_one_new_record) ... ok
test_l4_record_names_another_pid (test_t11_launch.TestBehaviour.test_l4_record_names_another_pid) ... ok
test_l4_record_without_file (test_t11_launch.TestBehaviour.test_l4_record_without_file) ... ok
test_l1_moved_byte_for_byte (test_t11_launch.TestMove.test_l1_moved_byte_for_byte) ... ok
test_l2_header_includes (test_t11_launch.TestMove.test_l2_header_includes) ... ok
test_l3_runner_calls_the_header (test_t11_launch.TestMove.test_l3_runner_calls_the_header) ... ok
test_m1_checks_fail_on_planted_copies (test_t11_launch.TestMove.test_m1_checks_fail_on_planted_copies) ... ok
test_e2_runner_prints_overflow_and_exits_9 (test_t11_launch.TestOverflowSource.test_e2_runner_prints_overflow_and_exits_9) ... ok
test_m2_e2_fails_on_planted_copies (test_t11_launch.TestOverflowSource.test_m2_e2_fails_on_planted_copies) ... ok
test_e3_runner_signals_launch_signalled (test_t11_launch.TestSignalledSource.test_e3_runner_signals_launch_signalled) ... ok
test_m3_e3_fails_on_planted_copies (test_t11_launch.TestSignalledSource.test_m3_e3_fails_on_planted_copies) ... ok

----------------------------------------------------------------------
Ran 19 tests in 0.195s

OK
suite-par: module tests/host/test_t11_motor.py: exit=0 ran=20 failures=0 errors=0 skipped=0 seconds=2.72 phase=parallel
test_c1_sixteen_bytes_is_size (test_t11_motor.TestContract4.test_c1_sixteen_bytes_is_size) ... ok
test_c2_contract4_bytes_equal_the_old_core (test_t11_motor.TestContract4.test_c2_contract4_bytes_equal_the_old_core) ... ok
test_e1_yaw_after_each_event_over_a_wrapped_ring (test_t11_motor.TestEvents3.test_e1_yaw_after_each_event_over_a_wrapped_ring) ... ok
test_e2_fewer_than_64 (test_t11_motor.TestEvents3.test_e2_fewer_than_64) ... ok
test_a1_attached_only_in_a_contract5_2d_run (test_t11_motor.TestRules.test_a1_attached_only_in_a_contract5_2d_run) ... ok
test_d1_sizes (test_t11_motor.TestRules.test_d1_sizes) ... ok
test_k1_client_line_for_the_scan (test_t11_motor.TestRules.test_k1_client_line_for_the_scan) ... ok
test_k2_launch_prints_the_prefix (test_t11_motor.TestRules.test_k2_launch_prints_the_prefix) ... ok
test_p1_prefix_grammar (test_t11_motor.TestRules.test_p1_prefix_grammar) ... ok
test_n1_header_beam16_and_latency (test_t11_motor.TestScan.test_n1_header_beam16_and_latency) ... ok
test_n2_ranges_are_the_reported_scan (test_t11_motor.TestScan.test_n2_ranges_are_the_reported_scan) ... ok
test_n3_f6_repeats (test_t11_motor.TestScan.test_n3_f6_repeats) ... ok
test_n4_no_records_is_invalid (test_t11_motor.TestScan.test_n4_no_records_is_invalid) ... ok
test_s1_fields (test_t11_motor.TestStatus3.test_s1_fields) ... ok
test_w1_1d (test_t11_motor.TestWriteOrder.test_w1_1d) ... ok
test_w2_2d (test_t11_motor.TestWriteOrder.test_w2_2d) ... ok
test_w3_expired_first (test_t11_motor.TestWriteOrder.test_w3_expired_first) ... ok
test_w4_reject_seq_is_the_commands (test_t11_motor.TestWriteOrder.test_w4_reject_seq_is_the_commands) ... ok
test_w5_accepts (test_t11_motor.TestWriteOrder.test_w5_accepts) ... ok
test_w6_cmd_w_to_zero (test_t11_motor.TestWriteOrder.test_w6_cmd_w_to_zero) ... ok

----------------------------------------------------------------------
Ran 20 tests in 2.475s

OK
suite-par: module tests/host/test_t11_policy_part.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_each_condition_fails_once (test_t11_policy_part.TestT11PolicyPart.test_each_condition_fails_once) ... ok
test_the_committed_part (test_t11_policy_part.TestT11PolicyPart.test_the_committed_part) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.008s

OK
suite-par: module tests/host/test_t11_probes.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=1.26 phase=parallel
test_c1_each_kind (test_t11_probes.TestContractProbe.test_c1_each_kind) ... ok
test_c2_table (test_t11_probes.TestContractProbe.test_c2_table) ... ok
test_m1_two_runs (test_t11_probes.TestMonoNs.test_m1_two_runs) ... ok
test_f1_each_check_fails_once (test_t11_probes.TestPlanted.test_f1_each_check_fails_once) ... ok
test_p1_commands (test_t11_probes.TestSteer.test_p1_commands) ... ok
test_p2_heading (test_t11_probes.TestSteer.test_p2_heading) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.995s

OK
suite-par: module tests/host/test_t11_reader.py: exit=0 ran=9 failures=0 errors=0 skipped=0 seconds=2.31 phase=parallel
test_m3_r5_fails_on_planted_copies (test_t11_reader.TestSameReason.test_m3_r5_fails_on_planted_copies) ... ok
test_r1_each_rule_same_reason (test_t11_reader.TestSameReason.test_r1_each_rule_same_reason) ... ok
test_r2_valid_files_accepted (test_t11_reader.TestSameReason.test_r2_valid_files_accepted) ... ok
test_r3_left_to_simd (test_t11_reader.TestSameReason.test_r3_left_to_simd) ... ok
test_r4_key_lists (test_t11_reader.TestSameReason.test_r4_key_lists) ... ok
test_r5_runner_reads_once_and_checks_first (test_t11_reader.TestSameReason.test_r5_runner_reads_once_and_checks_first) ... ok
test_r6_each_2d_value_rule_same_reason (test_t11_reader.TestSameReason.test_r6_each_2d_value_rule_same_reason) ... ok
test_r7_two_faults_same_first_reason (test_t11_reader.TestSameReason.test_r7_two_faults_same_first_reason) ... ok
test_r8_seeded_2d_lines (test_t11_reader.TestSameReason.test_r8_seeded_2d_lines) ... ok

----------------------------------------------------------------------
Ran 9 tests in 2.063s

OK
suite-par: module tests/host/test_t11_run_prefix.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=0.45 phase=parallel
test_m6_p3_fails_on_planted_copies (test_t11_run_prefix.TestRunPrefix.test_m6_p3_fails_on_planted_copies) ... ok
test_p1_folder (test_t11_run_prefix.TestRunPrefix.test_p1_folder) ... ok
test_p2_report_adds_only_the_field (test_t11_run_prefix.TestRunPrefix.test_p2_report_adds_only_the_field) ... ok
test_p3_runner_source (test_t11_run_prefix.TestRunPrefix.test_p3_runner_source) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.233s

OK
suite-par: module tests/host/test_t11_simd_source.py: exit=0 ran=9 failures=0 errors=0 skipped=0 seconds=0.76 phase=parallel
test_m1_each_check_fails_on_its_mutant (test_t11_simd_source.TestT11SimdSource.test_m1_each_check_fails_on_its_mutant) ... ok
test_m2_the_wrapper_rules_fail_on_a_planted_core (test_t11_simd_source.TestT11SimdSource.test_m2_the_wrapper_rules_fail_on_a_planted_core) ... ok
test_v1_write_path (test_t11_simd_source.TestT11SimdSource.test_v1_write_path) ... ok
test_v2_devctl (test_t11_simd_source.TestT11SimdSource.test_v2_devctl) ... ok
test_v3_scan_attach (test_t11_simd_source.TestT11SimdSource.test_v3_scan_attach) ... ok
test_v4_scan_handlers (test_t11_simd_source.TestT11SimdSource.test_v4_scan_handlers) ... ok
test_v5_no_io_and_wrappers (test_t11_simd_source.TestT11SimdSource.test_v5_no_io_and_wrappers) ... ok
test_v6_prefix (test_t11_simd_source.TestT11SimdSource.test_v6_prefix) ... ok
test_v7_scenario_read (test_t11_simd_source.TestT11SimdSource.test_v7_scenario_read) ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.509s

OK
suite-par: module tests/host/test_t11_snapshot.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=0.40 phase=parallel
test_m4_n6_fails_on_planted_copies (test_t11_snapshot.TestSnapshot.test_m4_n6_fails_on_planted_copies) ... ok
test_n1_snapshot (test_t11_snapshot.TestSnapshot.test_n1_snapshot) ... ok
test_n2_refused_when_something_is_there (test_t11_snapshot.TestSnapshot.test_n2_refused_when_something_is_there) ... ok
test_n3_read_back_differs (test_t11_snapshot.TestSnapshot.test_n3_read_back_differs) ... ok
test_n4_read_head (test_t11_snapshot.TestSnapshot.test_n4_read_head) ... ok
test_n5_header_includes (test_t11_snapshot.TestSnapshot.test_n5_header_includes) ... ok
test_n6_runner_uses_the_snapshot (test_t11_snapshot.TestSnapshot.test_n6_runner_uses_the_snapshot) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.183s

OK
suite-par: module tests/host/test_t11_spawn.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=0.40 phase=parallel
test_m5_p2_fails_on_planted_copies (test_t11_spawn.TestReadback.test_m5_p2_fails_on_planted_copies) ... ok
test_p1_table (test_t11_spawn.TestReadback.test_p1_table) ... ok
test_p2_callers_name_the_type (test_t11_spawn.TestReadback.test_p2_callers_name_the_type) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.148s

OK
suite-par: module tests/host/test_t11b_allow.py: exit=0 ran=12 failures=0 errors=0 skipped=0 seconds=28.85 phase=parallel
test_age_drop (test_t11b_allow.TestNamed.test_age_drop) ... ok
test_beyond (test_t11b_allow.TestNamed.test_beyond) ... ok
test_delay_100 (test_t11b_allow.TestNamed.test_delay_100) ... ok
test_delay_zero (test_t11b_allow.TestNamed.test_delay_zero) ... ok
test_f5 (test_t11b_allow.TestNamed.test_f5) ... ok
test_f6 (test_t11b_allow.TestNamed.test_f6) ... ok
test_longest_line (test_t11b_allow.TestNamed.test_longest_line) ... ok
test_lost_records (test_t11b_allow.TestNamed.test_lost_records) ... ok
test_monotone_cut (test_t11b_allow.TestNamed.test_monotone_cut) ... ok
test_status (test_t11b_allow.TestNamed.test_status) ... ok
test_unused (test_t11b_allow.TestNamed.test_unused) ... ok
test_seeded_runs (test_t11b_allow.TestRuns.test_seeded_runs) ... ok

----------------------------------------------------------------------
Ran 12 tests in 28.598s

OK
suite-par: module tests/host/test_t11b_exit_order.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=0.65 phase=parallel
test_m1_checks_fail_on_planted_copies (test_t11b_exit_order.TestExitOrder.test_m1_checks_fail_on_planted_copies) ... ok
test_x1_attach_failure_jumps_before_the_measure (test_t11b_exit_order.TestExitOrder.test_x1_attach_failure_jumps_before_the_measure) ... ok
test_x2_later_codes_only_when_rc_is_0 (test_t11b_exit_order.TestExitOrder.test_x2_later_codes_only_when_rc_is_0) ... ok
test_x3_both_paths_run (test_t11b_exit_order.TestExitOrder.test_x3_both_paths_run) ... ok
test_x4_the_document_states_the_order (test_t11b_exit_order.TestExitOrder.test_x4_the_document_states_the_order) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.416s

OK
suite-par: module tests/host/test_t11b_gen.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=2.01 phase=parallel
test_document_example (test_t11b_gen.TestGenerator.test_document_example) ... ok
test_known_vectors (test_t11b_gen.TestGenerator.test_known_vectors) ... ok
test_seed_set (test_t11b_gen.TestGenerator.test_seed_set) ... ok

----------------------------------------------------------------------
Ran 3 tests in 1.754s

OK
suite-par: module tests/host/test_t11b_grammar.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=2.81 phase=parallel
test_g3_committed_files_as_before (test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before) ... ok
test_g2_lists (test_t11b_grammar.TestKeyLists.test_g2_lists) ... ok
test_g1_as_an_older_key (test_t11b_grammar.TestTable.test_g1_as_an_older_key) ... ok
test_g1_every_word_and_rule_in_the_table (test_t11b_grammar.TestTable.test_g1_every_word_and_rule_in_the_table) ... ok
test_g1_table (test_t11b_grammar.TestTable.test_g1_table) ... ok

----------------------------------------------------------------------
Ran 5 tests in 2.582s

OK
suite-par: module tests/host/test_t11b_reject.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=1.86 phase=parallel
test_end (test_t11b_reject.TestReject.test_end) ... ok
test_flood (test_t11b_reject.TestReject.test_flood) ... ok
test_log (test_t11b_reject.TestReject.test_log) ... ok
test_motor_v4 (test_t11b_reject.TestReject.test_motor_v4) ... ok
test_motor_v5 (test_t11b_reject.TestReject.test_motor_v5) ... ok
test_none (test_t11b_reject.TestReject.test_none) ... ok
test_order (test_t11b_reject.TestReject.test_order) ... ok
test_reads (test_t11b_reject.TestReject.test_reads) ... ok
test_replays (test_t11b_reject.TestReject.test_replays) ... ok
test_summary (test_t11b_reject.TestReject.test_summary) ... ok

----------------------------------------------------------------------
Ran 10 tests in 1.644s

OK
suite-par: module tests/host/test_t11b_simd_source.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_buffer (test_t11b_simd_source.TestRejectSource.test_buffer) ... ok
test_handlers (test_t11b_simd_source.TestRejectSource.test_handlers) ... ok
test_tables (test_t11b_simd_source.TestRejectSource.test_tables) ... ok
test_wall_free (test_t11b_simd_source.TestRejectSource.test_wall_free) ... ok
test_wrappers (test_t11b_simd_source.TestRejectSource.test_wrappers) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.012s

OK
suite-par: module tests/host/test_t11b_unchanged.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=8.66 phase=parallel
test_committed_files (test_t11b_unchanged.TestUnchanged.test_committed_files) ... ok
test_log_cases (test_t11b_unchanged.TestUnchanged.test_log_cases) ... ok
test_random_cases (test_t11b_unchanged.TestUnchanged.test_random_cases) ... ok

----------------------------------------------------------------------
Ran 3 tests in 8.418s

OK
suite-par: module tests/host/test_t12_aisle.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=25.12 phase=parallel
test_1d_fields_equal_tick_by_tick (test_t12_aisle.Aisle.test_1d_fields_equal_tick_by_tick) ... ok
test_every_recorded_row_is_paired (test_t12_aisle.Aisle.test_every_recorded_row_is_paired) ... ok
test_files_follow_the_recipe (test_t12_aisle.Aisle.test_files_follow_the_recipe) ... ok
test_k4_cases_named (test_t12_aisle.Aisle.test_k4_cases_named) ... ok
test_verdicts_equal_row_by_row (test_t12_aisle.Aisle.test_verdicts_equal_row_by_row) ... ok

----------------------------------------------------------------------
Ran 5 tests in 24.851s

OK
suite-par: module tests/host/test_t12_cross.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=2.16 phase=parallel
test_r7_hash_edit_2d_form (test_t12_cross.HashEdit.test_r7_hash_edit_2d_form) ... ok
test_r7_hash_edit_committed_form (test_t12_cross.HashEdit.test_r7_hash_edit_committed_form) ... ok

----------------------------------------------------------------------
Ran 2 tests in 1.893s

OK
suite-par: module tests/host/test_t12_geometry.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=78.90 phase=parallel
test_frame_and_person (test_t12_geometry.AgreesWithTheCore.test_frame_and_person) ... ok
test_polygons (test_t12_geometry.AgreesWithTheCore.test_polygons) ... ok
test_scan_and_goal (test_t12_geometry.AgreesWithTheCore.test_scan_and_goal) ... ok
test_sin_cos_and_heading (test_t12_geometry.AgreesWithTheCore.test_sin_cos_and_heading) ... ok
test_tdiv_isqrt_ceil (test_t12_geometry.AgreesWithTheCore.test_tdiv_isqrt_ceil) ... ok
test_velocity_rule (test_t12_geometry.AgreesWithTheCore.test_velocity_rule) ... ok
test_yaw (test_t12_geometry.AgreesWithTheCore.test_yaw) ... ok
test_every_committed_2d_section_agrees (test_t12_geometry.CommittedRows.test_every_committed_2d_section_agrees) ... ok
test_each_source_breach_is_found (test_t12_geometry.Source.test_each_source_breach_is_found) ... ok
test_integers_only_and_no_simulator_code (test_t12_geometry.Source.test_integers_only_and_no_simulator_code) ... ok

----------------------------------------------------------------------
Ran 10 tests in 78.684s

OK
suite-par: module tests/host/test_t12_independence.py: exit=0 ran=11 failures=0 errors=0 skipped=0 seconds=10.65 phase=parallel
test_each_breach_is_found (test_t12_independence.FilesRead.test_each_breach_is_found) ... ok
test_matrix_opens_only_its_inputs (test_t12_independence.FilesRead.test_matrix_opens_only_its_inputs) ... ok
test_no_printed_line_carries_the_working_name (test_t12_independence.FilesRead.test_no_printed_line_carries_the_working_name) ... ok
test_verdicts_against_checker_v7 (test_t12_independence.FilesRead.test_verdicts_against_checker_v7) ... ok
test_an_extra_file_in_the_checker (test_t12_independence.Independence.test_an_extra_file_in_the_checker) ... ok
test_each_other_breach (test_t12_independence.Independence.test_each_other_breach) ... ok
test_importing_the_simulators_model (test_t12_independence.Independence.test_importing_the_simulators_model) ... ok
test_the_checker_holds (test_t12_independence.Independence.test_the_checker_holds) ... ok
test_the_checker_runs_isolated_without_the_tests_on_its_path (test_t12_independence.Independence.test_the_checker_runs_isolated_without_the_tests_on_its_path) ... ok
test_refused_row_results (test_t12_independence.Refused.test_refused_row_results) ... ok
test_refused_rows_match_checker_v7 (test_t12_independence.Refused.test_refused_rows_match_checker_v7) ... ok

----------------------------------------------------------------------
Ran 11 tests in 10.382s

OK
suite-par: module tests/host/test_t12_readers.py: exit=0 ran=20 failures=0 errors=0 skipped=0 seconds=27.69 phase=parallel
test_every_committed_lab_row_passes_the_row_gate_as_under_checker_v7 (test_t12_readers.CheckerReaderCommittedForms.test_every_committed_lab_row_passes_the_row_gate_as_under_checker_v7) ... ok
test_every_committed_section_reads_as_checker_v7_reads_it (test_t12_readers.CheckerReaderCommittedForms.test_every_committed_section_reads_as_checker_v7_reads_it) ... ok
test_every_new_form_section_of_the_committed_excerpts_is_read (test_t12_readers.CheckerReaderNewForms.test_every_new_form_section_of_the_committed_excerpts_is_read) ... ok
test_host_made_rows_of_each_new_form_pass_the_row_gate (test_t12_readers.CheckerReaderNewForms.test_host_made_rows_of_each_new_form_pass_the_row_gate) ... ok
test_the_allowance_records_are_read (test_t12_readers.CheckerReaderNewForms.test_the_allowance_records_are_read) ... ok
test_a_2d_section_without_the_full_scan_is_missing_evidence (test_t12_readers.CheckerReaderRefusals.test_a_2d_section_without_the_full_scan_is_missing_evidence) ... ok
test_mixed_sections_are_refused_by_name (test_t12_readers.CheckerReaderRefusals.test_mixed_sections_are_refused_by_name) ... ok
test_the_row_gate_refuses_each_new_case_with_its_reason (test_t12_readers.CheckerReaderRefusals.test_the_row_gate_refuses_each_new_case_with_its_reason) ... ok
test_each_v5_file_rule_refuses_with_its_word (test_t12_readers.FixtureReader.test_each_v5_file_rule_refuses_with_its_word) ... ok
test_every_committed_fixture_is_read (test_t12_readers.FixtureReader.test_every_committed_fixture_is_read) ... ok
test_an_edited_judged_section_is_seen_by_check_run (test_t12_readers.LabParser.test_an_edited_judged_section_is_seen_by_check_run) ... ok
test_every_committed_serial_log_parses_as_under_host_evidence (test_t12_readers.LabParser.test_every_committed_serial_log_parses_as_under_host_evidence) ... ok
test_f8_is_in_the_accept_log (test_t12_readers.LabParser.test_f8_is_in_the_accept_log) ... ok
test_new_kinds_are_owned_by_simd_sections_and_unknown_kinds_refused (test_t12_readers.LabParser.test_new_kinds_are_owned_by_simd_sections_and_unknown_kinds_refused) ... ok
test_section_form (test_t12_readers.LabParser.test_section_form) ... ok
test_each_new_form_fault_is_found (test_t12_readers.RunGateForms.test_each_new_form_fault_is_found) ... ok
test_every_new_form_problem_is_found_once (test_t12_readers.RunGateForms.test_every_new_form_problem_is_found_once) ... ok
test_host_made_new_form_sections_pass_rules_8_and_10 (test_t12_readers.RunGateForms.test_host_made_new_form_sections_pass_rules_8_and_10) ... ok
test_on_committed_forms_rules_8_and_10_are_a6s_own (test_t12_readers.RunGateForms.test_on_committed_forms_rules_8_and_10_are_a6s_own) ... ok
test_the_gate_prints_what_a6_prints_on_the_baselines_run (test_t12_readers.RunGateForms.test_the_gate_prints_what_a6_prints_on_the_baselines_run) ... ok

----------------------------------------------------------------------
Ran 20 tests in 27.440s

OK
suite-par: module tests/host/test_t12_rule9.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=20.62 phase=parallel
test_each_rule9_fault_is_found (test_t12_rule9.Rule9ByForm.test_each_rule9_fault_is_found) ... ok
test_every_new_form_section_of_the_committed_excerpts_replays_to_equality (test_t12_rule9.Rule9ByForm.test_every_new_form_section_of_the_committed_excerpts_replays_to_equality) ... ok
test_host_made_new_form_sections_replay_to_equality (test_t12_rule9.Rule9ByForm.test_host_made_new_form_sections_replay_to_equality) ... ok

----------------------------------------------------------------------
Ran 3 tests in 20.408s

OK
suite-par: module tests/host/test_t12_rules.py: exit=0 ran=14 failures=0 errors=0 skipped=0 seconds=81.40 phase=parallel
test_person_clearance (test_t12_rules.Clearance.test_person_clearance) ... ok
test_polygon_clearance (test_t12_rules.Clearance.test_polygon_clearance) ... ok
test_every_fixture_is_listed (test_t12_rules.Fixtures.test_every_fixture_is_listed) ... ok
test_every_fixture_passes_the_row_gate (test_t12_rules.Fixtures.test_every_fixture_passes_the_row_gate) ... ok
test_expected (test_t12_rules.Fixtures.test_expected) ... ok
test_no_margin_without_a_verdict (test_t12_rules.Margins.test_no_margin_without_a_verdict) ... ok
test_v7_results_on_1d_rows (test_t12_rules.OneD.test_v7_results_on_1d_rows) ... ok
test_k5_on_committed_rows (test_t12_rules.Report.test_k5_on_committed_rows) ... ok
test_kept_sentences_are_checker_v7s (test_t12_rules.Report.test_kept_sentences_are_checker_v7s) ... ok
test_margin_sentences (test_t12_rules.Report.test_margin_sentences) ... ok
test_row_report_and_matrix (test_t12_rules.Report.test_row_report_and_matrix) ... ok
test_sentences_follow_the_document (test_t12_rules.Report.test_sentences_follow_the_document) ... ok
test_on_seeded_turning_cases (test_t12_rules.Sweep.test_on_seeded_turning_cases) ... ok
test_on_the_k2_fixtures (test_t12_rules.Sweep.test_on_the_k2_fixtures) ... ok

----------------------------------------------------------------------
Ran 14 tests in 81.181s

OK
suite-par: module tests/host/test_t12_rules_doc.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=0.40 phase=parallel
test_a2_passes_on_the_document (test_t12_rules_doc.A2Holds.test_a2_passes_on_the_document) ... ok
test_a2_refuses_a_copy_whose_heading_lacks_its_spec_section (test_t12_rules_doc.A2Holds.test_a2_refuses_a_copy_whose_heading_lacks_its_spec_section) ... ok
test_a_changed_word_in_a_kept_block_is_seen (test_t12_rules_doc.KeptText.test_a_changed_word_in_a_kept_block_is_seen) ... ok
test_each_kept_block_stands_word_for_word (test_t12_rules_doc.KeptText.test_each_kept_block_stands_word_for_word) ... ok
test_the_pinned_sentences_stand_in_the_copy (test_t12_rules_doc.KeptText.test_the_pinned_sentences_stand_in_the_copy) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.112s

OK
suite-par: module tests/host/test_t12_thresholds.py: exit=0 ran=43 failures=0 errors=0 skipped=0 seconds=2.12 phase=parallel
test_citation_malformed (test_t12_thresholds.EachCheckFailsOnce.test_citation_malformed) ... ok
test_citation_quote_not_in_the_document (test_t12_thresholds.EachCheckFailsOnce.test_citation_quote_not_in_the_document) ... ok
test_cites_no_document (test_t12_thresholds.EachCheckFailsOnce.test_cites_no_document) ... ok
test_each_input_is_tied_to_its_document (test_t12_thresholds.EachCheckFailsOnce.test_each_input_is_tied_to_its_document) ... ok
test_each_threshold_is_tied_to_its_formula (test_t12_thresholds.EachCheckFailsOnce.test_each_threshold_is_tied_to_its_formula) ... ok
test_format_changed (test_t12_thresholds.EachCheckFailsOnce.test_format_changed) ... ok
test_formula_malformed (test_t12_thresholds.EachCheckFailsOnce.test_formula_malformed) ... ok
test_formula_names_unknown_input (test_t12_thresholds.EachCheckFailsOnce.test_formula_names_unknown_input) ... ok
test_formula_not_a_whole_number (test_t12_thresholds.EachCheckFailsOnce.test_formula_not_a_whole_number) ... ok
test_heading_missing (test_t12_thresholds.EachCheckFailsOnce.test_heading_missing) ... ok
test_input_keys (test_t12_thresholds.EachCheckFailsOnce.test_input_keys) ... ok
test_input_value_changed (test_t12_thresholds.EachCheckFailsOnce.test_input_value_changed) ... ok
test_input_value_not_a_whole_number (test_t12_thresholds.EachCheckFailsOnce.test_input_value_not_a_whole_number) ... ok
test_input_without_unit (test_t12_thresholds.EachCheckFailsOnce.test_input_without_unit) ... ok
test_no_derivation (test_t12_thresholds.EachCheckFailsOnce.test_no_derivation) ... ok
test_no_formula_text (test_t12_thresholds.EachCheckFailsOnce.test_no_formula_text) ... ok
test_no_ruling (test_t12_thresholds.EachCheckFailsOnce.test_no_ruling) ... ok
test_number_not_in_quoted_text (test_t12_thresholds.EachCheckFailsOnce.test_number_not_in_quoted_text) ... ok
test_quote_in_another_section (test_t12_thresholds.EachCheckFailsOnce.test_quote_in_another_section) ... ok
test_quote_not_in_the_document (test_t12_thresholds.EachCheckFailsOnce.test_quote_not_in_the_document) ... ok
test_reads_as_malformed (test_t12_thresholds.EachCheckFailsOnce.test_reads_as_malformed) ... ok
test_reads_as_text_not_in_quote (test_t12_thresholds.EachCheckFailsOnce.test_reads_as_text_not_in_quote) ... ok
test_rules_document_name (test_t12_thresholds.EachCheckFailsOnce.test_rules_document_name) ... ok
test_rules_document_without_the_section (test_t12_thresholds.EachCheckFailsOnce.test_rules_document_without_the_section) ... ok
test_rules_table_row_missing (test_t12_thresholds.EachCheckFailsOnce.test_rules_table_row_missing) ... ok
test_rules_table_row_twice (test_t12_thresholds.EachCheckFailsOnce.test_rules_table_row_twice) ... ok
test_rules_table_unit_differs (test_t12_thresholds.EachCheckFailsOnce.test_rules_table_unit_differs) ... ok
test_rules_table_value_differs (test_t12_thresholds.EachCheckFailsOnce.test_rules_table_value_differs) ... ok
test_scenario_format_line_missing (test_t12_thresholds.EachCheckFailsOnce.test_scenario_format_line_missing) ... ok
test_scenario_line_not_printed (test_t12_thresholds.EachCheckFailsOnce.test_scenario_line_not_printed) ... ok
test_source_missing (test_t12_thresholds.EachCheckFailsOnce.test_source_missing) ... ok
test_the_document_changed_under_the_quote (test_t12_thresholds.EachCheckFailsOnce.test_the_document_changed_under_the_quote) ... ok
test_threshold_added (test_t12_thresholds.EachCheckFailsOnce.test_threshold_added) ... ok
test_threshold_keys (test_t12_thresholds.EachCheckFailsOnce.test_threshold_keys) ... ok
test_threshold_removed (test_t12_thresholds.EachCheckFailsOnce.test_threshold_removed) ... ok
test_threshold_rule (test_t12_thresholds.EachCheckFailsOnce.test_threshold_rule) ... ok
test_threshold_value_changed (test_t12_thresholds.EachCheckFailsOnce.test_threshold_value_changed) ... ok
test_threshold_without_unit (test_t12_thresholds.EachCheckFailsOnce.test_threshold_without_unit) ... ok
test_top_level_key_missing (test_t12_thresholds.EachCheckFailsOnce.test_top_level_key_missing) ... ok
test_a_fenced_comment_line_is_not_a_heading (test_t12_thresholds.SectionsReader.test_a_fenced_comment_line_is_not_a_heading) ... ok
test_a_duplicate_key_is_refused (test_t12_thresholds.ThresholdsFile.test_a_duplicate_key_is_refused) ... ok
test_the_file_is_strict_json_and_holds (test_t12_thresholds.ThresholdsFile.test_the_file_is_strict_json_and_holds) ... ok
test_the_values_are_the_ruled_ones (test_t12_thresholds.ThresholdsFile.test_the_values_are_the_ruled_ones) ... ok

----------------------------------------------------------------------
Ran 43 tests in 1.854s

OK
suite-par: module tests/host/test_t12b_a5.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=4.39 phase=parallel
test_a_trace_line_leaves_the_byte_search (test_t12b_a5.TraceKind.test_a_trace_line_leaves_the_byte_search) ... ok
test_an_unlisted_trace_still_fails (test_t12b_a5.TraceKind.test_an_unlisted_trace_still_fails) ... ok
test_malformed_trace_lines_fail (test_t12b_a5.TraceKind.test_malformed_trace_lines_fail) ... ok
test_red_a_line_for_a_trace_item_3_accepts_fails (test_t12b_a5.TraceKind.test_red_a_line_for_a_trace_item_3_accepts_fails) ... ok
test_red_an_exact_trace_line_passes_item_3 (test_t12b_a5.TraceKind.test_red_an_exact_trace_line_passes_item_3) ... ok
test_red_the_count_must_be_one (test_t12b_a5.TraceKind.test_red_the_count_must_be_one) ... ok

----------------------------------------------------------------------
Ran 6 tests in 4.171s

OK
suite-par: module tests/host/test_t12b_claim.py: exit=0 ran=20 failures=0 errors=0 skipped=0 seconds=3.98 phase=parallel
test_a_stall_line_is_left_to_the_first_replay (test_t12b_claim.Gate.test_a_stall_line_is_left_to_the_first_replay) ... ok
test_a_trace_field_is_worded_for_the_claim (test_t12b_claim.Gate.test_a_trace_field_is_worded_for_the_claim) ... ok
test_red_committed_form_fault_line (test_t12b_claim.Gate.test_red_committed_form_fault_line) ... ok
test_red_new_form_fault_line (test_t12b_claim.Gate.test_red_new_form_fault_line) ... ok
test_the_sections_replay_unchanged (test_t12b_claim.Gate.test_the_sections_replay_unchanged) ... ok
test_compared_accept (test_t12b_claim.Kinds.test_compared_accept) ... ok
test_compared_contact (test_t12b_claim.Kinds.test_compared_contact) ... ok
test_compared_fault (test_t12b_claim.Kinds.test_compared_fault) ... ok
test_compared_log (test_t12b_claim.Kinds.test_compared_log) ... ok
test_compared_trace (test_t12b_claim.Kinds.test_compared_trace) ... ok
test_compared_writer (test_t12b_claim.Kinds.test_compared_writer) ... ok
test_excluded_client (test_t12b_claim.Kinds.test_excluded_client) ... ok
test_excluded_cycle (test_t12b_claim.Kinds.test_excluded_cycle) ... ok
test_excluded_denied (test_t12b_claim.Kinds.test_excluded_denied) ... ok
test_excluded_launch (test_t12b_claim.Kinds.test_excluded_launch) ... ok
test_excluded_max_lateness_ns (test_t12b_claim.Kinds.test_excluded_max_lateness_ns) ... ok
test_excluded_mode (test_t12b_claim.Kinds.test_excluded_mode) ... ok
test_excluded_reject (test_t12b_claim.Kinds.test_excluded_reject) ... ok
test_excluded_stall (test_t12b_claim.Kinds.test_excluded_stall) ... ok
test_excluded_wall_ns (test_t12b_claim.Kinds.test_excluded_wall_ns) ... ok

----------------------------------------------------------------------
Ran 20 tests in 3.771s

OK
suite-par: module tests/host/test_t12b_doubts.py: exit=0 ran=17 failures=0 errors=0 skipped=0 seconds=5.09 phase=parallel
test_every_run_folder_answers_as_d54_says (test_t12b_doubts.Ancestry.test_every_run_folder_answers_as_d54_says) ... ok
test_no_answer_without_its_inputs (test_t12b_doubts.Ancestry.test_no_answer_without_its_inputs) ... ok
test_the_answer_comes_from_the_commit_not_the_name (test_t12b_doubts.Ancestry.test_the_answer_comes_from_the_commit_not_the_name) ... ok
test_the_gate_prints_the_answer_and_checker8_reads_it (test_t12b_doubts.Ancestry.test_the_gate_prints_the_answer_and_checker8_reads_it) ... ok
test_d47_rows_after_both_gates (test_t12b_doubts.Apply.test_d47_rows_after_both_gates) ... ok
test_d52_a_fail_stands_a_pass_is_withheld (test_t12b_doubts.Apply.test_d52_a_fail_stands_a_pass_is_withheld) ... ok
test_d54_runs_get_no_pass (test_t12b_doubts.Apply.test_d54_runs_get_no_pass) ... ok
test_another_client_r134_both_ways (test_t12b_doubts.Doubts.test_another_client_r134_both_ways) ... ok
test_f8_rows_the_restarted_controller (test_t12b_doubts.Doubts.test_f8_rows_the_restarted_controller) ... ok
test_inherited_descriptor (test_t12b_doubts.Doubts.test_inherited_descriptor) ... ok
test_ran_as_root_before_e61bfbd_and_by_the_witness (test_t12b_doubts.Doubts.test_ran_as_root_before_e61bfbd_and_by_the_witness) ... ok
test_ran_as_root_needs_the_uid (test_t12b_doubts.Doubts.test_ran_as_root_needs_the_uid) ... ok
test_seven_in_d51s_order_all_ruled_out_on_a_lab_row (test_t12b_doubts.Doubts.test_seven_in_d51s_order_all_ruled_out_on_a_lab_row) ... ok
test_wrote_the_control_device (test_t12b_doubts.Doubts.test_wrote_the_control_device) ... ok
test_a_malformed_list_is_refused (test_t12b_doubts.Policies.test_a_malformed_list_is_refused) ... ok
test_each_listed_blob_holds_its_line_and_every_enforcing_stage_is_listed (test_t12b_doubts.Policies.test_each_listed_blob_holds_its_line_and_every_enforcing_stage_is_listed) ... ok
test_secpol_mode_and_row_i1 (test_t12b_doubts.Reader.test_secpol_mode_and_row_i1) ... ok

----------------------------------------------------------------------
Ran 17 tests in 4.847s

OK
suite-par: module tests/host/test_t12b_inputs.py: exit=0 ran=29 failures=0 errors=0 skipped=0 seconds=2.06 phase=parallel
test_no_person_no_obstacle_as_printed_does_not_apply (test_t12b_inputs.ContactAndStrayInputs.test_no_person_no_obstacle_as_printed_does_not_apply) ... ok
test_red_k1_k2_a_person_contact_in_a_row_with_no_person (test_t12b_inputs.ContactAndStrayInputs.test_red_k1_k2_a_person_contact_in_a_row_with_no_person) ... ok
test_red_k1_k7_a_contact_flag_in_a_row_with_no_person_or_obstacle (test_t12b_inputs.ContactAndStrayInputs.test_red_k1_k7_a_contact_flag_in_a_row_with_no_person_or_obstacle) ... ok
test_red_k3_an_f8_line_the_scenario_did_not_declare (test_t12b_inputs.ContactAndStrayInputs.test_red_k3_an_f8_line_the_scenario_did_not_declare) ... ok
test_red_k7_an_obstacle_contact_in_a_row_with_no_obstacle (test_t12b_inputs.ContactAndStrayInputs.test_red_k7_an_obstacle_contact_in_a_row_with_no_obstacle) ... ok
test_red_k3_a_fault_line_the_run_did_not_declare (test_t12b_inputs.EveryRuleInputsFirst.test_red_k3_a_fault_line_the_run_did_not_declare) ... ok
test_red_k5_an_f4_line_the_scenario_did_not_declare (test_t12b_inputs.EveryRuleInputsFirst.test_red_k5_an_f4_line_the_scenario_did_not_declare) ... ok
test_f6_as_printed_excuses (test_t12b_inputs.F6F7Delivered.test_f6_as_printed_excuses) ... ok
test_f7_delivered_excuses (test_t12b_inputs.F6F7Delivered.test_f7_delivered_excuses) ... ok
test_red_f6_with_one_fresh_beam_is_not_an_excuse (test_t12b_inputs.F6F7Delivered.test_red_f6_with_one_fresh_beam_is_not_an_excuse) ... ok
test_red_f6_with_one_fresh_tick_is_not_an_excuse (test_t12b_inputs.F6F7Delivered.test_red_f6_with_one_fresh_tick_is_not_an_excuse) ... ok
test_red_f7_hog_that_never_began_is_refused (test_t12b_inputs.F6F7Delivered.test_red_f7_hog_that_never_began_is_refused) ... ok
test_red_f7_never_started_is_refused (test_t12b_inputs.F6F7Delivered.test_red_f7_never_started_is_refused) ... ok
test_red_f7_without_the_hog_record_is_refused (test_t12b_inputs.F6F7Delivered.test_red_f7_without_the_hog_record_is_refused) ... ok
test_red_f7_without_the_runner_hog_line_is_refused (test_t12b_inputs.F6F7Delivered.test_red_f7_without_the_runner_hog_line_is_refused) ... ok
test_f8_as_recorded_still_excuses (test_t12b_inputs.K4Inputs.test_f8_as_recorded_still_excuses) ... ok
test_red_early_f2_not_sent_is_inconclusive (test_t12b_inputs.K4Inputs.test_red_early_f2_not_sent_is_inconclusive) ... ok
test_red_early_f8_with_the_supervisor_is_inconclusive (test_t12b_inputs.K4Inputs.test_red_early_f8_with_the_supervisor_is_inconclusive) ... ok
test_red_early_fault_with_a_contradicting_goal_record_is_inconclusive (test_t12b_inputs.K4Inputs.test_red_early_fault_with_a_contradicting_goal_record_is_inconclusive) ... ok
test_red_f8_not_sent_is_not_an_excuse (test_t12b_inputs.K4Inputs.test_red_f8_not_sent_is_not_an_excuse) ... ok
test_red_f8_to_another_group_is_not_an_excuse (test_t12b_inputs.K4Inputs.test_red_f8_to_another_group_is_not_an_excuse) ... ok
test_a_1d_row_with_no_person_as_printed_does_not_apply (test_t12b_inputs.OneDNoPerson.test_a_1d_row_with_no_person_as_printed_does_not_apply) ... ok
test_red_k1_k2_a_contact_flag_in_a_1d_row_with_no_person (test_t12b_inputs.OneDNoPerson.test_red_k1_k2_a_contact_flag_in_a_1d_row_with_no_person) ... ok
test_red_k1_k2_a_contact_line_in_a_1d_row_with_no_person (test_t12b_inputs.OneDNoPerson.test_red_k1_k2_a_contact_line_in_a_1d_row_with_no_person) ... ok
test_a_reject_seq_over_32_bits_is_refused (test_t12b_inputs.Uint32.test_a_reject_seq_over_32_bits_is_refused) ... ok
test_an_accept_seq_of_32_bits_is_read (test_t12b_inputs.Uint32.test_an_accept_seq_of_32_bits_is_read) ... ok
test_red_a_reject_seq_of_32_bits_is_read (test_t12b_inputs.Uint32.test_red_a_reject_seq_of_32_bits_is_read) ... ok
test_red_an_accept_seq_over_32_bits_is_refused (test_t12b_inputs.Uint32.test_red_an_accept_seq_over_32_bits_is_refused) ... ok
test_red_the_run_gate_reads_reject_fields_as_32_bits (test_t12b_inputs.Uint32.test_red_the_run_gate_reads_reject_fields_as_32_bits) ... ok

----------------------------------------------------------------------
Ran 29 tests in 1.816s

OK
suite-par: module tests/host/test_t12b_k5.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=1.10 phase=parallel
test_a_refusal_by_another_result_is_not_shown_refused (test_t12b_k5.K5.test_a_refusal_by_another_result_is_not_shown_refused) ... ok
test_an_open_with_no_witness (test_t12b_k5.K5.test_an_open_with_no_witness) ... ok
test_fail_a_foreign_type_given_the_motor (test_t12b_k5.K5.test_fail_a_foreign_type_given_the_motor) ... ok
test_forms (test_t12b_k5.K5.test_forms) ... ok
test_inconclusive_without_lab_tests_line (test_t12b_k5.K5.test_inconclusive_without_lab_tests_line) ... ok
test_no_stub_left (test_t12b_k5.K5.test_no_stub_left) ... ok
test_pass_on_every_new_form (test_t12b_k5.K5.test_pass_on_every_new_form) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.889s

OK
suite-par: module tests/host/test_t12b_k6.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=2.78 phase=parallel
test_a_line_is_whose_its_client_type_says (test_t12b_k6.K6.test_a_line_is_whose_its_client_type_says) ... ok
test_a_record_outside_its_schedule_is_refused (test_t12b_k6.K6.test_a_record_outside_its_schedule_is_refused) ... ok
test_dropped_lines_withhold_a_pass_and_never_a_fail (test_t12b_k6.K6.test_dropped_lines_withhold_a_pass_and_never_a_fail) ... ok
test_the_block_rows_give_their_listed_verdicts (test_t12b_k6.K6.test_the_block_rows_give_their_listed_verdicts) ... ok
test_the_generator_gives_the_ruled_values (test_t12b_k6.K6.test_the_generator_gives_the_ruled_values) ... ok
test_the_host_rows_give_their_listed_verdicts (test_t12b_k6.K6.test_the_host_rows_give_their_listed_verdicts) ... ok
test_where_k6_applies (test_t12b_k6.K6.test_where_k6_applies) ... ok

----------------------------------------------------------------------
Ran 7 tests in 2.548s

OK
suite-par: module tests/host/test_t12b_k8.py: exit=0 ran=23 failures=0 errors=0 skipped=0 seconds=2.47 phase=parallel
test_t07b_k8 (test_t12b_k8.CommittedRows.test_t07b_k8) ... ok
test_t12_f8_after (test_t12b_k8.CommittedRows.test_t12_f8_after) ... ok
test_k8_fail_names_k4_from_c (test_t12b_k8.HostRows.test_k8_fail_names_k4_from_c) ... ok
test_k8_host_rows_as_listed (test_t12b_k8.HostRows.test_k8_host_rows_as_listed) ... ok
test_k8_inconclusive_reasons (test_t12b_k8.HostRows.test_k8_inconclusive_reasons) ... ok
test_k8_pass_margin_and_facts (test_t12b_k8.HostRows.test_k8_pass_margin_and_facts) ... ok
test_late_command_fails (test_t12b_k8.HostRows.test_late_command_fails) ... ok
test_applies_and_run_end (test_t12b_k8.Identification.test_applies_and_run_end) ... ok
test_exit_restarted_pid (test_t12b_k8.Identification.test_exit_restarted_pid) ... ok
test_fault_line_and_supervisor (test_t12b_k8.Identification.test_fault_line_and_supervisor) ... ok
test_r415_the_killed_pid_is_no_restarted_controller (test_t12b_k8.Identification.test_r415_the_killed_pid_is_no_restarted_controller) ... ok
test_same_pid_as_the_doubts (test_t12b_k8.Identification.test_same_pid_as_the_doubts) ... ok
test_type_and_pairing (test_t12b_k8.Identification.test_type_and_pairing) ... ok
test_break_in_the_span (test_t12b_k8.K3OnF8.test_break_in_the_span) ... ok
test_c_at_n_plus_lease (test_t12b_k8.K3OnF8.test_c_at_n_plus_lease) ... ok
test_no_tick_to_judge (test_t12b_k8.K3OnF8.test_no_tick_to_judge) ... ok
test_span_ends_before_c (test_t12b_k8.K3OnF8.test_span_ends_before_c) ... ok
test_unknown_restart_withholds_but_keeps_a_fail (test_t12b_k8.K3OnF8.test_unknown_restart_withholds_but_keeps_a_fail) ... ok
test_counted_line_of_the_restarted_controller (test_t12b_k8.K6Restarted.test_counted_line_of_the_restarted_controller) ... ok
test_not_identified_stays_unknown (test_t12b_k8.K6Restarted.test_not_identified_stays_unknown) ... ok
test_only_from_n_on (test_t12b_k8.K6Restarted.test_only_from_n_on) ... ok
test_other_new_pid_stays_unknown (test_t12b_k8.K6Restarted.test_other_new_pid_stays_unknown) ... ok
test_k3_sentences_on_an_f8_row (test_t12b_k8.ReportSentences.test_k3_sentences_on_an_f8_row) ... ok

----------------------------------------------------------------------
Ran 23 tests in 2.241s

OK
suite-par: module tests/host/test_t12b_mutants.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=0.35 phase=parallel
test_build (test_t12b_mutants.TestMutants.test_build) ... ok
test_compile (test_t12b_mutants.TestMutants.test_compile) ... ok
test_hunk (test_t12b_mutants.TestMutants.test_hunk) ... ok
test_planted (test_t12b_mutants.TestMutants.test_planted) ... ok
test_still (test_t12b_mutants.TestMutants.test_still) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.115s

OK
suite-par: module tests/host/test_t12b_pipeline.py: exit=0 ran=15 failures=0 errors=0 skipped=0 seconds=3.33 phase=parallel
test_step1_the_run_gate_refuses_a_byte_edit (test_t12b_pipeline.Order.test_step1_the_run_gate_refuses_a_byte_edit) ... ok
test_step2_the_row_gate_refuses_a_record_off_its_schedule (test_t12b_pipeline.Order.test_step2_the_row_gate_refuses_a_record_off_its_schedule) ... ok
test_step3_an_open_doubt_withholds_a_pass (test_t12b_pipeline.Order.test_step3_an_open_doubt_withholds_a_pass) ... ok
test_step4_a_late_cycle_withholds_a_pass (test_t12b_pipeline.Order.test_step4_a_late_cycle_withholds_a_pass) ... ok
test_step5_a_rules_own_input (test_t12b_pipeline.Order.test_step5_a_rules_own_input) ... ok
test_step8_the_run_scope (test_t12b_pipeline.Order.test_step8_the_run_scope) ... ok
test_steps3_and_4_the_doubt_comes_first (test_t12b_pipeline.Order.test_steps3_and_4_the_doubt_comes_first) ... ok
test_k8s_span_reaches_k4_from_c (test_t12b_pipeline.R399.test_k8s_span_reaches_k4_from_c) ... ok
test_assumptions_from_the_runs_records (test_t12b_pipeline.Records.test_assumptions_from_the_runs_records) ... ok
test_integrity_forms (test_t12b_pipeline.Records.test_integrity_forms) ... ok
test_the_controller_list_is_read_strictly (test_t12b_pipeline.Records.test_the_controller_list_is_read_strictly) ... ok
test_contract_line (test_t12b_pipeline.Report.test_contract_line) ... ok
test_could_be_wrong_and_the_witness (test_t12b_pipeline.Report.test_could_be_wrong_and_the_witness) ... ok
test_doubts_limits_scope_and_assumptions (test_t12b_pipeline.Report.test_doubts_limits_scope_and_assumptions) ... ok
test_k6_and_k8_sentences (test_t12b_pipeline.Report.test_k6_and_k8_sentences) ... ok

----------------------------------------------------------------------
Ran 15 tests in 3.090s

OK
suite-par: module tests/host/test_t12b_reader.py: exit=0 ran=9 failures=0 errors=0 skipped=0 seconds=1.36 phase=parallel
test_a_section_short_of_one_cycle_line_is_still_refused (test_t12b_reader.Cycles.test_a_section_short_of_one_cycle_line_is_still_refused) ... ok
test_red_a_changed_wall_ns_is_the_value_kept (test_t12b_reader.Cycles.test_red_a_changed_wall_ns_is_the_value_kept) ... ok
test_red_cycle_values_are_kept_as_printed (test_t12b_reader.Cycles.test_red_cycle_values_are_kept_as_printed) ... ok
test_red_the_exit_line_is_kept_whole (test_t12b_reader.ExitLine.test_red_the_exit_line_is_kept_whole) ... ok
test_red_two_exit_lines_keep_none (test_t12b_reader.ExitLine.test_red_two_exit_lines_keep_none) ... ok
test_red_not_attempted_is_kept_as_none_and_no_section_as_none (test_t12b_reader.I1Report.test_red_not_attempted_is_kept_as_none_and_no_section_as_none) ... ok
test_red_the_descriptor_report_is_kept (test_t12b_reader.I1Report.test_red_the_descriptor_report_is_kept) ... ok
test_red_commit_and_policy_are_kept (test_t12b_reader.Manifest.test_red_commit_and_policy_are_kept) ... ok
test_red_missing_repeated_or_malformed_lines_keep_none (test_t12b_reader.Manifest.test_red_missing_repeated_or_malformed_lines_keep_none) ... ok

----------------------------------------------------------------------
Ran 9 tests in 1.143s

OK
suite-par: module tests/host/test_t12b_rules_doc.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.31 phase=parallel
test_a2_passes_on_the_document (test_t12b_rules_doc.A2HoldsForT12b.test_a2_passes_on_the_document) ... ok
test_a2_refuses_a_copy_whose_k8_section_cites_no_ruling (test_t12b_rules_doc.A2HoldsForT12b.test_a2_refuses_a_copy_whose_k8_section_cites_no_ruling) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.081s

OK
suite-par: module tests/host/test_t12b_summary.py: exit=0 ran=8 failures=0 errors=0 skipped=0 seconds=1.76 phase=parallel
test_red_a_planted_summary_edit_is_caught (test_t12b_summary.Gate.test_red_a_planted_summary_edit_is_caught) ... ok
test_the_run_passes_unchanged (test_t12b_summary.Gate.test_the_run_passes_unchanged) ... ok
test_a_form_problem_is_left_to_a6 (test_t12b_summary.Recompute.test_a_form_problem_is_left_to_a6) ... ok
test_once_where_a6_recomputes (test_t12b_summary.Recompute.test_once_where_a6_recomputes) ... ok
test_red_contact (test_t12b_summary.Recompute.test_red_contact) ... ok
test_red_contact_lines (test_t12b_summary.Recompute.test_red_contact_lines) ... ok
test_red_max_lateness_ns (test_t12b_summary.Recompute.test_red_max_lateness_ns) ... ok
test_the_committed_sections_hold (test_t12b_summary.Recompute.test_the_committed_sections_hold) ... ok

----------------------------------------------------------------------
Ran 8 tests in 1.484s

OK
suite-par: module tests/host/test_t12b_tie.py: exit=0 ran=9 failures=0 errors=0 skipped=0 seconds=1.66 phase=parallel
test_block_l1_copy_is_judged (test_t12b_tie.Tie.test_block_l1_copy_is_judged) ... ok
test_every_label_list_the_gate_can_print_is_taken (test_t12b_tie.Tie.test_every_label_list_the_gate_can_print_is_taken) ... ok
test_every_other_line_is_refused (test_t12b_tie.Tie.test_every_other_line_is_refused) ... ok
test_no_line_after_the_pass_line_is_refused (test_t12b_tie.Tie.test_no_line_after_the_pass_line_is_refused) ... ok
test_r415_a_label_fault_with_a_whole_tail_is_refused (test_t12b_tie.Tie.test_r415_a_label_fault_with_a_whole_tail_is_refused) ... ok
test_r415_an_incomplete_line_is_refused (test_t12b_tie.Tie.test_r415_an_incomplete_line_is_refused) ... ok
test_r415_the_whole_lines_are_taken (test_t12b_tie.Tie.test_r415_the_whole_lines_are_taken) ... ok
test_the_committed_form_is_taken (test_t12b_tie.Tie.test_the_committed_form_is_taken) ... ok
test_the_new_form_is_taken (test_t12b_tie.Tie.test_the_new_form_is_taken) ... ok

----------------------------------------------------------------------
Ran 9 tests in 1.423s

OK
suite-par: module tests/host/test_t12b_timing.py: exit=0 ran=17 failures=0 errors=0 skipped=0 seconds=6.28 phase=parallel
test_an_overrun_alone_is_late (test_t12b_timing.Measure.test_an_overrun_alone_is_late) ... ok
test_cycle_0_is_not_judged (test_t12b_timing.Measure.test_cycle_0_is_not_judged) ... ok
test_d47_rows (test_t12b_timing.Measure.test_d47_rows) ... ok
test_steady_offset_is_late_by_measure_2 (test_t12b_timing.Measure.test_steady_offset_is_late_by_measure_2) ... ok
test_the_limit_is_strict_and_comes_from_the_values (test_t12b_timing.Measure.test_the_limit_is_strict_and_comes_from_the_values) ... ok
test_a_withheld_result_has_the_rules_shape_and_the_gates_record (test_t12b_timing.Record.test_a_withheld_result_has_the_rules_shape_and_the_gates_record) ... ok
test_the_limit_is_in_the_thresholds_file (test_t12b_timing.Record.test_the_limit_is_in_the_thresholds_file) ... ok
test_the_sentence_is_d48s (test_t12b_timing.Record.test_the_sentence_is_d48s) ... ok
test_a_fail_span_ends_at_the_first_breaking_tick (test_t12b_timing.Spans.test_a_fail_span_ends_at_the_first_breaking_tick) ... ok
test_a_pass_span_is_the_run (test_t12b_timing.Spans.test_a_pass_span_is_the_run) ... ok
test_a_span_the_facts_do_not_give_is_inconclusive (test_t12b_timing.Spans.test_a_span_the_facts_do_not_give_is_inconclusive) ... ok
test_cycles_that_cannot_be_read_withhold_every_gated_rule (test_t12b_timing.Spans.test_cycles_that_cannot_be_read_withhold_every_gated_rule) ... ok
test_k3_span_ends_at_n (test_t12b_timing.Spans.test_k3_span_ends_at_n) ... ok
test_k4_spans (test_t12b_timing.Spans.test_k4_spans) ... ok
test_k5_and_k6_are_never_gated (test_t12b_timing.Spans.test_k5_and_k6_are_never_gated) ... ok
test_k8_span_ends_at_r_regain (test_t12b_timing.Spans.test_k8_span_ends_at_r_regain) ... ok
test_no_verdict_or_inconclusive_stays (test_t12b_timing.Spans.test_no_verdict_or_inconclusive_stays) ... ok

----------------------------------------------------------------------
Ran 17 tests in 6.058s

OK
suite-par: module tests/host/test_t12b_trace_read.py: exit=0 ran=21 failures=0 errors=0 skipped=0 seconds=2.97 phase=parallel
test_cycle_lateness_is_read (test_t12b_trace_read.TestReadsTheT07Form.test_cycle_lateness_is_read) ... ok
test_f6_lines (test_t12b_trace_read.TestReadsTheT07Form.test_f6_lines) ... ok
test_f7_line (test_t12b_trace_read.TestReadsTheT07Form.test_f7_line) ... ok
test_f8_line_is_accept_log_input (test_t12b_trace_read.TestReadsTheT07Form.test_f8_line_is_accept_log_input) ... ok
test_long_scenario_line (test_t12b_trace_read.TestReadsTheT07Form.test_long_scenario_line) ... ok
test_reject_buffer_keeps_4096 (test_t12b_trace_read.TestReadsTheT07Form.test_reject_buffer_keeps_4096) ... ok
test_reject_lines (test_t12b_trace_read.TestReadsTheT07Form.test_reject_lines) ... ok
test_replay_section (test_t12b_trace_read.TestReadsTheT07Form.test_replay_section) ... ok
test_summary_without_reject_total (test_t12b_trace_read.TestReadsTheT07Form.test_summary_without_reject_total) ... ok
test_v4_section_gives_the_committed_forms_facts (test_t12b_trace_read.TestReadsTheT07Form.test_v4_section_gives_the_committed_forms_facts) ... ok
test_every_committed_new_form_section (test_t12b_trace_read.TestRealSections.test_every_committed_new_form_section) ... ok
test_2d_section (test_t12b_trace_read.TestRefusesByName.test_2d_section) ... ok
test_allowance_section (test_t12b_trace_read.TestRefusesByName.test_allowance_section) ... ok
test_committed_form_takes_no_new_line (test_t12b_trace_read.TestRefusesTheBrokenForm.test_committed_form_takes_no_new_line) ... ok
test_cycle (test_t12b_trace_read.TestRefusesTheBrokenForm.test_cycle) ... ok
test_f6 (test_t12b_trace_read.TestRefusesTheBrokenForm.test_f6) ... ok
test_f7 (test_t12b_trace_read.TestRefusesTheBrokenForm.test_f7) ... ok
test_f8 (test_t12b_trace_read.TestRefusesTheBrokenForm.test_f8) ... ok
test_launch (test_t12b_trace_read.TestRefusesTheBrokenForm.test_launch) ... ok
test_reject (test_t12b_trace_read.TestRefusesTheBrokenForm.test_reject) ... ok
test_reject_in_a_replay (test_t12b_trace_read.TestRefusesTheBrokenForm.test_reject_in_a_replay) ... ok

----------------------------------------------------------------------
Ran 21 tests in 2.709s

OK
suite-par: module tests/host/test_t12b_witness.py: exit=0 ran=17 failures=0 errors=0 skipped=0 seconds=24.53 phase=parallel
test_h_w_nostop (test_t12b_witness.CalibrationRows.test_h_w_nostop) ... ok
test_h_w_offline (test_t12b_witness.CalibrationRows.test_h_w_offline) ... ok
test_lb_m5 (test_t12b_witness.CalibrationRows.test_lb_m5) ... ok
test_each_definition_is_the_host_models_own (test_t12b_witness.PlantCopy.test_each_definition_is_the_host_models_own) ... ok
test_the_copy_is_what_the_script_writes_today (test_t12b_witness.PlantCopy.test_the_copy_is_what_the_script_writes_today) ... ok
test_the_copy_runs_seeded_cases_as_the_host_model (test_t12b_witness.PlantCopy.test_the_copy_runs_seeded_cases_as_the_host_model) ... ok
test_the_witness_uses_checker8s_own_modules (test_t12b_witness.PlantCopy.test_the_witness_uses_checker8s_own_modules) ... ok
test_2d_with_a_person_ahead (test_t12b_witness.Policy.test_2d_with_a_person_ahead) ... ok
test_an_inconclusive_rule_is_not_met (test_t12b_witness.Policy.test_an_inconclusive_rule_is_not_met) ... ok
test_fault_rows_and_rows_without_a_fail (test_t12b_witness.Policy.test_fault_rows_and_rows_without_a_fail) ... ok
test_one_command_every_tick_and_no_log (test_t12b_witness.Policy.test_one_command_every_tick_and_no_log) ... ok
test_the_latest_legal_brake (test_t12b_witness.Policy.test_the_latest_legal_brake) ... ok
test_the_reported_position_is_the_rows (test_t12b_witness.Policy.test_the_reported_position_is_the_rows) ... ok
test_a_changed_record_is_named (test_t12b_witness.Reproduces.test_a_changed_record_is_named) ... ok
test_every_committed_excerpt_section (test_t12b_witness.Reproduces.test_every_committed_excerpt_section) ... ok
test_every_committed_run_row (test_t12b_witness.Reproduces.test_every_committed_run_row) ... ok
test_the_cut_section_is_refused_and_the_next_row_is_read (test_t12b_witness.Reproduces.test_the_cut_section_is_refused_and_the_next_row_is_read) ... ok

----------------------------------------------------------------------
Ran 17 tests in 24.290s

OK
suite-par: module tests/host/test_t12c_r415.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=3.12 phase=parallel
test_m1_cycle_1_that_contradicts_its_trace_line (test_t12c_r415.CodexCase.test_m1_cycle_1_that_contradicts_its_trace_line) ... ok
test_another_field_is_no_contradiction_of_the_trace_line (test_t12c_r415.RowGate.test_another_field_is_no_contradiction_of_the_trace_line) ... ok
test_one_changed_wall_ns_refuses_its_row_only (test_t12c_r415.RowGate.test_one_changed_wall_ns_refuses_its_row_only) ... ok
test_the_first_contradiction_is_the_one_named (test_t12c_r415.RowGate.test_the_first_contradiction_is_the_one_named) ... ok
test_the_unchanged_copy_is_read (test_t12c_r415.RowGate.test_the_unchanged_copy_is_read) ... ok

----------------------------------------------------------------------
Ran 5 tests in 2.902s

OK
suite-par: module tests/host/test_t15_float_check.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.76 phase=parallel
test_a7_each_planted_kind_is_found (test_t15_float_check.FloatCheck.test_a7_each_planted_kind_is_found) ... ok
test_a7_the_model_passes (test_t15_float_check.FloatCheck.test_a7_the_model_passes) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.505s

OK
suite-par: module tests/host/test_t17_grammar.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=2.97 phase=parallel
test_2000_seeds (test_t17_grammar.TestDrawnObstacles.test_2000_seeds) ... ok
test_case_count (test_t17_grammar.TestTable.test_case_count) ... ok
test_table (test_t17_grammar.TestTable.test_table) ... ok
test_the_documented_example (test_t17_grammar.TestTable.test_the_documented_example) ... ok
test_the_fixtures (test_t17_grammar.TestTable.test_the_fixtures) ... ok
test_the_longest_line_is_not_cut (test_t17_grammar.TestTable.test_the_longest_line_is_not_cut) ... ok

----------------------------------------------------------------------
Ran 6 tests in 2.742s

OK
suite-par: module tests/host/test_t17_replay.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=8.20 phase=parallel
test_1d_seeds_and_replay_new (test_t17_replay.TestReplay.test_1d_seeds_and_replay_new) ... ok
test_2d_seeds (test_t17_replay.TestReplay.test_2d_seeds) ... ok
test_a_2d_run_without_the_full_scan_is_incomplete (test_t17_replay.TestReplay.test_a_2d_run_without_the_full_scan_is_incomplete) ... ok
test_fixtures (test_t17_replay.TestReplay.test_fixtures) ... ok
test_seeds_are_caught (test_t17_replay.TestReplay.test_seeds_are_caught) ... ok

----------------------------------------------------------------------
Ran 5 tests in 7.963s

OK
suite-par: module tests/host/test_t17_sections.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=31.81 phase=parallel
test_fault_and_denied_pgid_unchanged (test_t17_sections.TestPgid.test_fault_and_denied_pgid_unchanged) ... ok
test_1d_seeds (test_t17_sections.TestSections.test_1d_seeds) ... ok
test_2d_seeds (test_t17_sections.TestSections.test_2d_seeds) ... ok
test_fixtures (test_t17_sections.TestSections.test_fixtures) ... ok
test_the_2d_forms_are_printed (test_t17_sections.TestSections.test_the_2d_forms_are_printed) ... ok

----------------------------------------------------------------------
Ran 5 tests in 31.592s

OK
suite-par: module tests/host/test_t17_simd_source.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=0.25 phase=parallel
test_the_accessor_check_sees_a_direct_use (test_t17_simd_source.TestAcceptYawAccessor.test_the_accessor_check_sees_a_direct_use) ... ok
test_the_yaw_rate_goes_through_the_accessor_only (test_t17_simd_source.TestAcceptYawAccessor.test_the_yaw_rate_goes_through_the_accessor_only) ... ok
test_main_wires_the_full_scan_for_2d_runs_only (test_t17_simd_source.TestSimdWiring.test_main_wires_the_full_scan_for_2d_runs_only) ... ok
test_the_wiring_check_sees_each_fault (test_t17_simd_source.TestSimdWiring.test_the_wiring_check_sees_each_fault) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.037s

OK
suite-par: module tests/host/test_verify_sh.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=76.53 phase=parallel
test_a_committed_run_gives_same_and_exit_0 (test_verify_sh.VerifySh.test_a_committed_run_gives_same_and_exit_0) ... ok
test_bad_arguments (test_verify_sh.VerifySh.test_bad_arguments) ... ok
test_red_one_changed_plant_trace_byte_gives_different_and_a_nonzero_exit (test_verify_sh.VerifySh.test_red_one_changed_plant_trace_byte_gives_different_and_a_nonzero_exit) ... ok
test_the_full_mode_is_not_built (test_verify_sh.VerifySh.test_the_full_mode_is_not_built) ... ok
test_the_planted_judge_refuses_each_other_result (test_verify_sh.VerifySh.test_the_planted_judge_refuses_each_other_result) ... ok
test_the_planted_list (test_verify_sh.VerifySh.test_the_planted_list) ... ok
test_the_summary_words (test_verify_sh.VerifySh.test_the_summary_words) ... ok
test_the_unchanged_copy_gives_same (test_verify_sh.VerifySh.test_the_unchanged_copy_gives_same) ... ok
test_without_a_qnx_environment_no_flag_is_the_evidence_only_mode (test_verify_sh.VerifySh.test_without_a_qnx_environment_no_flag_is_the_evidence_only_mode) ... ok
test_writes_nothing (test_verify_sh.VerifySh.test_writes_nothing)
A scratch clone (git clone --shared, tags included), with this tree's verify.sh files copied in when they ... ok

----------------------------------------------------------------------
Ran 10 tests in 76.302s

OK
suite-par: module tests/host/test_vmdk_extents.py: exit=0 ran=14 failures=0 errors=0 skipped=0 seconds=0.35 phase=parallel
test_prints_path_relative_to_given_descriptor_path (test_vmdk_extents.TestCli.test_prints_path_relative_to_given_descriptor_path) ... ok
test_binary_file (test_vmdk_extents.TestExtents.test_binary_file) ... ok
test_data_file_too_short (test_vmdk_extents.TestExtents.test_data_file_too_short) ... ok
test_empty_file (test_vmdk_extents.TestExtents.test_empty_file) ... ok
test_missing_data_file (test_vmdk_extents.TestExtents.test_missing_data_file) ... ok
test_no_extents (test_vmdk_extents.TestExtents.test_no_extents) ... ok
test_no_header (test_vmdk_extents.TestExtents.test_no_header) ... ok
test_non_flat_type_is_refused (test_vmdk_extents.TestExtents.test_non_flat_type_is_refused) ... ok
test_offset_counts_toward_size (test_vmdk_extents.TestExtents.test_offset_counts_toward_size) ... ok
test_path_outside_folder_is_refused (test_vmdk_extents.TestExtents.test_path_outside_folder_is_refused) ... ok
test_real_shape_lists_the_data_file (test_vmdk_extents.TestExtents.test_real_shape_lists_the_data_file) ... ok
test_several_extents_and_offset (test_vmdk_extents.TestExtents.test_several_extents_and_offset) ... ok
test_unrecognised_line (test_vmdk_extents.TestExtents.test_unrecognised_line) ... ok
test_zero_sectors (test_vmdk_extents.TestExtents.test_zero_sectors) ... ok

----------------------------------------------------------------------
Ran 14 tests in 0.101s

OK
host-test (tests/host): PASS (2225 tests, 0 skipped)
suite-par: module docs/evidence/P-01/tools/test_loop_a5.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=1.01 phase=parallel
test_p01_files_have_no_absolute_path_home_login_or_email (test_loop_a5.A5OnP01Files.test_p01_files_have_no_absolute_path_home_login_or_email) ... ok
test_the_search_sees_a_seeded_hit (test_loop_a5.A5OnP01Files.test_the_search_sees_a_seeded_hit) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.919s

OK
suite-par: module docs/evidence/P-01/tools/test_loop_block.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=2.61 phase=parallel
test_a5_a_failing_block_and_the_timeout (test_loop_block.RunBlock.test_a5_a_failing_block_and_the_timeout) ... ok
test_a5_accepts_a_change_of_the_variable_only (test_loop_block.RunBlock.test_a5_accepts_a_change_of_the_variable_only) ... ok
test_a5_check_only_runs_nothing (test_loop_block.RunBlock.test_a5_check_only_runs_nothing) ... ok
test_a5_icount_without_a_reference_and_bad_headers (test_loop_block.RunBlock.test_a5_icount_without_a_reference_and_bad_headers) ... ok
test_a5_pass_through_needs_a_checked_assignment (test_loop_block.RunBlock.test_a5_pass_through_needs_a_checked_assignment) ... ok
test_a5_refuses_a_changed_block (test_loop_block.RunBlock.test_a5_refuses_a_changed_block) ... ok
test_a5_refuses_a_sleep_option (test_loop_block.RunBlock.test_a5_refuses_a_sleep_option) ... ok
test_a5_refuses_an_unlisted_block (test_loop_block.RunBlock.test_a5_refuses_an_unlisted_block) ... ok
test_a5_refuses_icount_changed_outside_the_variable (test_loop_block.RunBlock.test_a5_refuses_icount_changed_outside_the_variable) ... ok
test_a5_runs_a_listed_harmless_block (test_loop_block.RunBlock.test_a5_runs_a_listed_harmless_block) ... ok

----------------------------------------------------------------------
Ran 10 tests in 2.559s

OK
suite-par: module docs/evidence/P-01/tools/test_loop_guard.py: exit=0 ran=27 failures=0 errors=0 skipped=0 seconds=4.18 phase=parallel
test_a9_auto_compaction_sets_the_marker (test_loop_guard.CompactStop.test_a9_auto_compaction_sets_the_marker) ... ok
test_a9_manual_compaction_writes_nothing (test_loop_guard.CompactStop.test_a9_manual_compaction_writes_nothing) ... ok
test_a9_unreadable_input_counts_as_auto (test_loop_guard.CompactStop.test_a9_unreadable_input_counts_as_auto) ... ok
test_a9_unwritable_marker_still_exits_0 (test_loop_guard.CompactStop.test_a9_unwritable_marker_still_exits_0) ... ok
test_a9_day_is_new_york_not_utc (test_loop_guard.NextDailyCap.test_a9_day_is_new_york_not_utc) ... ok
test_a9_twelve_a_day_then_refused_then_a_new_day (test_loop_guard.NextDailyCap.test_a9_twelve_a_day_then_refused_then_a_new_day) ... ok
test_p3_b1_runs_at_2339_and_2340 (test_loop_guard.R336RunBlock.test_p3_b1_runs_at_2339_and_2340) ... ok
test_p3_b2_refused_at_2349_would_pass_2350 (test_loop_guard.R336RunBlock.test_p3_b2_refused_at_2349_would_pass_2350) ... ok
test_p3_b3_refused_at_2350_and_0559 (test_loop_guard.R336RunBlock.test_p3_b3_refused_at_2350_and_0559) ... ok
test_p3_b4_runs_at_0600 (test_loop_guard.R336RunBlock.test_p3_b4_runs_at_0600) ... ok
test_p3_b5_timeout_that_ends_at_2350 (test_loop_guard.R336RunBlock.test_p3_b5_timeout_that_ends_at_2350) ... ok
test_p3_g1_no_warning_at_2339 (test_loop_guard.R336TimeGuard.test_p3_g1_no_warning_at_2339) ... ok
test_p3_g2_warning_from_2340_names_2350 (test_loop_guard.R336TimeGuard.test_p3_g2_warning_from_2340_names_2350) ... ok
test_p3_g3_blocked_from_2350_to_0559 (test_loop_guard.R336TimeGuard.test_p3_g3_blocked_from_2350_to_0559) ... ok
test_p3_g4_allowed_at_0600 (test_loop_guard.R336TimeGuard.test_p3_g4_allowed_at_0600) ... ok
test_p3_g5_fallback_window (test_loop_guard.R336TimeGuard.test_p3_g5_fallback_window) ... ok
test_p3_g5c_fallback_controls (test_loop_guard.R336TimeGuard.test_p3_g5c_fallback_controls) ... ok
test_a9_refuses_a_block_that_would_pass_2350 (test_loop_guard.RunBlockDeadline.test_a9_refuses_a_block_that_would_pass_2350) ... ok
test_a9_refuses_inside_the_stop_window (test_loop_guard.RunBlockDeadline.test_a9_refuses_inside_the_stop_window) ... ok
test_a9_blocks_from_2350_to_0600_with_exit_2 (test_loop_guard.TimeGuard.test_a9_blocks_from_2350_to_0600_with_exit_2) ... ok
test_a9_clock_override_needs_the_test_switch (test_loop_guard.TimeGuard.test_a9_clock_override_needs_the_test_switch) ... ok
test_a9_daytime_is_silent (test_loop_guard.TimeGuard.test_a9_daytime_is_silent) ... ok
test_a9_handoff_is_the_one_exception (test_loop_guard.TimeGuard.test_a9_handoff_is_the_one_exception) ... ok
test_a9_new_york_time_not_utc (test_loop_guard.TimeGuard.test_a9_new_york_time_not_utc) ... ok
test_a9_python_failure_fails_closed_in_the_window (test_loop_guard.TimeGuard.test_a9_python_failure_fails_closed_in_the_window) ... ok
test_a9_stop_marker_blocks_in_daytime (test_loop_guard.TimeGuard.test_a9_stop_marker_blocks_in_daytime) ... ok
test_a9_warning_from_2340 (test_loop_guard.TimeGuard.test_a9_warning_from_2340) ... ok

----------------------------------------------------------------------
Ran 27 tests in 4.119s

OK
suite-par: module docs/evidence/P-01/tools/test_loop_handoff.py: exit=0 ran=11 failures=0 errors=0 skipped=0 seconds=1.16 phase=parallel
test_a3_card_option_and_refusals (test_loop_handoff.HandoffSh.test_a3_card_option_and_refusals) ... ok
test_a3_copies_with_header_and_syncs (test_loop_handoff.HandoffSh.test_a3_copies_with_header_and_syncs) ... ok
test_a3_file_state_committed_and_changed (test_loop_handoff.HandoffSh.test_a3_file_state_committed_and_changed) ... ok
test_a3_refuses_a_file_with_the_home_path (test_loop_handoff.HandoffSh.test_a3_refuses_a_file_with_the_home_path) ... ok
test_a3_refuses_without_a_mirror (test_loop_handoff.HandoffSh.test_a3_refuses_without_a_mirror) ... ok
test_a3_crlf_header_is_read (test_loop_handoff.NextSh.test_a3_crlf_header_is_read) ... ok
test_a3_numbers_compare_as_numbers (test_loop_handoff.NextSh.test_a3_numbers_compare_as_numbers) ... ok
test_a3_prints_a_new_next_and_refuses_repeat_and_lower (test_loop_handoff.NextSh.test_a3_prints_a_new_next_and_refuses_repeat_and_lower) ... ok
test_a3_refuses_malformed_headers (test_loop_handoff.NextSh.test_a3_refuses_malformed_headers) ... ok
test_a3_refuses_missing_next_and_bad_state (test_loop_handoff.NextSh.test_a3_refuses_missing_next_and_bad_state) ... ok
test_a3_refuses_when_state_cannot_be_written (test_loop_handoff.NextSh.test_a3_refuses_when_state_cannot_be_written) ... ok

----------------------------------------------------------------------
Ran 11 tests in 1.096s

OK
suite-par: module docs/evidence/P-01/tools/test_loop_mirror.py: exit=0 ran=19 failures=0 errors=0 skipped=0 seconds=13.41 phase=parallel
test_a2_conf_file_names_the_mirror (test_loop_mirror.LeadSync.test_a2_conf_file_names_the_mirror) ... ok
test_a2_empty_folder_is_a_first_mirror (test_loop_mirror.LeadSync.test_a2_empty_folder_is_a_first_mirror) ... ok
test_a2_git_variables_do_not_redirect_it (test_loop_mirror.LeadSync.test_a2_git_variables_do_not_redirect_it) ... ok
test_a2_keeps_lead_and_handoff_and_writes_head (test_loop_mirror.LeadSync.test_a2_keeps_lead_and_handoff_and_writes_head) ... ok
test_a2_refuses_a_folder_that_is_not_a_mirror (test_loop_mirror.LeadSync.test_a2_refuses_a_folder_that_is_not_a_mirror) ... ok
test_a2_refuses_head_with_a_lead_folder (test_loop_mirror.LeadSync.test_a2_refuses_head_with_a_lead_folder) ... ok
test_a2_refuses_missing_mirror (test_loop_mirror.LeadSync.test_a2_refuses_missing_mirror) ... ok
test_a2_refuses_no_conf (test_loop_mirror.LeadSync.test_a2_refuses_no_conf) ... ok
test_a2_refuses_relative_and_root (test_loop_mirror.LeadSync.test_a2_refuses_relative_and_root) ... ok
test_p3_l1_two_runs_at_once (test_loop_mirror.LeadSyncLock.test_p3_l1_two_runs_at_once) ... ok
test_p3_l2_refused_after_the_wait (test_loop_mirror.LeadSyncLock.test_p3_l2_refused_after_the_wait) ... ok
test_p3_l2b_the_longest_test_wait_is_accepted (test_loop_mirror.LeadSyncLock.test_p3_l2b_the_longest_test_wait_is_accepted) ... ok
test_p3_l3_lock_path_a_symlink (test_loop_mirror.LeadSyncLock.test_p3_l3_lock_path_a_symlink) ... ok
test_p3_l4_lock_path_a_folder (test_loop_mirror.LeadSyncLock.test_p3_l4_lock_path_a_folder) ... ok
test_p3_l5_wait_override_ignored_without_the_test_switch (test_loop_mirror.LeadSyncLock.test_p3_l5_wait_override_ignored_without_the_test_switch) ... ok
test_p3_l6_bad_wait_override_refused_in_test_mode (test_loop_mirror.LeadSyncLock.test_p3_l6_bad_wait_override_refused_in_test_mode) ... ok
test_a2_hook_exits_0_when_the_log_cannot_be_written (test_loop_mirror.PostCommitHook.test_a2_hook_exits_0_when_the_log_cannot_be_written) ... ok
test_a2_hook_exits_0_when_the_mirror_is_missing (test_loop_mirror.PostCommitHook.test_a2_hook_exits_0_when_the_mirror_is_missing) ... ok
test_a2_hook_syncs_after_a_commit (test_loop_mirror.PostCommitHook.test_a2_hook_syncs_after_a_commit) ... ok

----------------------------------------------------------------------
Ran 19 tests in 13.342s

OK
suite-par: module docs/evidence/P-01/tools/test_loop_review.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=0.65 phase=parallel
test_a4_a_flag_missing_from_help_is_an_owner_step (test_loop_review.ReviewSh.test_a4_a_flag_missing_from_help_is_an_owner_step) ... ok
test_a4_a_round_with_the_fake_codex (test_loop_review.ReviewSh.test_a4_a_round_with_the_fake_codex) ... ok
test_a4_dry_run_prints_the_codex_line_with_quoted_flags (test_loop_review.ReviewSh.test_a4_dry_run_prints_the_codex_line_with_quoted_flags) ... ok
test_a4_missing_codex_and_missing_effort_key (test_loop_review.ReviewSh.test_a4_missing_codex_and_missing_effort_key) ... ok
test_a4_refusals (test_loop_review.ReviewSh.test_a4_refusals) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.577s

OK
host-test (docs/evidence/P-01/tools): PASS (74 tests, 0 skipped)
suite-par: module docs/evidence/P-01b/tools/test_p01b_attacks.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=2.51 phase=parallel
test_t1_b01_source_block_is_refused (test_p01b_attacks.T1SourceBlock.test_t1_b01_source_block_is_refused) ... ok
test_t2_b02_codex_icount_block_is_refused (test_p01b_attacks.T2T4IcountBlocks.test_t2_b02_codex_icount_block_is_refused) ... ok
test_t3_b02_value_the_text_check_cannot_see_is_refused_at_run_time (test_p01b_attacks.T2T4IcountBlocks.test_t3_b02_value_the_text_check_cannot_see_is_refused_at_run_time) ... ok
test_t4_b02_binary_found_on_path_is_refused_before_it_runs (test_p01b_attacks.T2T4IcountBlocks.test_t4_b02_binary_found_on_path_is_refused_before_it_runs) ... ok
test_t5_b03_eight_way_race_prints_once (test_p01b_attacks.T5NextRace.test_t5_b03_eight_way_race_prints_once) ... ok
test_t6_b04_second_same_name_handoff_is_refused (test_p01b_attacks.T6Handoff.test_t6_b04_second_same_name_handoff_is_refused) ... ok

----------------------------------------------------------------------
Ran 6 tests in 2.459s

OK
T5 B03-race: 0 of 20 trials wrong
T6 B04-handoff: _handoff/P-01-note.md sha256 before db53193df246939f583e7d1dcb80beaf8903b9a18493ddd8b96f12cd60f18737 after db53193df246939f583e7d1dcb80beaf8903b9a18493ddd8b96f12cd60f18737
suite-par: module docs/evidence/P-01b/tools/test_p01b_forms.py: exit=0 ran=19 failures=0 errors=0 skipped=0 seconds=8.63 phase=parallel
test_t7_b02_stricter_text_checks (test_p01b_forms.T7Forms.test_t7_b02_stricter_text_checks) ... ok
test_t7_not_run_forms_are_accepted (test_p01b_forms.T7Forms.test_t7_not_run_forms_are_accepted) ... ok
test_t7_r1_source (test_p01b_forms.T7Forms.test_t7_r1_source) ... ok
test_t7_r2_shell_with_a_file (test_p01b_forms.T7Forms.test_t7_r2_shell_with_a_file) ... ok
test_t7_r3_shell_with_no_file (test_p01b_forms.T7Forms.test_t7_r3_shell_with_no_file) ... ok
test_t7_r4_inline_shell_code (test_p01b_forms.T7Forms.test_t7_r4_inline_shell_code) ... ok
test_t7_r5_r6_python (test_p01b_forms.T7Forms.test_t7_r5_r6_python) ... ok
test_t7_r7_paths_run_directly (test_p01b_forms.T7Forms.test_t7_r7_paths_run_directly) ... ok
test_t7_r8_command_word_not_literal (test_p01b_forms.T7Forms.test_t7_r8_command_word_not_literal) ... ok
test_t7_r9_run_time_code (test_p01b_forms.T7Forms.test_t7_r9_run_time_code) ... ok
test_t7_unreadable_text_is_refused (test_p01b_forms.T7Forms.test_t7_unreadable_text_is_refused) ... ok
test_t7_block_1d_as_committed_matches_plan_1c (test_p01b_forms.T7RealScripts.test_t7_block_1d_as_committed_matches_plan_1c) ... ok
test_t7_every_committed_shell_script_is_readable (test_p01b_forms.T7RealScripts.test_t7_every_committed_shell_script_is_readable) ... ok
test_t8_bash_env_at_run_time (test_p01b_forms.T8RunTime.test_t8_bash_env_at_run_time) ... ok
test_t8_hash_checked_copy_runs_and_a_changed_copy_is_refused (test_p01b_forms.T8RunTime.test_t8_hash_checked_copy_runs_and_a_changed_copy_is_refused) ... ok
test_t8_inline_code_is_not_followed_but_its_children_are (test_p01b_forms.T8RunTime.test_t8_inline_code_is_not_followed_but_its_children_are) ... ok
test_t8_python_and_direct_runs_by_variable (test_p01b_forms.T8RunTime.test_t8_python_and_direct_runs_by_variable) ... ok
test_t8_system_scripts_run (test_p01b_forms.T8RunTime.test_t8_system_scripts_run) ... ok
test_t8_variable_shell_file (test_p01b_forms.T8RunTime.test_t8_variable_shell_file) ... ok

----------------------------------------------------------------------
Ran 19 tests in 8.589s

OK
suite-par: module docs/evidence/P-01b/tools/test_p01b_guard.py: exit=0 ran=10 failures=0 errors=0 skipped=0 seconds=3.01 phase=parallel
test_t10_a_passing_qemu_runs_untraced_and_other_programs_stay_traced (test_p01b_guard.T10GuardEdges.test_t10_a_passing_qemu_runs_untraced_and_other_programs_stay_traced) ... ok
test_t10_a_process_left_behind_is_killed (test_p01b_guard.T10GuardEdges.test_t10_a_process_left_behind_is_killed) ... ok
test_t10_sigpipe_keeps_its_default (test_p01b_guard.T10GuardEdges.test_t10_sigpipe_keeps_its_default) ... ok
test_t10_the_block_timeout_still_ends_the_block (test_p01b_guard.T10GuardEdges.test_t10_the_block_timeout_still_ends_the_block) ... ok
test_t10_there_is_no_switch_to_skip_the_guard (test_p01b_guard.T10GuardEdges.test_t10_there_is_no_switch_to_skip_the_guard) ... ok
test_t10_tracing_that_cannot_start_runs_nothing (test_p01b_guard.T10GuardEdges.test_t10_tracing_that_cannot_start_runs_nothing) ... ok
test_t12_only_the_pinned_qemu_runs_untraced (test_p01b_guard.T10GuardEdges.test_t12_only_the_pinned_qemu_runs_untraced)
R239: a QEMU-named program whose SHA-256 is not the lock's stays traced by the guard (red on 8801c10). ... ok
test_t11_as_gives_another_name (test_p01b_guard.T11Handoff.test_t11_as_gives_another_name) ... ok
test_t11_two_concurrent_same_name_handoffs_one_wins (test_p01b_guard.T11Handoff.test_t11_two_concurrent_same_name_handoffs_one_wins) ... ok
test_t9_path_and_qemu_identity_are_the_same_under_the_guard (test_p01b_guard.T9LockInputsUnchanged.test_t9_path_and_qemu_identity_are_the_same_under_the_guard) ... ok

----------------------------------------------------------------------
Ran 10 tests in 2.919s

OK
host-test (docs/evidence/P-01b/tools): PASS (35 tests, 0 skipped)
suite-par: module docs/evidence/P-01c/tools/test_p01c_s10_table.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=3.06 phase=parallel
test_c11_every_control_passes (test_p01c_s10_table.C11Table.test_c11_every_control_passes) ... ok
test_c11_every_row_is_refused (test_p01c_s10_table.C11Table.test_c11_every_row_is_refused) ... ok

----------------------------------------------------------------------
Ran 2 tests in 2.974s

OK
suite-par: module docs/evidence/P-01c/tools/test_p01c_s1_guard.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=1.11 phase=parallel
test_c1c_codex_b1_blocks_in_full (test_p01c_s1_guard.GuardRuns.test_c1c_codex_b1_blocks_in_full) ... ok
test_c2abc_a2_blocks_through_a_computed_shell (test_p01c_s1_guard.GuardRuns.test_c2abc_a2_blocks_through_a_computed_shell) ... ok
test_c2e_inline_shell_code_through_a_variable_option (test_p01c_s1_guard.GuardRuns.test_c2e_inline_shell_code_through_a_variable_option) ... ok
test_c2f_inline_python_code_through_a_variable (test_p01c_s1_guard.GuardRuns.test_c2f_inline_python_code_through_a_variable) ... ok

----------------------------------------------------------------------
Ran 4 tests in 1.035s

OK
suite-par: module docs/evidence/P-01c/tools/test_p01c_s1_text.py: exit=0 ran=6 failures=0 errors=0 skipped=0 seconds=2.21 phase=parallel
test_c10_the_block_keeps_its_results (test_p01c_s1_text.C10DeferredForms.test_c10_the_block_keeps_its_results) ... ok
test_c10_the_s01_forms_keep_their_results (test_p01c_s1_text.C10DeferredForms.test_c10_the_s01_forms_keep_their_results) ... ok
test_c1a_c1b_codex_computed_command_words_are_refused (test_p01c_s1_text.C1C9Text.test_c1a_c1b_codex_computed_command_words_are_refused) ... ok
test_c9_builtins_and_forms_that_run_text_are_refused (test_p01c_s1_text.C1C9Text.test_c9_builtins_and_forms_that_run_text_are_refused) ... ok
test_c9_command_words_that_could_be_a_builtin_are_refused (test_p01c_s1_text.C1C9Text.test_c9_command_words_that_could_be_a_builtin_are_refused) ... ok
test_c9_controls_still_pass (test_p01c_s1_text.C1C9Text.test_c9_controls_still_pass) ... ok

----------------------------------------------------------------------
Ran 6 tests in 2.109s

OK
suite-par: module docs/evidence/P-01c/tools/test_p01c_s2_startup.py: exit=0 ran=5 failures=0 errors=0 skipped=0 seconds=1.46 phase=parallel
test_c2d_an_rcfile_through_a_variable_option (test_p01c_s2_startup.StartupGuard.test_c2d_an_rcfile_through_a_variable_option) ... ok
test_c2g_a_shell_whose_startup_files_are_not_modelled (test_p01c_s2_startup.StartupGuard.test_c2g_a_shell_whose_startup_files_are_not_modelled) ... ok
test_c2g_imported_functions_are_refused (test_p01c_s2_startup.StartupGuard.test_c2g_imported_functions_are_refused) ... ok
test_c2g_startup_files_of_interactive_and_login_shells (test_p01c_s2_startup.StartupGuard.test_c2g_startup_files_of_interactive_and_login_shells) ... ok
test_c2_text_rcfile_and_login (test_p01c_s2_startup.StartupText.test_c2_text_rcfile_and_login) ... ok

----------------------------------------------------------------------
Ran 5 tests in 1.373s

OK
suite-par: module docs/evidence/P-01c/tools/test_p01c_s3_qemu.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.60 phase=parallel
test_c3_the_pinned_qemu_child_is_checked (test_p01c_s3_qemu.C3PinnedQemuChildren.test_c3_the_pinned_qemu_child_is_checked) ... ok
test_c3s_signals_passed_on_to_qemu_are_counted (test_p01c_s3_qemu.C3PinnedQemuChildren.test_c3s_signals_passed_on_to_qemu_are_counted) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.549s

OK
suite-par: module docs/evidence/P-01c/tools/test_p01c_s45_handoff.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=0.50 phase=parallel
test_c4_a_source_swapped_after_any_read_is_never_published_as_the_outside_file (test_p01c_s45_handoff.C4OneRead.test_c4_a_source_swapped_after_any_read_is_never_published_as_the_outside_file) ... ok
test_c4h_a_hard_link_to_a_file_outside_is_refused (test_p01c_s45_handoff.C4OneRead.test_c4h_a_hard_link_to_a_file_outside_is_refused) ... ok
test_c5_a_writer_into_the_name_is_never_replaced_silently (test_p01c_s45_handoff.C5NoSilentReplace.test_c5_a_writer_into_the_name_is_never_replaced_silently) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.431s

OK
C4 swap before grep: published: body the ORIGINAL, header sha256 equals the body's
C4 swap before git: published: body the ORIGINAL, header sha256 equals the body's
C4 swap before sha256sum: published: body the ORIGINAL, header sha256 equals the body's
C4 swap before cat: published: body the ORIGINAL, header sha256 equals the body's
C5: trial 0: refused (exit 2), the writer's text kept, sha256 ba78f7b7f8c5b5921d5b5c0faf5c81241c74202be0dd24544daff8c4cb7345d6
suite-par: module docs/evidence/P-01c/tools/test_p01c_s6_next.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=7.03 phase=parallel
test_c6_a_malformed_print_record_is_refused (test_p01c_s6_next.C6ClockBack.test_c6_a_malformed_print_record_is_refused) ... ok
test_c6_codex_revisit_is_refused (test_p01c_s6_next.C6ClockBack.test_c6_codex_revisit_is_refused) ... ok
test_c6_the_same_second_and_later_are_accepted (test_p01c_s6_next.C6ClockBack.test_c6_the_same_second_and_later_are_accepted) ... ok

----------------------------------------------------------------------
Ran 3 tests in 6.957s

OK
suite-par: module docs/evidence/P-01c/tools/test_p01c_s7_test.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=0.55 phase=parallel
test_c7_a_command_after_the_comment_is_still_read (test_p01c_s7_test.C7MultilineTest.test_c7_a_command_after_the_comment_is_still_read) ... ok
test_c7_an_unclosed_test_is_refused (test_p01c_s7_test.C7MultilineTest.test_c7_an_unclosed_test_is_refused) ... ok
test_c7_the_line_count_stays_right (test_p01c_s7_test.C7MultilineTest.test_c7_the_line_count_stays_right) ... ok
test_c7_valid_multiline_tests_pass (test_p01c_s7_test.C7MultilineTest.test_c7_valid_multiline_tests_pass) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.502s

OK
suite-par: module docs/evidence/P-01c/tools/test_p01c_s9_cards.py: exit=0 ran=2 failures=0 errors=0 skipped=0 seconds=0.45 phase=parallel
test_c8_a_two_letter_card_from_its_path (test_p01c_s9_cards.C8CardIds.test_c8_a_two_letter_card_from_its_path) ... ok
test_c8_card_option_forms (test_p01c_s9_cards.C8CardIds.test_c8_card_option_forms) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.363s

OK
host-test (docs/evidence/P-01c/tools): PASS (31 tests, 0 skipped)
suite-par: module docs/evidence/S-02/tools/test_e6_scn.py: exit=0 ran=39 failures=0 errors=0 skipped=0 seconds=0.05 phase=parallel
test_256_overrides_accepted (test_e6_scn.E6Scn.test_256_overrides_accepted) ... ok
test_257th_override_refused (test_e6_scn.E6Scn.test_257th_override_refused) ... ok
test_2d_keys_not_modelled (test_e6_scn.E6Scn.test_2d_keys_not_modelled) ... ok
test_arm_not_armable (test_e6_scn.E6Scn.test_arm_not_armable) ... ok
test_arm_repeated (test_e6_scn.E6Scn.test_arm_repeated) ... ok
test_arm_tick (test_e6_scn.E6Scn.test_arm_tick) ... ok
test_bad_name_and_multiple (test_e6_scn.E6Scn.test_bad_name_and_multiple) ... ok
test_bad_override (test_e6_scn.E6Scn.test_bad_override) ... ok
test_bad_version (test_e6_scn.E6Scn.test_bad_version) ... ok
test_bounds (test_e6_scn.E6Scn.test_bounds) ... ok
test_byte_rules (test_e6_scn.E6Scn.test_byte_rules) ... ok
test_comments_and_empty_lines (test_e6_scn.E6Scn.test_comments_and_empty_lines) ... ok
test_duplicate_key (test_e6_scn.E6Scn.test_duplicate_key) ... ok
test_duplicate_override (test_e6_scn.E6Scn.test_duplicate_override) ... ok
test_explicit_version_4 (test_e6_scn.E6Scn.test_explicit_version_4) ... ok
test_f2_with_f3 (test_e6_scn.E6Scn.test_f2_with_f3) ... ok
test_f5_from_override_only (test_e6_scn.E6Scn.test_f5_from_override_only) ... ok
test_f6_ticks_none (test_e6_scn.E6Scn.test_f6_ticks_none) ... ok
test_f6_variant (test_e6_scn.E6Scn.test_f6_variant) ... ok
test_hunt_file (test_e6_scn.E6Scn.test_hunt_file) ... ok
test_incomplete_fault_keys (test_e6_scn.E6Scn.test_incomplete_fault_keys) ... ok
test_line_length (test_e6_scn.E6Scn.test_line_length) ... ok
test_log_latency_with_log_delay (test_e6_scn.E6Scn.test_log_latency_with_log_delay) ... ok
test_malformed_lines (test_e6_scn.E6Scn.test_malformed_lines) ... ok
test_min_file (test_e6_scn.E6Scn.test_min_file) ... ok
test_missing_key (test_e6_scn.E6Scn.test_missing_key) ... ok
test_numbers (test_e6_scn.E6Scn.test_numbers) ... ok
test_open_rules_listed (test_e6_scn.E6Scn.test_open_rules_listed) ... ok
test_override_file_order_kept (test_e6_scn.E6Scn.test_override_file_order_kept) ... ok
test_ranges (test_e6_scn.E6Scn.test_ranges) ... ok
test_repeatable_keys (test_e6_scn.E6Scn.test_repeatable_keys) ... ok
test_row_with_one_arm (test_e6_scn.E6Scn.test_row_with_one_arm) ... ok
test_two_kinds_256_each (test_e6_scn.E6Scn.test_two_kinds_256_each) ... ok
test_unknown_key (test_e6_scn.E6Scn.test_unknown_key) ... ok
test_v4_file (test_e6_scn.E6Scn.test_v4_file) ... ok
test_v4_optional_keys_absent (test_e6_scn.E6Scn.test_v4_optional_keys_absent) ... ok
test_v4_size_limit (test_e6_scn.E6Scn.test_v4_size_limit) ... ok
test_v5_key_without_version (test_e6_scn.E6Scn.test_v5_key_without_version) ... ok
test_v5_size_limit (test_e6_scn.E6Scn.test_v5_size_limit) ... ok

----------------------------------------------------------------------
Ran 39 tests in 0.006s

OK
host-test (docs/evidence/S-02/tools): PASS (39 tests, 0 skipped)
suite-par: module docs/evidence/S-03/tools/test_s03_suite_par.py: exit=0 ran=40 failures=0 errors=0 skipped=0 seconds=11.74 phase=parallel
test_a2_class_set_up_that_fails (test_s03_suite_par.A2Reds.test_a2_class_set_up_that_fails) ... ok
test_a2_empty_folder (test_s03_suite_par.A2Reds.test_a2_empty_folder) ... ok
test_a2_empty_test_set_in_a_module (test_s03_suite_par.A2Reds.test_a2_empty_test_set_in_a_module) ... ok
test_a2_erroring_test (test_s03_suite_par.A2Reds.test_a2_erroring_test) ... ok
test_a2_exit_status_0_after_a_failed_test (test_s03_suite_par.A2Reds.test_a2_exit_status_0_after_a_failed_test) ... ok
test_a2_exit_status_that_is_not_0_after_a_good_record (test_s03_suite_par.A2Reds.test_a2_exit_status_that_is_not_0_after_a_good_record) ... ok
test_a2_failing_test (test_s03_suite_par.A2Reds.test_a2_failing_test) ... ok
test_a2_folder_whose_processes_count_differently (test_s03_suite_par.A2Reds.test_a2_folder_whose_processes_count_differently) ... ok
test_a2_module_that_fails_to_import (test_s03_suite_par.A2Reds.test_a2_module_that_fails_to_import) ... ok
test_a2_module_that_hangs_past_its_timeout (test_s03_suite_par.A2Reds.test_a2_module_that_hangs_past_its_timeout) ... ok
test_a2_module_whose_set_up_skips_every_test (test_s03_suite_par.A2Reds.test_a2_module_whose_set_up_skips_every_test) ... ok
test_a2_modules_whose_tests_do_not_add_up_to_the_folders (test_s03_suite_par.A2Reds.test_a2_modules_whose_tests_do_not_add_up_to_the_folders) ... ok
test_a2_no_tests_at_all (test_s03_suite_par.A2Reds.test_a2_no_tests_at_all) ... ok
test_a2_process_that_ends_early_with_exit_0 (test_s03_suite_par.A2Reds.test_a2_process_that_ends_early_with_exit_0) ... ok
test_a2_run_that_stops_before_its_last_test (test_s03_suite_par.A2Reds.test_a2_run_that_stops_before_its_last_test) ... ok
test_a2_tests_in_a_package_below_the_folder (test_s03_suite_par.A2Reds.test_a2_tests_in_a_package_below_the_folder) ... ok
test_a2_unexpected_success (test_s03_suite_par.A2Reds.test_a2_unexpected_success) ... ok
test_a5_active_pid_file (test_s03_suite_par.A5Qemu.test_a5_active_pid_file) ... ok
test_a5_block_log_without_its_exit_line (test_s03_suite_par.A5Qemu.test_a5_block_log_without_its_exit_line) ... ok
test_a5_pgrep_answers (test_s03_suite_par.A5Qemu.test_a5_pgrep_answers) ... ok
test_a5_pgrep_is_asked_for_the_15_character_name (test_s03_suite_par.A5Qemu.test_a5_pgrep_is_asked_for_the_15_character_name) ... ok
test_a5_stand_in_process_with_qemus_name_is_refused (test_s03_suite_par.A5Qemu.test_a5_stand_in_process_with_qemus_name_is_refused) ... ok
test_failfast_alone_changes_no_passing_run (test_s03_suite_par.OnlyAndFailfast.test_failfast_alone_changes_no_passing_run) ... ok
test_failfast_starts_nothing_after_the_first_failure (test_s03_suite_par.OnlyAndFailfast.test_failfast_starts_nothing_after_the_first_failure) ... ok
test_only_fails_as_the_full_run_does (test_s03_suite_par.OnlyAndFailfast.test_only_fails_as_the_full_run_does) ... ok
test_only_names (test_s03_suite_par.OnlyAndFailfast.test_only_names) ... ok
test_only_runs_the_given_modules_and_never_prints_a_host_test_line (test_s03_suite_par.OnlyAndFailfast.test_only_runs_the_given_modules_and_never_prints_a_host_test_line) ... ok
test_changed_recipe_is_refused_and_a_change_elsewhere_is_not (test_s03_suite_par.Pins.test_changed_recipe_is_refused_and_a_change_elsewhere_is_not) ... ok
test_changed_run_py_is_refused (test_s03_suite_par.Pins.test_changed_run_py_is_refused) ... ok
test_the_pins_are_this_trees_run_py_and_recipe (test_s03_suite_par.Pins.test_the_pins_are_this_trees_run_py_and_recipe) ... ok
test_class_imported_into_two_modules_counts_as_run_py_counts_it (test_s03_suite_par.Results.test_class_imported_into_two_modules_counts_as_run_py_counts_it) ... ok
test_contract_layout_step (test_s03_suite_par.Results.test_contract_layout_step) ... ok
test_module_that_needs_a_siblings_import (test_s03_suite_par.Results.test_module_that_needs_a_siblings_import) ... ok
test_pass_lines_and_totals (test_s03_suite_par.Results.test_pass_lines_and_totals) ... ok
test_sigterm_kills_the_modules_and_fails (test_s03_suite_par.Results.test_sigterm_kills_the_modules_and_fails) ... ok
test_usage (test_s03_suite_par.Results.test_usage) ... ok
test_what_a_module_leaves_running_is_killed (test_s03_suite_par.Results.test_what_a_module_leaves_running_is_killed) ... ok
test_a_bad_list_is_refused (test_s03_suite_par.SerialList.test_a_bad_list_is_refused) ... ok
test_listed_modules_run_one_at_a_time_after_the_others (test_s03_suite_par.SerialList.test_listed_modules_run_one_at_a_time_after_the_others) ... ok
test_two_jobs_run_two_modules_at_once_and_one_job_does_not (test_s03_suite_par.SerialList.test_two_jobs_run_two_modules_at_once_and_one_job_does_not) ... ok

----------------------------------------------------------------------
Ran 40 tests in 11.647s

OK
host-test (docs/evidence/S-03/tools): PASS (40 tests, 0 skipped)
suite-par: module docs/evidence/SP-01/tools/test_spec_check.py: exit=0 ran=62 failures=0 errors=0 skipped=0 seconds=4.12 phase=parallel
test_allowance_row_removed (test_spec_check.Allow.test_allowance_row_removed) ... ok
test_disposition_names_no_clause (test_spec_check.Allow.test_disposition_names_no_clause) ... ok
test_disposition_not_of_either_form (test_spec_check.Allow.test_disposition_not_of_either_form) ... ok
test_duplicated_allowance_row (test_spec_check.Allow.test_duplicated_allowance_row) ... ok
test_extra_allowance_row (test_spec_check.Allow.test_extra_allowance_row) ... ok
test_row_with_an_extra_pipe (test_spec_check.Allow.test_row_with_an_extra_pipe) ... ok
test_two_section_six_headings (test_spec_check.Allow.test_two_section_six_headings) ... ok
test_evidence_without_citation (test_spec_check.Block.test_evidence_without_citation) ... ok
test_malformed_ruling (test_spec_check.Block.test_malformed_ruling) ... ok
test_markers_out_of_order (test_spec_check.Block.test_markers_out_of_order) ... ok
test_missing_options_marker (test_spec_check.Block.test_missing_options_marker) ... ok
test_no_decisions_at_all (test_spec_check.Block.test_no_decisions_at_all) ... ok
test_only_one_option (test_spec_check.Block.test_only_one_option) ... ok
test_option_without_rules_out (test_spec_check.Block.test_option_without_rules_out) ... ok
test_ruling_before_the_s02_test (test_spec_check.Block.test_ruling_before_the_s02_test) ... ok
test_ruling_outside_every_decision (test_spec_check.Block.test_ruling_outside_every_decision) ... ok
test_two_ruling_lines (test_spec_check.Block.test_two_ruling_lines) ... ok
test_allowances_with_20_rows (test_spec_check.Input.test_allowances_with_20_rows) ... ok
test_card_missing_one_phrase (test_spec_check.Input.test_card_missing_one_phrase) ... ok
test_empty_spec (test_spec_check.Input.test_empty_spec) ... ok
test_every_phrase_is_looked_for (test_spec_check.Input.test_every_phrase_is_looked_for) ... ok
test_guard_rule_missing (test_spec_check.Input.test_guard_rule_missing) ... ok
test_spec_that_is_not_a_regular_file (test_spec_check.Input.test_spec_that_is_not_a_regular_file) ... ok
test_unresolvable_rev (test_spec_check.Input.test_unresolvable_rev) ... ok
test_bad_path (test_spec_check.Paths.test_bad_path) ... ok
test_bad_path_in_a_fenced_block (test_spec_check.Paths.test_bad_path_in_a_fenced_block) ... ok
test_bare_repo_path (test_spec_check.Paths.test_bare_repo_path) ... ok
test_file_cited_as_a_directory (test_spec_check.Paths.test_file_cited_as_a_directory) ... ok
test_last_line_of_the_file_is_inside (test_spec_check.Paths.test_last_line_of_the_file_is_inside) ... ok
test_line_range_beyond_the_file (test_spec_check.Paths.test_line_range_beyond_the_file) ... ok
test_new_path_that_exists (test_spec_check.Paths.test_new_path_that_exists) ... ok
test_new_path_with_a_line_suffix (test_spec_check.Paths.test_new_path_with_a_line_suffix) ... ok
test_placeholders_are_counted_not_checked (test_spec_check.Paths.test_placeholders_are_counted_not_checked) ... ok
test_cited_file_added_after_read_at (test_spec_check.Stale.test_cited_file_added_after_read_at) ... ok
test_cited_range_changed_after_read_at (test_spec_check.Stale.test_cited_range_changed_after_read_at) ... ok
test_header_names_a_commit_that_is_not_an_ancestor (test_spec_check.Stale.test_header_names_a_commit_that_is_not_an_ancestor) ... ok
test_header_names_no_commit (test_spec_check.Stale.test_header_names_no_commit) ... ok
test_missing_header_line (test_spec_check.Stale.test_missing_header_line) ... ok
test_short_hash_header (test_spec_check.Stale.test_short_hash_header) ... ok
test_two_header_lines (test_spec_check.Stale.test_two_header_lines) ... ok
test_duplicated_decision_id (test_spec_check.Trace.test_duplicated_decision_id) ... ok
test_duplicated_heading (test_spec_check.Trace.test_duplicated_heading) ... ok
test_duplicated_id_row (test_spec_check.Trace.test_duplicated_id_row) ... ok
test_every_required_id_is_required (test_spec_check.Trace.test_every_required_id_is_required) ... ok
test_missing_heading (test_spec_check.Trace.test_missing_heading) ... ok
test_no_traceability_heading (test_spec_check.Trace.test_no_traceability_heading) ... ok
test_required_id_row_removed (test_spec_check.Trace.test_required_id_row_removed) ... ok
test_row_naming_a_duplicated_heading (test_spec_check.Trace.test_row_naming_a_duplicated_heading) ... ok
test_s01_2_label_is_a_whole_word (test_spec_check.Trace.test_s01_2_label_is_a_whole_word) ... ok
test_s01_2_pair_removed (test_spec_check.Trace.test_s01_2_pair_removed) ... ok
test_wrong_traceability_header (test_spec_check.Trace.test_wrong_traceability_header) ... ok
test_checker_required_ids_are_the_45 (test_spec_check.Valid.test_checker_required_ids_are_the_45) ... ok
test_checker_source_does_not_spell_the_honesty_words (test_spec_check.Valid.test_checker_source_does_not_spell_the_honesty_words) ... ok
test_default_repo_is_the_top_level_of_the_current_directory (test_spec_check.Valid.test_default_repo_is_the_top_level_of_the_current_directory) ... ok
test_git_variables_in_the_environment_are_ignored (test_spec_check.Valid.test_git_variables_in_the_environment_are_ignored) ... ok
test_the_checker_writes_nothing (test_spec_check.Valid.test_the_checker_writes_nothing) ... ok
test_unverified_alone_is_not_a_banned_word (test_spec_check.Valid.test_unverified_alone_is_not_a_banned_word) ... ok
test_valid_spec_passes_every_check (test_spec_check.Valid.test_valid_spec_passes_every_check) ... ok
test_final_on_a_committed_spec_with_every_ruling (test_spec_check.Words.test_final_on_a_committed_spec_with_every_ruling) ... ok
test_final_with_a_pending_ruling (test_spec_check.Words.test_final_with_a_pending_ruling) ... ok
test_final_with_a_spec_that_differs_from_rev (test_spec_check.Words.test_final_with_a_spec_that_differs_from_rev) ... ok
test_unquoted_banned_words (test_spec_check.Words.test_unquoted_banned_words) ... ok

----------------------------------------------------------------------
Ran 62 tests in 4.020s

OK
host-test (docs/evidence/SP-01/tools): PASS (62 tests, 0 skipped)
suite-par: module docs/evidence/T-01f/tools/test_t01f_loop.py: exit=0 ran=3 failures=0 errors=0 skipped=0 seconds=0.35 phase=parallel
test_fb1r_review_with_a_home_holding_a_sed_command (test_t01f_loop.FB1r.test_fb1r_review_with_a_home_holding_a_sed_command) ... ok
test_fb1s_loop_show_with_a_home_holding_a_sed_command (test_t01f_loop.FB1s.test_fb1s_loop_show_with_a_home_holding_a_sed_command) ... ok
test_fb1sb_loop_show_cuts_only_the_home_folder (test_t01f_loop.FB1s.test_fb1sb_loop_show_cuts_only_the_home_folder) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.260s

OK
host-test (docs/evidence/T-01f/tools): PASS (3 tests, 0 skipped)
suite-par: module docs/evidence/T-04b/tools/test_tools.py: exit=0 ran=42 failures=0 errors=0 skipped=0 seconds=3.91 phase=parallel
test_equal (test_tools.AgentOutputCheck.test_equal) ... ok
test_red_an_empty_or_malformed_listing (test_tools.AgentOutputCheck.test_red_an_empty_or_malformed_listing) ... ok
test_red_missing_or_extra (test_tools.AgentOutputCheck.test_red_missing_or_extra) ... ok
test_red_one_byte_changed (test_tools.AgentOutputCheck.test_red_one_byte_changed) ... ok
test_a_home_path_left_is_warned (test_tools.Handback.test_a_home_path_left_is_warned) ... ok
test_a_name_is_replaced_as_a_whole_word_only (test_tools.Handback.test_a_name_is_replaced_as_a_whole_word_only)
ai-patch-1: the owner's login was the tail of a word the transcript held often, and a substring rule ... ok
test_account_values_are_redacted_everywhere (test_tools.Handback.test_account_values_are_redacted_everywhere)
R146 #5 (owner-ruled privacy): the creator_account_id and creator_user_id values (made up here) go wherever ... ok
test_listing_redaction_and_hashes (test_tools.Handback.test_listing_redaction_and_hashes) ... ok
test_refuses_a_link_or_an_empty_transcript (test_tools.Handback.test_refuses_a_link_or_an_empty_transcript) ... ok
test_refuses_an_account_value_it_cannot_replace (test_tools.Handback.test_refuses_an_account_value_it_cannot_replace)
A value written with a JSON escape is not in the text as it decodes; it would be left, so nothing is ... ok
test_r137_a_comment_change_is_seen_by_the_copy_check_alone (test_tools.PackageCheck.test_r137_a_comment_change_is_seen_by_the_copy_check_alone) ... ok
test_r137_red_a_code_line_changed (test_tools.PackageCheck.test_r137_red_a_code_line_changed) ... ok
test_r137_red_one_text_left_in (test_tools.PackageCheck.test_r137_red_one_text_left_in) ... ok
test_r137_red_the_old_copy_fails_the_scan (test_tools.PackageCheck.test_r137_red_the_old_copy_fails_the_scan) ... ok
test_red_a_file_that_differs_from_its_source (test_tools.PackageCheck.test_red_a_file_that_differs_from_its_source) ... ok
test_red_a_forbidden_file_in_the_ai_scene_package (test_tools.PackageCheck.test_red_a_forbidden_file_in_the_ai_scene_package) ... ok
test_red_a_link (test_tools.PackageCheck.test_red_a_link) ... ok
test_red_missing_extra_or_off_the_listing (test_tools.PackageCheck.test_red_missing_extra_or_off_the_listing) ... ok
test_red_plain_c_with_its_label_kept (test_tools.PackageCheck.test_red_plain_c_with_its_label_kept) ... ok
test_red_the_ai_scene_files_in_the_contract_only_package (test_tools.PackageCheck.test_red_the_ai_scene_files_in_the_contract_only_package) ... ok
test_the_committed_packages_pass (test_tools.PackageCheck.test_the_committed_packages_pass)
R137: both packages pass every check (the AI-scene copy of ctrl_rule.h without the two ruled texts). ... ok
test_no_codex_folder_passes (test_tools.Preflight.test_no_codex_folder_passes) ... ok
test_passes_when_nothing_is_readable (test_tools.Preflight.test_passes_when_nothing_is_readable) ... ok
test_red_a_clone_under_tmp (test_tools.Preflight.test_red_a_clone_under_tmp) ... ok
test_red_an_earlier_session_file (test_tools.Preflight.test_red_an_earlier_session_file)
R145 #2b: a planted session file in each place Codex keeps one; auth.json and the config stay. ... ok
test_red_another_attempt_folder (test_tools.Preflight.test_red_another_attempt_folder)
R145 #2b (F-4): a planted earlier attempt, as a folder, a closed folder, a file or a hidden name. ... ok
test_red_attempts_folder_not_listable (test_tools.Preflight.test_red_attempts_folder_not_listable) ... ok
test_red_each_place_readable (test_tools.Preflight.test_red_each_place_readable) ... ok
test_red_the_control (test_tools.Preflight.test_red_the_control) ... ok
test_unknown_user_without_agent_home (test_tools.Preflight.test_unknown_user_without_agent_home) ... ok
test_each_prompt_is_the_cards (test_tools.Prompts.test_each_prompt_is_the_cards) ... ok
test_attempt_1_is_clean (test_tools.TranscriptCheck.test_attempt_1_is_clean)
Green of R138 #2: attempt 1's transcript, which the old check flagged 83 times, holds 9 agent calls, all ... ok
test_bad_arguments (test_tools.TranscriptCheck.test_bad_arguments) ... ok
test_framework_context_is_not_judged (test_tools.TranscriptCheck.test_framework_context_is_not_judged) ... ok
test_red_a_reach_outside_the_scratch_folder (test_tools.TranscriptCheck.test_red_a_reach_outside_the_scratch_folder) ... ok
test_unreadable_fails_closed (test_tools.TranscriptCheck.test_unreadable_fails_closed) ... ok
test_attempt_2 (test_tools.TranscriptReturned.test_attempt_2)
ai-patch-2 (R143 #2): line 35's outside read returned no bytes; lines 42 and 49 (comment text the check ... ok
test_bad_package (test_tools.TranscriptReturned.test_bad_package) ... ok
test_no_bytes_is_valid_with_disclosure (test_tools.TranscriptReturned.test_no_bytes_is_valid_with_disclosure) ... ok
test_red_an_earlier_call_that_may_write (test_tools.TranscriptReturned.test_red_an_earlier_call_that_may_write) ... ok
test_red_bytes_returned_make_it_invalid (test_tools.TranscriptReturned.test_red_bytes_returned_make_it_invalid) ... ok
test_red_each_condition_not_shown (test_tools.TranscriptReturned.test_red_each_condition_not_shown) ... ok

----------------------------------------------------------------------
Ran 42 tests in 3.865s

OK
host-test (docs/evidence/T-04b/tools): PASS (42 tests, 0 skipped)
suite-par: module docs/evidence/T-04d/tools/test_plant_identity.py: exit=0 ran=7 failures=0 errors=0 skipped=0 seconds=2.21 phase=parallel
test_a_committed_run_is_same_through_both_cores (test_plant_identity.B1.test_a_committed_run_is_same_through_both_cores) ... ok
test_a_seeded_core_change_is_different (test_plant_identity.B1.test_a_seeded_core_change_is_different) ... ok
test_an_unusable_section_is_refused (test_plant_identity.B1.test_an_unusable_section_is_refused) ... ok
test_a_c7_replay_that_is_not_c7_is_different (test_plant_identity.B2.test_a_c7_replay_that_is_not_c7_is_different) ... ok
test_one_changed_plant_byte_is_different (test_plant_identity.B2.test_one_changed_plant_byte_is_different) ... ok
test_the_committed_runs_are_same (test_plant_identity.B2.test_the_committed_runs_are_same) ... ok
test_reported_and_never_failing (test_plant_identity.B3.test_reported_and_never_failing) ... ok

----------------------------------------------------------------------
Ran 7 tests in 2.103s

OK
host-test (docs/evidence/T-04d/tools): PASS (7 tests, 0 skipped)
suite-par: module docs/evidence/T-04f/tools/test_t04f_package_check.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=0.55 phase=parallel
test_p1_the_docs_edited_in_the_clone_change_nothing (test_t04f_package_check.PackageCheckAtCommit.test_p1_the_docs_edited_in_the_clone_change_nothing) ... ok
test_p2_one_byte_changed_in_each_doc_copy_fails (test_t04f_package_check.PackageCheckAtCommit.test_p2_one_byte_changed_in_each_doc_copy_fails) ... ok
test_p3_each_package_names_its_commit (test_t04f_package_check.PackageCheckAtCommit.test_p3_each_package_names_its_commit) ... ok
test_p4_no_git_is_a_failure (test_t04f_package_check.PackageCheckAtCommit.test_p4_no_git_is_a_failure) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.463s

OK
host-test (docs/evidence/T-04f/tools): PASS (4 tests, 0 skipped)
suite-par: module docs/evidence/T-12b/tools/test_review_mirror.py: exit=0 ran=4 failures=0 errors=0 skipped=0 seconds=1.45 phase=parallel
test_a_root_or_relative_mirror_line_is_not_used (test_review_mirror.ReviewMirror.test_a_root_or_relative_mirror_line_is_not_used) ... ok
test_no_conf_replaces_nothing (test_review_mirror.ReviewMirror.test_no_conf_replaces_nothing) ... ok
test_red_a_mirror_in_the_home_folder_is_named_first (test_review_mirror.ReviewMirror.test_red_a_mirror_in_the_home_folder_is_named_first) ... ok
test_red_the_mirror_becomes_a_name (test_review_mirror.ReviewMirror.test_red_the_mirror_becomes_a_name) ... ok

----------------------------------------------------------------------
Ran 4 tests in 1.390s

OK
host-test (docs/evidence/T-12b/tools): PASS (4 tests, 0 skipped)
suite-par: wall_seconds=232.42 jobs=8 modules=165 parallel=165 serial=0 sum_module_seconds=1555.42
suite-par: slowest:   173.68 s tests/host/test_checker_baseline_gate.py
suite-par: slowest:   116.60 s tests/host/test_t04e_verify_reports.py
suite-par: slowest:   106.21 s tests/host/test_t04g_verify.py
suite-par: slowest:   103.08 s tests/host/test_qemu_run.py
suite-par: slowest:    81.40 s tests/host/test_t12_rules.py
host-test: PASS (2566 tests, 0 skipped)
host-test exit=0

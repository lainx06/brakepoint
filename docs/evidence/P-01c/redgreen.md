# P-01c red/green (A1)

Every scope 8 test and scope 9's, red on 1887d2d's loop files and green after. Made from the committed records by
`python3 -I -B docs/evidence/P-01c/scripts/redgreen_table.py docs/evidence/P-01c` (the table below is its output).

**Red** (`red.txt`, before any `tools/loop/` change, HEAD 0d81d34): `git archive 1887d2d tools/loop | tar -x -C
build/p01c-red/base` (the eight SHA-256 equal to R241's, listed in red.txt), then
`P01C_LOOP_FROM=build/p01c-red/base/tools/loop timeout 1500 python3 -I -B tests/host/run.py docs/evidence/P-01c/tools
"P-01c red"` → `P-01c red: FAIL (76 failures, 0 errors)`, 0 skipped. Each failure was read for its tag's reason (the
payload or marker ran under a guard PASS, the outside file published, the writer's text replaced, a 13th print on a full
day, a valid `[[ ]]` refused), not a harness fault.

**One test file re-run red** (`red-s1-guard-rerun.txt`): in the first red run C2f's Python code held its own marker; on
the changed loop files the guard's refusal line prints that argv, so the marker check fired on a refusal (a harness
fault, seen at scope 1's first green try). The code now prints the marker without holding it; that file alone was run
again on 1887d2d's files: the same 7 failures, C2f's because the code ran. Its SHA-256 is in the re-run record.

**Green**: each item's tests in its own commit, `green-<item>.txt` (`rm -rf build/p01c-tests; timeout 900 python3 -I -B
tests/host/run.py docs/evidence/P-01c/tools "P-01c <item>"`), each recording its test files' SHA-256 as equal to the red
run's (`EQUAL`; s1_guard: the re-run's). `green-s3.txt` runs all 29 tests on the final loop files: `P-01c s3: PASS
(29 tests, 0 skipped)`. Every green ran inside the builder's sandbox, where ptrace works (plan F1): 0 SKIPPED. The
owner's run outside the sandbox is O1 (A3).

| Item | Commit | Loop files changed |
|---|---|---|
| scope 7 | ba858f9 | blockcheck.py |
| scope 6 | dbd91e9 | next.sh |
| scope 9 | 05ae035 | handoff.sh |
| scopes 4, 5 | 58cbb46 | handoff.sh |
| scope 1 | 7e319cf | blockcheck.py, execguard.py (+ P-01b's T7 R8 and T8, R258 Q1) |
| scope 2 | dade126 | blockcheck.py, execguard.py |
| scope 3 | this commit | execguard.py (+ P-01b's T10 detach and T12 pinned cases, R258 Q2) |

| Tag | Finding | Test (test_p01c_<file>.py) | Red on 1887d2d's files | Red's reason (from the failure text) | Green at its item | Green at scope 3 (all tests) | ptrace |
|---|---|---|---|---|---|---|---|
| C7 | B2 (R248) | s7_test::test_c7_valid_multiline_tests_pass | FAIL | a valid multi-line [[ ]] refused | ok (green-s7.txt) | ok | no |
| C7 | B2 | s7_test::test_c7_the_line_count_stays_right | FAIL | refused at the [[ line, not the source's | ok (green-s7.txt) | ok | no |
| C7 | B2 | s7_test::test_c7_a_command_after_the_comment_is_still_read | FAIL | a # inside [[ not read as bash does | ok (green-s7.txt) | ok | no |
| C7 | B2 control | s7_test::test_c7_an_unclosed_test_is_refused | ok | (control: refused on both) | ok (green-s7.txt) | ok | no |
| C6 | C1 (R247) | s6_next::test_c6_codex_revisit_is_refused | FAIL | number 217 printed on 2026-11-01 | ok (green-s6.txt) | ok | no |
| C6 | C1, stricter | s6_next::test_c6_a_malformed_print_record_is_refused | FAIL | a malformed record used | ok (green-s6.txt) | ok | no |
| C6 | C1 control | s6_next::test_c6_the_same_second_and_later_are_accepted | ok | (control) | ok (green-s6.txt) | ok | no |
| C8 | R250 | s9_cards::test_c8_a_two_letter_card_from_its_path | FAIL | SP-01 refused | ok (green-s9.txt) | ok | no |
| C8 | R250 | s9_cards::test_c8_card_option_forms | FAIL | ST-01 and SP-01 refused | ok (green-s9.txt) | ok | no |
| C4 | D1 (R245) | s45_handoff::test_c4_a_source_swapped_after_any_read_is_never_published_as_the_outside_file | FAIL | the outside file published; after read 3 the header's sha256 is not the body's | ok (green-s45.txt) | ok | no |
| C4h | D1, stricter | s45_handoff::test_c4h_a_hard_link_to_a_file_outside_is_refused | FAIL | copied (exit 0) | ok (green-s45.txt) | ok | no |
| C5 | D2 (R246) | s45_handoff::test_c5_a_writer_into_the_name_is_never_replaced_silently | FAIL | the writer's text replaced, exit 0 | ok (green-s45.txt) | ok | no |
| C1a, C1b | B1 (R242), A2 text | s1_text::test_c1a_c1b_codex_computed_command_words_are_refused | FAIL | blockcheck: PASS | ok (green-s1.txt) | ok | no |
| C9 | plan 1b (R8) | s1_text::test_c9_command_words_that_could_be_a_builtin_are_refused | FAIL | each accepted | ok (green-s1.txt) | ok | no |
| C9 | plan 1a (F6) | s1_text::test_c9_builtins_and_forms_that_run_text_are_refused | FAIL | each accepted | ok (green-s1.txt) | ok | no |
| C9 | controls | s1_text::test_c9_controls_still_pass | FAIL | 5 of 11 rows: the deferred count differs (1887d2d defers what R8 now resolves) | ok (green-s1.txt) | ok | no |
| C10 | A2 table | s1_text::test_c10_the_s01_forms_keep_their_results | FAIL | all 29 deferred (plan 1c's 'after' differs) | ok (green-s1.txt) | ok | no |
| C10 | control | s1_text::test_c10_the_block_keeps_its_results | ok | (control: same on both) | ok (green-s1.txt) | ok | no |
| C1c | B1 (R242) | s1_guard::test_c1c_codex_b1_blocks_in_full | FAIL (re-run, red-s1-guard-rerun.txt) | payload / eval marker ran, guard PASS | ok (green-s1.txt) | ok | yes |
| C2a-c | A2 (R243) | s1_guard::test_c2abc_a2_blocks_through_a_computed_shell | FAIL (re-run, red-s1-guard-rerun.txt) | rcfile and inline markers ran; C2c (control) refused on both | ok (green-s1.txt) | ok | yes |
| C2e | A2 run time | s1_guard::test_c2e_inline_shell_code_through_a_variable_option | FAIL (re-run, red-s1-guard-rerun.txt) | the -c source ran | ok (green-s1.txt) | ok | yes |
| C2f | A2 run time | s1_guard::test_c2f_inline_python_code_through_a_variable | FAIL (re-run, red-s1-guard-rerun.txt) | Python -c and -m ran | ok (green-s1.txt) | ok | yes |
| C2 | A2 text (scope 2) | s2_startup::test_c2_text_rcfile_and_login | FAIL | each accepted | ok (green-s2.txt) | ok | no |
| C2d | A2 (scope 2) | s2_startup::test_c2d_an_rcfile_through_a_variable_option | FAIL | the rcfile ran; init-file not refused | ok (green-s2.txt) | ok | yes |
| C2g | A2 (scope 2) | s2_startup::test_c2g_startup_files_of_interactive_and_login_shells | FAIL | ~/.bashrc, ~/.profile, ENV ran | ok (green-s2.txt) | ok | yes |
| C2g | R258 Q7 | s2_startup::test_c2g_imported_functions_are_refused | FAIL | ran with an imported function | ok (green-s2.txt) | ok | yes |
| C2g | scope 2, stricter | s2_startup::test_c2g_a_shell_whose_startup_files_are_not_modelled | FAIL | zsh ran | ok (green-s2.txt) | ok | yes |
| C3 | A1 (R244) | s3_qemu::test_c3_the_pinned_qemu_child_is_checked | FAIL | the pinned QEMU's child ran, guard PASS | ok (green-s3.txt) | ok | yes |
| C3s | R258 Q2 | s3_qemu::test_c3s_signals_passed_on_to_qemu_are_counted | FAIL | no signal count | ok (green-s3.txt) | ok | yes |

Rows not as A1 needs (a finding test not red, or any test not green): 0

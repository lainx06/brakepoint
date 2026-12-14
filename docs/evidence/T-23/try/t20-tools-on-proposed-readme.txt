# copy of build/t23/try-T-20.txt with the repository root written <repo>
test_card_cell (test_t20_claims.Claims.test_card_cell) ... ok
test_card_row_left_out (test_t20_claims.Claims.test_card_row_left_out) ... ok
test_copied_table (test_t20_claims.Claims.test_copied_table) ... ok
test_example_line (test_t20_claims.Claims.test_example_line) ... ok
test_fault_count (test_t20_claims.Claims.test_fault_count) ... ok
test_green (test_t20_claims.Claims.test_green) ... FAIL
test_index_claim_not_in_readme (test_t20_claims.Claims.test_index_claim_not_in_readme) ... ok
test_index_noted_claim_not_in_readme (test_t20_claims.Claims.test_index_noted_claim_not_in_readme)
R424 item 3: a claim cell may carry a note after its quotes; the quoted claim must still be the README's. ... ok
test_index_record_text (test_t20_claims.Claims.test_index_record_text) ... ok
test_index_two_notes (test_t20_claims.Claims.test_index_two_notes) ... ok
test_loose_number (test_t20_claims.Claims.test_loose_number) ... ok
test_main_prints_the_verdict (test_t20_claims.Claims.test_main_prints_the_verdict) ... ok
test_placeholder (test_t20_claims.Claims.test_placeholder) ... ok
test_the_tree_itself (test_t20_claims.Claims.test_the_tree_itself) ... FAIL
test_wrong_record_value (test_t20_claims.Claims.test_wrong_record_value) ... ok
test_wrong_stopping_gap (test_t20_claims.Claims.test_wrong_stopping_gap) ... ok
test_wrong_voice_number (test_t20_claims.Claims.test_wrong_voice_number) ... ok
test_wrong_wait (test_t20_claims.Claims.test_wrong_wait) ... ok
test_heading_missing (test_t20_replay.Replay.test_heading_missing) ... ok
test_heading_twice (test_t20_replay.Replay.test_heading_twice) ... ok
test_network_reference_is_counted (test_t20_replay.Replay.test_network_reference_is_counted) ... ok
test_old_name_a_third_time (test_t20_replay.Replay.test_old_name_a_third_time) ... ok
test_page_data (test_t20_replay.Replay.test_page_data) ... ok
test_page_is_written_again_the_same (test_t20_replay.Replay.test_page_is_written_again_the_same) ... ok
test_page_name (test_t20_replay.Replay.test_page_name) ... ok
test_page_names_nothing_outside (test_t20_replay.Replay.test_page_names_nothing_outside) ... ok
test_stranger_in_work_folder (test_t20_replay.Replay.test_stranger_in_work_folder) ... ok
test_title_text_missing (test_t20_replay.Replay.test_title_text_missing) ... ok
test_allowed_option_twice (test_t20_words.Words.test_allowed_option_twice) ... ok
test_barred_word_readme (test_t20_words.Words.test_barred_word_readme) ... ok
test_barred_word_voice (test_t20_words.Words.test_barred_word_voice) ... ok
test_green (test_t20_words.Words.test_green) ... FAIL
test_next_line_must_say_emulation (test_t20_words.Words.test_next_line_must_say_emulation) ... ok
test_page_footer (test_t20_words.Words.test_page_footer) ... ok
test_stale_exemption (test_t20_words.Words.test_stale_exemption) ... ok
test_the_list_is_t13as (test_t20_words.Words.test_the_list_is_t13as) ... ok
test_timing_without_emulation (test_t20_words.Words.test_timing_without_emulation) ... ok

======================================================================
FAIL: test_green (test_t20_claims.Claims.test_green)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/docs/evidence/T-20/tools/test_t20_claims.py", line 63, in test_green
    self.assertEqual((bad, fails), (0, []))
AssertionError: Tuples differ: (1, ['FAIL NUMBER 5 number(s) of the new s[136 chars]5)']) != (0, [])

First differing element 0:
1
0

+ (0, [])
- (1,
-  ['FAIL NUMBER 5 number(s) of the new sections outside a checked claim: 700 '
-   '(README line 9), 3 (README line 13), 700 (README line 15), 440 (README line '
-   '15), 440 (README line 15)'])

======================================================================
FAIL: test_the_tree_itself (test_t20_claims.Claims.test_the_tree_itself)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/docs/evidence/T-20/tools/test_t20_claims.py", line 67, in test_the_tree_itself
    self.assertEqual((bad, [l for l in out if l.startswith("FAIL ")]), (0, []))
AssertionError: Tuples differ: (1, ['FAIL NUMBER 5 number(s) of the new s[136 chars]5)']) != (0, [])

First differing element 0:
1
0

+ (0, [])
- (1,
-  ['FAIL NUMBER 5 number(s) of the new sections outside a checked claim: 700 '
-   '(README line 9), 3 (README line 13), 700 (README line 15), 440 (README line '
-   '15), 440 (README line 15)'])

======================================================================
FAIL: test_green (test_t20_words.Words.test_green)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/docs/evidence/T-20/tools/test_t20_words.py", line 46, in test_green
    self.assertEqual((bad, hits, [l for l in out if l.startswith("FAIL ")]), (0, 0, []))
AssertionError: Tuples differ: (1, 0, ['FAIL TIMING README.md:13: 3 minut[90 chars]nU']) != (0, 0, [])

First differing element 0:
1
0

+ (0, 0, [])
- (1,
-  0,
-  ['FAIL TIMING README.md:13: 3 minutes with no "in emulation" in its unit: '
-   'Video (under 3 minutes): https://youtu.be/YMGbSB5ZDnU'])

----------------------------------------------------------------------
Ran 37 tests in 0.943s

FAILED (failures=3)
try (docs/evidence/T-20/tools): FAIL (3 failures, 0 errors)

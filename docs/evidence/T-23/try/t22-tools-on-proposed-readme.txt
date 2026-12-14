# copy of build/t23/try-T-22.txt with the repository root written <repo>
test_caption_not_in_emulation (test_t22_claims.Claims.test_caption_not_in_emulation) ... ok
test_card_line_changed (test_t22_claims.Claims.test_card_line_changed) ... FAIL
test_derived_number (test_t22_claims.Claims.test_derived_number) ... ok
test_green (test_t22_claims.Claims.test_green) ... FAIL
test_heading_names_an_untracked_screenshot (test_t22_claims.Claims.test_heading_names_an_untracked_screenshot) ... ok
test_image_line_gone (test_t22_claims.Claims.test_image_line_gone) ... ok
test_link_to_untracked_file (test_t22_claims.Claims.test_link_to_untracked_file) ... ok
test_loose_number (test_t22_claims.Claims.test_loose_number) ... ok
test_main_prints_the_verdict (test_t22_claims.Claims.test_main_prints_the_verdict) ... ok
test_nojekyll_not_empty (test_t22_claims.Claims.test_nojekyll_not_empty) ... ok
test_quoted_record_text (test_t22_claims.Claims.test_quoted_record_text) ... ok
test_reading_not_marked (test_t22_claims.Claims.test_reading_not_marked) ... ok
test_record_changed_under_a_claim (test_t22_claims.Claims.test_record_changed_under_a_claim) ... ok
test_row_without_the_new_page (test_t22_claims.Claims.test_row_without_the_new_page) ... ok
test_the_tree_itself (test_t22_claims.Claims.test_the_tree_itself) ... FAIL
test_trace_file_changed (test_t22_claims.Claims.test_trace_file_changed) ... ok
test_record_equals_a_fresh_run (test_t22_profiler.Profiler.test_record_equals_a_fresh_run) ... ok
test_text_is_the_filter_records (test_t22_profiler.Profiler.test_text_is_the_filter_records) ... ok
test_files_are_the_cards (test_t22_words.Words.test_files_are_the_cards)
Every listed file but the report (written at the close) exists in the tree, under T-22's folder or the ... ok
test_green (test_t22_words.Words.test_green) ... ok
test_listed_file_missing (test_t22_words.Words.test_listed_file_missing) ... ok
test_main_prints_the_verdict (test_t22_words.Words.test_main_prints_the_verdict) ... ok
test_the_tree_itself (test_t22_words.Words.test_the_tree_itself) ... FAIL
test_timing_without_emulation (test_t22_words.Words.test_timing_without_emulation) ... ok
test_word_in_the_page (test_t22_words.Words.test_word_in_the_page) ... ok
test_word_in_the_plan (test_t22_words.Words.test_word_in_the_plan) ... ok

======================================================================
FAIL: test_card_line_changed (test_t22_claims.Claims.test_card_line_changed)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/docs/evidence/T-22/tools/test_t22_claims.py", line 99, in test_card_line_changed
    self.edit("README.md", "nothing to install: https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html",
  File "<repo>/docs/evidence/T-22/tools/test_t22_claims.py", line 55, in edit
    self.assertEqual(s.count(old), 1, "T22-PLANT the text %r is not in %s once" % (old, rel))
AssertionError: T22-PLANT the text 'nothing to install: https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html' is not in README.md once

======================================================================
FAIL: test_green (test_t22_claims.Claims.test_green)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/docs/evidence/T-22/tools/test_t22_claims.py", line 70, in test_green
    self.assertEqual((bad, fails), (0, []))
AssertionError: Tuples differ: (6, ['FAIL IMAGE the paragraph under the f[1040 chars]/)']) != (0, [])

First differing element 0:
6
0

Diff is 1213 characters long. Set self.maxDiff to None to see it.

======================================================================
FAIL: test_the_tree_itself (test_t22_claims.Claims.test_the_tree_itself)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/docs/evidence/T-22/tools/test_t22_claims.py", line 74, in test_the_tree_itself
    self.assertEqual((bad, [l for l in out if l.startswith("FAIL ")]), (0, []))
AssertionError: Tuples differ: (7, ['FAIL IMAGE the paragraph under the f[1040 chars]/)']) != (0, [])

First differing element 0:
7
0

Diff is 1213 characters long. Set self.maxDiff to None to see it.

======================================================================
FAIL: test_the_tree_itself (test_t22_words.Words.test_the_tree_itself)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<repo>/docs/evidence/T-22/tools/test_t22_words.py", line 60, in test_the_tree_itself
    self.assertEqual((bad, hits, [l for l in out if l.startswith("FAIL ")]), (0, 0, []))
AssertionError: Tuples differ: (1, 0, []) != (0, 0, [])

First differing element 0:
1
0

- (1, 0, [])
+ (0, 0, [])

----------------------------------------------------------------------
Ran 26 tests in 0.760s

FAILED (failures=4)
try (docs/evidence/T-22/tools): FAIL (4 failures, 0 errors)

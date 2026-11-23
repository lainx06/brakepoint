#!/usr/bin/env python3
"""P-01c A1: the red/green table, read from the committed records (red.txt, red-s1-guard-rerun.txt, green-<item>.txt).
Prints Markdown. Usage: python3 -I -B docs/evidence/P-01c/scripts/redgreen_table.py <docs/evidence/P-01c>"""
import os
import re
import sys

ROWS = [  # (file, method, tag, finding, red reason expected, ptrace)
    ("s7_test", "test_c7_valid_multiline_tests_pass", "C7", "B2 (R248)", "a valid multi-line [[ ]] refused", "no"),
    ("s7_test", "test_c7_the_line_count_stays_right", "C7", "B2", "refused at the [[ line, not the source's", "no"),
    ("s7_test", "test_c7_a_command_after_the_comment_is_still_read", "C7", "B2", "a # inside [[ not read as bash does", "no"),
    ("s7_test", "test_c7_an_unclosed_test_is_refused", "C7", "B2 control", "(control: refused on both)", "no"),
    ("s6_next", "test_c6_codex_revisit_is_refused", "C6", "C1 (R247)", "number 217 printed on 2026-11-01", "no"),
    ("s6_next", "test_c6_a_malformed_print_record_is_refused", "C6", "C1, stricter", "a malformed record used", "no"),
    ("s6_next", "test_c6_the_same_second_and_later_are_accepted", "C6", "C1 control", "(control)", "no"),
    ("s9_cards", "test_c8_a_two_letter_card_from_its_path", "C8", "R250", "SP-01 refused", "no"),
    ("s9_cards", "test_c8_card_option_forms", "C8", "R250", "ST-01 and SP-01 refused", "no"),
    ("s45_handoff", "test_c4_a_source_swapped_after_any_read_is_never_published_as_the_outside_file", "C4",
     "D1 (R245)", "the outside file published; after read 3 the header's sha256 is not the body's", "no"),
    ("s45_handoff", "test_c4h_a_hard_link_to_a_file_outside_is_refused", "C4h", "D1, stricter", "copied (exit 0)", "no"),
    ("s45_handoff", "test_c5_a_writer_into_the_name_is_never_replaced_silently", "C5", "D2 (R246)",
     "the writer's text replaced, exit 0", "no"),
    ("s1_text", "test_c1a_c1b_codex_computed_command_words_are_refused", "C1a, C1b", "B1 (R242), A2 text",
     "blockcheck: PASS", "no"),
    ("s1_text", "test_c9_command_words_that_could_be_a_builtin_are_refused", "C9", "plan 1b (R8)", "each accepted", "no"),
    ("s1_text", "test_c9_builtins_and_forms_that_run_text_are_refused", "C9", "plan 1a (F6)", "each accepted", "no"),
    ("s1_text", "test_c9_controls_still_pass", "C9", "controls", "5 of 11 rows: the deferred count differs (1887d2d "
     "defers what R8 now resolves)", "no"),
    ("s1_text", "test_c10_the_s01_forms_keep_their_results", "C10", "A2 table", "all 29 deferred (plan 1c's "
     "'after' differs)", "no"),
    ("s1_text", "test_c10_the_block_keeps_its_results", "C10", "control", "(control: same on both)", "no"),
    ("s1_guard", "test_c1c_codex_b1_blocks_in_full", "C1c", "B1 (R242)", "payload / eval marker ran, guard PASS", "yes"),
    ("s1_guard", "test_c2abc_a2_blocks_through_a_computed_shell", "C2a-c", "A2 (R243)", "rcfile and inline markers "
     "ran; C2c (control) refused on both", "yes"),
    ("s1_guard", "test_c2e_inline_shell_code_through_a_variable_option", "C2e", "A2 run time", "the -c source ran",
     "yes"),
    ("s1_guard", "test_c2f_inline_python_code_through_a_variable", "C2f", "A2 run time", "Python -c and -m ran", "yes"),
    ("s2_startup", "test_c2_text_rcfile_and_login", "C2", "A2 text (scope 2)", "each accepted", "no"),
    ("s2_startup", "test_c2d_an_rcfile_through_a_variable_option", "C2d", "A2 (scope 2)", "the rcfile ran; "
     "init-file not refused", "yes"),
    ("s2_startup", "test_c2g_startup_files_of_interactive_and_login_shells", "C2g", "A2 (scope 2)",
     "~/.bashrc, ~/.profile, ENV ran", "yes"),
    ("s2_startup", "test_c2g_imported_functions_are_refused", "C2g", "R258 Q7", "ran with an imported function", "yes"),
    ("s2_startup", "test_c2g_a_shell_whose_startup_files_are_not_modelled", "C2g", "scope 2, stricter", "zsh ran",
     "yes"),
    ("s3_qemu", "test_c3_the_pinned_qemu_child_is_checked", "C3", "A1 (R244)", "the pinned QEMU's child ran, guard "
     "PASS", "yes"),
    ("s3_qemu", "test_c3s_signals_passed_on_to_qemu_are_counted", "C3s", "R258 Q2", "no signal count", "yes"),
]
ITEM = {"s7_test": "s7", "s6_next": "s6", "s9_cards": "s9", "s45_handoff": "s45", "s1_text": "s1", "s1_guard": "s1",
        "s2_startup": "s2", "s3_qemu": "s3"}


def results(text):
    """{method: "FAIL" | "ERROR" | "ok" | "skipped"} from unittest -v output."""
    out = {}
    for m in re.finditer(r"^(test_\w+) \([^)]*\) \.\.\. (ok|skipped.*|FAIL|ERROR)?", text, re.M):
        if m.group(2):
            out[m.group(1)] = m.group(2).split()[0]
    for m in re.finditer(r"^(FAIL|ERROR): (test_\w+) ", text, re.M):
        out[m.group(2)] = m.group(1)
    return out


def main(argv):
    d = argv[1]
    red = results(open(os.path.join(d, "red.txt"), encoding="utf-8").read())
    rerun = results(open(os.path.join(d, "red-s1-guard-rerun.txt"), encoding="utf-8").read())
    greens = {i: results(open(os.path.join(d, "green-%s.txt" % i), encoding="utf-8").read()) for i in set(ITEM.values())}
    final = greens["s3"]
    print("| Tag | Finding | Test (test_p01c_<file>.py) | Red on 1887d2d's files | Red's reason (from the failure text) | "
          "Green at its item | Green at scope 3 (all tests) | ptrace |")
    print("|---|---|---|---|---|---|---|---|")
    bad = 0
    for f, meth, tag, finding, why, pt in ROWS:
        r = rerun.get(meth) if f == "s1_guard" else red.get(meth)
        g, gf = greens[ITEM[f]].get(meth, "missing"), final.get(meth, "missing")
        control = "control" in finding or why.startswith("(control")
        ok = g == "ok" and gf == "ok" and (control or r in ("FAIL", "ERROR"))
        bad += not ok
        print("| %s | %s | %s::%s | %s%s | %s | %s (green-%s.txt) | %s | %s |" % (
            tag, finding, f, meth, r, " (re-run, red-s1-guard-rerun.txt)" if f == "s1_guard" else "", why, g, ITEM[f],
            gf, pt))
    print("\nRows not as A1 needs (a finding test not red, or any test not green): %d" % bad)


if __name__ == "__main__":
    main(sys.argv)

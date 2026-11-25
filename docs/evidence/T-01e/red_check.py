#!/usr/bin/env python3
"""T-01e A1 (plan.md section 4 step 2; R282: red on clean clones of f3b2e38 and of the red commit). T-01d's red_check.py
with T-01e's EXPECT: each new test fails on a red run for its named reason.

  python3 -I -B docs/evidence/T-01e/red_check.py RUN_TXT

RUN_TXT is redgreen.sh's full output (build/t01e/<label>/run.txt). For every test of EXPECT it finds the test's
result line and every failure block (a subTest's included), and checks: a red test FAILed and the first line of each
of its failure blocks starts with "AssertionError: " + its tag and holds its named reason; a control passed. It prints
one line per test (`RED-OK`, `CONTROL-OK` or `WRONG`), then the counts, checked against unittest's own "Ran N tests"
totals (every test of the run is in EXPECT, and every test of EXPECT ran). Exit 0 when nothing is WRONG."""

import re
import sys

# test name -> (tag, the reason its first failure line must hold), or None for a control (it must pass)
EXPECT = {
    'test_b1u_make_parent_refuses_a_pid_that_is_not_a_make': ('B1u', 'make-parent did not refuse a pid that is not a make'),
    'test_b1u_make_parent_names_the_make_of_the_recipe': ('B1u', 'make-parent under /usr/bin/make did not print its sha256 and real path'),
    'test_b1u_make_identity_checks_the_running_bytes': ('B1u', 'build_tools has no make_identity'),
    'test_b1u_make_caller_checks_the_parent_make': ('B1u', 'make_caller_problems takes no make identity'),
    'test_c1i_card_id_accepts_every_loop_id': ('C1i', 'card-id refused the loop id'),
    'test_c1i_card_id_refuses_each_bad_text': ('C1i', 'card-id did not refuse'),
    'test_e1m_the_equal_traceprinter_line_passes': ('E1m', '--extra traceprinter=<sha256> refused a manifest whose one traceprinter line has that hash'),
    'test_e1m_each_wrong_traceprinter_line_is_refused': ('E1m', '--extra traceprinter=<sha256> did not refuse'),
    'test_e2u_an_entry_outside_the_file_bytes_of_an_exec_load_is_refused': ('E2u', 'elf_problem did not refuse the entry point'),
    'test_e2u_the_entry_inside_passes': None,
    'test_b1_a_make_planted_first_on_path': ('B1', 'B1: the planted make ran 2 times'),
    'test_b1r_the_run_targets_with_a_planted_make': ('B1r', 'the planted make ran 1 times'),
    'test_b1s_the_sdps_make_first_on_path': ('B1s', 'the stamp says make_source=sdp'),
    'test_b1p_a_parent_identity_that_is_not_this_make': ('B1p', 'make exited 0 (CRASHLAB_MK_PARENT_MAKE names a make that is not this one'),
    'test_b2_a_source_changed_after_make_target': ('B2', 'make exited 0 (target/hello/hello.c changed after make target; the manifest says git_modified_tracked_files=0'),
    'test_b2a_a_change_marked_assume_unchanged': ('B2a', 'make exited 0 (target/hello/hello.c changed after make target and marked assume-unchanged'),
    'test_b2d_a_file_outside_target_changed': ('B2d', 'make exited 0 (README changed after make target'),
    'test_c1_a_card_holding_shell_code': ('C1', "the card's text ran as code (marker made"),
    'test_c1b_the_backtick_form': ('C1b', "the card's text ran as code (marker made"),
    'test_c1o_o_card_check': ('C1o', "the card's text ran as code (marker made"),
    'test_c1t_each_target_that_uses_the_card': ('C1t', "the card's text ran as code (marker made"),
    'test_c1t_matrix_ctl_after_an_honest_target': ('C1t', "the card's text ran as code (marker made"),
    'test_c1w_a_loop_card_id': None,
    'test_d1_curdir_holding_a_command_substitution': ('D1', 'the folder name ran as code'),
    'test_d1b_curdir_holding_backticks': ('D1b', 'the folder name ran as code'),
    'test_d1m_curdir_in_a_prerequisite': ('D1m', 'the folder name ran as code'),
    'test_d1g_a_git_variable_name_holding_code': ('D1g', "a GIT_* variable's name ran as code"),
    'test_d1q_qnx_host_holding_a_backtick': ('D1q', "QNX_HOST's text ran as code"),
    'test_d1h_home_holding_a_sed_command': ('D1h', "HOME's text ran as code"),
    'test_kt_an_unlisted_host_traceprinter': ('KT', 'make exited 0 (a host traceprinter no descriptor lists)'),
    'test_e1_a_qnx_target_of_another_tree': ('E1', 'make image exited 0 with another QNX_TARGET (the script staged: True'),
    'test_e1t_a_qnx_target_of_another_tree_for_make_target': ('E1t', 'make target exited 0 with another QNX_TARGET'),
    'test_e1u_an_unlisted_traceprinter': ('E1u', 'make image exited 0 with an unlisted traceprinter'),
    'test_e1l_traceprinter_a_link_to_a_listed_copy': ('E1l', 'make image exited 0 with traceprinter a link'),
    'test_e1x_a_listed_traceprinter_that_is_not_elf': ('E1x', 'make image exited 0 with a traceprinter that is not ELF'),
    'test_e1r_the_manifest_names_traceprinter': ('E1r', 'the manifest has no traceprinter_package line'),
    'test_e2_an_entry_point_in_no_file_byte': ('E2', 'make target exited 0 with entry 0xdeadbeef in an empty exec PT_LOAD'),
    'test_e1c_the_honest_trace_image': None,
    'test_e1s_the_sdp_through_a_link': None,
}


def main(argv):
    if len(argv) != 1:
        print("usage: red_check.py RUN_TXT")
        return 2
    text = open(argv[0], encoding="utf-8", errors="replace").read()
    result = {}
    # a test with subTests prints its own line with no result ("... "), then one indented line per subTest
    for m in re.finditer(r"(?m)^(test_\w+) \([\w.]+\)(?:\n.*?)? \.\.\. ?(ok|FAIL|ERROR|skipped.*)?$", text):
        result[m.group(1)] = m.group(2) or "ok"
    blocks = {}
    for m in re.finditer(r"(?ms)^(FAIL|ERROR): (test_\w+) \((.*?)\)\n-{20,}\n(.*?)(?=^={20,}|^-{20,}\nRan |\Z)", text):
        body = m.group(4).strip().splitlines()
        first = next((l for l in body if re.match(r"^\w*(Error|Exception)\b", l)), body[-1] if body else "")
        blocks.setdefault(m.group(2), []).append((m.group(1), first))
        if result.get(m.group(2)) == "ok":   # a failing subTest leaves the test's own line at ok in -v mode
            result[m.group(2)] = m.group(1)
    ran = sum(int(n) for n in re.findall(r"(?m)^Ran (\d+) tests? in ", text))
    wrong = 0
    for t in sorted(set(EXPECT) | set(result)):
        exp = EXPECT.get(t, "missing")
        got = result.get(t)
        if exp == "missing":
            verdict, why = "WRONG", "not in EXPECT"
        elif got is None:
            verdict, why = "WRONG", "did not run"
        elif exp is None:
            verdict, why = ("CONTROL-OK", "passed") if got == "ok" and t not in blocks else ("WRONG", "a control failed")
        else:
            tag, reason = exp
            bad = [f for k, f in blocks.get(t, []) if k != "FAIL" or not f.startswith("AssertionError: %s: " % tag)
                   or reason not in f]
            if got != "FAIL" or not blocks.get(t):
                verdict, why = "WRONG", "result %s" % got
            elif bad:
                verdict, why = "WRONG", "a failure is not the named one: %s" % bad[0][:200]
            else:
                verdict, why = "RED-OK", "%d failure block(s), each: %s ... %s" % (len(blocks[t]), tag, reason)
        wrong += verdict == "WRONG"
        print("%-10s %-58s %s" % (verdict, t, why))
    print("tests in EXPECT: %d; tests the run printed: %d; unittest's Ran totals: %d" % (len(EXPECT), len(result), ran))
    if ran != len(result) or len(result) != len(EXPECT):
        print("WRONG: the counts differ")
        wrong += 1
    print("red_check: %d wrong" % wrong)
    return 0 if wrong == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

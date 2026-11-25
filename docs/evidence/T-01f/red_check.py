#!/usr/bin/env python3
"""T-01f A1 (plan.md section 4 step 2; R288: red on clean clones of 214db3d and of the red commit). T-01e's
red_check.py with T-01f's EXPECT and two changes: a named reason may list alternatives (FA1f's subTests fail on
214db3d in three ways, each named), and a test of the run that EXPECT does not name is a control (every other test of
the changed T-01d and T-01e files): it must pass.

  python3 -I -B docs/evidence/T-01f/red_check.py RUN_TXT

RUN_TXT is redgreen.sh's full output (build/t01f/<label>/run.txt). For every test of EXPECT it finds the test's
result line and every failure block (a subTest's included), and checks: a red test FAILed and the first line of each
of its failure blocks starts with "AssertionError: " + its tag + ": " and holds one of its named reasons; a control
passed. It prints one line per test (`RED-OK`, `CONTROL-OK` or `WRONG`), then the counts, checked against unittest's
own "Ran N tests" totals (every test of the run is counted, and every test of EXPECT ran). Exit 0 when nothing is
WRONG."""

import re
import sys

# test name -> (tag, the reason, or a tuple of reasons, its failure lines must hold), or None for a named control
EXPECT = {
    # tests/host/test_t01f_build_chain.py
    'test_fa1_ignore_errors': ('FA1', 'make target with MAKEFLAGS=-i exited 0, not 2'),
    'test_fa1f_each_refused_letter_in_four_forms': ('FA1f', ('exited 0, not 2', 'exited 1, not 2',
                                                             '(the refusal came from a recipe: True)')),
    'test_fa1m_three_refused_letters': ('FA1m', 'make -e -i -n target exited 0, not 2'),
    'test_fa1c_makeflags_on_the_command_line': ('FA1c', 'make target MAKEFLAGS=-i exited 0, not 2'),
    'test_fa1e_eval_in_three_forms': ('FA1e', '(the refusal came from a recipe: True)'),
    'test_fa1p_p_on_help': ('FA1p', 'make -p help exited 0, not 2'),
    'test_fa1k_honest_flags_pass': None,
    'test_fa2_no_caller_qemu': ('FA2', 'make qemu with MAKEFLAGS=-e started the runner'),
    'test_fa2i_ignore_errors_qemu': ('FA2i', 'make qemu with MAKEFLAGS=-i exited 0, not 2'),
    'test_fa2c_qemus_own_recipe': ('FA2c', 'make -o card-check qemu QCCFLAGS=-DX started the runner'),
    'test_fa2r_the_other_recipes': ('FA2r', 'QCCFLAGS=-DX ran its recipe'),
    'test_fc2_traceprinter_link': ('FC2', "make image PROFILE=trace exited 0 with the target tree's usr/bin a link out"),
    'test_fc2q_qnx_host_usr_bin_a_link_out': ('FC2q', 'make target exited 0 with $QNX_HOST/usr/bin a link out'),
    'test_fc2m_common_bin_a_link_out': ('FC2m', 'make image PROFILE=none exited 0 with host/common/bin a link out'),
    'test_fe1m_make_target_with_codexs_header': ('FE1m', "make target exited 0 with Codex's header"),
    # tests/host/test_t01f_units.py
    'test_fa1l_the_blocks_letters_and_reasons_are_make_callers': ('FA1l', 'the Makefile has no parse-time letter reasons'),
    'test_fa2s_every_recipe_starts_with_make_caller': ('FA2s', '10 recipe(s) do not start with @$(CALLER_CHECK)'),
    'test_fc2u_each_usr_bin_tool_through_a_linked_folder': ('FC2u', 'passed with $QNX_HOST/usr/bin a link out of the SDP'),
    'test_fc2u_mkqnximage_through_a_linked_folder': ('FC2u', 'sdp-tool mkqnximage passed with host/common/bin a link out'),
    'test_fc2u_the_target_traceprinter_through_a_linked_folder': ('FC2u', 'sdp-target traceprinter passed with its folder a link out'),
    'test_fc2u_make_ids_check_of_the_sdps_make': ('FC2u', "make_check of the SDP's make through a linked folder: 'PASSED"),
    'test_fc2i_a_link_that_stays_inside_the_sdp': ('FC2i', 'sdp-tool qcc passed with $QNX_HOST/usr/bin a link to another folder of the SDP'),
    'test_fc2w_the_whole_sdp_behind_a_link': None,
    'test_fe1_elf_overflow': ('FE1', "elf-check on Codex's header printed 'elf_check prog ok'"),
    'test_fe1b_the_edge_of_the_address_space': ('FE1b', 'gave None'),
    # tests/host/test_t01f_scrub.py
    'test_fb1_qemu_home_sed': ('FB1', "HOME's text ran as code in qemu-run.sh (marker made"),
    'test_fb1c_a_plain_home_is_written_as_tilde': None,
    'test_fb1a_home_holding_a_sed_command': ('FB1a', "HOME's text ran as code in a5-check.sh (marker made"),
    'test_fb1l_a_login_holding_a_sed_command': ('FB1l', 'the login name ran as code in a5-check.sh (marker made'),
    'test_fb1lc_a_plain_login_is_shown_as_login': None,
    'test_fb1w_the_login_is_a_fixed_string': ('FB1w', "the login a.c was read as a pattern: docs/w.txt's word abc"),
    'test_fb1v_python3_in_a_folder_holding_shell_code': ('FB1v', "the python3 folder's name ran as code in verify.sh's wrapper (marker made"),
    # docs/evidence/T-01f/tools/test_t01f_loop.py
    'test_fb1r_review_with_a_home_holding_a_sed_command': ('FB1r', "HOME's text ran as code in review.sh (marker made"),
    'test_fb1s_loop_show_with_a_home_holding_a_sed_command': ('FB1s', "HOME's text ran as code in loop_show (marker made)"),
    'test_fb1sb_loop_show_cuts_only_the_home_folder': ('FB1sb', "loop_show with HOME=/a/b printed ['~c'"),
    # the changed tests (section 2): Mx red for its new block check; F2p and R285's five pass on 214db3d too
    'test_mx_the_reader_agrees_with_makes_database': ('Mx', 'the Makefile has no T-01f block'),
    'test_f2p_bash_env_at_parse_time': None,
    'test_b1p_a_parent_identity_that_is_not_this_make': None,
    'test_e1_a_qnx_target_of_another_tree': None,
    'test_e1t_a_qnx_target_of_another_tree_for_make_target': None,
    'test_kt_an_unlisted_host_traceprinter': None,
    'test_e1u_an_unlisted_traceprinter': None,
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
    wrong = named = 0
    for t in sorted(set(EXPECT) | set(result)):
        exp = EXPECT.get(t, "other")
        got = result.get(t)
        named += t in EXPECT
        if got is None:
            verdict, why = "WRONG", "did not run"
        elif exp is None or exp == "other":
            kind = "a named control" if exp is None else "another test of the run (a control)"
            verdict, why = ("CONTROL-OK", "passed") if got == "ok" and t not in blocks else ("WRONG", kind + " failed")
        else:
            tag, reasons = exp
            reasons = reasons if isinstance(reasons, tuple) else (reasons,)
            bad = [f for k, f in blocks.get(t, []) if k != "FAIL" or not f.startswith("AssertionError: %s: " % tag)
                   or not any(r in f for r in reasons)]
            if got != "FAIL" or not blocks.get(t):
                verdict, why = "WRONG", "result %s" % got
            elif bad:
                verdict, why = "WRONG", "a failure is not a named one: %s" % bad[0][:200]
            else:
                verdict, why = "RED-OK", "%d failure block(s), each: %s ... %s" % (len(blocks[t]), tag,
                                                                                " | ".join(reasons))
        wrong += verdict == "WRONG"
        print("%-10s %-58s %s" % (verdict, t, why))
    print("tests in EXPECT: %d (all ran: %s); tests the run printed: %d; unittest's Ran totals: %d"
          % (len(EXPECT), named == len(EXPECT) and all(t in result for t in EXPECT), len(result), ran))
    if ran != len(result) or not all(t in result for t in EXPECT):
        print("WRONG: the counts differ, or a test of EXPECT did not run")
        wrong += 1
    print("red_check: %d wrong" % wrong)
    return 0 if wrong == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

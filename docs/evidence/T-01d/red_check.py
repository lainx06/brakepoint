#!/usr/bin/env python3
"""T-01d A1 (plan.md section 4 step 2): each new test fails on a red run for its named reason.

  python3 -I -B docs/evidence/T-01d/red_check.py RUN_TXT

RUN_TXT is redgreen.sh's full output (build/t01d/<label>/run.txt). For every test of EXPECT it finds the test's
result line and every failure block (a subTest's included), and checks: a red test FAILed and the first line of each
of its failure blocks starts with "AssertionError: " + its tag and holds its named reason; a control passed. It prints
one line per test (`RED-OK`, `CONTROL-OK` or `WRONG`), then the counts, checked against unittest's own "Ran N tests"
totals (every test of the run is in EXPECT, and every test of EXPECT ran). Exit 0 when nothing is WRONG."""

import re
import sys

# test name -> (tag, the reason its first failure line must hold), or None for a control (it must pass)
EXPECT = {
    "test_a1g_git_pin_on_the_command_line": ("A1g", "make exited 0 (GIT_PIN= on the command line; stamp git_commit=0000"),
    "test_a1s_stamp_py_on_the_command_line": ("A1s", "make exited 0 (STAMP_PY= on the command line; the other git ran"),
    "test_b1c_groups_on_the_command_line": ("B1c", "evil built from rogue/: True"),
    "test_b1e_groups_from_the_environment_with_e": ("B1e", "evil built: True"),
    "test_b1g_a_group_that_is_not_a_plain_name": ("B1g", "evil built: True"),
    "test_b1l_a_mutant_patch_adding_a_link_outside_the_tree": ("B1l", "x built from it: True"),
    "test_b1m_a_missing_group_folder": ("B1m", "make exited 0 (the source group features has no folder)"),
    "test_b1n_a_program_name_that_is_not_plain": ("B1n", "program a=b built: True"),
    "test_b2_a_name_that_forges_the_count_line": ("B2", "count lines ['src_blob_mismatches=0', 'src_blob_mismatches=1']"),
    "test_c1i_build_py_for_image": ("C1i", "it ran: True"),
    "test_c1t_build_py_for_target": ("C1t", "a text program built: True"),
    "test_d1_the_control_passes": None,
    "test_d1a_a_pt_load_beyond_the_file": ("D1a", "elf_problem accepted a PT_LOAD of 4096 file bytes"),
    "test_d1b_a_qcc_writing_a_pt_load_beyond_the_file": ("D1b", "make exited 0 (programs whose PT_LOAD holds 4096"),
    "test_d1c_p_filesz_larger_than_p_memsz": ("D1c", "elf_problem accepted a PT_LOAD with p_filesz 64 > p_memsz 32"),
    "test_d1d_an_offset_that_would_wrap": ("D1d", "elf_problem accepted a PT_LOAD at offset 2**64-8"),
    "test_d2b_bin_on_the_command_line": ("D2b", "the rogue program staged: True"),
    "test_d2m_a_matrix_program_swapped": ("D2m", "exited 0 with simd swapped after make target"),
    "test_d2s_a_program_swapped_after_make_target": ("D2s", "the text staged: True"),
    "test_e1_a_name_that_forges_a_hash_line": ("E1", "the stamp holds it as a line: True"),
    "test_e1h_two_hash_lines_for_one_program": ("E1h", "make exited 0 (a hash line added by hand)"),
    "test_e1k_a_key_twice_in_the_manifest": ("E1k", "the manifest's src_blob_mismatches lines: 2"),
    "test_f1_shell_on_the_command_line": ("F1", "make exited 0 (SHELL= on the command line; the caller's shell ran"),
    "test_f2p_bash_env_at_parse_time": ("F2p", "the BASH_ENV hook ran 1 times at parse time"),
    "test_f2r_bash_env_in_recipes": ("F2r", "the BASH_ENV/ENV hook ran"),
    "test_k4_makeflags_f_from_the_environment": None,
    "test_k5_honest_run_targets_and_the_sdps_makeflags": None,
    "test_l1_qccflags_on_the_command_line": ("L1", "qcc got the flag 2 times"),
    "test_l2i_makefiles_for_image": ("L2i", "the file read: True"),
    "test_l2m_makefiles_for_matrix_ctl": ("L2m", "exited 0 with MAKEFILES set (the file read: True)"),
    "test_l2t_makefiles_for_target": ("L2t", "the file read: True"),
    "test_l3_run_on_the_command_line_of_make_lab": ("L3", "ran that command in the runner's place"),
    "test_ld_each_loader_variable_is_refused": ("LD", "has no make_caller_problems"),
    "test_m2_the_frozen_readers_skip_the_program_lines": ("M2", "the scratch build wrote no program_sha256 line"),
    "test_m3_every_committed_manifest_passes_the_line_rules": ("M3", "has no manifest_line_problems"),
    "test_m_only_the_inputs_lack_override": ("M", "41 names without override, not the seven inputs"),
    "test_mc_a_value_is_never_printed": ("MC", "has no make_caller_problems"),
    "test_mc_each_rule": ("MC", "has no make_caller_problems"),
    "test_mc_the_command": ("MC", "has no make_caller_problems"),
    "test_mc_the_honest_environment_passes": ("MC", "has no make_caller_problems"),
    "test_mc_without_the_makefiles_values_it_refuses": ("MC", "has no make_caller_problems"),
    "test_mf_each_refused_flag_is_refused_by_name": ("MF", "has no make_caller_problems"),
    "test_mf_every_allowed_form_passes": ("MF", "has no make_caller_problems"),
    "test_mk_each_rule": ("MK", "has no cmd_manifest_check"),
    "test_mk_the_control_passes": ("MK", "has no cmd_manifest_check"),
    "test_mr_the_reader_sees_every_form": None,
    "test_mx_the_reader_agrees_with_makes_database": ("Mx", "41 names without override, not the seven inputs"),
    "test_p1_o_skips_no_check": ("P1", "-o git-guard -o require-qnx; a stamp written: True"),
    "test_p2_eval": ("P2", "a stamp written: True"),
    "test_p3_n_and_i_on_a_run_target": ("P3", "make -n boot-test ran the runner with no build"),
    "test_p4_make_and_shell_text_in_inputs": ("P4", "text ran as code"),
    "test_p5_make_from_the_environment": ("P5", "the fake make ran ['make target', 'make image PROFILE=none']"),
    "test_p6a_exported_functions": ("P6a", "exported functions ran (grep calls that went to the function: 2"),
    "test_p6b_shellopts_with_a_ps4_command": ("P6b", "ran the PS4 command 73 times"),
    "test_p6c_cdpath": ("P6c", "CDPATH moved a cd"),
    "test_pg_each_rule": ("PG", "has no cmd_programs"),
    "test_pg_the_control_passes": ("PG", "has no cmd_programs"),
    "test_s6_the_stamp_lists_every_program": ("S6", "the stamp has no program_sha256 line"),
    "test_s6u_program_lines_from_the_checked_bytes": ("S6u", "no program_sha256 line for hello"),
    "test_u_staged_and_tracked_refuse": ("U", "tracked printed a path with a newline instead of refusing"),
    "test_u_the_control_passes": None,
    "test_u_tree_refuses_each_kind": ("U", "tree printed a path with a"),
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

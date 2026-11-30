#!/usr/bin/env python3
"""T-01g A1 (plan.md section 4 step 2; R316: red on clean clones of b6fb141 and of the red commit). T-01f's
red_check.py (docs/evidence/T-01f/red_check.py) with T-01g's EXPECT and one change, which makes it stricter: a named
reason is the whole rest of the failure block's first line, not a part of it. Each failure block's first line must be
exactly "AssertionError: " + its tag + ": " + one of its named reasons.

  python3 -I -B docs/evidence/T-01g/red_check.py RUN_TXT

RUN_TXT is redgreen.sh's full output (build/t01g/<label>/run.txt). For every test of EXPECT it finds the test's
result line and every failure block (a subTest's included), and checks: a red test FAILed and the first line of each
of its failure blocks is its tag and one of its named reasons; a control passed. A test of the run that EXPECT does not
name is a control too: it must pass. It prints one line per test (`RED-OK`, `CONTROL-OK` or `WRONG`), then the counts,
checked against unittest's own "Ran N tests" totals (every test of the run is counted, and every test of EXPECT ran).
Exit 0 when nothing is WRONG."""

import re
import sys

TWICE = "build_tools: refusing: the stamp names the program reference twice"
USAGE = "; stderr begins: T-01c (scopes 3 and 4, plan docs/evidence/T-01c/plan.md 1.3"   # b6fb141: no such command


def usage(rc):
    return "matrix-program exited 2, not %d%s" % (rc, USAGE)


# test name -> (tag, the reason, or a tuple of reasons, its failure lines must be), or None for a named control
EXPECT = {
    # tests/host/test_t01g_build_chain.py
    'test_gc0_the_calibration_build': ('GC0', 'make image PROFILE=matrix exited 2, not 0; its refusing lines: ' + TWICE),
    'test_gc0m_the_calibration_build_through_make_matrix': (
        'GC0m', 'make matrix CTRL=target/controllers/reference.c NAME=reference exited 2, not 0 (the runner ran 0 '
                'time(s)); its refusing lines: ' + TWICE),
    'test_gc1_a_rebuilt_binary_that_differs': (
        'GC1', 'make matrix-ctl exited 0, not 2 (make image PROFILE=matrix exited 2; its refusing lines: %s)' % TWICE),
    'test_gs2c_ctrl_a_copy_outside_the_source_groups': None,
    'test_gs2b_name_not_a_lab_program': None,
    'test_gs2m_a_malformed_program_line': None,
    'test_gs2n_no_program_line': None,
    'test_gk_the_honest_ctl_x_build': None,
    # tests/host/test_t01g_units.py
    'test_gu1_the_calibration_case_equal_hashes': ('GU1', usage(0)),
    'test_gu2_the_calibration_case_different_hashes': ('GU2', usage(1)),
    'test_gu3_ctrl_not_the_programs_own_source': ('GU3', usage(0)),
    'test_gu4_not_exactly_one_stamp_line_for_name': ('GU4', usage(0)),
    'test_gu5_a_malformed_line_for_name': ('GU5', usage(0)),
    'test_gu6_the_elf_check_output_not_one_line_for_name': ('GU6', usage(1)),
    'test_gu7_arguments_and_an_unreadable_stamp': ('GU7', usage(1)),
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
            lines = ["AssertionError: %s: %s" % (tag, r) for r in reasons]
            bad = [f for k, f in blocks.get(t, []) if k != "FAIL" or f not in lines]
            if got != "FAIL" or not blocks.get(t):
                verdict, why = "WRONG", "result %s" % got
            elif bad:
                verdict, why = "WRONG", "a failure is not a named one: %s" % bad[0][:300]
            else:
                verdict, why = "RED-OK", "%d failure block(s), each: %s: %s" % (len(blocks[t]), tag,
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

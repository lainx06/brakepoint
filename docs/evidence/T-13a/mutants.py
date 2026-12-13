#!/usr/bin/env python3
"""throwaway, not product code (T-13a A4; NEXT B2, R418): one mutant per exit-code branch of `brakepoint grade`, the
branches of `diff` and `verify`, and (B2) of `explain`, `export` and `doctor`, each run against its named test of
docs/evidence/T-13a/tools. A mutant is one text replacement in cli/brakepoint.py; its search text must occur exactly
once (T-01f's lesson). Each run is a child `python3 -I -B` that
loads the mutated text as the module `brakepoint` (sys.modules, __file__ the real path, so the module finds the
repository as the real one does), then runs only the named test (T-04c's lesson: a mutant counts only if its named
test runs). The same harness first runs every named test on the unmutated text: each must pass there.
A mutant is CAUGHT when its named test fails or errors on it. Nothing is written into the tree: the mutated text exists
only in the child's memory.
Usage (repository root): python3 -I -B docs/evidence/T-13a/mutants.py
Prints one line per run and `MUTANTS caught=<n> of <n>` and `MUTANTS=PASS|FAIL` last. Exit 0 PASS, 1 FAIL.
"""
import hashlib
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
SRC = os.path.join(REPO, "cli", "brakepoint.py")
TOOLS = os.path.join(REPO, "docs", "evidence", "T-13a", "tools")

# (id, the branch it hits, search text, replacement, named test)
MUTANTS = [
    ("g0", "grade exit 0", 'return 0, "Exit 0: every one', 'return 2, "Exit 0: every one',
     "test_t13a_grade.StandIn.test_exit0_every_applying_cell_pass"),
    ("g1", "grade exit 1", 'return 1, "Exit 1: %d of %d applying', 'return 2, "Exit 1: %d of %d applying',
     "test_t13a_grade.StandIn.test_exit1_a_fail_beats_inconclusive"),
    ("g2i", "grade exit 2 (INCONCLUSIVE)", 'return 2, "Exit 2: no cell is FAIL and', 'return 0, "Exit 2: no cell is '
     'FAIL and', "test_t13a_grade.StandIn.test_exit2_inconclusive_without_fail"),
    ("g2n", "grade exit 2 (no cell applies)", "    if not applying:\n        return 2,",
     "    if not applying:\n        return 0,", "test_t13a_grade.StandIn.test_exit2_when_no_cell_applies"),
    ("g3c", "grade exit 3 (the checker's exit 3)", "    if checker_exit != 0:\n        return 3,",
     "    if checker_exit not in (0, 3):\n        return 3,", "test_t13a_grade.StandIn.test_exit3_checker_exit3_beats_fail"),
    ("g3r", "grade exit 3 (cannot run)", 'code, sentence = 3, "Exit 3: the checker could not give',
     'code, sentence = 2, "Exit 3: the checker could not give', "test_t13a_grade.StandIn.test_exit3_cannot_run"),
    ("g3u", "exit 3 (bad arguments)", '        print(ap.format_usage(), end="", file=sys.stderr)\n        return 3',
     '        print(ap.format_usage(), end="", file=sys.stderr)\n        return 2',
     "test_t13a_grade.StandIn.test_exit3_bad_arguments"),
    ("gB", "the checker's -B wrapper", "exec -a \"$0\" %s -B \"$@\"", "exec -a \"$0\" %s \"$@\"",
     "test_t13a_grade.StandIn.test_wrapper_gives_children_B"),
    ("gJ", "junit: INCONCLUSIVE as an error", 'ET.SubElement(case, "error", message="INCONCLUSIVE"',
     'ET.SubElement(case, "skipped", message="INCONCLUSIVE"', "test_t13a_grade.StandIn.test_junit_form"),
    ("d3", "diff exit 3", "        if problems or not rows:\n            code = 3",
     "        if problems or not rows:\n            code = 0", "test_t13a_diff.StandIn.test_exit3_when_a_run_is_not_judged"),
    ("dP", "diff: the controller's pid", 'c.get("device") == device and c.get("pid") == pid',
     'c.get("device") == device', "test_t13a_diff.Facts.test_log_opened_by_another_pid_only"),
    ("v", "verify's exit code", "    return p.returncode if p.returncode >= 0 else 128 - p.returncode",
     "    return 0", "test_t13a_verify.StandIn.test_exit_codes_passed_on"),
    # NEXT B2 (R418): explain, export, doctor
    ("e0", "explain exit 0", '    return 0 if res["exit"] == 0 else 3', '    return 3 if res["exit"] == 0 else 3',
     "test_t13a_explain.StandIn.test_cell_sentence_section_lines"),
    ("e3c", "explain exit 3 (the checker's exit)", '    return 0 if res["exit"] == 0 else 3',
     '    return 0 if res["exit"] == 0 else 0', "test_t13a_explain.StandIn.test_exit3_checker"),
    ("e3r", "explain exit 3 (an unknown row)", "        if row not in rows:", "        if False:",
     "test_t13a_explain.StandIn.test_exit3_unknown_row_or_rule"),
    ("e3u", "explain exit 3 (an unknown rule)", "        if len(result) != 1:", "        if len(result) > 1:",
     "test_t13a_explain.StandIn.test_exit3_unknown_row_or_rule"),
    ("x0", "export exit 0", "    return 0\n\n\ndef doctor_lines(", "    return 3\n\n\ndef doctor_lines(",
     "test_t13a_export.StandIn.test_two_exports_equal_and_manifest"),
    ("x3", "export exit 3 (a link in the run)", "            if os.path.islink(p) or not os.path.isfile(p):",
     "            if not os.path.isfile(p):", "test_t13a_export.StandIn.test_exit3"),
    ("xT", "export's fixed times", "len(data), 0, 0o644, 0, 0", "len(data), 1, 0o644, 0, 0",
     "test_t13a_export.StandIn.test_two_exports_equal_and_manifest"),
    ("k0", "doctor exit 0", "    return 0 if not bad else 1", "    return 1 if not bad else 1",
     "test_t13a_doctor.Planted.test_all_needed_pass"),
    ("k1", "doctor exit 1", "    return 0 if not bad else 1", "    return 0 if not bad else 0",
     "test_t13a_doctor.Planted.test_each_planted_missing_item_fails"),
    ("kL", "doctor: the lab's checks do not count", 'bad = [t for need, ok, t in lines if need == "verify.sh" and not ok]',
     "bad = [t for need, ok, t in lines if not ok]", "test_t13a_doctor.Planted.test_lab_lines_do_not_change_the_exit"),
]

CHILD = r"""
import sys, types, unittest
src, path, tools, test = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, tools)
m = types.ModuleType("brakepoint")
m.__file__ = path
sys.modules["brakepoint"] = m
exec(compile(open(src, encoding="utf-8").read() if src != "-" else sys.stdin.read(), path, "exec"), m.__dict__)
suite = unittest.defaultTestLoader.loadTestsFromName(test)
r = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
print("ran=%d failures=%d errors=%d" % (r.testsRun, len(r.failures), len(r.errors)))
sys.exit(0 if r.wasSuccessful() and r.testsRun > 0 else 1)
"""


def run(text, test):
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-c", CHILD, "-", SRC, TOOLS,
                        test], input=text.encode("utf-8"), capture_output=True, cwd=REPO, timeout=900)
    last = (p.stdout.decode("utf-8", "replace").strip().split("\n") or [""])[-1]
    return p.returncode, last


def main():
    with open(SRC, encoding="utf-8") as f:
        text = f.read()
    print("source cli/brakepoint.py sha256 %s" % hashlib.sha256(text.encode("utf-8")).hexdigest())
    bad, caught = 0, 0
    for mid, branch, old, new, test in MUTANTS:
        n = text.count(old)
        if n != 1:
            print("MUTANT %s REFUSED: its search text occurs %d times, not once" % (mid, n))
            bad += 1
            continue
        rc0, l0 = run(text, test)
        rc1, l1 = run(text.replace(old, new, 1), test)
        ok = rc0 == 0 and rc1 != 0 and "ran=0" not in l1
        caught += ok
        print("MUTANT %s (%s) test %s: unmutated exit=%d %s; mutant exit=%d %s; %s" % (
            mid, branch, test, rc0, l0, rc1, l1, "CAUGHT" if ok else "NOT CAUGHT"))
    print("MUTANTS caught=%d of %d" % (caught, len(MUTANTS)))
    ok = caught == len(MUTANTS) and bad == 0
    print("MUTANTS=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

"""T-11b step 4b (R375 T11-02, "the runner's exit code is the first failure's; 9 when the overflow is the only one; the
EXIT line always shows the overflow"): the order of the runner's exit codes when the launcher's records overflowed.
target/runner/runner.c is QNX code, so the test reads its text and builds, with tests/host/test_t07b_runner_report.py's
harness (main's declarations, the report and its helpers, cut from the source and compiled with gcc), the code from
`stop:` to `report:`'s last two statements followed by the report; the harness's exit code is main's `return rc;`.

X1 the HAM attach failure sets 8 and jumps to `stop:`, before which the overflow is not yet measured (its line is after
`stop:`). X2 after `stop:`, every line that sets rc is the body of an `if (rc == 0 && ...)`: no later code replaces an
earlier failure's code. X3 the two statements, run: the overflow alone exits 9; the HAM attach failure with an overflow
exits 8 (T11-02's case); simd's failure with an overflow exits 4; neither exits 0; and in each overflow case the EXIT
line (and the HAM line) shows `restarted_pid=overflow`. X4 docs/trace-format.md's T-11b addition states the order once.
M1 X1-X3 fail on planted copies (the 9 set without `rc == 0`, the attach failure's jump moved to `report:`, a 9 set
before `stop:`). Each failure message starts with its tag.
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import test_t07b_runner_report as T07B  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
DOC = os.path.join(REPO, "docs", "trace-format.md")
ATTACH = ("            rc = attach_rc == -3 ? 2 : 8;   /* 8: HAM's set-up failed, no arm */\n"
          "            goto stop;\n")
MEASURE = "        launch_overflow = launch_overflowed(nlaunch0, nlaunch1);"
LAST = "    if (rc == 0 && (!simd_done || !WIFEXITED(simd_status) || WEXITSTATUS(simd_status) != 0)) {\n"
SENTENCE = ("- **The runner's exit code** (R375, T11-02): it is the first failure's, and 9 only when the overflow is "
            "the only one;\n"
            "  a run whose HAM attach failed (8) or whose simd failed (4) keeps that code, and its EXIT line still "
            "shows\n"
            "  `restarted_pid=overflow`.\n")
SECTION = "## REJECT and the allowance records (T-11b;"
# (case, the T-07b harness's case, overflow, the exit code, the overflow shown)
CASES = (("the overflow alone", "f8", 1, 9, True), ("the HAM attach failure with an overflow (T11-02)",
                                                    "f8-attach-failed", 1, 8, True),
         ("simd's failure with an overflow", "f8-simd-failed", 1, 4, True), ("neither", "f8", 0, 0, False),
         ("the HAM attach failure alone", "f8-attach-failed", 0, 8, False))


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def main_text(src):
    return src[src.index("int main(int argc, char **argv)\n{\n"):]


def x1_problems(src):
    main = main_text(src)
    stop = main.find("\nstop:\n")
    a = main.find(ATTACH)
    p = []
    if main.count(ATTACH) != 1 or not 0 <= a < stop:
        p.append("X1: the HAM attach failure does not set 8 and jump to stop: once, before stop:")
    if main.count(MEASURE) != 1 or not 0 <= stop < main.find(MEASURE):
        p.append("X1: the overflow is not measured once, after stop:")
    return p


def x2_problems(src):
    main = main_text(src)
    stop, report = main.find("\nstop:\n"), main.find("\nreport:\n")
    if not 0 <= stop < report:
        return ["X2: main has no stop: before report:"]
    lines = main[:report].split("\n")
    start = main[:stop].count("\n") + 1
    p = []
    sets = 0
    for i in range(start, len(lines)):
        if re.match(r"\s*rc = ", lines[i]):
            sets += 1
            if not re.match(r"    if \(rc == 0 && .*\) \{(\s*/\*.*\*/)?$", lines[i - 1]):
                p.append("X2: rc is set after stop: outside an `if (rc == 0 && ...)`: %r" % lines[i].strip())
    if sets != 2:
        p.append("X2: %d lines set rc after stop:, not the two (4 and 9)" % sets)
    if "rc = 9;" not in main[stop:report] or main.count("rc = 9;") != 1:
        p.append("X2: rc = 9 is not set once, after stop:")
    return p


def exit_decision(src):
    """main's text from its last two statements before `report:` up to `report:`."""
    main = main_text(src)
    a, b = main.find(LAST), main.find("\nreport:\n")
    if not 0 <= a < b:
        return None
    return main[a:b + 1]


def harness_text(src, decision):
    extra = ('    if (argc > 2 && strcmp(argv[2], "overflow") == 0) {\n        launch_overflow = 1;\n    }\n'
             '    if (strcmp(which, "f8-simd-failed") == 0) {\n        simd_status = 1 << 8;\n    }\n')
    text = T07B.harness(src, True)
    jump = "    goto report;\n"
    assert text.count(jump) == 1, "the T-07b harness's jump"
    return text.replace(jump, extra + decision, 1)


def run_cases(src, tmp):
    """{case: (exit code, stdout)}, or (None, why)."""
    decision = exit_decision(src)
    if decision is None:
        return None, "X3: no decision lines before report:"
    c, exe = os.path.join(tmp, "x.c"), os.path.join(tmp, "x")
    with open(c, "w", encoding="utf-8") as f:
        f.write(harness_text(src, decision))
    r = subprocess.run(["gcc", "-std=gnu11", "-w", "-I", T07B.INCLUDE, "-o", exe, c], capture_output=True,
                       timeout=120)
    if r.returncode != 0:
        return None, "X3: the harness did not build: %s" % r.stderr.decode(errors="replace")[-400:]
    out = {}
    for case, which, over, _, _ in CASES:
        p = subprocess.run([exe, which] + (["overflow"] if over else []), capture_output=True, timeout=30)
        out[case] = (p.returncode, p.stdout.decode(errors="replace"))
    return out, ""


def x3_problems(src):
    with tempfile.TemporaryDirectory() as tmp:
        out, why = run_cases(src, tmp)
    if out is None:
        return [why]
    p = []
    for case, _, _, want, shown in CASES:
        rc, text = out[case]
        exits = [l for l in text.splitlines() if l.startswith("EXIT ")]
        hams = [l for l in text.splitlines() if l.startswith("HAM ")]
        if rc != want:
            p.append("X3: %s: exit %d, not %d" % (case, rc, want))
        if len(exits) != 1 or (" restarted_pid=overflow " in exits[0] + " ") != shown:
            p.append("X3: %s: the EXIT line %s restarted_pid=overflow: %r" % (case, "lacks" if shown else "shows",
                                                                            exits))
        if len(hams) != 1 or (" restarted_pid=overflow " in hams[0] + " ") != shown:
            p.append("X3: %s: the HAM line %s restarted_pid=overflow: %r" % (case, "lacks" if shown else "shows",
                                                                           hams))
    return p


class TestExitOrder(unittest.TestCase):
    longMessage = False

    def test_x1_attach_failure_jumps_before_the_measure(self):
        self.assertEqual(x1_problems(read(RUNNER)), [], "X1: %s" % x1_problems(read(RUNNER)))

    def test_x2_later_codes_only_when_rc_is_0(self):
        self.assertEqual(x2_problems(read(RUNNER)), [], "X2: %s" % x2_problems(read(RUNNER)))

    def test_x3_both_paths_run(self):
        self.assertEqual(x3_problems(read(RUNNER)), [], "X3: %s" % x3_problems(read(RUNNER)))

    def test_x4_the_document_states_the_order(self):
        doc = read(DOC)
        self.assertEqual(doc.count(SENTENCE), 1, "X4: docs/trace-format.md does not hold the sentence once")
        self.assertLess(doc.find(SECTION), doc.find(SENTENCE), "X4: the sentence is not in T-11b's addition")
        self.assertEqual(doc.find("\n## ", doc.find(SECTION) + 1), -1, "X4: T-11b's addition is not the last section")

    def test_m1_checks_fail_on_planted_copies(self):
        src = read(RUNNER)
        nine = "    if (rc == 0 && launch_overflow) {"
        planted = (("the 9 set without rc == 0", src.replace(nine, "    if (launch_overflow) {", 1), x2_problems),
                   ("the 9 set without rc == 0, run", src.replace(nine, "    if (launch_overflow) {", 1), x3_problems),
                   ("the attach failure jumps to report:",
                    src.replace(ATTACH, ATTACH.replace("goto stop;", "goto report;"), 1), x1_problems),
                   ("a 9 set before stop:", src.replace("\nstop:\n", "\n    rc = 9;\nstop:\n", 1), x2_problems))
        for name, text, check in planted:
            with self.subTest(planted=name):
                self.assertNotEqual(text, src, "M1: %s: the planted copy changed nothing" % name)
                self.assertTrue(check(text), "M1: %s: the planted copy passes" % name)


if __name__ == "__main__":
    unittest.main()

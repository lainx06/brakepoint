#!/usr/bin/env python3
"""T-04b (R135): the controller matrix is written down in several places, which must agree with the evidence check's
own table (host/a6_check.py MATRIX_ROWS, the checker's run gate):

  - target/tests/lab_test.c: the rows it runs with `--matrix NAME` (id, fixture, fault, fault tick), each row's
    situation (the calibration row whose expected facts judge it), its LAB line, its exit rule;
  - target/image/autorun.sh: the matrix profile runs lab_test with `--matrix` and the staged controller name;
  - the Makefile: CTRL and NAME are never pasted into a recipe's shell text; the image stages only four programs;
  - locks/ktrace-matrix: the rows whose kernel trace is recorded (R135 Q8: M5).

lab_test.c is QNX code; it is read here, not compiled (its compile is the target build's)."""

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_check  # noqa: E402


def read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


def no_comments(code):
    return re.sub(r"/\*.*?\*/", " ", code, flags=re.S)


class LabTestMatrixMode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = no_comments(read("target/tests/lab_test.c"))

    def test_the_rows_are_the_evidence_checks(self):
        block = re.search(r"static struct row MATRIX_ROWS\[\] = \{(.*?)\n\};", self.code, re.S)
        self.assertIsNotNone(block)
        rows = re.findall(r'\{ "(M\d)", "[a-z0-9_A-Z]+", NULL, "([a-z0-9.]+)", (NULL|"F[23]"), NULL, (0|F_AT) \}',
                          block.group(1))
        self.assertEqual(len(rows), len(re.findall(r"\{ \"M", block.group(1))))
        f_at = int(re.search(r"#define F_AT (\d+)u", self.code).group(1))
        got = {r[0]: (r[1], None if r[2] == "NULL" else r[2].strip('"'), None if r[3] == "0" else f_at) for r in rows}
        want = {k: (v[0], v[1], v[2]) for k, v in a6_check.MATRIX_ROWS.items()}
        self.assertEqual(got, want)
        situ = re.search(r"static const char \*const MATRIX_SITU\[\] = \{([^}]*)\};", self.code)
        self.assertEqual(re.findall(r'"(C\d)"', situ.group(1)), [a6_check.MATRIX_ROWS[r[0]][3] for r in rows])

    def test_each_row_is_judged_as_its_situation(self):
        self.assertIn("row_plain(rw, matrix != NULL ? MATRIX_SITU[i] : rw->id);", self.code)
        body = self.code[self.code.index("static void row_plain(const struct row *rw, const char *situ)"):]
        body = body[:body.index("\n}\n")]
        self.assertIn("lj_judge_c(&cx, situ, &t, &f.j, rw->at, r.pgid, r.stopped_tick);", body)
        self.assertEqual(self.code.count("lj_judge_c("), 1)

    def test_the_lab_line_names_the_controller(self):
        self.assertIn('printf("LAB runner_sha256=%s simd_sha256=%s controller=%s controller_sha256=%s\\n", runner_sha, '
                      'simd_sha,\n               matrix, ctl_sha);', self.code)

    def test_the_exit_rule(self):
        self.assertIn("return counts[V_INC] == 0 && ran == n ? 0 : 1;", self.code)
        self.assertIn("return counts[V_PASS] == (int)n ? 0 : 1;", self.code)   # the lab rows, unchanged

    def test_the_matrix_is_refused_in_the_policy_generation_pass(self):
        self.assertRegex(self.code, r"if \(policy_gen\) \{[^}]*refused --matrix[^}]*return 1;")

    def test_the_name_rule_is_the_folders(self):
        for ok in ("reference", "ai-patch-1", "a"):
            self.assertTrue(a6_check.MATRIX_RUN_RE.match("matrix-%s-20261120T000000Z" % ok))
        self.assertIn("if (len < 1 || len > 24 || n[0] < 'a' || n[0] > 'z') {", self.code)
        self.assertIn("if (!((n[i] >= 'a' && n[i] <= 'z') || (n[i] >= '0' && n[i] <= '9') || n[i] == '-')) {", self.code)


class AutorunMatrixProfile(unittest.TestCase):
    def test_the_case(self):
        text = read("target/image/autorun.sh")
        case = text[text.index("    matrix)\n"):]
        case = case[:case.index("        ;;\n")]
        self.assertIn('ctl=$(cat "$D/matrix-ctl" 2>/dev/null)', case)
        self.assertIn('"$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows" --matrix "$ctl"', case)
        self.assertIn("if [ -e /dev/secpolgenerate/policy ]; then\n            export LAB_POLICY_GEN=1", case)
        self.assertIn('echo "=== CRASHLAB KDUMP BEGIN $n $sz"', case)
        self.assertIn('echo "=== CRASHLAB END lab_test rc=$rc"', case)


class MakefileMatrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read("Makefile")

    def recipe(self, target):
        i = self.text.index("\n%s:" % target)
        j = self.text.index("\n\n", i + 1)
        return self.text[i:j]

    def test_ctrl_and_name_are_never_shell_text(self):
        self.assertIn("\nexport CTRL NAME\n", self.text)
        for target in ("matrix", "matrix-ctl"):
            r = self.recipe(target)
            self.assertNotIn("$(CTRL)", r, target)
            self.assertNotIn("$(NAME)", r, target)
            self.assertIn("$$CTRL", r, target)

    def test_the_image_stages_four_programs(self):
        # T-07 (card scope 5, the stated reason the list changed): five programs now, the runner's F7 hog added
        # T-07b (R346, design section (c), the stated reason): HAM's set-up program and launcher join the runner group: seven
        self.assertIn('for b in simd runner lab_test hog ham_setup ham_launch "$$ctl"; do', self.text)
        self.assertIn('staged_programs="simd runner lab_test hog ham_setup ham_launch $$ctl"', self.text)
        self.assertIn("ctl=$$(sed -n 's/^matrix_ctl_name=//p' $(STAMP))", self.text)

    def test_the_inputs_and_the_freeze_are_checked_before_the_build(self):
        r = self.recipe("matrix")
        at = [r.index(s) for s in ("host/matrix_input.py", "host/freeze_check.py", "$(MAKE) target",
                                   "$(MAKE) matrix-ctl", "$(MAKE) image PROFILE=matrix", "--suite \"matrix-$$NAME\"")]
        self.assertEqual(at, sorted(at))

    def test_host_test_runs_the_card_tools_tests(self):
        """R136, plan N10: make host-test also runs every docs/evidence/<card>/tools/ folder's tests."""
        r = self.recipe("host-test")
        at = [r.index(s) for s in ("python3 -I tests/host/run.py tests/host\n",
                                   "for d in docs/evidence/*/tools; do",
                                   'python3 -I tests/host/run.py "$$d" "host-test ($$d)"')]
        self.assertEqual(at, sorted(at))

    def test_the_compile_is_the_labs(self):
        r = self.recipe("matrix-ctl")
        self.assertIn('$(QCC) $(QCCFLAGS) $(PATHMAP) -I"target/include" -o "$(BIN)/$$NAME" "$$CTRL"', r)
        self.assertIn('$(QCC) $(QCCFLAGS) $(PATHMAP) -I"$$src/include" -o "$(BIN)/$$p" "$$c"', self.recipe("target"))


class CheckerV4IsCheckerV3sRules(unittest.TestCase):
    """R135: checker-v4 is checker-v3's rules plus the run gate's changes; the checker's own files are the tag's.

    Until T-12b's swap the working tree's checker/ was that frozen checker, and the pin compared the working files with
    the tag checker-v3; it held from checker-v4 to checker-v7, none of which changed checker/. From the swap on
    checker/ is checker-v8 (docs/evidence/T-12b/plan.md section 6, the `checker/*` row), so the same pin is read from
    the tags' own objects: the checker/ of each of checker-v4 .. checker-v7 is checker-v3's."""

    def git(self, *args):
        import subprocess
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.run(["git", "--no-replace-objects", "-C", REPO] + list(args), capture_output=True, text=True,
                              env=env, timeout=120)

    def test_the_checker_is_the_tags(self):
        for tag in ("checker-v4", "checker-v5", "checker-v6", "checker-v7"):
            for path in ("checker/", "checker/rules.py", "checker/thresholds.json"):
                ids = [self.git("rev-parse", "--verify", "--quiet", "%s:%s" % (t, path.rstrip("/"))).stdout.strip()
                       for t in ("checker-v3", tag)]
                self.assertRegex(ids[0], r"^[0-9a-f]{40}$", "checker-v3 has no %s" % path)   # both exist before "same"
                self.assertEqual(ids[1], ids[0], "%s of %s differs from checker-v3" % (path, tag))
                p = self.git("diff", "--quiet", "checker-v3", tag, "--", path)
                self.assertEqual(p.returncode, 0, "%s of %s differs from checker-v3" % (path, tag))
        # the comparison can fail: checker-v2's checker/ is not checker-v3's (checker-v3 changed four files of it)
        self.assertNotEqual(self.git("rev-parse", "--verify", "--quiet", "checker-v2:checker").stdout.strip(),
                            self.git("rev-parse", "--verify", "--quiet", "checker-v3:checker").stdout.strip())
        self.assertEqual(self.git("diff", "--quiet", "checker-v2", "checker-v3", "--", "checker/").returncode, 1)

    def test_the_rules_document_names_checker_v4(self):
        doc = read("docs/checker-rules.md")
        self.assertIn("checker-v4 (T-04b, rulings R134 and R135) changed the run gate only", doc)
        self.assertIn("(`git diff checker-v3 -- checker/` is empty)", doc)
        self.assertIn("A controller-matrix run (checker-v4, R135) is accepted when its evidence is complete", doc)


class TheTraceLock(unittest.TestCase):
    def test_m5(self):
        self.assertEqual(read("locks/ktrace-matrix"), a6_check.MATRIX_KTRACE_ROWS + "\n")


if __name__ == "__main__":
    unittest.main()

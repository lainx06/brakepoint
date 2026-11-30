"""T-01g (plan docs/evidence/T-01g/plan.md sections 1.2 and 2, ruling R316): `host/build_tools.py matrix-program STAMP
NAME CTRL ELF_CHECK GROUP ...` on data files in a scratch folder, run as `python3 -I -B host/build_tools.py` with an
environment built for the test (PATH, HOME, LC_ALL), never the caller's, and stdin /dev/null.

The rule (1.2): `own` is target/<g>/<NAME>.c for each GROUP g; `have` is STAMP's lines that are exactly
`program_sha256 <64 hex> <NAME>`; `new` is ELF_CHECK's lines that start `program_sha256 `. The calibration case is
CTRL in `own` and exactly one line in `have`: then `new` must be one well-formed line for NAME with `have`'s SHA-256,
and nothing is printed; every other case prints `new` unchanged.
  GU1  the calibration case, equal hashes: exit 0, nothing printed
  GU2  the calibration case, different hashes: exit 1, the line naming both
  GU3  CTRL not in `own` (target/image/reference.c; target/controllers/other.c; controllers not among the GROUPs)
  GU4  CTRL its own source and `have` with no line, two equal lines, two different lines
  GU5  a malformed program line for NAME beside the good one (the good one is compared), and alone (fall-through)
  GU6  the calibration case with ELF_CHECK holding no program line, two, one for another name, one malformed
  GU7  four arguments; a STAMP that cannot be read
Red on the start commit b6fb141 (matrix-program is not a command there: the usage text, exit 2), green after. Every
failure message starts with its tag."""

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
BUILD_TOOLS = os.path.join(REPO, "host", "build_tools.py")

GROUPS = ("hello", "features", "sim", "tests", "runner", "controllers")   # the Makefile's $(GROUPS)
A, B, H, R = "a" * 64, "b" * 64, "1" * 64, "2" * 64
OWN = "target/controllers/reference.c"


def stamp(*program_lines):
    """a stamp in make target's form: other lines, hello's program line first (another hash), then the lines given"""
    return "".join(["git_commit=%s\n" % ("0" * 40), "qcc_path=~/sdp/host/linux/x86_64/usr/bin/qcc\n",
                    "elf_check hello ok\n", "program_sha256 %s hello\n" % H]
                   + [l + "\n" for l in program_lines]
                   + ["program_sha256 %s runner\n" % R, "elf_check_programs=3\n", "elf_check_failures=0\n"])


def elf_check(*program_lines, name="reference"):
    """matrix-ctl's elf-check output for one file, with these program lines"""
    return "".join(["elf_check %s ok\n" % name] + [l + "\n" for l in program_lines]
                   + ["elf_check_programs=1\n", "elf_check_failures=0\n"])


class Units(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.dir = self._t.name
        os.mkdir(os.path.join(self.dir, "home"))

    def tearDown(self):
        self._t.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8") as f:
            f.write(text)
        return name

    def mp(self, *args):
        """(exit, stdout, stderr) of `python3 -I -B host/build_tools.py matrix-program ARGS` in the scratch folder"""
        env = {"PATH": "/usr/bin:/bin", "HOME": os.path.join(self.dir, "home"), "LC_ALL": "C"}
        p = subprocess.run([sys.executable, "-I", "-B", BUILD_TOOLS, "matrix-program"] + list(args), cwd=self.dir,
                           env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def case(self, stamp_text, elf_text, name="reference", ctrl=OWN, groups=GROUPS):
        self.write("stamp.txt", stamp_text)
        self.write("elf.txt", elf_text)
        return self.mp("stamp.txt", name, ctrl, "elf.txt", *groups)

    def want(self, tag, got, rc, out, err=""):
        grc, gout, gerr = got
        self.assertEqual(grc, rc, "%s: matrix-program exited %d, not %d; stderr begins: %s"
                         % (tag, grc, rc, gerr.split("\n")[0][:60].rstrip()))
        self.assertEqual(gout, out, "%s: matrix-program printed %r, not %r" % (tag, gout, out))
        self.assertEqual(gerr, err, "%s: matrix-program's stderr is %r, not %r" % (tag, gerr, err))


class GU(Units):
    def test_gu1_the_calibration_case_equal_hashes(self):
        self.want("GU1", self.case(stamp("program_sha256 %s reference" % A), elf_check("program_sha256 %s reference" % A)),
                  0, "")

    def test_gu2_the_calibration_case_different_hashes(self):
        line = ("build_tools: refusing: the calibration build's reference has sha256 %s, but the stamp's line for the "
                "lab's own reference (make target) is %s: the rebuilt program is not the lab's binary (T-01g)\n" % (B, A))
        self.want("GU2", self.case(stamp("program_sha256 %s reference" % A), elf_check("program_sha256 %s reference" % B)),
                  1, "", line)

    def test_gu3_ctrl_not_the_programs_own_source(self):
        new = "program_sha256 %s reference" % A
        for ctrl, groups in (("target/image/reference.c", GROUPS), ("target/controllers/other.c", GROUPS),
                             (OWN, tuple(g for g in GROUPS if g != "controllers"))):
            with self.subTest(ctrl=ctrl, groups=" ".join(groups)):
                self.want("GU3", self.case(stamp(new), elf_check(new), ctrl=ctrl, groups=groups), 0, new + "\n")

    def test_gu4_not_exactly_one_stamp_line_for_name(self):
        new = "program_sha256 %s reference" % A
        for what, lines in (("no line", ()), ("two equal lines", (new, new)),
                            ("two different lines", (new, "program_sha256 %s reference" % B))):
            with self.subTest(have=what):
                self.want("GU4", self.case(stamp(*lines), elf_check(new)), 0, new + "\n")

    def test_gu5_a_malformed_line_for_name(self):
        new = "program_sha256 %s reference" % A
        bad = "program_sha256 xyz reference"
        with self.subTest(have="the malformed line beside the good one"):
            self.want("GU5", self.case(stamp(bad, new), elf_check(new)), 0, "")
        with self.subTest(have="the malformed line alone"):
            self.want("GU5", self.case(stamp(bad), elf_check(new)), 0, new + "\n")

    def test_gu6_the_elf_check_output_not_one_line_for_name(self):
        good = "program_sha256 %s reference" % A
        for what, lines, n in (("no program line", (), 0), ("two", (good, good), 2),
                               ("one for another name", ("program_sha256 %s other" % A,), 1),
                               ("one malformed", ("program_sha256 %s reference" % A[:63],), 1)):
            with self.subTest(elf_check=what):
                line = ("build_tools: refusing: matrix-program: elf.txt holds %d program line(s), not one for reference "
                        "(T-01g)\n" % n)
                self.want("GU6", self.case(stamp(good), elf_check(*lines)), 1, "", line)

    def test_gu7_arguments_and_an_unreadable_stamp(self):
        self.write("stamp.txt", stamp("program_sha256 %s reference" % A))
        self.write("elf.txt", elf_check("program_sha256 %s reference" % A))
        with self.subTest(case="four arguments"):
            self.want("GU7", self.mp("stamp.txt", "reference", OWN, "elf.txt"), 1, "",
                      "build_tools: refusing: matrix-program takes STAMP NAME CTRL ELF_CHECK GROUP ...\n")
        with self.subTest(case="a STAMP that cannot be read"):
            self.want("GU7", self.mp("missing-stamp.txt", "reference", OWN, "elf.txt", *GROUPS), 1, "",
                      "build_tools: refusing: the stamp missing-stamp.txt cannot be read (No such file or directory)\n")


if __name__ == "__main__":
    unittest.main()

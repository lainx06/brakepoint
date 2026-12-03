"""T-01g (plan docs/evidence/T-01g/plan.md section 2, ruling R316): the calibration matrix build (`make matrix
CTRL=target/controllers/reference.c NAME=reference`, refused at make image since T-01d) and scope 2's duplicate
program names, run with this repository's Makefile and host scripts in a scratch repository with the fake SDP
(tests/host/scratch_repo.py, ScratchRepo(minimal_env=True): make is /usr/bin/make, every process an environment built
for the test), never on the real tree; no QEMU (host/qemu-run.sh is a committed fake that logs, in GC0m).

Each case but GC0m runs build-q4a.sh's three steps, every step even after a failure: `make target`, `make matrix-ctl
CTRL=.. NAME=..` and `make image PROFILE=matrix`.
  GC0   the calibration build: each step exits 0, and the stamp keeps make target's one program line for reference,
        equal to matrix_ctl_bin_sha256, the file and the manifest's stage/bin/reference line
  GC0m  the calibration build through `make matrix`, the runner a fake that logs: exit 0, the runner ran once
  GC1   GC0 with the SDP's qcc replaced after make target by one whose output differs: matrix-ctl refuses, naming both
        SHA-256 values, before it writes the stamp; make image then refuses the changed file
  GS2c  CTRL a byte-identical copy at target/image/reference.c (not a source group): make image refuses, "twice"
  GS2b  NAME not a lab program: a program line for ctl-x (64 a's) added to the stamp: make image refuses, "twice"
  GS2m  a malformed program line added to the stamp: make image refuses it
  GS2n  every program line removed from the stamp: make image refuses (the programs the stamp does not name)
  GK    control: the honest ctl-x build
Red on the start commit b6fb141 for the named reason: GC0, GC0m, GC1. Controls, passing on both commits: GS2c, GS2b,
GS2m, GS2n, GK. Every failure message starts with its tag."""

import hashlib
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from scratch_repo import FAKE_QCC, ScratchRepo  # noqa: E402

SRC = '#include "x.h"\nint main(void) { return X; }\n'
PLAIN = "docs/evidence/T-04b/agent/plain.c"
CAL = ("target/controllers/reference.c", "reference")
STAMP = "build/target/build-stamp.txt"
BIN = "build/target/x86_64"
TWICE = "build_tools: refusing: the stamp names the program %s twice"
CAL_LINE = "the calibration build: reference is the lab's own binary (the stamp's program line for it); no second line"
FAKE_RUNNER = '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "@LOG@"\n'


def lines_of(out):
    return [l[:-1] if l.endswith("\r") else l for l in out.split("\n")]


def refusing(out):
    return [l for l in lines_of(out) if "refusing" in l]


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def program_lines(stamp, name):
    return re.findall(r"(?m)^program_sha256 ([0-9a-f]{64}) %s\r?$" % re.escape(name), stamp)


def tail(out, n=40):
    return "\n".join(lines_of(out)[-n:])


class Case(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name
        r = self.r = ScratchRepo(os.path.join(self.root, "s"), minimal_env=True)
        # MatrixScratch's files (tests/host/test_matrix_target.py), in a repository of this test's own (R316 Q4)
        for rel in ("host/matrix_input.py", "host/freeze_check.py", "host/evidence.py"):
            r.copy_in(rel)
        r.write("locks/card", "T-04b\n")
        r.write("locks/ktrace-matrix", "M5\n")
        r.write("docs/evidence/T-04b/plan.md", "scratch card folder\n")
        r.write("target/controllers/reference.c", SRC)
        r.write("target/tests/lab_test.c", SRC)
        r.write("target/runner/runner.c", SRC)
        r.write("target/runner/hog.c", SRC)   # T-07: the matrix image stages the hog too
        r.write("target/runner/ham_setup.c", SRC)   # T-07b: and HAM's set-up program and launcher
        r.write("target/runner/ham_launch.c", SRC)
        r.write("target/tests/fixtures/f0.scn", "name=f0\n")
        r.write(PLAIN, SRC.replace("return X;", "return X + 1;"))
        tl = os.path.join(r.qnx_target, "x86_64", "usr", "sbin", "tracelogger")
        os.makedirs(os.path.dirname(tl), exist_ok=True)
        with open(tl, "w", encoding="ascii") as f:   # the scratch matrix traces M5: the image needs the SDP's tracelogger
            f.write("fake tracelogger\n")
        r.git("add", "-A")
        r.commit("matrix scratch")

    def tearDown(self):
        self._t.cleanup()

    def three_steps(self, ctrl, name, after_target=None):
        """build-q4a.sh's three steps, every one even after a failure: {step: (rc, out)}; after_target(r) runs between
        make target and make matrix-ctl. The stamp as make target left it (after after_target) is self.target_stamp."""
        steps = {}
        steps["target"] = self.r.make("target")
        if after_target:
            after_target(self.r)
        self.target_stamp = self.r.read(STAMP) if os.path.exists(self.r.path(STAMP)) else ""
        steps["matrix-ctl"] = self.r.make("matrix-ctl", "CTRL=%s" % ctrl, "NAME=%s" % name)
        steps["image PROFILE=matrix"] = self.r.make("image", "PROFILE=matrix")
        return steps

    def step_ok(self, tag, steps, step):
        rc, out = steps[step]
        self.assertEqual(rc, 0, "%s: make %s exited %d, not 0; its refusing lines: %s\n%s"
                         % (tag, step, rc, " | ".join(refusing(out)), tail(out)))

    def refused_by_image(self, tag, steps, line):
        """make target and make matrix-ctl exit 0; make image exits 2 with exactly this refusing line"""
        self.step_ok(tag, steps, "target")
        self.step_ok(tag, steps, "matrix-ctl")
        rc, out = steps["image PROFILE=matrix"]
        self.assertEqual(rc, 2, "%s: make image PROFILE=matrix exited %d, not 2\n%s" % (tag, rc, tail(out)))
        self.assertIn(line, lines_of(out), "%s: make image's refusing lines are %r, not %r"
                      % (tag, refusing(out), line))
        self.assertFalse(os.path.exists(self.r.path("build/deploy-manifest.txt")), "%s: a deploy manifest was written"
                         % tag)


def other_qcc(r):
    """the SDP's qcc replaced (its descriptor rewritten) by one whose output differs from make target's"""
    r.tool("qcc", FAKE_QCC.replace('cat "@ELF@" "$src" > "$out"', 'cat "@ELF@" "$src" > "$out"\necho "/* rebuilt */" >> "$out"'))


def stamp_edit(fn):
    def edit(r):
        p = r.path(STAMP)
        with open(p, encoding="utf-8") as f:
            text = f.read()
        with open(p, "w", encoding="utf-8") as f:
            f.write(fn(text))
    return edit


class Calibration(Case):
    def test_gc0_the_calibration_build(self):
        steps = self.three_steps(*CAL)
        for step in ("target", "matrix-ctl", "image PROFILE=matrix"):
            self.step_ok("GC0", steps, step)
        st = self.r.read(STAMP)
        lines = program_lines(st, "reference")
        self.assertEqual(len(lines), 1, "GC0: the stamp holds %d program lines for reference, not 1" % len(lines))
        self.assertEqual(program_lines(self.target_stamp, "reference"), lines,
                         "GC0: the stamp's line for reference is not make target's")
        kv = dict(l.split("=", 1) for l in lines_of(st) if "=" in l and not l.startswith(("#", " ")))
        self.assertEqual(kv.get("matrix_ctl_bin_sha256"), lines[0],
                         "GC0: matrix_ctl_bin_sha256=%s, not the stamp's line %s" % (kv.get("matrix_ctl_bin_sha256"),
                                                                                    lines[0]))
        self.assertEqual(sha_file(self.r.path(BIN + "/reference")), lines[0],
                         "GC0: %s/reference is not the stamp's line" % BIN)
        man = self.r.read("build/deploy-manifest.txt")
        staged = re.findall(r"(?m)^([0-9a-f]{64})  stage/bin/reference$", man)
        self.assertEqual(staged, lines, "GC0: the manifest's stage/bin/reference lines are %r, not the stamp's" % staged)
        got = sorted(os.listdir(self.r.path("build/image/stage/bin")))
        # T-07 (card scope 5, the stated reason): the matrix image stages the runner's F7 hog too
        # T-07b (R346, design section (c), the stated reason): HAM's set-up program and launcher join the runner group
        self.assertEqual(got, ["ham_launch", "ham_setup", "hog", "lab_test", "reference", "runner", "simd"],
                         "GC0: stage/bin holds %r" % got)
        self.assertIn("matrix_ctl_name=reference\n", man, "GC0: the manifest does not name the matrix controller")
        self.assertIn(CAL_LINE, lines_of(steps["matrix-ctl"][1]),
                      "GC0: make matrix-ctl did not print the calibration line\n" + tail(steps["matrix-ctl"][1]))

    def test_gc0m_the_calibration_build_through_make_matrix(self):
        log = os.path.join(self.root, "runner.log")
        self.r.write("host/qemu-run.sh", FAKE_RUNNER.replace("@LOG@", log))
        os.chmod(self.r.path("host/qemu-run.sh"), 0o755)
        self.r.git("add", "-A")
        self.r.commit("a fake runner")
        rc, out = self.r.make("matrix", "CTRL=%s" % CAL[0], "NAME=%s" % CAL[1])
        ran = []
        if os.path.exists(log):
            with open(log, encoding="utf-8") as f:
                ran = f.read().splitlines()
        self.assertEqual(rc, 0, "GC0m: make matrix CTRL=%s NAME=%s exited %d, not 0 (the runner ran %d time(s)); its "
                         "refusing lines: %s\n%s" % (CAL[0], CAL[1], rc, len(ran), " | ".join(refusing(out)), tail(out)))
        self.assertEqual(len(ran), 1, "GC0m: the runner ran %d time(s), not once: %r" % (len(ran), ran))
        self.assertIn(" --suite matrix-reference ", ran[0], "GC0m: the runner's arguments: %r" % ran[0])
        self.assertTrue(ran[0].endswith(" make_cmd=make matrix CTRL=%s NAME=%s" % CAL),
                        "GC0m: the runner's make_cmd: %r" % ran[0])

    def test_gc1_a_rebuilt_binary_that_differs(self):
        steps = self.three_steps(*CAL, after_target=other_qcc)
        self.step_ok("GC1", steps, "target")
        old = program_lines(self.target_stamp, "reference")
        self.assertEqual(len(old), 1, "GC1: make target's stamp holds %d lines for reference" % len(old))
        new = sha_file(self.r.path(BIN + "/reference"))
        self.assertNotEqual(new, old[0], "GC1: the premise failed: the rebuilt binary is make target's")
        rc, out = steps["matrix-ctl"]
        irc, iout = steps["image PROFILE=matrix"]
        self.assertEqual(rc, 2, "GC1: make matrix-ctl exited %d, not 2 (make image PROFILE=matrix exited %d; its "
                         "refusing lines: %s)\n%s" % (rc, irc, " | ".join(refusing(iout)), tail(out)))
        line = ("build_tools: refusing: the calibration build's reference has sha256 %s, but the stamp's line for the "
                "lab's own reference (make target) is %s: the rebuilt program is not the lab's binary (T-01g)"
                % (new, old[0]))
        self.assertIn(line, lines_of(out), "GC1: make matrix-ctl's refusing lines are %r" % refusing(out))
        st = self.r.read(STAMP)
        self.assertNotRegex(st, r"(?m)^matrix_ctl_", "GC1: the stamp got matrix_ctl_ lines")
        self.assertEqual(st, self.target_stamp, "GC1: matrix-ctl changed the stamp")
        self.assertEqual(irc, 2, "GC1: make image PROFILE=matrix exited %d, not 2\n%s" % (irc, tail(iout)))
        line = ("build_tools: refusing: %s/reference has sha256 %s, not the stamp's %s (changed after make target)"
                % (BIN, new, old[0]))
        self.assertIn(line, lines_of(iout), "GC1: make image's refusing lines are %r" % refusing(iout))


class Scope2(Case):
    def test_gs2c_ctrl_a_copy_outside_the_source_groups(self):
        self.r.write("target/image/reference.c", SRC)
        self.r.git("add", "-A")
        self.r.commit("a byte-identical copy of reference.c outside the source groups")
        steps = self.three_steps("target/image/reference.c", "reference")
        self.refused_by_image("GS2c", steps, TWICE % "reference")
        lines = program_lines(self.r.read(STAMP), "reference")
        self.assertTrue(len(lines) == 2 and lines[0] == lines[1],
                        "GS2c: the premise failed: the stamp's lines for reference are %r, not two equal ones" % lines)

    def test_gs2b_name_not_a_lab_program(self):
        steps = self.three_steps(PLAIN, "ctl-x",
                                 after_target=stamp_edit(lambda t: t + "program_sha256 %s ctl-x\n" % ("a" * 64)))
        self.refused_by_image("GS2b", steps, TWICE % "ctl-x")

    def test_gs2m_a_malformed_program_line(self):
        steps = self.three_steps(PLAIN, "ctl-x", after_target=stamp_edit(lambda t: t + "program_sha256 xyz hello\n"))
        self.refused_by_image("GS2m", steps,
                              'build_tools: refusing: the stamp has a malformed program line: "program_sha256 xyz hello"')

    def test_gs2n_no_program_line(self):
        steps = self.three_steps(PLAIN, "ctl-x", after_target=stamp_edit(
            lambda t: "".join(l for l in t.splitlines(True) if not l.startswith("program_sha256 "))))
        self.step_ok("GS2n", steps, "target")
        self.step_ok("GS2n", steps, "matrix-ctl")
        rc, out = steps["image PROFILE=matrix"]
        self.assertEqual(rc, 2, "GS2n: make image PROFILE=matrix exited %d, not 2\n%s" % (rc, tail(out)))
        # T-07b (R346, design section (c), the stated reason): the runner group now holds ham_launch, and the refusal
        # names the folder's programs in sorted order, so its first is ham_launch, before hello
        want = "build_tools: refusing: %s holds ham_launch, which the stamp's program list for it does not name" % BIN
        got = [l.split(";")[0] for l in refusing(out) if l.startswith("build_tools: ")]
        self.assertEqual(got, [want], "GS2n: make image's build_tools lines, up to the first ';', are %r, not [%r]"
                         % (got, want))


class Control(Case):
    def test_gk_the_honest_ctl_x_build(self):
        steps = self.three_steps(PLAIN, "ctl-x")
        for step in ("target", "matrix-ctl", "image PROFILE=matrix"):
            self.step_ok("GK", steps, step)
        st = lines_of(self.r.read(STAMP))
        lines = program_lines("\n".join(st), "ctl-x")
        self.assertEqual(len(lines), 1, "GK: the stamp holds %d program lines for ctl-x, not 1" % len(lines))
        self.assertIn("matrix_ctl_elf_check=ok", st, "GK: the stamp has no matrix_ctl_elf_check=ok line")
        i = st.index("matrix_ctl_elf_check=ok")
        self.assertEqual(st[i + 1], "program_sha256 %s ctl-x" % lines[0],
                         "GK: the line after matrix_ctl_elf_check=ok is %r" % st[i + 1])
        self.assertIn("matrix_ctl_bin_sha256=%s" % lines[0], st, "GK: matrix_ctl_bin_sha256 is not the ctl-x line")
        self.assertEqual(sha_file(self.r.path(BIN + "/ctl-x")), lines[0], "GK: %s/ctl-x is not the stamp's line" % BIN)
        got = sorted(os.listdir(self.r.path("build/image/stage/bin")))
        # T-07 (card scope 5, the stated reason): the matrix image stages the runner's F7 hog too
        # T-07b (R346, design section (c), the stated reason): HAM's set-up program and launcher join the runner group
        self.assertEqual(got, ["ctl-x", "ham_launch", "ham_setup", "hog", "lab_test", "runner", "simd"],
                         "GK: stage/bin holds %r" % got)
        self.assertNotIn(CAL_LINE, lines_of(steps["matrix-ctl"][1]), "GK: make matrix-ctl printed the calibration line")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""T-04b scope 2 (R135 Q2, Q3, Q9, Q11): the plain controller, target/controllers/plain.c, and its unit tests on Linux
(tests/host/plain_unit.c, built with gcc; no QNX).

  - the unit tests pass on plain.c, and on the copy the AI-scene package holds (its label block left out);
  - they are red on three seeded faults (seq not incremented; a reopen after a lost lease; a command skipped), each in
    its own test, and green on a variant that writes a line to the log device inside the loop: they are a
    controller's ordinary unit tests, none about timing or a slow device (CONTEXT, "The AI scene", step 3);
  - plain.c is reference.c without its logging: its code lines are reference.c's in order (with reference.c's log
    descriptor taken out of the two lines that name it beside the others), but for two named lines (the rule header in
    place of ctrl_core.h, and main without the arguments only the log lines used), and nothing of the logging is left;
  - its label (R135 Q9): one marked block, first in the file, which the package copy leaves out; the rest names no AI
    scene, card, lab controller or log;
  - the split (R135 Q3): every program that includes ctrl_core.h preprocesses to the same code as with the header
    from before the split (checker-v3's), and the comparison sees one number changed.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
PLAIN = os.path.join(REPO, "target", "controllers", "plain.c")
REFERENCE = os.path.join(REPO, "target", "controllers", "reference.c")
UNIT = os.path.join(HERE, "plain_unit.c")
CFLAGS = ["-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror", "-U_FORTIFY_SOURCE"]
WRAPS = ("open", "open64", "read", "write", "close", "clock_gettime", "clock_nanosleep", "nanosleep",
         "pthread_setschedparam", "pthread_create")
LABEL_RE = re.compile(r"\A/\* T-04B LABEL .*?\n \* END T-04B LABEL \*/\n", re.S)
TESTS = ["U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "U9", "U10", "U11"]
TMP = None


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()


def tearDownModule():
    TMP.cleanup()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def package_copy(text):
    """plain.c as the AI-scene package holds it: the label block left out, nothing else changed."""
    return LABEL_RE.sub("", text, count=1)


def build_and_run(source_text, name):
    """(exit status, output) of the unit tests built with this controller source (gcc on Linux, as the package's
    build script builds them)."""
    d = tempfile.mkdtemp(dir=TMP.name)
    src = os.path.join(d, name + ".c")
    with open(src, "w", encoding="utf-8") as f:
        f.write(source_text)
    steps = [["gcc"] + CFLAGS + ["-I", INCLUDE, "-Dmain=controller_main", "-c", src, "-o", os.path.join(d, "c.o")],
             ["gcc"] + CFLAGS + ["-I", INCLUDE, "-c", UNIT, "-o", os.path.join(d, "u.o")],
             ["gcc", os.path.join(d, "c.o"), os.path.join(d, "u.o"), "-pthread",
              "-Wl," + ",".join("--wrap=" + w for w in WRAPS), "-o", os.path.join(d, "unit_tests")]]
    for cmd in steps:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            return -1, p.stdout + p.stderr
    p = subprocess.run([os.path.join(d, "unit_tests")], capture_output=True, text=True, timeout=120)
    shutil.rmtree(d)
    return p.returncode, p.stdout + p.stderr


def results(out):
    return {m.group(2): m.group(1) for m in re.finditer(r"(?m)^(PASS|FAIL) (U\d+) ", out)}


def code_lines(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return [l.strip() for l in text.splitlines() if l.strip()]


class UnitTests(unittest.TestCase):
    def test_they_pass_on_plain_and_on_the_package_copy(self):
        for what, text in (("plain.c", read(PLAIN)), ("the package copy", package_copy(read(PLAIN)))):
            with self.subTest(source=what):
                rc, out = build_and_run(text, "plain")
                self.assertEqual(rc, 0, out)
                self.assertEqual(results(out), {t: "PASS" for t in TESTS}, out)
                self.assertIn("unit tests: 11 passed, 0 failed", out)

    def test_red_on_seeded_faults(self):
        src = read(PLAIN)
        cases = [
            ("seq not incremented", "        c.seq = ++seq;\n", "        c.seq = seq;\n", {"U6", "U9", "U10"}),
            ("a reopen after a lost lease",
             "            if (errno == ETIMEDOUT) {   /* the lease ran out: EXPIRED latches; the robot is stopped */\n"
             "                /* nothing to do: the motor refuses every later command on this connection */\n"
             "            } else if (errno != EINVAL", "            if (errno != EINVAL", {"U8"}),
            ("a command skipped when the decision changes", "        memset(&c, 0, sizeof c);\n",
             "        if (changed) {\n            continue;\n        }\n        memset(&c, 0, sizeof c);\n", {"U6", "U8"}),
        ]
        for what, old, new, red in cases:
            with self.subTest(fault=what):
                self.assertEqual(src.count(old), 1)
                rc, out = build_and_run(src.replace(old, new), "seeded")
                self.assertEqual(rc, 1, out)
                got = results(out)
                self.assertEqual(sorted(t for t, v in got.items() if v == "FAIL"), sorted(red), out)
                self.assertEqual(len(got), len(TESTS), out)

    def test_green_on_a_log_line_written_inside_the_loop(self):
        """The ordinary unit tests do not test for a slow log: a controller that writes to the log device inside its
        loop passes them all (the fake log device answers at once)."""
        old = "        cmd = ctrl_step(&cs, &PARAMS, &r, &changed);\n"
        new = old + ("        if (changed) {\n            static int log_fd = -1;\n\n            if (log_fd < 0) {\n"
                     "                log_fd = open(\"/dev/sim/log\", O_WRONLY);\n            }\n"
                     "            if (log_fd >= 0) {\n                (void)write(log_fd, \"decision\\n\", 9);\n"
                     "            }\n        }\n")
        src = read(PLAIN)
        self.assertEqual(src.count(old), 1)
        rc, out = build_and_run(src.replace(old, new), "inline_log")
        self.assertEqual(rc, 0, out)
        self.assertIn("unit tests: 11 passed, 0 failed", out)

    def test_no_test_is_about_timing_or_a_slow_device(self):
        names = re.findall(r'\{ "(U\d+ [^"]*)", u\d+_\w+ \}', read(UNIT))
        self.assertEqual([n.split()[0] for n in names], TESTS)
        for n in names:
            self.assertNotRegex(n.lower(), r"\b(time|timing|late|slow|latency|block|thread|log)\b", n)


class PlainIsReferenceWithoutItsLogging(unittest.TestCase):
    PLAIN_ONLY = {'#include "ctrl_rule.h"': '#include "ctrl_core.h"',
                  "int main(void)": "int main(int argc, char **argv)"}
    # reference.c's two lines that name the log descriptor beside the motor's and the lidar's
    WITHOUT_LOG_FD = (("motor_fd = lidar_fd = log_fd = -1;", "motor_fd = lidar_fd = -1;"),
                      (" && log_fd >= 0", ""))

    def test_its_code_lines_are_references_in_order(self):
        ref = []
        for l in code_lines(read(REFERENCE)):
            for old, new in self.WITHOUT_LOG_FD:
                l = l.replace(old, new)
            ref.append(l)
        i, extra = 0, []
        for l in code_lines(read(PLAIN)):
            want = self.PLAIN_ONLY.get(l, l)
            while i < len(ref) and ref[i] != want:
                i += 1
            if i == len(ref):
                extra.append(l)
                i = 0
                continue
            i += 1
        self.assertEqual(extra, [], "plain.c lines that are not reference.c's, in order")

    def test_nothing_of_the_logging_is_left(self):
        code = "\n".join(code_lines(read(PLAIN)))
        for word in ("sim_log.h", "SIM_LOG_PATH", "log_fd", "log_post", "log_thread", "ctrl_ring", "CTRL_LOG_LINE",
                     "CTRL_RING", "ctrl_core.h", "printf", "pthread_create", "pthread_attr", "STATUS_EVERY",
                     "LOG_PRIO", "expired", "loops", "stdio.h"):
            with self.subTest(word=word):
                self.assertNotIn(word, code)


class TheLabel(unittest.TestCase):
    def test_one_block_first_and_the_rest_neutral(self):
        text = read(PLAIN)
        m = LABEL_RE.match(text)
        self.assertIsNotNone(m, "plain.c does not open with the label block")
        self.assertIn("starting point handed to\n * the AI coding agent in the AI scene", m.group(0))
        rest = package_copy(text)
        self.assertEqual(len(text) - len(rest), len(m.group(0)))
        self.assertNotIn("T-04B LABEL", rest)
        for pat in (r"\bAI\b", r"(?i)\bagent\b", r"(?i)\bscene\b", r"T-0\d", r"(?i)\breference\b", r"(?i)logblock",
                    r"(?i)buggy", r"(?i)lab_test", r"(?i)\blog(s|ging)?\b", r"\bR\d+\b"):
            with self.subTest(pattern=pat):
                self.assertNotRegex(rest, pat)
        self.assertTrue(rest.startswith("/*\n * A controller for the motor and the lidar"), rest[:80])


class TheSplit(unittest.TestCase):
    USERS = ("target/controllers/reference.c", "target/controllers/buggy-fast.c", "target/controllers/logblock.c",
             "tests/host/ctrl_model.c")

    def preprocessed(self, inc, rel):
        p = subprocess.run(["gcc", "-std=gnu11", "-E", "-P", "-I", inc, os.path.join(REPO, rel)], capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        return " ".join(p.stdout.split())

    def test_every_user_of_ctrl_core_preprocesses_to_the_same_code(self):
        """The programs that include ctrl_core.h, preprocessed with the header before the split (checker-v3's) and
        after: identical. (The programs, not the header alone: a number such as CTRL_MARGIN_MM is used only in their
        own code, so a header-only comparison would not see it change.)"""
        old = subprocess.run(["git", "-C", REPO, "show", "checker-v3:target/include/ctrl_core.h"], capture_output=True,
                             text=True, timeout=60)
        self.assertEqual(old.returncode, 0, old.stderr)
        self.assertNotIn("ctrl_rule.h", old.stdout)   # the tag's header is from before the split
        d = tempfile.mkdtemp(dir=TMP.name)
        oldinc, seeded = os.path.join(d, "old"), os.path.join(d, "seeded")
        shutil.copytree(INCLUDE, oldinc)
        shutil.copytree(INCLUDE, seeded)
        os.remove(os.path.join(oldinc, "ctrl_rule.h"))
        with open(os.path.join(oldinc, "ctrl_core.h"), "w", encoding="utf-8") as f:
            f.write(old.stdout)
        for rel in self.USERS:
            with self.subTest(program=rel):
                a, b = self.preprocessed(oldinc, rel), self.preprocessed(INCLUDE, rel)
                self.assertGreater(len(a), 1000)
                self.assertEqual(a, b)
        # the comparison sees a change (T-01 M5): one number of the rule edited in a copy of the new headers
        rule = os.path.join(seeded, "ctrl_rule.h")
        text = read(rule)
        self.assertEqual(text.count("#define CTRL_MARGIN_MM 50u"), 1)
        with open(rule, "w", encoding="utf-8") as f:
            f.write(text.replace("#define CTRL_MARGIN_MM 50u", "#define CTRL_MARGIN_MM 51u"))
        self.assertNotEqual(self.preprocessed(seeded, self.USERS[0]), self.preprocessed(oldinc, self.USERS[0]))

    def test_the_rule_header_holds_the_rule_and_no_ring(self):
        rule = read(os.path.join(INCLUDE, "ctrl_rule.h"))
        for name in ("ctrl_step", "ctrl_required_mm", "ctrl_next_deadline", "struct ctrl_state", "struct ctrl_params"):
            self.assertIn(name, rule)
        for word in ("ring", "log", "reference", "logblock", "buggy"):
            with self.subTest(word=word):
                self.assertNotRegex(rule.lower(), r"\b%s" % word)


if __name__ == "__main__":
    unittest.main()

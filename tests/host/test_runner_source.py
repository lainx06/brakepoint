"""Source guards for the lab's runner (T-03a, target/runner/runner.c), read from the text; the target rows (lab_test)
and mutant m18 check the behaviour. Each condition is also shown failing once on a one-line mutation (T-01 M5 lesson).

- The runner uses only the contract headers and sim_sha256.h: never simd's rules (sim_core.h, sim_scenario.h).
- It writes no plant fact: it prints only its own section's lines (RUN, SPAWN, ARM, EXIT and the markers), never a
  simd line (SCENARIO, TRACE, CONTACT, WRITER, ACCEPT, LOG, FAULT, STALL, SUMMARY, REPLAY).
- The controller starts in a new process group (POSIX_SPAWN_SETPGROUP, group 0).
- /dev/sim/ctl is opened close-on-exec, before the controller is started.
- After simd ends, the runner SIGKILLs the controller's whole group (killpg) and checks that none of it is left
  (kill(-pgid, 0) and ESRCH).
- The output files it creates are close-on-exec, so the controller inherits none of them except its own stdout.
"""

import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
ALLOWED = {"sim_ctl.h", "sim_log.h", "sim_lidar.h", "sim_motor.h", "sim_sha256.h"}
SIMD_KINDS = ("SCENARIO", "REPLAY", "STALL", "TRACE", "CONTACT", "WRITER", "ACCEPT", "LOG", "FAULT", "SUMMARY")


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r"//[^\n]*", " ", text)


def problems(raw):
    code, p = strip_comments(raw), []
    inc = set(re.findall(r'(?m)^#include "([^"]+)"', raw))
    if not inc <= ALLOWED:
        p.append("includes %s" % sorted(inc - ALLOWED))
    for s in re.findall(r'printf\s*\(\s*"((?:\\.|[^"\\])*)"', code):
        word = s.split(" ", 1)[0]
        if word in SIMD_KINDS:
            p.append("prints a simd line: %r" % s[:30])
    if not re.search(r"flags\s*\|=\s*POSIX_SPAWN_SETPGROUP", code) or \
            not re.search(r"posix_spawnattr_setpgroup\s*\(\s*&at\s*,\s*0\s*\)", code):
        p.append("the controller is not started in a new process group")
    ctl_open = re.search(r"open\s*\(\s*SIM_CTL_PATH\s*,\s*O_WRONLY\s*\|\s*O_CLOEXEC\s*\)", code)
    ctl_spawn = re.search(r"start_child\s*\(\s*&ctl_pid", code)
    if not ctl_open or not ctl_spawn or ctl_open.start() > ctl_spawn.start():
        p.append("/dev/sim/ctl is not opened close-on-exec before the controller starts")
    stop = code.find("\nstop:")
    if stop < 0 or not re.search(r"killpg\s*\(\s*ctl_pid\s*,\s*SIGKILL\s*\)", code[stop:]):
        p.append("the controller's group is not killed after the run")
    if not re.search(r"kill\s*\(\s*-ctl_pid\s*,\s*0\s*\)\s*==\s*-1\s*&&\s*errno\s*==\s*ESRCH", code):
        p.append("the runner does not check that the group is gone")
    opens = re.findall(r"\bopen\s*\(\s*path\s*,([^)]*)\)", code)
    if not opens or any("O_CLOEXEC" not in o for o in opens):
        p.append("an output file is not close-on-exec")
    return p


class TestRunnerSource(unittest.TestCase):
    def setUp(self):
        self.raw = open(RUNNER, encoding="utf-8").read()

    def test_real_source(self):
        self.assertEqual(problems(self.raw), [])

    def mutated(self, old, new):
        self.assertIn(old, self.raw)
        return self.raw.replace(old, new, 1)

    def test_each_condition_fails_once(self):
        cases = [
            ('#include "sim_sha256.h"', '#include "sim_sha256.h"\n#include "sim_core.h"', "includes"),
            ('    printf("=== CRASHLAB END runner', '    printf("TRACE 0 forged\\n");\n    printf("=== CRASHLAB END runner',
             "prints a simd line"),
            ("        flags |= POSIX_SPAWN_SETPGROUP;", "        flags |= 0;", "new process group"),
            ("posix_spawnattr_setpgroup(&at, 0);", "posix_spawnattr_setpgroup(&at, getpgrp());", "new process group"),
            ("ctl_fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);", "ctl_fd = open(SIM_CTL_PATH, O_WRONLY);",
             "close-on-exec before"),
            ("        if (killpg(ctl_pid, SIGKILL) == 0) {", "        if (kill(ctl_pid, SIGKILL) == 0) {",
             "group is not killed"),
            ("group_gone = kill(-ctl_pid, 0) == -1 && errno == ESRCH;", "group_gone = 1;", "group is gone"),
            ("O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644", "O_WRONLY | O_CREAT | O_TRUNC, 0644",
             "not close-on-exec"),
        ]
        for old, new, needle in cases:
            with self.subTest(change=new[:50]):
                got = problems(self.mutated(old, new))
                self.assertTrue(any(needle in x for x in got), got)

    def test_card_command_line_in_usage(self):
        self.assertIn("runner --simd PATH --controller PATH --scenario FILE --label L --out DIR", self.raw)
        self.assertIn("[--fault F2|F3 --at-tick N] [-- ARG...]", self.raw)


if __name__ == "__main__":
    unittest.main()

"""Source guards for the lab's runner (T-03a, target/runner/runner.c), read from the text; the target rows (lab_test)
and mutant m18 check the behaviour. Each condition is also shown failing once on a one-line mutation (T-01 M5 lesson).

- The runner uses only the contract headers and sim_sha256.h: never simd's rules (sim_core.h, sim_scenario.h).
- It writes no plant fact: it prints only its own section's lines (RUN, SPAWN, ARM, EXIT and the markers; T-07: and
  HOG in an F7 row, checked by tests/host/test_t07_runner_hog.py), never a simd line (SCENARIO, TRACE, CONTACT, WRITER,
  ACCEPT, LOG, FAULT, STALL, SUMMARY, REPLAY).
- The controller starts in a new process group (POSIX_SPAWN_SETPGROUP, group 0).
- /dev/sim/ctl is opened close-on-exec, before the controller is started.
- After simd ends, the runner SIGKILLs the controller's whole group (killpg) and checks that none of it is left
  (kill(-pgid, 0) and ESRCH).
- The output files it creates are close-on-exec, so the controller inherits none of them except its own stdout.
- R56, the device wait: no stat() or access() (simd's ctl and log open handlers refuse the connects they send;
  docs/evidence/T-03a/stop-u1.md). The runner retries a write-only, close-on-exec open of /dev/sim/ctl, then opens
  log (write-only), motor and lidar (read-only), all close-on-exec, before the controller starts. Each outcome
  prints one stderr line with the path, the result, the last errno and the elapsed time. Every failure there gives
  rc 4 after its line, and success prints an "ok" line.
"""

import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
# T-04b R141 #1 (the stated reason for the added header): lab_fd.h, the descriptor sweep (standard headers and QNX's
# sys/neutrino.h only, no simulator code)
# T-07 (R326 item 5, the stated reason for the added header): run_faults.h, the runner's D7.2 checks and its own reader
# of the scenario's F7 keys (standard headers only, no simulator code; tests/host/test_run_faults.py checks its includes)
# T-07b (R346, design section (b); the stated reason for the two added headers): ham_conf.h, the reader of the lab's HAM
# configuration file (standard headers only, no simulator code; tests/host/test_ham_conf.py checks its includes), and
# lab_spawn.h, R333 F1's spawn checks (the spawn getters and secpol, no simulator code;
# tests/host/test_t07b_spawn_source.py checks its read-back)
# T-11 (R366, plan Q-P5 "R352 E1"; the stated reason for the added header): run_launch.h, the reader of HAM's launcher
# records moved out of runner.c (dirent.h, stdio.h, string.h, sys/types.h and run_faults.h, no simulator code;
# tests/host/test_t11_launch.py checks its includes)
# T-11 step 3b (R366, plan Q-P5 "The snapshot"; the stated reason for the added header): run_snapshot.h, the runner's
# one read of the scenario and its snapshot for simd (POSIX calls only, no simulator code;
# tests/host/test_t11_snapshot.py checks its includes)
ALLOWED = {"sim_ctl.h", "sim_log.h", "sim_lidar.h", "sim_motor.h", "sim_sha256.h", "lab_fd.h", "run_faults.h",
           "ham_conf.h", "lab_spawn.h", "run_launch.h", "run_snapshot.h"}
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
    p += device_wait_problems(code, ctl_spawn)
    p += sweep_problems(code, ctl_spawn)
    return p


def sweep_problems(code, ctl_spawn):
    """T-04b R141 #1 (F-3): just before the controller's spawn, every open descriptor above 2 is made close-on-exec
    (lab_fd.h's lab_fd_cloexec_from, from 3), with the runner's own cout_fd, ctl_fd and motor_fd as the descriptors
    the scan must find; on failure the runner prints the descriptor, sets rc 7 and goes to stop without spawning."""
    p = []
    m = re.search(r"const int must\[\] = \{ cout_fd, ctl_fd, motor_fd \};\s*struct lab_fd_sweep sw;\s*"
                  r"if \(lab_fd_cloexec_from\(3, must, sizeof must / sizeof must\[0\], &sw\) != 0\) \{(.*?)\n        \}",
                  code, re.S)
    if not m or not ctl_spawn or m.start() > ctl_spawn.start():
        p.append("the descriptors are not made close-on-exec (from 3, must cout_fd, ctl_fd, motor_fd) before the "
                 "controller starts")
    elif not re.search(r"inherited_descriptor fd=%d.*rc = 7;\s*goto stop;", m.group(1), re.S):
        p.append("a failed descriptor sweep does not print the descriptor, give rc 7 and stop without spawning")
    elif re.search(r"start_child\s*\(", code[m.start():ctl_spawn.start()]):
        p.append("another child starts between the descriptor sweep and the controller")
    return p


def device_wait_problems(code, ctl_spawn):
    """R56: the runner waits for simd's devices by opening them, never by stat() or access()."""
    p = []
    if re.search(r"\b(?:l?stat|fstatat|access)\s*\(", code):
        p.append("calls stat() or access(), whose connects simd's ctl and log open handlers refuse")
    wait = re.search(r"for\s*\(\s*;\s*;\s*\)\s*\{\s*ctl_fd\s*=\s*open\s*\(\s*SIM_CTL_PATH\s*,\s*O_WRONLY\s*\|"
                     r"\s*O_CLOEXEC\s*\)\s*;", code)
    log = re.search(r"open\s*\(\s*SIM_LOG_PATH\s*,\s*O_WRONLY\s*\|\s*O_CLOEXEC\s*\)", code)
    motor = re.search(r"open\s*\(\s*SIM_MOTOR_PATH\s*,\s*O_RDONLY\s*\|\s*O_CLOEXEC\s*\)", code)
    lidar = re.search(r"open\s*\(\s*SIM_LIDAR_PATH\s*,\s*O_RDONLY\s*\|\s*O_CLOEXEC\s*\)", code)
    if not wait or not log or "nap(" not in code[wait.end():log.start()]:
        p.append("the device wait is not a retried write-only open of /dev/sim/ctl")
    if not (wait and log and motor and lidar and ctl_spawn and
            wait.start() < log.start() < motor.start() < lidar.start() < ctl_spawn.start()):
        p.append("log, motor and lidar are not opened, with their allowed access, after ctl and before the controller")
    if '"runner: device_wait path=%s result=%s errno=%s elapsed_ms=%llu\\n"' not in code:
        p.append("the device wait does not print its path, result, last errno and elapsed time")
    end = code.find("cargv = calloc")
    if wait and lidar and end > lidar.start():
        region = code[wait.start():end]
        lines = re.findall(r'device_wait_line\s*\(\s*SIM_\w+_PATH\s*,\s*"(\w+)"', region)
        fails = [r for r in lines if r != "ok"]
        rcs = re.findall(r"\brc\s*=\s*([^;]+);", region)
        after = re.findall(r'device_wait_line\s*\([^;]*"(?!ok")\w+"[^;]*\)\s*;\s*rc\s*=\s*4\s*;', region)
        if "ok" not in lines or not fails or rcs != ["4"] * len(fails) or len(after) != len(fails):
            p.append("a device wait outcome does not print its line, or a failure does not give rc 4 right after it")
    else:
        p.append("a device wait outcome does not print its line, or a failure does not give rc 4 right after it")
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
            # R56: the device wait
            ("    wait0 = mono_ns();\n", "    wait0 = mono_ns();\n    (void)access(SIM_CTL_PATH, F_OK);\n",
             "calls stat() or access()"),
            ("    wait0 = mono_ns();\n", "    wait0 = mono_ns();\n    { struct stat sb; (void)stat(SIM_CTL_PATH, &sb); }\n",
             "calls stat() or access()"),
            ("        nap(5000000L);\n    }\n    device_wait_line(SIM_CTL_PATH, \"ok\"",
             "        break;\n    }\n    device_wait_line(SIM_CTL_PATH, \"ok\"", "not a retried write-only open"),
            ("    for (;;) {\n        ctl_fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);",
             "    for (;;) {\n        ctl_fd = open(SIM_CTL_PATH, O_RDWR | O_CLOEXEC);", "not a retried write-only open"),
            ("log_fd = open(SIM_LOG_PATH, O_WRONLY | O_CLOEXEC);", "log_fd = open(SIM_LOG_PATH, O_RDWR | O_CLOEXEC);",
             "log, motor and lidar are not opened"),
            ("motor_fd = open(SIM_MOTOR_PATH, O_RDONLY | O_CLOEXEC);", "motor_fd = open(SIM_MOTOR_PATH, O_RDONLY);",
             "log, motor and lidar are not opened"),
            ("lidar_fd = open(SIM_LIDAR_PATH, O_RDONLY | O_CLOEXEC);", "lidar_fd = -1;",
             "log, motor and lidar are not opened"),
            ('"runner: device_wait path=%s result=%s errno=%s elapsed_ms=%llu\\n"',
             '"runner: device_wait path=%s result=%s elapsed_ms=%llu\\n"', "does not print its path"),
            ('device_wait_line(SIM_CTL_PATH, "timeout", last, wait0);\n            rc = 4;',
             'device_wait_line(SIM_CTL_PATH, "timeout", last, wait0);\n            rc = 1;', "does not give rc 4"),
            ('device_wait_line(SIM_LIDAR_PATH, "open_failed", errno, wait0);\n        rc = 4;',
             'rc = 4;', "does not give rc 4"),
            ('    device_wait_line(SIM_CTL_PATH, "ok", last, wait0);\n', "\n", "does not give rc 4"),
            # T-04b R141 #1: the descriptor sweep before the controller's spawn
            ("lab_fd_cloexec_from(3, must,", "lab_fd_cloexec_from(4, must,", "not made close-on-exec"),
            ("const int must[] = { cout_fd, ctl_fd, motor_fd };", "const int must[] = { cout_fd, ctl_fd };",
             "not made close-on-exec"),
            ("            rc = 7;\n            goto stop;", "            rc = 1;\n            goto stop;", "give rc 7"),
            ("            rc = 7;\n            goto stop;", "            rc = 7;", "give rc 7"),
            ("    if (give_simd_pid) {\n        /* R103 #2 (F-C3)",
             "    (void)start_child(&simd_pid, simd, NULL, cout_fd, cout_fd, 0, 0, NULL);\n    if (give_simd_pid) {\n"
             "        /* R103 #2 (F-C3)", "another child starts between"),
        ]
        for old, new, needle in cases:
            with self.subTest(change=new[:50]):
                got = problems(self.mutated(old, new))
                self.assertTrue(any(needle in x for x in got), got)

    def test_card_command_line_in_usage(self):
        self.assertIn("runner --simd PATH --controller PATH --scenario FILE --label L --out DIR", self.raw)
        self.assertIn("[--fault F2|F3|F4 --at-tick N] [-- ARG...]", self.raw)

    def test_t03b_f4_launch_isolation_and_user_containment(self):
        """T-03b: the F4 two-launch (R85, Q6), the controller's restricted spawn (R86) and the user-wide cleanup
        (R87, Q7/Q8)."""
        code = strip_comments(self.raw)
        # Q6: unapproved_client is run before the controller and again at tick N (two launches)
        # (T-03c R128 #4: each launch waits against the run's deadline, so the call carries it)
        self.assertEqual(len(re.findall(r"run_unapproved\s*\(\s*simd\s*,\s*deadline\s*\)", code)), 2)
        # R86: the controller is spawned restricted (SETCRED to the dedicated user, the ctl security type); simd is not
        self.assertIn("start_child(&ctl_pid, ctl, cargv, cout_fd, cout_fd, 1, 1, LAB_CTL_TYPE)", code)
        self.assertIn("start_child(&simd_pid, simd, sargv, trace_fd, err_fd, 0, 0, NULL)", code)
        self.assertIn("POSIX_SPAWN_SETCRED", code)
        self.assertIn("secpol_posix_spawnattr_settypeid", code)
        # R97 #1: the flags are applied with the 32-bit posix_spawnattr_setxflags, never the 16-bit setflags, so
        # POSIX_SPAWN_SETCRED (0x80000, past bit 15) is not truncated and the controller's uid is actually dropped.
        self.assertRegex(code, r"posix_spawnattr_setxflags\s*\(\s*&at\s*,\s*flags\s*\)")
        self.assertNotRegex(code, r"posix_spawnattr_setflags\s*\(")
        self.assertRegex(code, r"uint32_t\s+flags\b")
        # R87 Q7/Q8 / R96 #2: the user-wide cleanup kills every process of the controller's user with a helper that
        # drops to the user and kill(-1)s it -- no /proc enumeration (the euid scan read -1 in this image).
        self.assertRegex(code, r"setuid\s*\(\s*uid\s*\)")
        self.assertRegex(code, r"kill\s*\(\s*-1\s*,\s*SIGKILL\s*\)")
        self.assertRegex(code, r"user_gone\s*=\s*reap_user\s*\(\s*ctl_uid\s*\)")
        self.assertRegex(code, r"group_gone\s*=\s*kill\s*\(\s*-ctl_pid\s*,\s*0\s*\)")   # old meaning kept (Q8)
        self.assertIn("group_gone=%d user_gone=%d", code)
        # R96 #2: the escaped child (row I2) is read back from the controller's output and confirmed gone
        self.assertIn("read_escaped_pid", code)
        self.assertRegex(code, r"kill\s*\(\s*escaped_pid\s*,\s*0\s*\)\s*==\s*-1\s*&&\s*errno\s*==\s*ESRCH")
        # (T-03c R114, stated reason: the runner's group reads are printed between the two keys now)
        self.assertIn('printf(" escaped_pid=%d", (int)escaped_pid);', code)
        self.assertIn('printf(" escaped_gone=%d", escaped_gone);', code)


if __name__ == "__main__":
    unittest.main()

"""host/a6_check.py (A6 + R21): a complete run passes; each missing or wrong item fails it."""

import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host", "a6_check.py")
RUN = "target-test-20261110T010000Z"
H = "0" * 64


def good_files():
    log = "boot\r\n=== CRASHLAB BEGIN motor_test\r\n"
    log += "".join("TEST T%02d PASS name\r\n" % i for i in range(15))
    log += "=== CRASHLAB END motor_test rc=0\r\n=== CRASHLAB DONE rc=0\r\n"
    return {
        "deploy-manifest.txt": "profile=tests\nmutant=none\ngit_commit=%s\ngit_modified_tracked_files=0\n"
                               "git_untracked_target_files=0\n# sha256\n%s  stage/bin/sim_motor\n%s  stage/bin/motor_test\n"
                               "%s  stage/bin/motor_client\n%s  output/ifs.bin\n" % ("a" * 40, H, H, H, H),
        "dumps.txt": "raw_serial_log_sha256=%s\ndump motor_client: yes\ndump motor_test: yes\ndump sim_motor: yes\n"
                     "overall=OK\n" % H,
        "env.txt": "accelerator=tcg\nhost_os=Ubuntu\nqemu_version=QEMU emulator version 8.2.2\n"
                   "sdp_version_owner=8.0.5 (owner)\nsdp_version_packages=buildversion: x (8.0.500)\n"
                   "sdp_version_tree=name=QNX SDP 8.0\nqcc_V:\n  cc: targets available\n  12.2.0,gcc_ntox86_64\n",
        "commands.txt": "make: make target-test\nqemu: timeout --kill-after=10 1200 qemu-system-x86_64 -smp 2 -nic none\n",
        "serial.log": log,
        "result.txt": "status=COMPLETE\nreason=x\n",
    }


class Case:
    def __init__(self, files=None, accel="tcg", run=RUN):
        self._t = tempfile.TemporaryDirectory()
        self.card = os.path.join(self._t.name, "T-01")
        self.runs = os.path.join(self.card, "runs")
        os.makedirs(os.path.join(self.runs, run))
        with open(os.path.join(self.card, "accel"), "w") as f:
            f.write(accel + "\n")
        for name, text in (files if files is not None else good_files()).items():
            with open(os.path.join(self.runs, run, name), "w", newline="") as f:
                f.write(text)

    def run(self, *extra):
        p = subprocess.run([sys.executable, "-I", SCRIPT, self.runs, *extra], capture_output=True, text=True,
                           timeout=30)
        self._t.cleanup()
        return p.returncode, p.stdout


def with_change(name, old, new):
    f = good_files()
    assert old in f[name], (name, old)
    f[name] = f[name].replace(old, new)
    return f


class TestA6(unittest.TestCase):
    def assert_fails(self, files, needle):
        rc, out = Case(files).run()
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)

    def test_complete_run_passes(self):
        rc, out = Case().run()
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s" % RUN, out)

    def test_dirty_tree_fails_r21(self):
        self.assert_fails(with_change("deploy-manifest.txt", "git_modified_tracked_files=0",
                                      "git_modified_tracked_files=2"), "(R21)")

    def test_untracked_target_files_fail(self):
        self.assert_fails(with_change("deploy-manifest.txt", "git_untracked_target_files=0",
                                      "git_untracked_target_files=1"), "untracked files in target/")

    def test_missing_binary_hash_fails(self):
        self.assert_fails(with_change("deploy-manifest.txt", "%s  stage/bin/motor_client\n" % H, ""),
                          "no sha256 for motor_client")

    def test_mutant_manifest_fails(self):
        self.assert_fails(with_change("deploy-manifest.txt", "mutant=none", "mutant=m1"), "mutant=m1")

    def test_unconfirmed_dump_fails(self):
        self.assert_fails(with_change("dumps.txt", "dump sim_motor: yes", "dump sim_motor: no"),
                          "does not confirm sim_motor")

    def test_missing_versions_fail(self):
        self.assert_fails(with_change("env.txt", "sdp_version_packages=buildversion: x (8.0.500)",
                                      "sdp_version_packages=NOT FOUND"), "sdp_version_packages missing")
        self.assert_fails(with_change("env.txt", "  cc: targets available\n  12.2.0,gcc_ntox86_64\n", ""),
                          "qcc_V block missing")

    def test_accelerator_must_match_lock(self):
        self.assert_fails(with_change("env.txt", "accelerator=tcg", "accelerator=kvm"), "card lock says tcg")

    def test_missing_commands_fail(self):
        self.assert_fails(with_change("commands.txt", "make: make target-test\n", ""), "make target-test")

    def test_missing_or_duplicate_test_line_fails(self):
        self.assert_fails(with_change("serial.log", "TEST T07 PASS name\r\n", ""), "0 TEST lines for T07")
        self.assert_fails(with_change("serial.log", "TEST T07 PASS name\r\n", "TEST T07 PASS name\r\n" * 2),
                          "2 TEST lines for T07")

    # T-01b scope 3 (finding E-05): TEST lines count only inside a cleanly parsed motor_test section
    def test_test_line_outside_motor_test_fails(self):
        self.assert_fails(with_change("serial.log", "boot\r\n", "boot\r\nTEST T07 PASS planted\r\n"),
                          "result line 'TEST T07' outside any section")

    def test_nested_begin_inside_motor_test_fails(self):
        self.assert_fails(with_change("serial.log", "TEST T03 PASS name\r\n",
                                      "TEST T03 PASS name\r\n=== CRASHLAB BEGIN other\r\n=== CRASHLAB END other rc=0\r\n"),
                          "BEGIN other inside open section motor_test")

    def test_second_done_fails(self):
        self.assert_fails(with_change("serial.log", "=== CRASHLAB DONE rc=0\r\n",
                                      "=== CRASHLAB DONE rc=0\r\n=== CRASHLAB DONE rc=0\r\n"),
                          "2 '=== CRASHLAB DONE' lines")

    def test_test_line_after_done_fails(self):
        self.assert_fails(with_change("serial.log", "=== CRASHLAB DONE rc=0\r\n",
                                      "=== CRASHLAB DONE rc=0\r\nTEST T07 PASS late\r\n"), "after DONE")

    def test_unended_motor_test_section_fails(self):
        self.assert_fails(with_change("serial.log", "=== CRASHLAB END motor_test rc=0\r\n", ""),
                          "no complete motor_test section")

    def test_fail_lines_still_count_as_recorded(self):
        rc, out = Case(with_change("serial.log", "TEST T05 PASS", "TEST T05 FAIL")).run()
        self.assertEqual(rc, 0, out)   # A6 is about the record; A3 judges the verdicts

    def test_not_complete_fails(self):
        self.assert_fails(with_change("result.txt", "status=COMPLETE", "status=INCONCLUSIVE"), "not COMPLETE")

    def test_missing_manifest_fails(self):
        f = good_files()
        del f["deploy-manifest.txt"]
        self.assert_fails(f, "deploy-manifest.txt missing")

    def test_no_runs_fails(self):
        rc, out = Case(run="target-test-m1-20261110T010000Z").run()
        self.assertEqual(rc, 1, out)
        self.assertIn("no target-test run found", out)

    def test_only_selects_and_rejects_unknown(self):
        rc, out = Case().run("--only", RUN)
        self.assertEqual(rc, 0, out)
        rc, out = Case().run("--only", "target-test-20990101T000000Z")
        self.assertEqual(rc, 1, out)


if __name__ == "__main__":
    unittest.main()

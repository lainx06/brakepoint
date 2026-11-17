"""host/a6_check.py (A6, R21, and T-01b scopes 2 and 3): a complete, self-consistent run passes; each missing,
wrong or contradicting item fails it. The fixture recomputes its own hashes after an edit (unless the test is about
those hashes), so most tests show their one condition failing alone."""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host", "a6_check.py")


def no_git_env():
    """R43: a6's rule 9 refuses to run with any GIT_* variable set; its callers (acceptance-checks.sh and these tests)
    run it with every one removed."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def without_git_env():
    """os.environ without GIT_* for in-process calls (R43)."""
    return mock.patch.dict(os.environ, no_git_env(), clear=True)
RUN = "target-test-20261110T010000Z"
MRUN = "target-test-m1-20261110T020000Z"
BINS = {"motor_client": "1" * 64, "motor_test": "2" * 64, "sim_motor": "3" * 64}
RAW = "4" * 64
EOL = "\r\n"
QEMU_SHA = "6" * 64
IMAGES = {"output/ifs.bin": "5" * 64, "output/disk-qemu.vmdk": "a" * 64, "output/disk-qemu": "b" * 64}
QEMU_VER = "QEMU emulator version 8.2.2 (test)"


def sha(text):
    return hashlib.sha256(text.encode("latin-1")).hexdigest()


def manifest(mutant):
    lines = ["profile=tests", "mutant=%s" % mutant, "git_commit=" + "a" * 40, "git_modified_tracked_files=0",
             "git_untracked_target_files=0", "mutant_patch_blob=none",
             "src_blob %s target/motor/sim_motor.c ok" % ("b" * 40), "src_blob_files=1", "src_blob_mismatches=0",
             "stage_blob %s target/image/autorun.sh stage/autorun.sh ok" % ("c" * 40), "stage_blob_mismatches=0",
             "# sha256, paths relative to build/image/"]
    lines += ["%s  stage/bin/%s" % (h, b) for b, h in sorted(BINS.items())]
    lines += ["%s  %s" % (h, f) for f, h in sorted(IMAGES.items())]
    return "\n".join(lines) + "\n"


def image_check():
    rows = "".join("%s  %s\n" % (h, f) for f, h in sorted(IMAGES.items()))
    return "before launch:\n%safter the run:\n%s" % (rows, rows)


def serial_log(verdicts):
    rc = 0 if all(v == "PASS" for v in verdicts) else 1
    log = ["boot", "=== CRASHLAB BEGIN env", "uname -a: QNX", "=== CRASHLAB END env rc=0"]
    log += ["dump /data/crashlab/bin/%s: 100 B, sha256 %s, matches manifest: yes" % (b, h)
            for b, h in sorted(BINS.items())]
    log += ["=== CRASHLAB BEGIN motor_test"]
    log += ["TEST T%02d %s name" % (i, v) for i, v in enumerate(verdicts)]
    log += ["TESTS total=15 pass=%d fail=%d inconclusive=%d" % (verdicts.count("PASS"), verdicts.count("FAIL"),
                                                               verdicts.count("INCONCLUSIVE"))]
    log += ["=== CRASHLAB END motor_test rc=%d" % rc, "=== CRASHLAB DONE rc=%d" % rc]
    return EOL.join(log) + EOL


def good_files(run=RUN, mutant="none", fails=()):
    suite = run.rsplit("-", 1)[0]
    verdicts = ["FAIL" if i in fails else "PASS" for i in range(15)]
    man = manifest(mutant)
    make = "make target-test" + (" MUTANT=%s" % mutant if mutant != "none" else "")
    return {
        "deploy-manifest.txt": man,
        "deploy-manifest.sha256": sha(man) + "\n",
        "dumps.txt": "raw_serial_log_sha256=%s\nmanifest_binaries=3\n%soverall=OK\n"
                     % (RAW, "".join("dump %s: yes\n" % b for b in sorted(BINS))),
        "serial-raw.sha256": "%s  raw serial log, kept at build/run/%s/serial.log\n" % (RAW, run),
        "env.txt": "run_id=%s\nsuite=%s\nmode=headless\nprofile=tests\nmutant=%s\naccelerator=tcg\nhost_os=Ubuntu\n"
                   "qemu_version=%s\nqemu_identity=PINNED sha256=%s version=%s\nsdp_version_owner=8.0.5 (owner)\n"
                   "sdp_version_packages=buildversion: x (8.0.500)\nsdp_version_tree=name=QNX SDP 8.0\n"
                   "manifest_sha256=%s\nqcc_V:\n  cc: targets available\n  12.2.0,gcc_ntox86_64\n"
                   % (run, suite, mutant, QEMU_VER, QEMU_SHA, QEMU_VER, sha(man)),
        "commands.txt": "make: %s\nqemu-run: host/qemu-run.sh --mode headless --accel tcg --runs-dir "
                        "docs/evidence/T-01b/runs --suite %s --timeout 1200\n"
                        "qemu: timeout --kill-after=10 1200 qemu-system-x86_64 -smp 2 -nic none\n" % (make, suite),
        "serial.log": serial_log(verdicts),
        "result.txt": "status=COMPLETE\nreason=x\nstopped_by=guest\nqemu_exit=0\ndump_check_rc=0\n"
                      "qemu_binary_after=OK\nimage_check_before=OK\nimage_check_after=OK\n",
        "image-check.txt": image_check(),
    }


def rehash(f):
    """Make the manifest hash records agree with the (edited) manifest again."""
    new = sha(f["deploy-manifest.txt"])
    f["deploy-manifest.sha256"] = new + "\n"
    lines = [("manifest_sha256=" + new) if l.startswith("manifest_sha256=") else l for l in f["env.txt"].split("\n")]
    f["env.txt"] = "\n".join(lines)
    return f


def with_change(name, old, new, files=None, keep_hashes=False):
    f = files if files is not None else good_files()
    assert old in f[name], (name, old)
    f[name] = f[name].replace(old, new)
    return f if keep_hashes else rehash(f)


class Case:
    def __init__(self, runs, accel="tcg"):
        self._t = tempfile.TemporaryDirectory()
        self.card = os.path.join(self._t.name, "T-01")
        self.runs = os.path.join(self.card, "runs")
        os.makedirs(self.runs)
        with open(os.path.join(self.card, "accel"), "w") as f:
            f.write(accel + "\n")
        with open(os.path.join(self.card, "host-tools.lock"), "w") as f:
            f.write("# test lock\nqemu-system-x86_64 sha256=%s version=%s\n" % (QEMU_SHA, QEMU_VER))
        for run, files in runs.items():
            os.makedirs(os.path.join(self.runs, run))
            for name, text in files.items():
                with open(os.path.join(self.runs, run, name), "w", newline="") as f:
                    f.write(text)

    def run(self, *extra):
        p = subprocess.run([sys.executable, "-I", SCRIPT, self.runs, "--locks", self.card, *extra],
                           capture_output=True, text=True, timeout=30, env=no_git_env())
        self._t.cleanup()
        return p.returncode, p.stdout


class TestA6(unittest.TestCase):
    def assert_fails(self, files, needle, only=False, run=RUN):
        rc, out = Case({run: files} if run == RUN else {RUN: good_files(), run: files}).run()
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)
        if only:
            self.assertEqual(len([l for l in out.splitlines() if l.startswith("  - ")]), 1, out)

    def test_complete_run_passes(self):
        rc, out = Case({RUN: good_files()}).run()
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s (acceptance)" % RUN, out)

    def test_dirty_tree_fails_r21(self):
        self.assert_fails(with_change("deploy-manifest.txt", "git_modified_tracked_files=0",
                                      "git_modified_tracked_files=2"), "(R21)", only=True)

    def test_untracked_target_files_fail(self):
        self.assert_fails(with_change("deploy-manifest.txt", "git_untracked_target_files=0",
                                      "git_untracked_target_files=1"), "untracked files in target/", only=True)

    def test_blob_stamp_must_be_clean(self):
        # T-01b scope 1: a build whose blob stamp shows a difference from HEAD is not evidence
        for old, new, needle in (("src_blob_mismatches=0", "src_blob_mismatches=1", "src_blob_mismatches=1"),
                                 ("stage_blob_mismatches=0", "stage_blob_mismatches=1", "stage_blob_mismatches=1"),
                                 ("src_blob_files=1", "src_blob_files=0", "src_blob_files=0"),
                                 ("src_blob_files=1\n", "", "src_blob_files=None")):
            with self.subTest(change=new or "removed"):
                self.assert_fails(with_change("deploy-manifest.txt", old, new), needle, only=True)

    def test_missing_binary_hash_fails(self):
        self.assert_fails(with_change("deploy-manifest.txt", "%s  stage/bin/motor_client\n" % BINS["motor_client"], ""),
                          "no sha256 for motor_client")

    def test_mutant_manifest_fails(self):
        self.assert_fails(with_change("deploy-manifest.txt", "mutant=none", "mutant=m1"), "mutant=m1", only=True)

    def test_unconfirmed_dump_fails(self):
        self.assert_fails(with_change("dumps.txt", "dump sim_motor: yes", "dump sim_motor: no"),
                          "does not confirm sim_motor", only=True)

    def test_missing_versions_fail(self):
        self.assert_fails(with_change("env.txt", "sdp_version_packages=buildversion: x (8.0.500)",
                                      "sdp_version_packages=NOT FOUND"), "sdp_version_packages missing", only=True)
        self.assert_fails(with_change("env.txt", "  cc: targets available\n  12.2.0,gcc_ntox86_64\n", ""),
                          "qcc_V block missing", only=True)

    def test_accelerator_must_match_lock(self):
        self.assert_fails(with_change("env.txt", "accelerator=tcg", "accelerator=kvm"), "card lock says tcg", only=True)

    def test_missing_commands_fail(self):
        # R41: a6's own message (evidence.py's make-line check also mentions "make target-test")
        self.assert_fails(with_change("commands.txt", "make: make target-test\n", ""),
                          "commands.txt has no 'make: make target-test' line")
        self.assert_fails(with_change("commands.txt", " -nic none", ""), "no full qemu command line", only=True)

    def test_missing_or_duplicate_test_line_fails(self):
        self.assert_fails(with_change("serial.log", "TEST T07 PASS name\r\n", ""), "0 TEST lines for T07")
        self.assert_fails(with_change("serial.log", "TEST T07 PASS name\r\n", "TEST T07 PASS name\r\n" * 2),
                          "2 TEST lines for T07")

    def test_fail_line_in_an_acceptance_run_fails(self):
        # T-01b scope 2 replaces test_fail_lines_still_count_as_recorded: an acceptance run now needs fail=0.
        self.assert_fails(good_files(fails=(5,)), "acceptance run needs TESTS total=15 pass=15 fail=0")

    def test_fail_lines_in_a_mutant_run_are_recorded(self):
        rc, out = Case({RUN: good_files(), MRUN: good_files(MRUN, "m1", fails=(5, 7))}).run()
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s (mutant m1, record only)" % MRUN, out)

    def test_not_complete_fails(self):
        self.assert_fails(with_change("result.txt", "status=COMPLETE", "status=INCONCLUSIVE"), "not COMPLETE")

    def test_missing_manifest_fails(self):
        f = good_files()
        del f["deploy-manifest.txt"]
        self.assert_fails(f, "deploy-manifest.txt missing")

    def test_no_runs_fails(self):
        rc, out = Case({MRUN: good_files(MRUN, "m1")}).run()
        self.assertEqual(rc, 1, out)
        self.assertIn("no target-test run found", out)

    def test_only_selects_and_rejects_unknown(self):
        rc, out = Case({RUN: good_files()}).run("--only", RUN)
        self.assertEqual(rc, 0, out)
        rc, out = Case({RUN: good_files()}).run("--only", "target-test-20990101T000000Z")
        self.assertEqual(rc, 1, out)
        # R41: its own message (without that check, an unknown --only run still fails, as "no target-test run found")
        # T-03a: the message names the lab suite too (a6 learned it); T-04b (R135; stated reason): and the matrix
        # suite, which a6 learned the same way
        self.assertIn("a6_check: not found or not a target-test, sim, lab or matrix run: target-test-20990101T000000Z",
                      out)

    # --- T-01b scope 2 (finding E-03): the evidence files must agree ----------------------------------------------
    def test_manifest_hash_records_must_match_the_manifest(self):
        self.assert_fails(with_change("deploy-manifest.sha256", sha(manifest("none")), "6" * 64, keep_hashes=True),
                          "deploy-manifest.sha256 says 666", only=True)
        self.assert_fails(with_change("env.txt", "manifest_sha256=" + sha(manifest("none")), "manifest_sha256=" + "6" * 64,
                                      keep_hashes=True), "env.txt manifest_sha256=666", only=True)
        self.assert_fails(with_change("deploy-manifest.txt", "git_commit=", "git_commit=0", keep_hashes=True),
                          "hashes to")

    def test_run_id_must_be_the_folder(self):
        self.assert_fails(with_change("env.txt", "run_id=" + RUN, "run_id=target-test-20990101T000000Z"),
                          "env.txt run_id=target-test-20990101T000000Z, folder is", only=True)

    def test_labels_must_agree_with_the_folder(self):
        cases = (("env.txt", "suite=target-test\n", "suite=target-test-m1\n", "env.txt suite=target-test-m1"),
                 ("env.txt", "profile=tests", "profile=features", "env.txt profile=features"),
                 ("env.txt", "mutant=none", "mutant=m1", "env.txt mutant=m1"),
                 ("deploy-manifest.txt", "profile=tests", "profile=hello", "deploy-manifest.txt profile=hello"),
                 ("deploy-manifest.txt", "mutant=none\n", "mutant=none\nmutant=none\n", "2 mutant= lines"),
                 ("commands.txt", "make: make target-test\n", "make: make target-test MUTANT=m1\n",
                  "make line(s) ['make target-test MUTANT=m1']"),
                 ("commands.txt", "--suite target-test ", "--suite target-test-m1 ", "--suite ['target-test-m1']"))
        for name, old, new, needle in cases:
            with self.subTest(file=name, change=new):
                self.assert_fails(with_change(name, old, new), needle, only=True)

    def test_mutant_folder_labels_must_agree(self):
        self.assert_fails(with_change("deploy-manifest.txt", "mutant=m1", "mutant=m2", good_files(MRUN, "m1")),
                          "deploy-manifest.txt mutant=m2, folder %s says m1" % MRUN, only=True, run=MRUN)

    def test_unknown_folder_name_is_not_a_run(self):
        rc, out = Case({RUN: good_files(), "target-test-m1-2026": good_files()}).run()
        self.assertEqual(rc, 0, out)                      # ignored: not a run folder name
        self.assertNotIn("target-test-m1-2026", out)

    def test_result_must_show_a_clean_stop(self):
        for old, new in (("stopped_by=guest", "stopped_by=monitor-quit"), ("qemu_exit=0", "qemu_exit=1"),
                         ("dump_check_rc=0", "dump_check_rc=3")):
            with self.subTest(change=new):
                self.assert_fails(with_change("result.txt", old, new), "result.txt %s" % new, only=True)

    def test_raw_log_hash_records_must_agree(self):
        self.assert_fails(with_change("serial-raw.sha256", RAW, "7" * 64), "serial-raw.sha256 says 777", only=True)

    def test_dump_lines_must_match_the_manifest(self):
        line = "dump /data/crashlab/bin/sim_motor: 100 B, sha256 %s, matches manifest: yes" % BINS["sim_motor"]
        cases = ((line, line.replace(BINS["sim_motor"], "8" * 64), "dump line for sim_motor says sha256 888"),
                 (line, line.replace("yes", "no"), "matches manifest: no"),
                 (line, line + "\r\n" + line, "2 dump lines for sim_motor"),
                 (line + "\r\n", "", "0 dump lines for sim_motor"),
                 (line, line + "\r\n" + line.replace("sim_motor", "extra"), "dump line for extra, which the manifest"))
        for old, new, needle in cases:
            with self.subTest(needle=needle):
                self.assert_fails(with_change("serial.log", old, new), needle, only=True)

    def test_tests_summary_must_agree_with_the_test_lines(self):
        self.assert_fails(with_change("serial.log", "TEST T04 PASS name", "TEST T04 FAIL name"),
                          "disagrees with the TEST lines")
        self.assert_fails(with_change("serial.log", "TESTS total=15 pass=15 fail=0 inconclusive=0\r\n", ""),
                          "0 TESTS summary lines", only=True)

    def test_done_rc_must_equal_end_rc_and_be_0(self):
        self.assert_fails(with_change("serial.log", "=== CRASHLAB DONE rc=0", "=== CRASHLAB DONE rc=1"),
                          "DONE rc=1 but END motor_test rc=0")
        self.assert_fails(with_change("serial.log", "=== CRASHLAB DONE rc=0", "=== CRASHLAB DONE rc=1"),
                          "acceptance run needs DONE rc=0")

    def test_codex_e03_relabelled_mutant_run_fails(self):
        # Codex's steps: an m1 run with failing tests, copied to an acceptance-shaped folder; only the manifest's
        # mutant= line and the commands.txt make line are changed. No hash is recomputed.
        f = good_files(MRUN, "m1", fails=(5, 7, 13))
        f = with_change("deploy-manifest.txt", "mutant=m1", "mutant=none", f, keep_hashes=True)
        f = with_change("commands.txt", "make: make target-test MUTANT=m1", "make: make target-test", f,
                        keep_hashes=True)
        rc, out = Case({RUN: f}).run()
        self.assertEqual(rc, 1, out)
        for needle in ("deploy-manifest.sha256 says", "env.txt manifest_sha256=", "env.txt run_id=" + MRUN,
                       "env.txt suite=target-test-m1, folder", "env.txt mutant=m1, folder",
                       "qemu-run --suite ['target-test-m1']",
                       "acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=15 pass=12 fail=3",
                       "acceptance run needs DONE rc=0, has DONE rc=1"):
            self.assertIn(needle, out)

    # --- T-01b scope 4 (finding E-01): only a run of the pinned QEMU is evidence ----------------------------------
    def test_qemu_identity_must_match_the_lock(self):
        ident = "qemu_identity=PINNED sha256=%s version=%s" % (QEMU_SHA, QEMU_VER)
        for new, needle in (("qemu_identity=UNPINNED-TEST", "qemu_identity=UNPINNED-TEST, the lock pins"),
                            ("", "qemu_identity=None, the lock pins"),
                            (ident.replace(QEMU_SHA, "7" * 64), "qemu_identity=PINNED sha256=777"),
                            (ident.replace(QEMU_VER, "QEMU emulator version FAKE (test stand-in)"),
                             "version=QEMU emulator version FAKE")):
            with self.subTest(identity=new):
                self.assert_fails(with_change("env.txt", ident, new), needle, only=True)
        self.assert_fails(with_change("env.txt", "qemu_version=" + QEMU_VER, "qemu_version=other"),
                          "qemu_version=other, the lock pins", only=True)

    def test_qemu_binary_must_be_unchanged_after_the_run(self):
        self.assert_fails(with_change("result.txt", "qemu_binary_after=OK", "qemu_binary_after=CHANGED"),
                          "qemu_binary_after=CHANGED", only=True)

    # --- T-01b scope 5 (finding E-04): QEMU must have booted unchanged copies of the checked image ---------------
    def test_image_checks_must_be_ok(self):
        for old, new in (("image_check_before=OK", "image_check_before=MISMATCH"),
                         ("image_check_after=OK", "image_check_after=CHANGED"),
                         ("image_check_after=OK", "image_check_after=skipped")):
            with self.subTest(change=new):
                self.assert_fails(with_change("result.txt", old, new), "result.txt %s" % new, only=True)

    def test_image_check_record_must_match_the_manifest(self):
        row = "%s  output/ifs.bin\n" % IMAGES["output/ifs.bin"]
        before, after = image_check().split("after the run:\n")
        changed = with_change("image-check.txt", before + "after the run:\n" + after,
                              before + "after the run:\n" + after.replace(row, row.replace("5", "c")))
        self.assert_fails(changed, "image-check.txt 'after the run:' does not list", only=True)
        for name, old, new, section in (
                ("image-check.txt", row, "", "before launch:"),
                ("image-check.txt", "after the run:\n", "", "after the run:"),
                ("deploy-manifest.txt", "%s  output/disk-qemu\n" % IMAGES["output/disk-qemu"], "", "before launch:")):
            with self.subTest(file=name, section=section, new=new):
                self.assert_fails(with_change(name, old, new),
                                  "image-check.txt '%s' does not list the manifest's image files" % section)

    def test_missing_or_bad_host_tools_lock_fails(self):
        c = Case({RUN: good_files()})
        os.remove(os.path.join(c.card, "host-tools.lock"))
        rc, out = c.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("host-tools.lock has no single well-formed qemu-system-x86_64 line", out)

    # --- T-01b scope 3 (finding E-05): TEST lines count only inside a cleanly parsed motor_test section -----------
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


if __name__ == "__main__":
    unittest.main()

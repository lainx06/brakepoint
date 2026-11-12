"""host/evidence.py check-run (T-01b): the run cross-checks on one folder, plus the A1 conditions for a boot-test run
(a clean hello section with the hello line and END hello rc=0), used to judge the regression boot-test mechanically."""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host", "evidence.py")
RUN = "boot-test-20261110T030000Z"
BIN = "9" * 64
RAW = "8" * 64
IMG = "7" * 64


def files(hello="hello from crashlab: QNX localhost 8.0.0 x86_64", rc=0):
    man = ("profile=hello\nmutant=none\ngit_modified_tracked_files=0\ngit_untracked_target_files=0\nsrc_blob_files=1\n"
           "src_blob_mismatches=0\nstage_blob_mismatches=0\n%s  stage/bin/hello\n%s  output/ifs.bin\n" % (BIN, IMG))
    msha = hashlib.sha256(man.encode()).hexdigest()
    log = ("dump /data/crashlab/bin/hello: 10 B, sha256 %s, matches manifest: yes\r\n=== CRASHLAB BEGIN hello\r\n%s\r\n"
           "=== CRASHLAB END hello rc=%d\r\n=== CRASHLAB DONE rc=%d\r\n" % (BIN, hello, rc, rc))
    return {"deploy-manifest.txt": man, "deploy-manifest.sha256": msha + "\n",
            "env.txt": "run_id=%s\nsuite=boot-test\nprofile=hello\nmutant=none\naccelerator=tcg\nmanifest_sha256=%s\n"
                       "qemu_version=V\nqemu_identity=PINNED sha256=%s version=V\n" % (RUN, msha, "6" * 64),
            "commands.txt": "make: make boot-test\nqemu-run: host/qemu-run.sh --suite boot-test --timeout 600\n",
            "result.txt": "status=COMPLETE\nstopped_by=guest\nqemu_exit=0\ndump_check_rc=0\nqemu_binary_after=OK\n"
                          "image_check_before=OK\nimage_check_after=OK\n",
            "image-check.txt": "before launch:\n%s  output/ifs.bin\nafter the run:\n%s  output/ifs.bin\n" % (IMG, IMG),
            "dumps.txt": "raw_serial_log_sha256=%s\noverall=OK\n" % RAW, "serial-raw.sha256": RAW + "  raw\n",
            "serial.log": log}


def check(fs, run=RUN):
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "locks"))
        with open(os.path.join(d, "locks", "accel"), "w") as f:
            f.write("tcg\n")
        with open(os.path.join(d, "locks", "host-tools.lock"), "w") as f:
            f.write("qemu-system-x86_64 sha256=%s version=V\n" % ("6" * 64))
        run = os.path.join(d, run)
        os.makedirs(run)
        for name, text in fs.items():
            with open(os.path.join(run, name), "w", newline="") as f:
                f.write(text)
        p = subprocess.run([sys.executable, "-I", SCRIPT, "check-run", run, "--locks", os.path.join(d, "locks")],
                           capture_output=True, text=True, timeout=30)
        return p.returncode, p.stdout


class TestCheckRun(unittest.TestCase):
    def test_complete_boot_test_passes(self):
        rc, out = check(files())
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS run=%s (0 problem(s))" % RUN, out)

    def test_a1_conditions(self):
        for fs, needle in ((files(hello="something else"), "no 'hello from crashlab: QNX' line"),
                           (files(rc=1), "END hello rc=1 (0 needed)")):
            with self.subTest(needle=needle):
                rc, out = check(fs)
                self.assertEqual(rc, 1, out)
                self.assertIn(needle, out)

    # R41: each run check asserted with its own message (each was untested: a6_drop_sweep.py)
    def test_run_checks_each_with_its_message(self):
        def with_manifest(fs, man):
            msha = hashlib.sha256(man.encode()).hexdigest()
            old = fs["deploy-manifest.sha256"].strip()
            fs["deploy-manifest.txt"], fs["deploy-manifest.sha256"] = man, msha + "\n"
            fs["env.txt"] = fs["env.txt"].replace("manifest_sha256=" + old, "manifest_sha256=" + msha)
            return fs
        cases = []
        fs = files()
        cases.append((with_manifest(fs, fs["deploy-manifest.txt"].replace("%s  output/ifs.bin\n" % IMG, "")),
                      "deploy-manifest.txt lists no output/ image file"))
        fs = files()
        cases.append((with_manifest(fs, fs["deploy-manifest.txt"].replace("%s  stage/bin/hello\n" % BIN, "")),
                      "deploy-manifest.txt lists no stage/bin binary"))
        fs = files()
        fs["dumps.txt"] = fs["dumps.txt"].replace("overall=OK", "overall=FAIL")
        cases.append((fs, "dumps.txt overall=FAIL (OK needed)"))
        fs = files()
        fs["serial.log"] = fs["serial.log"].replace("=== CRASHLAB END hello rc=0\r\n", "")
        cases.append((fs, "no complete hello section"))
        for fs, needle in cases:
            with self.subTest(needle=needle):
                rc, out = check(fs)
                self.assertEqual(rc, 1, out)
                self.assertIn("  - " + needle, out)

    def test_a_folder_name_of_no_known_suite(self):
        rc, out = check(files(), run="bogus-20261110T030000Z")
        self.assertEqual(rc, 1, out)
        self.assertIn("  - folder name bogus-20261110T030000Z is not <suite>-<YYYYmmddTHHMMSSZ> for a known suite", out)

    def test_cross_check_problem_fails(self):
        fs = files()
        fs["env.txt"] = fs["env.txt"].replace("suite=boot-test", "suite=features")
        rc, out = check(fs)
        self.assertEqual(rc, 1, out)
        self.assertIn("env.txt suite=features", out)


if __name__ == "__main__":
    unittest.main()

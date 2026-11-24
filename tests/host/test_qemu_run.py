"""R19: host/qemu-run.sh against a fake QEMU (tests/host/fakeqemu.py), in a scratch copy of the repo.

Converted from docs/evidence/T-01/qemu-run-shim-check.md. The scratch copy's accelerator lock says tcg because
/dev/kvm is not visible in the sandbox; the kvm branch itself is not exercised here. No real QEMU, no qcc.
Also covers R17 (three SDP version records, paths with ~), R20 (mutant refusals) and R22 (condensed log).
T-02: the locks live in locks/ (with locks/card naming the current card), the suites are an explicit list, and the
mutant suites are sim-m1 .. sim-m15 (target-test was retired with sim_motor, ruling R32 Q7; m14 from R36, m15 from
R39).
"""

import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
HEX_LINE = re.compile(r"^\s*([0-9a-f]{2}\s+){7,}[0-9a-f]{2}\s*$")
PAYLOAD = bytes(range(256)) * 2 + b"fake hello binary"
RUNS_DIR = "docs/evidence/T-02/runs"
FAKE_VERSION = "QEMU emulator version FAKE (test stand-in)"
LOCK = "locks/host-tools.lock"
VMDK_DESCRIPTOR = ('# Disk DescriptorFile\nversion=1\nencoding="UTF-8"\nparentCID=ffffffff\n'
                   'isNativeSnapshot="no"\ncreateType="monolithicFlat"\n\n# Extent description\n'
                   'RW %d FLAT "disk-qemu" 0\n')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Scratch:
    """A minimal repo copy: host scripts, accel lock, fake image + manifest, fake SDP tree, fake tools."""

    def __init__(self, root):
        self.root = root
        self.repo = os.path.join(root, "repo")
        self.home = os.path.join(root, "home")
        self.bin = os.path.join(root, "bin")
        os.makedirs(os.path.join(self.repo, "host"))
        os.makedirs(os.path.join(self.repo, "docs", "evidence", "T-01b"))   # another card's folder
        os.makedirs(os.path.join(self.repo, "docs", "evidence", "T-02"))
        os.makedirs(os.path.join(self.repo, "locks"))
        os.makedirs(os.path.join(self.repo, "build", "image", "output"))
        os.makedirs(self.bin)
        for f in ("qemu-run.sh", "serial_dump.py", "vmdk_extents.py", "evidence.py"):
            shutil.copy2(os.path.join(REPO, "host", f), os.path.join(self.repo, "host", f))
        self.write("locks/accel", "tcg\n")
        self.write("locks/card", "T-02\n")
        self.payload = os.path.join(root, "hello.bin")
        with open(self.payload, "wb") as f:
            f.write(PAYLOAD)
        self.write_bytes("build/image/output/ifs.bin", os.urandom(4096))
        # Shaped like the image tool's output: a text descriptor naming a flat data file (fix a).
        self.write("build/image/output/disk-qemu.vmdk", VMDK_DESCRIPTOR % 16)
        self.write_bytes("build/image/output/disk-qemu", os.urandom(16 * 512))
        self.write_manifest()
        # fake tools: QEMU stand-in and a qcc that prints a fixed line (the real one is never called). The scratch
        # copy's own lock pins the fake (ruling R28 Q1: there is no switch to skip the pin).
        self.exec_log = os.path.join(root, "fakeqemu-exec.log")
        self.install_tool("qemu-system-x86_64", open(os.path.join(HERE, "fakeqemu.py")).read())
        self.install_tool("qcc", "#!/bin/sh\necho 'fake qcc -V output'\n")
        # fake SDP tree under the fake HOME, laid out like the real one (R17)
        self.qnx_host = os.path.join(self.home, "sdp", "host", "linux", "x86_64")
        os.makedirs(self.qnx_host)
        meta = os.path.join(self.home, "sdp", ".packages", "metadata")
        self.write_abs(os.path.join(meta, "com.qnx.qnx800", "8.0.0.00141T202311271501L", "ResourceDescriptor.afd"),
                       json.dumps({"name": "QNX Software Development Platform 8.0",
                                   "version": "8.0.0.00141T202311271501L",
                                   "properties": {"com.qnx.marketingVersion": "8.0 Build 141 - November 27, 2023"}}))
        self.write_abs(os.path.join(meta, "com.qnx.qnx800.host.linux.x86_64.gcc", "12.2.0.00500T202604231841L",
                                    "ResourceDescriptor.afd"),
                       json.dumps({"descriptions": ["buildversion: com.qnx.qnx800.host.linux.x86_64.gcc (8.0.500)",
                                                    "primary: something else"]}))

    def write(self, rel, text):
        self.write_abs(os.path.join(self.repo, rel), text)

    def write_abs(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def write_bytes(self, rel, data):
        with open(os.path.join(self.repo, rel), "wb") as f:
            f.write(data)

    def install_tool(self, name, text):
        p = os.path.join(self.bin, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text if text.startswith("#!") else "#!/usr/bin/env python3\n" + text)
        os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR | stat.S_IRUSR)
        if name == "qemu-system-x86_64":
            self.pin_qemu()

    def pin_qemu(self, sha=None, version=FAKE_VERSION, lines=None):
        """Write the scratch lock: by default it pins the installed fake QEMU."""
        if lines is None:
            with open(os.path.join(self.bin, "qemu-system-x86_64"), "rb") as f:
                sha = sha or hashlib.sha256(f.read()).hexdigest()
            lines = ["# test lock", "qemu-system-x86_64 sha256=%s version=%s" % (sha, version)]
        self.write(LOCK, "\n".join(lines) + "\n")

    def executions(self):
        if not os.path.exists(self.exec_log):
            return []
        with open(self.exec_log, encoding="utf-8") as f:
            return f.read().splitlines()

    def write_manifest(self, profile="hello", mutant="none", mutant_lines=None, binaries=None, skip_image_files=(),
                       extra_lines=()):
        img = os.path.join(self.repo, "build", "image", "output")
        lines = ["profile=%s" % profile]
        lines += mutant_lines if mutant_lines is not None else ["mutant=%s" % mutant]
        lines += ["git_commit=" + "0" * 40, "git_modified_tracked_files=0"] + list(extra_lines)
        lines += ["# sha256, paths relative to build/image/"]
        for name, data in (binaries if binaries is not None else {"hello": PAYLOAD}).items():
            lines.append("%s  stage/bin/%s" % (sha256(data), name))
        for f in ("ifs.bin", "disk-qemu.vmdk", "disk-qemu"):
            if f in skip_image_files:
                continue
            lines.append("%s  output/%s" % (sha256(open(os.path.join(img, f), "rb").read()), f))
        self.write("build/deploy-manifest.txt", "\n".join(lines) + "\n")

    def run(self, mode="clean", suite="boot-test", timeout=30, accel="tcg", extra_env=None, args=None):
        env = dict(os.environ, PATH=self.bin + os.pathsep + os.environ["PATH"], HOME=self.home,
                   QNX_HOST=self.qnx_host, FAKE_MODE=mode, FAKE_DUMP_NAME="hello", FAKE_DUMP_FILE=self.payload,
                   FAKE_EXEC_LOG=self.exec_log)
        env.pop("CRASHLAB_POST_MARKER_WAIT_S", None)
        env.update(extra_env or {})
        cmd = [os.path.join(self.repo, "host", "qemu-run.sh")]
        cmd += args if args is not None else ["--mode", "headless", "--accel", accel, "--runs-dir", RUNS_DIR,
                                              "--suite", suite, "--timeout", str(timeout)]
        t0 = time.monotonic()
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
        self.elapsed = time.monotonic() - t0
        out = p.stdout + p.stderr
        m = re.search(r"evidence in (\S+)", out)
        return p.returncode, out, (os.path.join(self.repo, m.group(1)) if m else None)

    def read_kv(self, path):
        kv = {}
        for line in open(path, encoding="utf-8"):
            if "=" in line:
                k, v = line.rstrip("\n").split("=", 1)
                kv[k] = v
        return kv

    def stray_pids(self):
        """PIDs of processes whose command line mentions this scratch root (the fake QEMU, if any survived)."""
        pids = []
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            try:
                cmdline = open("/proc/%s/cmdline" % d, "rb").read().decode("utf-8", "replace")
            except OSError:
                continue
            if self.bin in cmdline:
                pids.append(int(d))
        return pids


class QemuRunTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.s = Scratch(self._tmp.name)

    def tearDown(self):
        stray = self.s.stray_pids()
        for pid in stray:          # stop by PID, never pkill -f
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        self._tmp.cleanup()
        self.assertEqual(stray, [], "qemu-run.sh left a fake QEMU running")

    def assert_no_leftovers(self):
        run_root = os.path.join(self.s.repo, "build", "run")
        self.assertFalse(os.path.exists(os.path.join(run_root, "active.pid")))
        for d in os.listdir(run_root) if os.path.isdir(run_root) else []:
            self.assertFalse(os.path.exists(os.path.join(run_root, d, "tmp")), d)

    def result(self, ev):
        return self.s.read_kv(os.path.join(ev, "result.txt"))


class TestStopLogic(QemuRunTestCase):
    def test_clean_shutdown_is_complete(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["stopped_by"], r["qemu_exit"], r["dump_check_rc"]),
                         ("COMPLETE", "guest", "0", "0"))
        self.assert_no_leftovers()

    def test_regression_bug1_fast_exit_after_marker_is_complete(self):
        # Bug 1: a guest that printed the marker and exited within one poll was labelled exited-without-end-marker.
        rc, out, ev = self.s.run("fastexit")
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.result(ev)["stopped_by"], "guest")

    def test_regression_bug2_timeout_during_post_marker_wait_is_not_guest(self):
        # Bug 2: `timeout` firing during the post-marker wait was labelled "guest". Timeout 10 s < wait 30 s.
        rc, out, ev = self.s.run("hang", timeout=10)
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["stopped_by"], "timeout-after-end-marker")
        self.assertNotEqual(r["qemu_exit"], "0")
        self.assert_no_leftovers()

    def test_hang_after_marker_falls_back_to_kill_by_pidfile(self):
        rc, out, ev = self.s.run("hang", timeout=60, extra_env={"CRASHLAB_POST_MARKER_WAIT_S": "2"})
        self.assertEqual(rc, 2, out)
        self.assertEqual(self.result(ev)["stopped_by"], "killed")
        self.assertLess(self.s.elapsed, 30)
        self.assert_no_leftovers()

    def test_crash_after_marker_is_inconclusive(self):
        rc, out, ev = self.s.run("crash")
        self.assertEqual(rc, 2, out)
        self.assertEqual(self.result(ev)["stopped_by"], "qemu-exit-1-after-end-marker")

    def test_two_done_lines_are_inconclusive(self):
        # T-01b scope 3 (R28 Q4): a program printing its own DONE can't make the run COMPLETE.
        rc, out, ev = self.s.run("twodone")
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["stopped_by"]), ("INCONCLUSIVE", "guest"))
        self.assertIn("2 '=== CRASHLAB DONE' lines in the serial log (exactly 1 expected)", r["reason"])

    def test_no_marker_times_out(self):
        rc, out, ev = self.s.run("nomarker", timeout=10)
        self.assertEqual(rc, 2, out)
        self.assertEqual(self.result(ev)["stopped_by"], "timeout")
        self.assert_no_leftovers()


class TestDumps(QemuRunTestCase):
    """R22."""

    def test_committed_log_is_condensed_and_raw_hash_recorded(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        log = open(os.path.join(ev, "serial.log"), encoding="latin-1").read()
        self.assertIn("dump /data/crashlab/bin/hello: %d B, sha256 %s, matches manifest: yes"
                      % (len(PAYLOAD), sha256(PAYLOAD)), log)
        self.assertNotIn("CRASHLAB DUMP BEGIN", log)
        self.assertFalse(any(HEX_LINE.match(l) for l in log.splitlines()))
        run_id = os.path.basename(ev)
        raw = open(os.path.join(self.s.repo, "build", "run", run_id, "serial.log"), "rb").read()
        self.assertIn("CRASHLAB DUMP BEGIN", raw.decode("latin-1"))
        recorded = open(os.path.join(ev, "serial-raw.sha256"), encoding="utf-8").read().split()[0]
        self.assertEqual(recorded, sha256(raw))

    def test_mismatched_dump_is_inconclusive(self):
        rc, out, ev = self.s.run("baddump")
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertIn("dump check failed", r["reason"])
        self.assertIn("matches manifest: no", open(os.path.join(ev, "serial.log"), encoding="latin-1").read())

    def test_missing_dump_is_inconclusive(self):
        rc, out, ev = self.s.run("nodump")
        self.assertEqual(rc, 2, out)
        self.assertIn("dump check failed", self.result(ev)["reason"])


class TestEnv(QemuRunTestCase):
    """R17 and the $HOME scrub."""

    def test_three_sdp_version_records_with_tilde_paths(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        env = self.s.read_kv(os.path.join(ev, "env.txt"))
        self.assertTrue(env["sdp_version_owner"].startswith("8.0.5 "))
        self.assertEqual(env["sdp_version_packages"],
                         "buildversion: com.qnx.qnx800.host.linux.x86_64.gcc (8.0.500) (from ~/sdp/.packages/metadata/"
                         "com.qnx.qnx800.host.linux.x86_64.gcc/12.2.0.00500T202604231841L/ResourceDescriptor.afd)")
        self.assertIn("version=8.0.0.00141T202311271501L", env["sdp_version_tree"])
        self.assertIn("marketingVersion=8.0 Build 141 - November 27, 2023", env["sdp_version_tree"])
        self.assertIn("(from ~/sdp/.packages/metadata/com.qnx.qnx800/", env["sdp_version_tree"])
        self.assertEqual(env["accelerator"], "tcg")
        self.assertEqual(env["mutant"], "none")

    def test_no_home_path_in_any_evidence_file(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        for f in os.listdir(ev):
            text = open(os.path.join(ev, f), encoding="latin-1").read()
            self.assertNotIn(self.s.home, text, f)


class TestRefusals(QemuRunTestCase):
    """Each refusal exits 1 before QEMU starts and creates no run directory."""

    def assert_refused(self, rc, out, needle):
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, "docs", "evidence", "T-01b", "runs")))
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, RUNS_DIR)))

    def test_accelerator_differs_from_lock(self):
        rc, out, _ = self.s.run(accel="kvm")
        self.assert_refused(rc, out, "differs from the card's lock")

    def test_profile_does_not_fit_suite(self):
        rc, out, _ = self.s.run(suite="sim")
        self.assert_refused(rc, out, "needs an image built with PROFILE=sim")

    # T-02: an explicit suite list
    def test_retired_target_test_suite_is_refused(self):
        self.s.write_manifest(profile="tests", mutant="none")
        rc, out, _ = self.s.run(suite="target-test")
        self.assert_refused(rc, out, "unknown suite target-test")

    def test_unknown_headless_suite_is_refused(self):
        rc, out, _ = self.s.run(suite="whatever")
        self.assert_refused(rc, out, "unknown suite whatever")

    def test_qemu_suite_is_interactive_only(self):
        rc, out, _ = self.s.run(suite="qemu")
        self.assert_refused(rc, out, "suite qemu is for --mode interactive only")

    def test_interactive_mode_is_only_for_qemu(self):
        rc, out, _ = self.s.run(args=["--mode", "interactive", "--accel", "tcg", "--runs-dir", RUNS_DIR, "--suite",
                                      "boot-test", "--timeout", "30"])
        self.assert_refused(rc, out, "--mode interactive is only for suite qemu")

    def test_timeout_too_short(self):
        rc, out, _ = self.s.run(timeout=5)
        self.assert_refused(rc, out, "--timeout must be 10..3600")

    def test_post_marker_wait_cannot_be_lengthened(self):
        rc, out, _ = self.s.run(extra_env={"CRASHLAB_POST_MARKER_WAIT_S": "31"})
        self.assert_refused(rc, out, "CRASHLAB_POST_MARKER_WAIT_S must be 1..30")

    def test_image_changed_after_manifest(self):
        with open(os.path.join(self.s.repo, "build", "image", "output", "ifs.bin"), "ab") as f:
            f.write(b"x")
        rc, out, _ = self.s.run()
        self.assert_refused(rc, out, "image files differ")

    def test_unknown_argument(self):
        rc, out, _ = self.s.run(args=["--mode", "headless", "--network", "on"])
        self.assert_refused(rc, out, "unknown argument")

    # T-01b: evidence goes to the card's own runs folder, given explicitly and in a fixed form
    def base_args(self, runs_dir):
        args = ["--mode", "headless", "--accel", "tcg", "--suite", "boot-test", "--timeout", "30"]
        return args + (["--runs-dir", runs_dir] if runs_dir is not None else [])

    def test_runs_dir_is_required(self):
        rc, out, _ = self.s.run(args=self.base_args(None))
        self.assert_refused(rc, out, "--runs-dir must be docs/evidence/T-<NN>[x]/runs")

    def test_runs_dir_must_have_the_fixed_form(self):
        for bad in ("build/runs", "/x/runs", "docs/evidence/T-02/runs/", "docs/evidence/T-02/../T-02/runs",
                    "docs/evidence/T-02/other", "docs/evidence/T-2/runs", "docs/evidence/T-02bb/runs"):
            with self.subTest(runs_dir=bad):
                rc, out, _ = self.s.run(args=self.base_args(bad))
                self.assert_refused(rc, out, "--runs-dir must be")

    def test_runs_dir_card_folder_must_exist(self):
        rc, out, _ = self.s.run(args=self.base_args("docs/evidence/T-09/runs"))
        self.assert_refused(rc, out, "card folder docs/evidence/T-09 does not exist")

    # T-02 scope 9: the runs folder follows locks/card
    def test_runs_dir_must_be_the_current_cards(self):
        rc, out, _ = self.s.run(args=self.base_args("docs/evidence/T-01b/runs"))
        self.assert_refused(rc, out, "is not the current card's (docs/evidence/T-02/runs, from locks/card)")

    def test_card_lock_missing_or_malformed_is_refused(self):
        for text, needle in (("", "missing locks/card"), ("T-2\n", "must hold exactly one card id"),
                             ("T-02\nT-03\n", "must hold exactly one card id"), ("T-02 \n", "must hold exactly")):
            with self.subTest(text=text):
                self.s.write("locks/card", text)
                rc, out, _ = self.s.run(args=self.base_args(RUNS_DIR))
                self.assert_refused(rc, out, needle)

    def test_runs_follow_the_card_file(self):
        os.makedirs(os.path.join(self.s.repo, "docs", "evidence", "T-03"))
        self.s.write("locks/card", "T-03\n")
        rc, out, ev = self.s.run(args=self.base_args("docs/evidence/T-03/runs"))
        self.assertEqual(rc, 0, out)
        self.assertEqual(os.path.dirname(ev), os.path.join(self.s.repo, "docs", "evidence", "T-03", "runs"))

    def test_evidence_lands_in_the_runs_dir(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        self.assertEqual(os.path.dirname(ev), os.path.join(self.s.repo, RUNS_DIR))
        cmds = open(os.path.join(ev, "commands.txt"), encoding="utf-8").read()
        self.assertIn("--runs-dir docs/evidence/T-02/runs", cmds)

    # R20
    def test_sim_refuses_a_mutant_image(self):
        self.s.write_manifest(profile="sim", mutant="m1")
        rc, out, _ = self.s.run(suite="sim")
        self.assert_refused(rc, out, "needs manifest mutant=none, found 'm1'")

    def test_sim_mN_refuses_a_different_mutant(self):
        self.s.write_manifest(profile="sim", mutant="m1")
        rc, out, _ = self.s.run(suite="sim-m2")
        self.assert_refused(rc, out, "needs manifest mutant=m2, found 'm1'")

    def test_sim_mN_refuses_an_unmutated_image(self):
        self.s.write_manifest(profile="sim", mutant="none")
        rc, out, _ = self.s.run(suite="sim-m3")
        self.assert_refused(rc, out, "needs manifest mutant=m3, found 'none'")

    def test_other_suites_refuse_a_mutant_image(self):
        self.s.write_manifest(profile="hello", mutant="m4")
        rc, out, _ = self.s.run(suite="boot-test")
        self.assert_refused(rc, out, "needs manifest mutant=none, found 'm4'")

    def test_missing_mutant_line_is_refused(self):
        self.s.write_manifest(mutant_lines=[])
        rc, out, _ = self.s.run()
        self.assert_refused(rc, out, "exactly one mutant= line")

    def test_unknown_mutant_suite_is_refused(self):
        for m in ("m16", "m0", "m01", "x"):
            with self.subTest(mutant=m):
                self.s.write_manifest(profile="sim", mutant=m)
                rc, out, _ = self.s.run(suite="sim-" + m)
                self.assert_refused(rc, out, "unknown mutant suite")

    def test_matching_mutant_runs(self):
        for m in ("m1", "m10", "m13", "m14", "m15"):
            with self.subTest(mutant=m):
                self.s.write_manifest(profile="sim", mutant=m)
                rc, out, ev = self.s.run(suite="sim-" + m)
                self.assertEqual(rc, 0, out)
                self.assertEqual(self.s.read_kv(os.path.join(ev, "env.txt"))["mutant"], m)


class TestT04bMatrixSuite(QemuRunTestCase):
    """T-04b (R135): suite matrix-<NAME> needs a matrix image whose manifest names that controller (matrix_ctl_name,
    from the build stamp, as R20's mutant id), and a NAME of the run folder's form; a refusal exits 1 before QEMU
    starts and creates no run directory."""

    def assert_refused(self, rc, out, needle):
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, RUNS_DIR)))

    def test_a_malformed_name(self):
        # a suite the general check allows ([a-z0-9-]{1,40}) but not a matrix NAME (a letter first; at most 24)
        for name in ("1x", "a" * 25):
            with self.subTest(name=name):
                self.s.write_manifest(profile="matrix", extra_lines=["matrix_ctl_name=%s" % name])
                rc, out, _ = self.s.run(suite="matrix-" + name)
                self.assert_refused(rc, out, "suite matrix-%s: NAME must be [a-z][a-z0-9-]{0,23}" % name)

    def test_the_manifest_must_name_the_controller(self):
        for lines in ([], ["matrix_ctl_name=other"], ["matrix_ctl_name=ctl-x", "matrix_ctl_name=ctl-x"]):
            with self.subTest(lines=lines):
                self.s.write_manifest(profile="matrix", extra_lines=lines)
                rc, out, _ = self.s.run(suite="matrix-ctl-x")
                self.assert_refused(rc, out, "suite matrix-ctl-x needs the manifest's one matrix_ctl_name=ctl-x")

    def test_a_lab_image_is_not_a_matrix_image(self):
        self.s.write_manifest(profile="lab", extra_lines=["matrix_ctl_name=ctl-x"])
        rc, out, _ = self.s.run(suite="matrix-ctl-x")
        self.assert_refused(rc, out, "suite matrix-ctl-x needs an image built with PROFILE=matrix, found 'lab'")

    def test_a_matrix_run(self):
        self.s.write_manifest(profile="matrix", extra_lines=["matrix_ctl_name=ctl-x"])
        rc, out, ev = self.s.run(suite="matrix-ctl-x")
        self.assertEqual(rc, 0, out)
        self.assertRegex(os.path.basename(ev), r"^matrix-ctl-x-\d{8}T\d{6}Z$")
        env = self.s.read_kv(os.path.join(ev, "env.txt"))
        self.assertEqual((env["suite"], env["profile"], env["mutant"]), ("matrix-ctl-x", "matrix", "none"))


class TestDiskExtents(QemuRunTestCase):
    """Fix a: the image check covers the .vmdk descriptor and the disk data file it names."""

    def test_changed_disk_data_is_refused(self):
        with open(os.path.join(self.s.repo, "build", "image", "output", "disk-qemu"), "r+b") as f:
            first = f.read(1)
            f.seek(0)
            # same size, different contents; the descriptor is untouched. T-03b R101 (F-M3-3): the first byte XOR 0xff,
            # which always differs from the original; a fixed b"\xff" left the file unchanged when the random first
            # byte was already 0xff (1 run in 256), and the wrapper then rightly accepted it
            f.write(bytes([first[0] ^ 0xFF]))
        rc, out, _ = self.s.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("image files differ", out)

    def test_missing_disk_data_is_refused(self):
        os.remove(os.path.join(self.s.repo, "build", "image", "output", "disk-qemu"))
        rc, out, _ = self.s.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("extent file output/disk-qemu is missing", out)
        self.assertIn("disk descriptor check failed", out)

    def test_short_disk_data_is_refused(self):
        with open(os.path.join(self.s.repo, "build", "image", "output", "disk-qemu"), "r+b") as f:
            f.truncate(15 * 512)
        self.s.write_manifest()         # even with a manifest that matches the short file
        rc, out, _ = self.s.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("descriptor needs 8192", out)

    def test_manifest_without_disk_data_line_is_refused(self):
        self.s.write_manifest(skip_image_files=("disk-qemu",))
        rc, out, _ = self.s.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("manifest needs exactly one sha256 line for output/disk-qemu", out)

    def test_manifest_without_descriptor_line_is_refused(self):
        self.s.write_manifest(skip_image_files=("disk-qemu.vmdk",))
        rc, out, _ = self.s.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("manifest needs exactly one sha256 line for output/disk-qemu.vmdk", out)

    def test_descriptor_without_extents_is_refused(self):
        self.s.write("build/image/output/disk-qemu.vmdk", "# Disk DescriptorFile\nversion=1\n")
        self.s.write_manifest()
        rc, out, _ = self.s.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("no extent lines", out)

    def test_binary_descriptor_is_refused(self):
        self.s.write_bytes("build/image/output/disk-qemu.vmdk", os.urandom(8192))
        self.s.write_manifest()
        rc, out, _ = self.s.run()
        self.assertEqual(rc, 1, out)
        self.assertIn("disk descriptor check failed", out)

    def test_intact_image_runs(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        man = open(os.path.join(ev, "deploy-manifest.txt"), encoding="utf-8").read()
        self.assertRegex(man, r"(?m)^[0-9a-f]{64}  output/disk-qemu$")


class TestKvmUsable(QemuRunTestCase):
    """Fix b: --accel kvm is refused before boot unless KVM is usable. Kept although the card uses TCG (R24)."""

    def fake_proc(self, misc, cpuinfo):
        d = os.path.join(self.s.root, "proc")
        self.s.write_abs(os.path.join(d, "misc"), misc)
        self.s.write_abs(os.path.join(d, "cpuinfo"), cpuinfo)
        self.s.write("locks/accel", "kvm\n")
        return {"CRASHLAB_PROC_DIR": d}

    def test_no_kvm_in_misc_is_refused(self):
        env = self.fake_proc(" 58 rfkill\n232 kvm_typo\n", "flags\t\t: fpu svm sse\n")
        rc, out, _ = self.s.run(accel="kvm", extra_env=env)
        self.assertEqual(rc, 1, out)
        self.assertIn("KVM not usable: no kvm entry", out)
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, "build", "run")))

    def test_no_svm_or_vmx_flag_is_refused(self):
        env = self.fake_proc("232 kvm\n", "flags\t\t: fpu sse hypervisor svm_lock\n")
        rc, out, _ = self.s.run(accel="kvm", extra_env=env)
        self.assertEqual(rc, 1, out)
        self.assertIn("KVM not usable: no svm/vmx flag", out)

    def test_missing_proc_files_are_refused(self):
        d = os.path.join(self.s.root, "emptyproc")
        os.makedirs(d)
        self.s.write("locks/accel", "kvm\n")
        rc, out, _ = self.s.run(accel="kvm", extra_env={"CRASHLAB_PROC_DIR": d})
        self.assertEqual(rc, 1, out)
        self.assertIn("KVM not usable", out)

    def test_usable_kvm_passes_these_checks(self):
        env = self.fake_proc("232 kvm\n", "flags\t\t: fpu vmx sse\n")
        rc, out, _ = self.s.run(accel="kvm", extra_env=env)
        self.assertNotIn("KVM not usable", out)
        # In the sandbox /dev/kvm is not visible, so the next check refuses; on a KVM host the fake run proceeds.
        if rc == 1:
            self.assertIn("/dev/kvm", out)
        else:
            self.assertEqual(rc, 0, out)

    def test_tcg_does_not_look_at_proc(self):
        d = os.path.join(self.s.root, "emptyproc")
        os.makedirs(d)
        rc, out, _ = self.s.run("clean", accel="tcg", extra_env={"CRASHLAB_PROC_DIR": d})
        self.assertEqual(rc, 0, out)


class TestDumpSkipped(QemuRunTestCase):
    """Fix c."""

    def test_no_serial_log_reports_dump_check_skipped(self):
        rc, out, ev = self.s.run("noserial")
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["reason"], r["dump_check_rc"]),
                         ("INCONCLUSIVE", "empty serial log", "skipped"))
        self.assertFalse(os.path.exists(os.path.join(ev, "serial.log")))
        self.assert_no_leftovers()


class TestQemuPin(QemuRunTestCase):
    """T-01b scope 4 (finding E-01): QEMU must be the binary pinned in host-tools.lock, checked before it runs."""

    REAL_SHA = "8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854"
    REAL_VERSION = "QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)"

    def assert_refused(self, rc, out, needle):
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, RUNS_DIR)))

    def test_codex_e01_fake_qemu_not_in_the_lock_is_refused_and_never_run(self):
        self.s.pin_qemu(sha=self.REAL_SHA, version=self.REAL_VERSION)
        rc, out, _ = self.s.run("clean")
        self.assert_refused(rc, out, "does not match locks/host-tools.lock (%s)" % self.REAL_SHA)
        self.assertEqual(self.s.executions(), [])

    def test_version_mismatch_is_refused(self):
        self.s.pin_qemu(version="QEMU emulator version 9.9.9")
        rc, out, _ = self.s.run("clean")
        self.assert_refused(rc, out, "version '%s' differs" % FAKE_VERSION)
        self.assertEqual(self.s.executions(), ["--version"])     # hash matched, so only --version ran

    def test_bad_lock_is_refused(self):
        good = "qemu-system-x86_64 sha256=%s version=%s" % (self.REAL_SHA, self.REAL_VERSION)
        for lines, needle in (([], "missing locks/host-tools.lock"),
                              (["# only a comment"], "needs exactly one qemu-system-x86_64 line"),
                              ([good, good], "needs exactly one qemu-system-x86_64 line"),
                              (["qemu-system-x86_64 sha256=abc version=x"], "malformed qemu-system-x86_64 line"),
                              (["qemu-system-x86_64 version=x sha256=%s" % self.REAL_SHA], "malformed")):
            with self.subTest(lines=lines):
                if lines:
                    self.s.pin_qemu(lines=lines)
                else:
                    os.remove(os.path.join(self.s.repo, LOCK))
                rc, out, _ = self.s.run("clean")
                self.assert_refused(rc, out, needle)
        self.assertEqual(self.s.executions(), [])

    def test_qemu_shadowed_by_a_shell_function_is_refused(self):
        rc, out, _ = self.s.run("clean", extra_env={"BASH_FUNC_qemu-system-x86_64%%": "() {  echo fake; }"})
        self.assert_refused(rc, out, "qemu-system-x86_64 is not a plain command on PATH (type: function)")

    def test_pinned_qemu_is_recorded_and_run_by_its_path(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        with open(os.path.join(self.s.bin, "qemu-system-x86_64"), "rb") as f:
            fake_sha = sha256(f.read())
        env = self.s.read_kv(os.path.join(ev, "env.txt"))
        self.assertEqual(env["qemu_identity"], "PINNED sha256=%s version=%s" % (fake_sha, FAKE_VERSION))
        self.assertEqual(env["qemu_version"], FAKE_VERSION)
        cmds = open(os.path.join(ev, "commands.txt"), encoding="utf-8").read()
        self.assertIn(" %s -smp 2" % os.path.join(self.s.bin, "qemu-system-x86_64"), cmds)
        self.assertEqual(self.result(ev)["qemu_binary_after"], "OK")

    def test_qemu_binary_changed_during_the_run_is_inconclusive(self):
        rc, out, ev = self.s.run("mutateself")
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["qemu_binary_after"]), ("INCONCLUSIVE", "CHANGED"))
        self.assertIn("the QEMU binary changed during the run", r["reason"])


class TestToolProvenance(QemuRunTestCase):
    """T-01b scope 4 (ruling R28 Q4): the other tools must not be the invoking user's files or shell functions."""

    def assert_refused(self, rc, out, needle):
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, RUNS_DIR)))
        self.assertEqual(self.s.executions(), [])

    def test_user_owned_tool_on_path_is_refused(self):
        for tool in ("timeout", "sha256sum", "python3", "grep"):
            with self.subTest(tool=tool):
                self.s.install_tool(tool, "#!/bin/sh\nexit 0\n")
                rc, out, _ = self.s.run("clean")
                self.assert_refused(rc, out, "tool %s (%s) is owned by the invoking user"
                                    % (tool, os.path.join(self.s.bin, tool)))
                os.remove(os.path.join(self.s.bin, tool))

    def test_tool_shadowed_by_a_shell_function_is_refused(self):
        rc, out, _ = self.s.run("clean", extra_env={"BASH_FUNC_sha256sum%%": "() {  echo 0; }"})
        self.assert_refused(rc, out, "tool sha256sum is not a plain command on PATH (type: function)")

    def test_tools_in_the_users_home_are_named_with_a_tilde(self):
        os.makedirs(os.path.join(self.s.home, "bin"))
        with open(os.path.join(self.s.home, "bin", "timeout"), "w") as f:
            f.write("#!/bin/sh\nexit 0\n")
        os.chmod(os.path.join(self.s.home, "bin", "timeout"), 0o755)
        rc, out, _ = self.s.run("clean", extra_env={"PATH": os.path.join(self.s.home, "bin") + os.pathsep
                                                    + self.s.bin + os.pathsep + os.environ["PATH"]})
        self.assert_refused(rc, out, "tool timeout (~/bin/timeout) is owned by the invoking user")

    def test_script_runs_under_bin_bash(self):
        with open(os.path.join(REPO, "host", "qemu-run.sh"), encoding="utf-8") as f:
            self.assertEqual(f.readline(), "#!/bin/bash\n")


class TestBootTheCopies(QemuRunTestCase):
    """T-01b scope 5 (finding E-04): QEMU boots copies of exactly the checked files; any change is INCONCLUSIVE."""

    def manifest_hashes(self):
        out = {}
        for line in open(os.path.join(self.s.repo, "build", "deploy-manifest.txt"), encoding="utf-8"):
            parts = line.split()
            if len(parts) == 2 and parts[1].startswith("output/"):
                out[parts[1]] = parts[0]
        return out

    def test_codex_e04_image_changed_before_launch_is_inconclusive(self):
        img = os.path.join(self.s.repo, "build", "image", "output", "ifs.bin")
        self.s.install_tool("qcc", "#!/bin/sh\nprintf x >> \"$CRASHLAB_MUTATE\"\necho fake-qcc-mutated-image\n")
        rc, out, ev = self.s.run("clean", extra_env={"CRASHLAB_MUTATE": img})
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["image_check_before"], r["image_check_after"], r["stopped_by"]),
                         ("INCONCLUSIVE", "MISMATCH", "skipped", "not-started"))
        self.assertIn("image copy differs from the manifest before launch; QEMU not started", r["reason"])
        self.assertEqual(self.s.executions(), ["--version"])      # never booted
        self.assertIn("before launch:", open(os.path.join(ev, "image-check.txt")).read())
        self.assert_no_leftovers()

    def test_kernel_changed_during_the_run_is_inconclusive(self):
        rc, out, ev = self.s.run("mutatekernel")
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["image_check_before"], r["image_check_after"]),
                         ("INCONCLUSIVE", "OK", "CHANGED"))
        self.assertIn("image copy changed during the run", r["reason"])
        # the original image was never touched: only the copy QEMU was given changed
        self.assertEqual(sha256(open(os.path.join(self.s.repo, "build", "image", "output", "ifs.bin"), "rb").read()),
                         self.manifest_hashes()["output/ifs.bin"])

    def test_qemu_is_given_only_checked_copies(self):
        seen = os.path.join(self.s.root, "seen")
        rc, out, ev = self.s.run("clean", extra_env={"FAKE_SEEN_LOG": seen})
        self.assertEqual(rc, 0, out)
        run_id = os.path.basename(ev)
        got = {l.split()[0]: l.split()[1:] for l in open(seen).read().splitlines()}
        want = self.manifest_hashes()
        self.assertEqual(got["kernel"], ["build/run/%s/image/output/ifs.bin" % run_id, want["output/ifs.bin"]])
        self.assertEqual(got["drive"], ["build/run/%s/image/output/disk-qemu.vmdk" % run_id,
                                        want["output/disk-qemu.vmdk"]])
        r = self.result(ev)
        self.assertEqual((r["image_check_before"], r["image_check_after"]), ("OK", "OK"))
        check = open(os.path.join(ev, "image-check.txt"), encoding="utf-8").read()
        for section in ("before launch:", "after the run:"):
            self.assertIn(section, check)
        for f, h in want.items():
            self.assertEqual(check.count("%s  %s" % (h, f)), 2, check)
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, "build", "run", run_id, "image")))   # deleted

    def test_copied_descriptor_naming_other_files_is_inconclusive(self):
        out_dir = os.path.join(self.s.repo, "build", "image", "output")
        with open(os.path.join(out_dir, "disk-other"), "wb") as f:
            f.write(b"\0" * 16 * 512)
        # after the early check, a fake qcc points the descriptor at another data file
        self.s.install_tool("qcc", "#!/bin/sh\nsed -i 's/\"disk-qemu\"/\"disk-other\"/' \"$CRASHLAB_DESC\"\necho q\n")
        rc, out, ev = self.s.run("clean", extra_env={"CRASHLAB_DESC": os.path.join(out_dir, "disk-qemu.vmdk")})
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["image_check_before"]), ("INCONCLUSIVE", "MISMATCH"))
        self.assertIn("the copied disk descriptor names other files", r["reason"])
        self.assertEqual(self.s.executions(), ["--version"])


class TestKernelTraces(QemuRunTestCase):
    """T-05 (rulings R66, R70): a lab run's kernel traces are extracted from the console, checked against lab_test's
    own hash, and copied into the evidence folder with their report; any trace problem makes the run INCONCLUSIVE."""

    KEV = bytes(range(256)) * 7 + b"fake kernel trace"
    SDP = "7" * 64

    def traced_run(self, kev_sha=None, state="ok", dump=True, end=True, rows="C7"):
        self.s.write_manifest(profile="lab", extra_lines=["ktrace_rows=%s" % rows,
                                                          "sdp_tracelogger_sha256=" + self.SDP])
        sha = kev_sha or sha256(self.KEV)
        text = ("=== CRASHLAB BEGIN lab_test\r\nKTRACE-ROWS %s\r\n"
                "KTRACE row=C7 state=%s tracelogger_exit=0 kev_bytes=%d kev_sha256=%s tracelogger_sha256=%s "
                "logger_lines=0 start_ms=300 stop_ms=40 start_errno=0 stop_errno=0\r\n"
                "=== CRASHLAB END lab_test rc=0\r\n" % (rows, state, len(self.KEV), sha, self.SDP))
        if dump:
            text += "=== CRASHLAB KDUMP BEGIN C7 %d\r\n" % len(self.KEV)
            text += "".join(" " + " ".join("%02x" % b for b in self.KEV[i:i + 16]) + "\r\n"
                            for i in range(0, len(self.KEV), 16))
            text += "=== CRASHLAB KDUMP END C7\r\n" if end else ""
        extra = os.path.join(self.s.root, "extra.txt")
        with open(extra, "w", newline="", encoding="latin-1") as f:
            f.write(text)
        return self.s.run("clean", suite="lab", extra_env={"FAKE_SERIAL_EXTRA": extra})

    def read(self, ev, name):
        with open(os.path.join(ev, name), encoding="latin-1") as f:
            return f.read()

    def test_a_good_trace_is_extracted_reported_and_condensed(self):
        rc, out, ev = self.traced_run()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.result(ev)["status"], "COMPLETE")
        with open(os.path.join(ev, "ktrace", "C7.kev"), "rb") as f:
            self.assertEqual(f.read(), self.KEV)
        self.assertEqual(os.listdir(os.path.join(ev, "ktrace")), ["C7.kev"])
        rep = self.read(ev, "ktrace.txt")
        self.assertIn("ktrace_rows=C7\nrow=C7 state=ok ", rep)
        self.assertIn(" dump_bytes=%d dump_sha256=%s match=yes " % (len(self.KEV), sha256(self.KEV)), rep)
        self.assertIn(" tracelogger_match=yes logger_lines=0 usable=yes\n", rep)
        self.assertTrue(rep.endswith("overall=OK\n"))
        log = self.read(ev, "serial.log")
        self.assertIn("ktrace C7: %d B, sha256 %s, dump: ok" % (len(self.KEV), sha256(self.KEV)), log)
        self.assertNotIn("KDUMP", log)
        self.assertFalse(any(HEX_LINE.match(l) for l in log.splitlines()))
        self.assertIn("ktrace C7: ok\n", self.read(ev, "dumps.txt"))
        raw = open(os.path.join(self.s.repo, "build", "run", os.path.basename(ev), "serial.log"), "rb").read()
        self.assertIn(b"CRASHLAB KDUMP BEGIN C7", raw)            # the raw log keeps the dump; its hash is recorded
        self.assertEqual(self.read(ev, "serial-raw.sha256").split()[0], sha256(raw))
        self.assert_no_leftovers()

    def test_the_dump_must_be_the_file_the_guest_hashed(self):
        rc, out, ev = self.traced_run(kev_sha="0" * 64)
        self.assertEqual(rc, 2, out)
        r = self.result(ev)
        self.assertEqual((r["status"], r["dump_check_rc"]), ("INCONCLUSIVE", "3"))
        self.assertIn("dump check failed", r["reason"])
        rep = self.read(ev, "ktrace.txt")
        self.assertIn(" match=no ", rep)
        self.assertIn("is not the file lab_test hashed", rep)
        self.assertTrue(rep.endswith("overall=PROBLEM\n"))
        self.assertFalse(os.path.exists(os.path.join(ev, "ktrace")))

    def test_a_truncated_trace_dump_is_inconclusive(self):
        rc, out, ev = self.traced_run(end=False)
        self.assertEqual(rc, 2, out)
        self.assertEqual(self.result(ev)["status"], "INCONCLUSIVE")
        self.assertIn("problem: ktrace C7: no END line (truncated)", self.read(ev, "dumps.txt"))
        self.assertIn("dump: bad", self.read(ev, "serial.log"))
        self.assertFalse(os.path.exists(os.path.join(ev, "ktrace")))

    def test_a_capture_that_is_not_ok_leaves_the_run_complete_without_a_trace(self):
        rc, out, ev = self.traced_run(state="stop_timeout", dump=False)
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.result(ev)["status"], "COMPLETE")
        rep = self.read(ev, "ktrace.txt")
        self.assertIn("row=C7 state=stop_timeout ", rep)
        self.assertIn(" match=no ", rep)
        self.assertTrue(rep.endswith(" usable=no\noverall=OK\n"), rep)
        self.assertFalse(os.path.exists(os.path.join(ev, "ktrace")))

    def test_a_row_the_guest_did_not_report_is_inconclusive(self):
        rc, out, ev = self.traced_run(rows="C6 C7")
        self.assertEqual(rc, 2, out)
        self.assertIn("problem: ktrace C6: 0 KTRACE lines in the lab_test section", self.read(ev, "ktrace.txt"))

    def test_a_run_whose_manifest_names_no_row_gets_no_trace_files(self):
        rc, out, ev = self.s.run("clean")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(os.path.join(ev, "ktrace.txt")))
        self.assertFalse(os.path.exists(os.path.join(ev, "ktrace")))

    def test_no_home_path_in_the_trace_report(self):
        rc, out, ev = self.traced_run()
        self.assertEqual(rc, 0, out)
        self.assertNotIn(self.s.home, self.read(ev, "ktrace.txt"))


class TestCardLocks(unittest.TestCase):
    """T-01b scope 4: the real repo's host-tools lock is well formed (its values are checked in redgreen.md, not here,
    so a QEMU update can't fail host-test on a second clone)."""

    def test_host_tools_lock_format(self):
        with open(os.path.join(REPO, LOCK), encoding="utf-8") as f:
            data = [l for l in f.read().splitlines() if l and not l.startswith("#")]
        # T-01c (R268, the stated reason for the changed expectation): the lock also pins git, one line after QEMU's
        self.assertEqual(len(data), 2, data)
        self.assertRegex(data[0], r"^qemu-system-x86_64 sha256=[0-9a-f]{64} version=QEMU emulator version \S.*$")
        self.assertRegex(data[1], r"^git path=/\S+ sha256=[0-9a-f]{64} version=git version \S.*$")


class TestCardAccelerator(unittest.TestCase):
    """R24: the real repo's lock file and Makefile both say tcg, so no run of this card can use KVM."""

    def test_lock_file_says_tcg(self):
        with open(os.path.join(REPO, "locks", "accel"), encoding="utf-8") as f:
            self.assertEqual(f.read().strip(), "tcg")

    def test_card_file_names_one_card_with_a_folder(self):
        with open(os.path.join(REPO, "locks", "card"), encoding="utf-8") as f:
            text = f.read()
        self.assertRegex(text, r"^T-[0-9]{2}[a-z]?\n$")
        self.assertTrue(os.path.isdir(os.path.join(REPO, "docs", "evidence", text.strip())))

    def test_old_lock_paths_are_gone(self):
        for rel in ("docs/evidence/T-01/accel", "docs/evidence/T-01/host-tools.lock"):
            self.assertFalse(os.path.exists(os.path.join(REPO, rel)), rel)

    def test_makefile_pins_tcg(self):
        with open(os.path.join(REPO, "Makefile"), encoding="utf-8") as f:
            pins = [l.strip() for l in f if l.startswith("override ACCEL")]
        self.assertEqual(pins, ["override ACCEL := tcg"])


if __name__ == "__main__":
    unittest.main()

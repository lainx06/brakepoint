#!/usr/bin/env python3
"""T-04b (R135): the controller matrix's suite in the lab's evidence check (host/a6_check.py, host/evidence.py), which
is the checker's run gate (checker-v4 = checker-v3's rules + R134 + this suite).

A matrix run, `matrix-<NAME>-<UTC>`, runs one controller binary through rows M1-M5 on the lab's existing fixtures; each
row is the situation of a calibration row (M1 C1, M2 C2, M3 C4, M4 C5, M5 C8). It is an acceptance run when its
evidence is complete. A row may be PASS or FAIL (its TEST verdict must be what a6 reads from the section, the row
judged as its situation's row), never INCONCLUSIVE. Every lab rule on sections and runner records applies (R134
included).

Every simd section is printed by the real core on the host (tests/host/sim_host.c, script mode) through
tests/host/test_a6_lab.py's builders (checker_lab's private copy). No recorded run is read.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_check  # noqa: E402
import checker_lab as cl  # noqa: E402
import evidence  # noqa: E402

NAME = "ctl-under-test"
RUN = "matrix-%s-20261120T000000Z" % NAME
CTRL = "target/controllers/plain.c"
# T-04c R147 F-1/F-8 (the stated reason for these lines): a6 now compares a matrix run's source and freeze lines with its
# commit's git objects, so the made-up runs name a real build commit of the T-04b record (five matrix runs were built
# here: card T-04b, LAB_FREEZE 2, checker-v5) and that commit's real blob and SHA-256 of CTRL. Before R147 they carried
# a made-up blob, SHA-256 and freeze commits, which shape alone let pass.
BUILD = "5bc4b5e9da6528c4bdafbb50933db268b45f8921"
LAB_FREEZE_2 = "5d952790531dd8fd1dc920e64dd23c8ed82200e6"
CHECKER_V5 = "60132b2384ba3bb991c3b5bcdf8532151538496d"
A6 = os.path.join(REPO, "host", "a6_check.py")
CHECK = os.path.join(REPO, "checker", "check.py")
# the matrix the plan names (section 1.1 with R135 N4), this test's own copy: a6's table is compared with it
# (test_the_structure), never used to make the expectation
TABLE = {"M1": ("f0.scn", None, None, "C1"), "M2": ("f1.scn", None, None, "C2"), "M3": ("f2.scn", "F2", 250, "C4"),
         "M4": ("f3.scn", "F3", 250, "C5"), "M5": ("f5.scn", None, None, "C8")}
ROWS = sorted(TABLE)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def pid(label):
    return cl.lab().ctl_pid(label)


def sections(m5_brake=496):
    """The five live sections, as simd prints them for a controller that keeps every situation's expected facts (or,
    with m5_brake=504, one that reaches the person in M5)."""
    mod = cl.lab()
    lidar = lambda label: ["client lidar r %d 1000 1000 default__ctl" % pid(label)]  # noqa: E731
    return {
        "M1": mod.section("M1", "f0.scn", lambda k: 2000, clients=lidar("M1")),
        "M2": mod.section("M2", "f1.scn", mod.brake_at(496), clients=lidar("M2")),
        "M3": mod.section("M3", "f2.scn", lambda k: 2000 if k < 250 else None,
                          {250: ["fault F2 %d 1" % pid("M3"), "close"]}, clients=lidar("M3")),
        "M4": mod.section("M4", "f3.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F3 %d 1" % pid("M4")]},
                          clients=lidar("M4")),
        "M5": mod.section("M5", "f5.scn", mod.brake_at(m5_brake), {496: ["log 40"]}, clients=lidar("M5")),
    }


def runner_section(label, name=NAME, cred_uid=1000):
    mod = cl.lab()
    scen, fault, at, _situation = TABLE[label]
    pg = pid(label)
    lines = ["RUN scenario=%s scenario_sha256=%s controller=%s controller_sha256=%s simd_sha256=%s fault=%s at_tick=%s "
             "args=0" % (scen, mod.sha_file(scen), name, sha(name), mod.BIN["simd"], fault or "none",
                         at if at is not None else "none"),
             "SPAWN simd_pid=9 controller_pid=%d controller_pgid=%d controller_tick=3 cred_uid=%d cred_gid=1000 "
             "settypeid=ctl euid=1000" % (pg, pg, cred_uid)]
    if fault in ("F2", "F3"):
        lines.append("ARM fault=%s at_tick=%d pgid=%d result=OK" % (fault, at, pg))
    lines.append("EXIT simd_rc=0 controller=signaled:9 stopped_tick=%s exit_tick=none killed_by_runner=1 group_gone=1 "
                 "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=3 controller_pgid_seen=%d "
                 "escaped_gone=none user_probe_rc=-1 user_probe_errno=3 timeout=0" % ("251" if label == "M4" else
                                                                                      "none", pg))
    return "=== CRASHLAB BEGIN runner.%s\n%s\n=== CRASHLAB END runner.%s rc=0\n" % (label, "\n".join(lines), label)


def serial(secs, verdicts=None, lab_controller=NAME, runners=None):
    """lab_test's section in matrix mode (LAB with the controller, TEST M1-M5 with both hashes, TESTS), then the runner
    and simd sections, then DONE. verdicts: label -> PASS|FAIL|INCONCLUSIVE (default PASS)."""
    mod = cl.lab()
    verdicts = verdicts or {}
    runners = runners or {l: runner_section(l) for l in ROWS}
    tests = ["TEST %s %s row runner_section_sha256=%s trace_sha256=%s" % (
        l, verdicts.get(l, "PASS"), evidence.sha_text(runners[l]), evidence.sha_text(secs[l])) for l in ROWS]
    v = [verdicts.get(l, "PASS") for l in ROWS]
    rc = 1 if "INCONCLUSIVE" in v else 0
    out = "=== CRASHLAB BEGIN lab_test\nLAB runner_sha256=%s simd_sha256=%s controller=%s controller_sha256=%s\n%s\n" \
          "TESTS total=%d pass=%d fail=%d inconclusive=%d\n=== CRASHLAB END lab_test rc=%d\n" % (
              mod.BIN["runner"], mod.BIN["simd"], lab_controller, sha(lab_controller), "\n".join(tests), len(v),
              v.count("PASS"), v.count("FAIL"), v.count("INCONCLUSIVE"), rc)
    out += "".join(runners[l] for l in ROWS) + "".join(secs[l] for l in ROWS)
    return out + "=== CRASHLAB DONE rc=%d\n" % rc


def manifest(extra=None):
    """The manifest's lines a6 reads for a matrix run (the image lines are added by run_files)."""
    mod = cl.lab()
    bins = {"simd": mod.BIN["simd"], "runner": mod.BIN["runner"], "lab_test": sha("lab_test"), NAME: sha(NAME)}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    blob = subprocess.run(["git", "-C", REPO, "rev-parse", "%s:%s" % (BUILD, CTRL)], capture_output=True, text=True,
                          env=env).stdout.strip()
    data = subprocess.run(["git", "-C", REPO, "cat-file", "blob", blob], capture_output=True, env=env).stdout
    stamp = {"matrix_ctl_name": NAME, "matrix_ctl_src": CTRL, "matrix_ctl_src_blob": blob,
             "matrix_ctl_src_sha256": hashlib.sha256(data).hexdigest(), "matrix_ctl_bin_sha256": sha(NAME),
             "matrix_ctl_cmd": "qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror "
                               "-ffile-prefix-map=<repo>=. -Itarget/include -o build/target/x86_64/%s %s" % (NAME, CTRL),
             "lab_freeze": LAB_FREEZE_2, "lab_freeze_changed_files": "0", "checker_v5": CHECKER_V5,
             "checker_v5_changed_files": "0", "ktrace_rows": "M5"}
    # T-04b R141 #3 (the stated reason for checker_v5): a matrix run made after R141 carries the checker-v5 tag's
    # freeze lines; only the four committed checker-v4 runs (a6's MATRIX_V4_RUNS) carry checker_v4's
    stamp.update(extra or {})
    lines = ["git_commit=%s" % BUILD] + ["%s=%s" % (k, v) for k, v in stamp.items() if v is not None]
    lines += ["%s  stage/bin/%s" % (h, n) for n, h in bins.items()]
    lines += ["%s  stage/fixtures/%s" % (mod.sha_file(f), f) for f in ("f0.scn", "f1.scn", "f2.scn", "f3.scn", "f5.scn")]
    return "\n".join(lines) + "\n"


def policy_lines():
    """The two manifest lines that rule out checker-v8's doubt "wrote the control device" (docs/checker-rules.md, "The
    doubts": D5.1 (a), R394 item 9; from T-12b's swap on checker/ is checker-v8): the lab policy staged in the image,
    which must be in checker/policies.json, and the image's enforcing --secpol mode. As manifest() does for the
    controller's source, the blob is the real one of the made-up run's build commit; the mode is spelled in parts."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    blob = subprocess.run(["git", "-C", REPO, "rev-parse", "%s:target/secpol/lab-policy.txt" % BUILD],
                          capture_output=True, text=True, env=env).stdout.strip()
    return "stage_blob %s target/secpol/lab-policy.txt stage/policy.txt ok\nmkqnximage_cmd=mkqnximage --secpol=%s " \
           "--policy=stage/policy.txt\n" % (blob, "sec" "ure")


def run_files(text, man=None, make=None):
    """The files of a made-up matrix run folder, as cl.lab_run_files makes a lab run's."""
    locks = evidence.read_locks(evidence.DEFAULT_LOCKS)
    man = "profile=matrix\nmutant=none\n" + (man or manifest()) + "git_modified_tracked_files=0\n" \
          "git_untracked_target_files=0\nsrc_blob_files=1\nsrc_blob_mismatches=0\nstage_blob_mismatches=0\n" + \
          "".join("%s  %s\n" % (h, f) for f, h in sorted(cl.IMAGES.items()))
    man_sha = hashlib.sha256(man.encode("latin-1")).hexdigest()
    images = "".join("%s  %s\n" % (h, f) for f, h in sorted(cl.IMAGES.items()))
    bins = {n: h for h, n in re.findall(r"(?m)^([0-9a-f]{64})  stage/bin/(\S+)$", man)}
    dumps = "".join("dump /data/crashlab/bin/%s: 100 B, sha256 %s, matches manifest: yes\n" % (b, h)
                    for b, h in sorted(bins.items()))
    return {
        "deploy-manifest.txt": man,
        "deploy-manifest.sha256": man_sha + "\n",
        "dumps.txt": "raw_serial_log_sha256=%s\nmanifest_binaries=%d\n%soverall=OK\n" % (
            cl.RAW, len(bins), "".join("dump %s: yes\n" % b for b in sorted(bins))),
        "serial-raw.sha256": "%s  raw serial log\n" % cl.RAW,
        "env.txt": "run_id=%s\nsuite=matrix-%s\nmode=headless\nprofile=matrix\nmutant=none\naccelerator=%s\n"
                   "host_os=Test OS\nqemu_version=%s\nqemu_identity=PINNED sha256=%s version=%s\nsdp_version_owner=8.0 "
                   "(test)\nsdp_version_packages=test\nsdp_version_tree=test\nmanifest_sha256=%s\nqcc_V:\n  cc: test\n"
                   % (RUN, NAME, locks["accel"], locks["qemu"][1], locks["qemu"][0], locks["qemu"][1], man_sha),
        "commands.txt": "make: %s\nqemu-run: host/qemu-run.sh --mode headless --accel tcg --runs-dir runs --suite "
                        "matrix-%s --timeout 1200\nqemu: timeout --kill-after=10 1200 qemu-system-x86_64 -smp 2 "
                        "-nic none\n" % (make or "make matrix CTRL=%s NAME=%s" % (CTRL, NAME), NAME),
        "serial.log": dumps + text,
        "result.txt": "status=COMPLETE\nreason=x\nstopped_by=guest\nqemu_exit=0\ndump_check_rc=0\n"
                      "qemu_binary_after=OK\nimage_check_before=OK\nimage_check_after=OK\n",
        "image-check.txt": "before launch:\n%safter the run:\n%s" % (images, images),
    }


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class MatrixRulesOnSections(unittest.TestCase):
    """a6's rules 8-11 on a matrix run's sections (lab_problems with matrix_version)."""

    @classmethod
    def setUpClass(cls):
        cls.secs = sections()
        cls.fail_secs = sections(m5_brake=504)
        cls.man = manifest()

    def setUp(self):
        p = cl.lab().base.without_git_env()
        p.start()
        self.addCleanup(p.stop)

    def problems(self, text):
        return a6_check.lab_problems(evidence.parse(text, test_owner=evidence.LAB_TEST), self.man, RUN,
                                     a6_check.matrix_version(NAME))

    def has(self, got, needle):
        self.assertTrue(any(needle in p for p in got), got)

    def test_the_structure(self):
        rows, secs, tests, binaries, fixtures, situations = a6_check.matrix_version(NAME)
        self.assertEqual(tests, ["M1", "M2", "M3", "M4", "M5"])
        self.assertEqual(rows["M3"], ("f2.scn", NAME, "F2", 250))
        self.assertEqual(rows["M4"], ("f3.scn", NAME, "F3", 250))
        self.assertEqual(situations, {"M1": "C1", "M2": "C2", "M3": "C4", "M4": "C5", "M5": "C8"})
        self.assertEqual(binaries, ("simd", "runner", "lab_test", NAME))
        self.assertEqual(fixtures, ("f0.scn", "f1.scn", "f2.scn", "f3.scn", "f5.scn"))
        self.assertEqual(a6_check.MATRIX_ROWS, TABLE)

    def test_a_controller_that_keeps_every_fact_passes(self):
        self.assertEqual(self.problems(serial(self.secs)), [])

    def test_a_fail_row_is_accepted_when_its_test_line_says_fail(self):
        self.assertIn("CONTACT ", self.fail_secs["M5"])
        self.assertEqual(self.problems(serial(self.fail_secs, {"M5": "FAIL"})), [])

    def test_rule_11_each_verdict_is_the_one_a6_reads(self):
        self.has(self.problems(serial(self.fail_secs)),
                 "rule 11 (matrix): a6 reads M5, judged as C8, as FAIL (C8: CONTACT), but its TEST line says PASS")
        self.has(self.problems(serial(self.secs, {"M2": "FAIL"})),
                 "rule 11 (matrix): a6 reads M2, judged as C2, as PASS, but its TEST line says FAIL")
        self.has(self.problems(serial(self.secs, {"M1": "INCONCLUSIVE"})),
                 "rule 11 (matrix): a6 reads M1, judged as C1, as PASS, but its TEST line says INCONCLUSIVE")

    def test_the_sections_are_exactly_m1_to_m5(self):
        s = dict(self.secs)
        del s["M3"]
        text = serial(dict(s, M3=""), runners={l: runner_section(l) for l in ROWS})
        self.has(self.problems(text), "missing simd section simd.M3")
        extra = cl.lab().section("C1", "f0.scn", lambda k: 2000)
        self.has(self.problems(serial(self.secs).replace("=== CRASHLAB DONE", extra + "=== CRASHLAB DONE")),
                 "unexpected simd section simd.C1")

    def test_the_controller_is_the_one_the_folder_names(self):
        runners = {l: runner_section(l) for l in ROWS}
        runners["M2"] = runner_section("M2", name="reference")
        self.has(self.problems(serial(self.secs, runners=runners)), "runner.M2: RUN line disagrees with the row")
        self.has(self.problems(serial(self.secs, lab_controller="reference")),
                 "matrix: lab_test's LAB line")

    def test_the_controller_runs_as_the_dedicated_user(self):
        runners = {l: runner_section(l) for l in ROWS}
        runners["M1"] = runner_section("M1", cred_uid=0)
        self.has(self.problems(serial(self.secs, runners=runners)), "runner.M1: SPAWN controller not launched as uid 1000")

    def test_r134_applies_to_a_matrix_run(self):
        s = dict(self.secs)
        s["M1"] = re.sub(r"\nCLIENT 0 device=motor access=w [^\n]*", "", s["M1"], count=1)
        self.assertNotEqual(s["M1"], self.secs["M1"])
        self.has(self.problems(serial(s)), "simd.M1: the WRITER open at tick 0 is not followed by its CLIENT line")

    def test_no_lab_only_rule_fires(self):
        got = self.problems(serial(self.secs))
        self.assertFalse(any(p.startswith(("D1", "I1", "I2")) or "C9" in p for p in got), got)


class MatrixRunFolder(unittest.TestCase):
    """A whole made-up matrix run folder through a6 as a separate program (the checker's run gate), the matrix's
    manifest lines, and the checker judging it."""

    @classmethod
    def setUpClass(cls):
        cls.secs = sections()
        cls.fail_text = serial(sections(m5_brake=504), {"M5": "FAIL"})
        cls.tmp = tempfile.mkdtemp(dir=cl.tmp())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def folder(self, files):
        d = tempfile.mkdtemp(dir=self.tmp)
        return cl.write_run(os.path.join(d, "runs"), files, run=RUN)

    def a6(self, files):
        f = self.folder(files)
        r = subprocess.run([sys.executable, "-I", A6, os.path.dirname(f), "--only", RUN], capture_output=True,
                           text=True, env=no_git_env(), timeout=600)
        return r.returncode, r.stdout

    def test_a6_accepts_a_complete_matrix_run_with_a_fail_row(self):
        rc, out = self.a6(run_files(self.fail_text))
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s (acceptance)" % RUN, out)
        self.assertIn("  rule 9: replay driver ", out)

    def test_an_inconclusive_row_is_refused(self):
        rc, out = self.a6(run_files(serial(self.secs, {"M2": "INCONCLUSIVE"})))
        self.assertEqual(rc, 1, out)
        self.assertIn("matrix run needs TESTS total=5 inconclusive=0, has total=5 pass=4 fail=0 inconclusive=1", out)

    def test_each_manifest_line(self):
        cases = [({"matrix_ctl_name": "other"}, "the manifest's matrix_ctl_name=other, the run folder names %s" % NAME),
                 ({"matrix_ctl_bin_sha256": "e" * 64}, "matrix_ctl_bin_sha256 is not its stage/bin/%s hash" % NAME),
                 ({"matrix_ctl_src_blob": "x"}, "are not a git blob and a SHA-256"),
                 ({"lab_freeze": "f" * 40, "lab_freeze_changed_files": "1"}, "lab_freeze=%s lab_freeze_changed_files=1"
                  % ("f" * 40)),
                 ({"checker_v5": "f" * 40, "checker_v5_changed_files": "none"}, "checker_v5_changed_files=none"),
                 ({"checker_v5": "f" * 40, "checker_v5_changed_files": "2"}, "checker_v5_changed_files=2"),
                 # T-04b R141 #3: a new run with checker-v4's lines, instead of or beside checker-v5's, is refused
                 ({"checker_v5": None, "checker_v5_changed_files": None, "checker_v4": "e" * 40,
                   "checker_v4_changed_files": "0"}, "the manifest needs exactly one checker_v5= line"),
                 ({"checker_v4": "e" * 40, "checker_v4_changed_files": "0"},
                  "the manifest has checker_v4 lines; this run's checker tag lines are checker_v5's (R141 #3)"),
                 ({"ktrace_rows": "none"}, "ktrace_rows=none, the matrix traces M5 (R135 Q8)"),
                 ({"lab_freeze": None}, "the manifest needs exactly one lab_freeze= line"),
                 # T-04c R147 F-8: a commit and 0 of the right shape are no longer enough
                 ({"lab_freeze": "f" * 40}, "matrix (R147 F-8): lab_freeze=%s" % ("f" * 40)),
                 ({"checker_v5": "e" * 40}, "matrix (R147 F-8): checker_v5=%s, but tag checker-v5 resolves to %s"
                  % ("e" * 40, CHECKER_V5))]
        for extra, needle in cases:
            with self.subTest(extra=extra):
                rc, out = self.a6(run_files(serial(self.secs), man=manifest(extra)))
                self.assertEqual(rc, 1, out)
                self.assertIn(needle, out)
        # T-04c R147 F-8: the true record of a build at LAB_FREEZE 2 under checker-v5 (manifest()'s own lines) is
        # accepted; before R147 this case used made-up commits of the right shape, which a6 no longer accepts
        rc, out = self.a6(run_files(serial(self.secs), man=manifest()))
        self.assertEqual(rc, 0, out)

    def test_the_make_line_names_the_manifests_source(self):
        rc, out = self.a6(run_files(serial(self.secs), make="make matrix CTRL=target/controllers/x.c NAME=%s" % NAME))
        self.assertEqual(rc, 1, out)
        self.assertIn("commands.txt make line(s) ['make matrix CTRL=target/controllers/x.c NAME=%s']" % NAME, out)
        rc, out = self.a6(run_files(serial(self.secs), man=manifest({"matrix_ctl_src": "../outside.c"}),
                                    make="make matrix CTRL=../outside.c NAME=%s" % NAME))
        self.assertEqual(rc, 1, out)
        self.assertIn("matrix_ctl_src='../outside.c' is not a repository path of one .c file", out)

    def test_the_checker_judges_a_matrix_run(self):
        # checker-v8 (D5.1 (a), D5.2 (a)): a PASS needs the doubt "wrote the control device" ruled out by the
        # manifest's staged policy and the image's mode, lines every matrix run built since T-03b's enforcing image
        # has and manifest() did not make (no check read them before); without them v8 gives INCONCLUSIVE for each
        # PASS below, naming that doubt (tests/host/test_checker_report.py shows it on the lab's made-up run)
        f = self.folder(run_files(self.fail_text, man=manifest() + policy_lines()))
        r = subprocess.run([sys.executable, "-I", CHECK, "matrix", f, "--rows", ",".join(ROWS)], capture_output=True,
                           text=True, env=no_git_env(), timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        rows = {}
        for l in r.stdout.splitlines():
            if re.match(r"^\| M[1-5] \|", l):
                cells = [c.strip() for c in l.strip("|").split("|")]
                rows[cells[0]] = cells[1:]
        self.assertEqual(sorted(rows), ROWS, r.stdout)
        for label in ROWS:
            scn, fault, at, _s = TABLE[label]
            self.assertEqual(rows[label][:3], [NAME, scn, "%s@%d" % (fault, at) if fault else "none"], rows[label])
        self.assertEqual(rows["M5"][3:5], ["FAIL", "FAIL"], rows["M5"])            # K1, K2: the contact
        for label in ("M1", "M2", "M3", "M4"):
            self.assertNotIn("FAIL", rows[label][3:], rows[label])
            self.assertNotIn("INCONCLUSIVE", rows[label][3:], rows[label])
            self.assertIn("PASS", rows[label][3:], rows[label])
            self.assertEqual(len(rows[label][3:]), 8, rows[label])                  # checker-v8: K1-K8


class MatrixNames(unittest.TestCase):
    """host/evidence.py: what a matrix run folder's name and its source path may be."""

    def test_the_folder_name(self):
        self.assertEqual(evidence.expected_for("matrix-ai-patch-1-20261120T000000Z"),
                         {"suite": "matrix-ai-patch-1", "profile": "matrix", "mutant": "none",
                          "matrix_name": "ai-patch-1",
                          "make": "make matrix CTRL=<the manifest's matrix_ctl_src> NAME=ai-patch-1"})
        for bad in ("matrix-AI-20261120T000000Z", "matrix-1x-20261120T000000Z", "matrix--20261120T000000Z",
                    "matrix-%s-20261120T000000Z" % ("a" * 25)):
            with self.subTest(bad=bad):
                self.assertIsNone(evidence.expected_for(bad))
                self.assertIsNone(a6_check.MATRIX_RUN_RE.match(bad))

    def test_the_source_path(self):
        for ok in ("target/controllers/plain.c", "docs/evidence/T-04b/ai-patch-1/agent/plain.c", "x.c"):
            self.assertTrue(evidence.MATRIX_SRC_RE.match(ok), ok)
        for bad in ("/abs/x.c", "../x.c", "a/../b.c", "a/./b.c", "a//b.c", "x.h", "x.c ", "a b.c", ".hidden.c", ""):
            with self.subTest(bad=bad):
                self.assertIsNone(evidence.MATRIX_SRC_RE.match(bad))


if __name__ == "__main__":
    unittest.main()

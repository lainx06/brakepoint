"""S-03: tools/loop/suite-par.py on scratch trees (s03kit.Tree): the card's A2 reds, A5's refusals, the result lines,
the serial list, --only, --failfast and the two pins. Each failure message starts with its tag. Nothing planted here
is ever in tests/host. Not lab code; run by `make host-test` through docs/evidence/*/tools.
"""
import os
import shutil
import signal
import subprocess
import time
import unittest

from s03kit import HEAD, ROOT, Tree, gone, last_line, wait_until

SHA = "a" * 64


def stamp(seconds_ago):
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(time.time() - seconds_ago))


class Base(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.t = Tree()
        self.addCleanup(self.t.close)

    def lines(self, out):
        return out.split("\n")

    def must_pass(self, tag, rc, out, total):
        self.assertEqual(rc, 0, "%s: exit %s\n%s" % (tag, rc, out))
        self.assertEqual(last_line(out), total, "%s: last line\n%s" % (tag, out))

    def must_refuse(self, tag, rc, out, text):
        self.assertEqual(rc, 2, "%s: exit %s\n%s" % (tag, rc, out))
        self.assertIn("suite-par: REFUSED, ", out, "%s: no refusal line\n%s" % (tag, out))
        self.assertIn(text, out, "%s: the reason is not named\n%s" % (tag, out))
        self.assertTrue(last_line(out).endswith("; nothing was run"), "%s: last line\n%s" % (tag, out))
        self.assertFalse(self.t.ran("a"), "%s: a module ran" % tag)
        self.assertFalse([x for x in self.lines(out) if x.startswith(("host-test", "only"))],
                         "%s: a result line was printed\n%s" % (tag, out))


class A2Reds(Base):
    def red(self, tag, kind, *args, serial_rc=1):
        self.t.ok("a")
        path = self.t.plant(kind)
        rc, out = self.t.run(*args)
        self.assertEqual(rc, 1, "%s: exit %s\n%s" % (tag, rc, out))
        self.assertTrue(last_line(out).startswith("host-test: FAIL ("), "%s: last line\n%s" % (tag, out))
        self.assertIn("suite-par: FAIL %s" % path, self.lines(out), "%s: the module is not named\n%s" % (tag, out))
        folder = [x for x in self.lines(out) if x.startswith("host-test (tests/host): ")]
        self.assertEqual(len(folder), 1, "%s: folder lines\n%s" % (tag, out))
        self.assertTrue(folder[0].startswith("host-test (tests/host): FAIL (") and os.path.basename(path) in folder[0],
                        "%s: the folder line\n%s" % (tag, out))
        self.assertFalse([x for x in self.lines(out) if ": PASS" in x and x.startswith("host-test")],
                         "%s: a PASS line beside the FAIL\n%s" % (tag, out))
        self.assertTrue(self.t.ran("a"), "%s: the other module did not run" % tag)
        if serial_rc is not None:
            s_rc, s_out = self.t.run_py()
            self.assertEqual(s_rc, serial_rc, "%s: run.py's exit on the same tree is %s\n%s" % (tag, s_rc, s_out))
        return out

    def test_a2_failing_test(self):
        out = self.red("S3-A2-fail", "fail")
        self.assertIn("host-test: FAIL (1 failures, 0 errors; ", last_line(out), "S3-A2-fail: counts\n%s" % out)

    def test_a2_erroring_test(self):
        out = self.red("S3-A2-error", "error")
        self.assertIn("host-test: FAIL (0 failures, 1 errors; ", last_line(out), "S3-A2-error: counts\n%s" % out)

    def test_a2_module_that_fails_to_import(self):
        out = self.red("S3-A2-import", "import")
        self.assertIn("No module named 's03_no_such_module'", out, "S3-A2-import: the cause is not shown\n%s" % out)

    def test_a2_module_that_hangs_past_its_timeout(self):
        t0 = time.monotonic()
        out = self.red("S3-A2-hang", "hang", "--timeout", "3", serial_rc=None)
        self.assertLess(time.monotonic() - t0, 60, "S3-A2-hang: the run took too long")
        self.assertIn("TIMEOUT: still running after 3 s, killed", out, "S3-A2-hang: no timeout reason\n%s" % out)
        pids = [int(x) for x in self.t.read("home/hang.pids").split()]
        self.assertEqual(len(pids), 2, "S3-A2-hang: the planted module's pids")
        for pid in pids:
            self.assertTrue(wait_until(lambda: gone(pid), 10), "S3-A2-hang: process %d of the module is left" % pid)

    def test_a2_empty_test_set_in_a_module(self):
        # stricter than run.py, which passes this tree: the folder has the other module's test
        out = self.red("S3-A2-empty", "empty", serial_rc=0)
        self.assertIn("no tests found in tests/host/test_empty.py (an empty test set never passes)", out,
                      "S3-A2-empty: the reason\n%s" % out)

    def test_a2_empty_folder(self):
        self.t.ok("a")
        self.t.write("docs/evidence/E-01/tools/kit.py", "X = 1\n")
        rc, out = self.t.run()
        self.assertEqual(rc, 1, "S3-A2-nofolder: exit %s\n%s" % (rc, out))
        self.assertIn("host-test (docs/evidence/E-01/tools): FAIL (0 failures, 0 errors; no test module in the folder "
                      "(an empty test set never passes))", self.lines(out), "S3-A2-nofolder: folder line\n%s" % out)
        self.assertTrue(last_line(out).startswith("host-test: FAIL ("), "S3-A2-nofolder: last line\n%s" % out)
        s_rc, s_out = self.t.run_py("docs/evidence/E-01/tools")
        self.assertEqual(s_rc, 1, "S3-A2-nofolder: run.py's exit on that folder is %s\n%s" % (s_rc, s_out))

    def test_a2_no_tests_at_all(self):
        rc, out = self.t.run()
        self.assertEqual(rc, 1, "S3-A2-none: exit %s\n%s" % (rc, out))
        self.assertTrue(last_line(out).startswith("host-test: FAIL ("), "S3-A2-none: last line\n%s" % out)

    def test_a2_process_that_ends_early_with_exit_0(self):
        # run.py's own process ends with exit 0 and no result line here; suite-par needs the result record
        out = self.red("S3-A2-exit0", "exit0", serial_rc=0)
        self.assertIn("ended with exit 0 and left no result record", out, "S3-A2-exit0: the reason\n%s" % out)

    def test_a2_class_set_up_that_fails(self):
        self.red("S3-A2-setupclass", "setupclass")

    def test_a2_unexpected_success(self):
        self.red("S3-A2-unexpected", "unexpected")

    def test_a2_exit_status_that_is_not_0_after_a_good_record(self):
        out = self.red("S3-A2-atexit3", "atexit3", serial_rc=3)
        self.assertIn("FAIL: exit 3 (0 failures, 0 errors, 0 unexpected successes)", out, "S3-A2-atexit3: reason\n" + out)

    def test_a2_exit_status_0_after_a_failed_test(self):
        # run.py prints FAIL and its process ends with exit 0 here; suite-par reads the record as well
        out = self.red("S3-A2-atexit0", "atexit0", serial_rc=0)
        self.assertIn("FAIL: exit 0 but its record does not say ok", out, "S3-A2-atexit0: the reason\n%s" % out)

    def test_a2_run_that_stops_before_its_last_test(self):
        # run.py passes this tree with one test fewer; suite-par wants every test the module was given
        out = self.red("S3-A2-stop", "stop", serial_rc=0)
        self.assertIn("FAIL: it ran 1 of its 2 tests", out, "S3-A2-stop: the reason\n%s" % out)

    def test_a2_module_whose_set_up_skips_every_test(self):
        # run.py passes this tree (the other module's test ran); suite-par wants each module to run its tests
        out = self.red("S3-A2-skipall", "skipall", serial_rc=0)
        self.assertIn("ran=0 failures=0 errors=0 skipped=1 ", out, "S3-A2-skipall: the module's counts\n%s" % out)

    def test_a2_tests_in_a_package_below_the_folder(self):
        self.t.ok("a")
        self.t.write("tests/host/sub/__init__.py", "")
        self.t.ok("deep", folder="tests/host/sub")
        rc, out = self.t.run()
        self.assertEqual(rc, 1, "S3-A2-package: exit %s\n%s" % (rc, out))
        self.assertIn("FAIL: 1 tests of its folder belong to no test module file", out, "S3-A2-package: reason\n" + out)
        self.assertIn("suite-par: FAIL tests/host/test_a.py", self.lines(out), "S3-A2-package: module\n%s" % out)
        self.assertEqual(self.t.run_py()[0], 0, "S3-A2-package: run.py does not pass this tree")

    def test_a2_modules_whose_tests_do_not_add_up_to_the_folders(self):
        self.t.write("tests/host/kit2.py", "import os\n\nN = os.environ['HOME'] + '/count2'\n"
                     "n = int(open(N).read()) if os.path.exists(N) else 0\nopen(N, 'w').write(str(n + 1))\n")
        for name, count in (("x", "1 + kit2.n % 2"), ("y", "2 - kit2.n % 2")):
            self.t.write("tests/host/test_%s.py" % name, "import kit2\n" + HEAD + "class D(unittest.TestCase):\n"
                         "    pass\n\n\nfor i in range(%s):\n    setattr(D, 'test_%%d' %% i, lambda self: None)\n" % count)
        rc, out = self.t.run("--jobs", "1")
        self.assertEqual(rc, 1, "S3-A2-sum: exit %s\n%s" % (rc, out))
        self.assertIn("host-test (tests/host): FAIL (0 failures, 0 errors; the modules' tests are 2 of the folder's 3)",
                      self.lines(out), "S3-A2-sum: the folder line\n%s" % out)

    def test_a2_folder_whose_processes_count_differently(self):
        self.t.ok("a")
        self.t.write("tests/host/test_dyn.py", HEAD + "N = HOME + '/count'\nn = int(open(N).read()) if os.path.exists(N)"
                     " else 0\nopen(N, 'w').write(str(n + 1))\n\n\nclass D(unittest.TestCase):\n    pass\n\n\n"
                     "for i in range(n + 1):\n    setattr(D, 'test_%d' % i, lambda self: None)\n")
        rc, out = self.t.run("--jobs", "1")
        self.assertEqual(rc, 1, "S3-A2-count: exit %s\n%s" % (rc, out))
        self.assertIn("its processes do not agree on the folder's number of tests (2, 3)", out,
                      "S3-A2-count: the reason\n%s" % out)


class Results(Base):
    def test_pass_lines_and_totals(self):
        self.t.ok("a", skip=True)
        self.t.ok("b")
        self.t.ok("c", folder="docs/evidence/X-01/tools")
        rc, out = self.t.run()
        self.must_pass("S3-pass", rc, out, "host-test: PASS (4 tests, 1 skipped)")
        for want in ("host-test (tests/host): PASS (3 tests, 1 skipped)",
                     "host-test (docs/evidence/X-01/tools): PASS (1 tests, 0 skipped)"):
            self.assertIn(want, self.lines(out), "S3-pass: no line `%s`\n%s" % (want, out))
        heads = [x for x in self.lines(out) if x.startswith("suite-par: module ")]
        self.assertEqual([x.split()[2] for x in heads], ["tests/host/test_a.py:", "tests/host/test_b.py:",
                                                         "docs/evidence/X-01/tools/test_c.py:"], "S3-pass: modules\n" + out)
        self.assertIn("exit=0 ran=2 failures=0 errors=0 skipped=1 ", heads[0], "S3-pass: counts\n%s" % out)
        self.assertIn("test_one (test_a.Ok.test_one) ... ok", out, "S3-pass: the module's own output\n%s" % out)
        s_rc, s_out = self.t.run_py()
        self.assertEqual((s_rc, last_line(s_out)), (0, "host-test: PASS (3 tests, 1 skipped)"), "S3-pass: run.py\n" + s_out)

    def test_module_that_needs_a_siblings_import(self):
        # the shape of docs/evidence/P-01b/tools (S-03 probe run 1): test_b can only load after test_a's import
        self.t.write("tests/host/lib/helper.py", "X = 1\n")
        self.t.write("tests/host/test_a.py", "import sys\n" + HEAD + "sys.path.insert(0, os.path.join(os.path.dirname("
                     "os.path.abspath(__file__)), 'lib'))\n\n\nclass A(unittest.TestCase):\n    def test_one(self):\n"
                     "        pass\n")
        self.t.write("tests/host/test_b.py", "import helper\n" + HEAD + "class B(unittest.TestCase):\n"
                     "    def test_one(self):\n        self.assertEqual(helper.X, 1)\n")
        rc, out = self.t.run()
        self.must_pass("S3-sibling", rc, out, "host-test: PASS (2 tests, 0 skipped)")
        self.assertEqual(self.t.run_py()[0], 0, "S3-sibling: run.py fails this tree")

    def test_class_imported_into_two_modules_counts_as_run_py_counts_it(self):
        self.t.write("tests/host/kit.py", HEAD + "class Shared(unittest.TestCase):\n    def test_k(self):\n        pass\n")
        self.t.write("tests/host/test_a.py", "from kit import Shared  # noqa: F401\n")
        self.t.write("tests/host/test_b.py", "from kit import Shared  # noqa: F401\n" + HEAD
                     + "class B(unittest.TestCase):\n    def test_own(self):\n        pass\n")
        rc, out = self.t.run()
        self.must_pass("S3-shared", rc, out, "host-test: PASS (3 tests, 0 skipped)")
        ran = [x.split(" ran=")[1].split()[0] for x in self.lines(out) if x.startswith("suite-par: module ")]
        self.assertEqual(ran, ["1", "2"], "S3-shared: tests per module\n%s" % out)
        s_rc, s_out = self.t.run_py()
        self.assertEqual(last_line(s_out), "host-test: PASS (3 tests, 0 skipped)", "S3-shared: run.py\n%s" % s_out)

    def test_contract_layout_step(self):
        self.t.ok("a")
        self.t.write("tests/host/contract_layout.c", "#include <stdio.h>\nint main(void) { puts(\"layout 7\"); return 0; }\n")
        rc, out = self.t.run()
        self.must_pass("S3-layout", rc, out, "host-test: PASS (1 tests, 0 skipped)")
        self.assertIn("layout 7", self.lines(out), "S3-layout: the program's output\n%s" % out)
        self.t.write("tests/host/contract_layout.c", "int main(void) { return planted; }\n")
        os.remove(self.t.p("home/a.ran"))
        rc, out = self.t.run()
        self.assertEqual(rc, 1, "S3-layout-red: exit %s\n%s" % (rc, out))
        self.assertTrue(last_line(out).startswith("host-test: FAIL (") and "contract_layout" in last_line(out),
                        "S3-layout-red: last line\n%s" % out)
        self.assertFalse(self.t.ran("a"), "S3-layout-red: a module ran after the step failed")

    def test_what_a_module_leaves_running_is_killed(self):
        self.t.write("tests/host/test_left.py", "import subprocess\n" + HEAD + "class L(unittest.TestCase):\n"
                     "    def test_one(self):\n        p = subprocess.Popen(['sleep', '600'])\n"
                     "        open(HOME + '/left.pid', 'w').write(str(p.pid))\n")
        rc, out = self.t.run()
        self.must_pass("S3-left", rc, out, "host-test: PASS (1 tests, 0 skipped)")
        pid = int(self.t.read("home/left.pid"))
        self.assertTrue(wait_until(lambda: gone(pid), 10), "S3-left: the module's process %d is left" % pid)

    def test_sigterm_kills_the_modules_and_fails(self):
        self.t.plant("hang")
        p = subprocess.Popen(self.t.cmd(), cwd=self.t.top, env=self.t.env(), stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            self.assertTrue(wait_until(lambda: os.path.exists(self.t.p("home/hang.pids")), 60),
                            "S3-term: the planted module did not start")
            time.sleep(0.2)
            p.send_signal(signal.SIGTERM)
            out = p.communicate(timeout=60)[0]
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
        self.assertEqual(p.returncode, 1, "S3-term: exit %s\n%s" % (p.returncode, out))
        self.assertIn("stopped (signal 15)", last_line(out), "S3-term: last line\n%s" % out)
        for pid in [int(x) for x in self.t.read("home/hang.pids").split()]:
            self.assertTrue(wait_until(lambda: gone(pid), 10), "S3-term: process %d of the module is left" % pid)

    def test_usage(self):
        self.t.ok("a")
        for tag, args in (("S3-use-jobs", ("--jobs", "0")), ("S3-use-timeout", ("--timeout", "0")),
                          ("S3-use-option", ("--no-such",)), ("S3-use-abbrev", ("--fail",)),
                          ("S3-use-one", ("--one", "tests/host"))):
            rc, out = self.t.run(*args)
            self.assertEqual(rc, 2, "%s: exit %s\n%s" % (tag, rc, out))
            self.assertFalse(self.t.ran("a"), "%s: a module ran" % tag)
        r = subprocess.run(self.t.cmd()[:2] + ["../tools/loop/suite-par.py"], cwd=self.t.p("tests"), env=self.t.env(),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(r.returncode, 2, "S3-use-cwd: exit %s\n%s" % (r.returncode, r.stdout))
        self.assertIn("from its repository root", r.stdout, "S3-use-cwd: the message\n%s" % r.stdout)


class SerialList(Base):
    WAIT = HEAD + ("class W(unittest.TestCase):\n    def test_one(self):\n        open(HOME + '/%s.mark', 'w').close()\n"
                   "        end = time.monotonic() + float(open(HOME + '/wait').read())\n"
                   "        while not os.path.exists(HOME + '/%s.mark'):\n"
                   "            self.assertLess(time.monotonic(), end, 'the other module never started')\n"
                   "            time.sleep(0.02)\n        open(HOME + '/%s.end', 'w').write(repr(time.time()))\n")
    SPAN = HEAD + ("class S(unittest.TestCase):\n    def test_one(self):\n        t0 = time.time()\n        time.sleep(0.4)\n"
                   "        open(HOME + '/%s.span', 'w').write('%%r %%r' %% (t0, time.time()))\n")

    def pair(self, wait):
        self.t.write("home/wait", wait)
        self.t.write("tests/host/test_p1.py", self.WAIT % ("p1", "p2", "p1"))
        self.t.write("tests/host/test_p2.py", self.WAIT % ("p2", "p1", "p2"))

    def test_two_jobs_run_two_modules_at_once_and_one_job_does_not(self):
        self.pair("60")
        rc, out = self.t.run("--jobs", "2")
        self.must_pass("S3-jobs2", rc, out, "host-test: PASS (2 tests, 0 skipped)")
        for n in ("p1", "p2"):
            os.remove(self.t.p("home/%s.mark" % n))
        self.t.write("home/wait", "1.5")
        rc, out = self.t.run("--jobs", "1")
        self.assertEqual(rc, 1, "S3-jobs1: exit %s (with one job no module can see the other start)\n%s" % (rc, out))

    def test_listed_modules_run_one_at_a_time_after_the_others(self):
        self.pair("60")
        for n in ("s1", "s2"):
            self.t.write("tests/host/test_%s.py" % n, self.SPAN % n)
        self.t.write("tools/loop/serial-modules.txt", "# two\n\ntests/host/test_s1.py writes a shared path (planted)\n"
                     "tests/host/test_s2.py   reads it\n")
        rc, out = self.t.run("--jobs", "4")
        self.must_pass("S3-serial", rc, out, "host-test: PASS (4 tests, 0 skipped)")
        phase = dict((x.split()[2], x.split(" phase=")[1].split()[0]) for x in self.lines(out)
                     if x.startswith("suite-par: module "))
        self.assertEqual(phase, {"tests/host/test_p1.py:": "parallel", "tests/host/test_p2.py:": "parallel",
                                 "tests/host/test_s1.py:": "serial", "tests/host/test_s2.py:": "serial"},
                         "S3-serial: phases\n%s" % out)
        s1, s2 = ([float(v) for v in self.t.read("home/%s.span" % n).split()] for n in ("s1", "s2"))
        self.assertTrue(s1[1] <= s2[0] or s2[1] <= s1[0], "S3-serial: the two listed modules overlap: %r %r" % (s1, s2))
        ends = max(float(self.t.read("home/%s.end" % n)) for n in ("p1", "p2"))
        self.assertLessEqual(ends, min(s1[0], s2[0]), "S3-serial: a listed module began before the others ended")
        self.assertIn("parallel=2 serial=2", out, "S3-serial: the times line\n%s" % out)

    def test_a_bad_list_is_refused(self):
        self.t.ok("a")
        for tag, text, why in (
                ("S3-list-stale", "tests/host/test_gone.py a reason\n", "which is not a test module of this tree"),
                ("S3-list-bare", "test_a.py a reason\n", "which is not a test module of this tree"),
                ("S3-list-reason", "tests/host/test_a.py\n", "needs `<folder>/<module file> <reason>`"),
                ("S3-list-twice", "tests/host/test_a.py one\ntests/host/test_a.py two\n", "a second time")):
            self.t.write("tools/loop/serial-modules.txt", text)
            rc, out = self.t.run()
            self.must_refuse(tag, rc, out, why)
        os.remove(self.t.p("tools/loop/serial-modules.txt"))
        rc, out = self.t.run()
        self.must_refuse("S3-list-missing", rc, out, "tools/loop/serial-modules.txt cannot be read")


class A5Qemu(Base):
    def setUp(self):
        super().setUp()
        self.t.ok("a")

    def test_a5_stand_in_process_with_qemus_name_is_refused(self):
        os.remove(self.t.p("bin/pgrep"))            # the system's pgrep, the process list as it is
        self.assertTrue(os.path.exists("/usr/bin/pgrep"), "S3-A5-name: this test needs /usr/bin/pgrep")
        shutil.copyfile("/usr/bin/sleep", self.t.p("bin/qemu-system-x86_64"))
        os.chmod(self.t.p("bin/qemu-system-x86_64"), 0o755)
        p = subprocess.Popen([self.t.p("bin/qemu-system-x86_64"), "120"], stdin=subprocess.DEVNULL)
        try:
            with open("/proc/%d/comm" % p.pid) as f:
                self.assertEqual(f.read(), "qemu-system-x86\n", "S3-A5-name: the stand-in's process name")
            rc, out = self.t.run()
        finally:
            p.kill()
            p.wait()
        self.must_refuse("S3-A5-name", rc, out, "pgrep -x qemu-system-x86 finds ")

    def test_a5_pgrep_answers(self):
        self.t.pgrep("echo 4242; echo 4243; exit 0")
        rc, out = self.t.run()
        self.must_refuse("S3-A5-found", rc, out, "pgrep -x qemu-system-x86 finds 2 process(es)")
        self.t.pgrep("exit 3")
        rc, out = self.t.run()
        self.must_refuse("S3-A5-pgrep-error", rc, out, "ended with exit 3: whether a QEMU runs is not known")
        os.remove(self.t.p("bin/pgrep"))
        self.t.path = self.t.p("bin")
        rc, out = self.t.run()
        self.must_refuse("S3-A5-no-pgrep", rc, out, "pgrep could not be run")

    def test_a5_pgrep_is_asked_for_the_15_character_name(self):
        self.t.pgrep('echo "$*" > "$HOME/pgrep.args"; exit 1')
        rc, out = self.t.run()
        self.must_pass("S3-A5-args", rc, out, "host-test: PASS (1 tests, 0 skipped)")
        self.assertEqual(self.t.read("home/pgrep.args"), "-x qemu-system-x86\n", "S3-A5-args: pgrep's arguments")

    def test_a5_active_pid_file(self):
        self.t.write("build/run/active.pid", "12345\n")
        rc, out = self.t.run()
        self.must_refuse("S3-A5-active", rc, out, "build/run/active.pid is there and not empty")
        self.t.write("build/run/active.pid", "")
        rc, out = self.t.run()
        self.must_pass("S3-A5-active-empty", rc, out, "host-test: PASS (1 tests, 0 skipped)")

    def block(self, tag, ago, refused, timeout="# timeout: 600\n", log="run-block: running\n"):
        shutil.rmtree(self.t.p("build/run-block"), ignore_errors=True)
        if os.path.exists(self.t.p("home/a.ran")):
            os.remove(self.t.p("home/a.ran"))
        if timeout is not None:
            self.t.write("build/run-block/%s.sh" % SHA, "#!/bin/bash\n%secho block\n" % timeout)
        self.t.write("build/run-block/%s-%s.log" % (SHA, stamp(ago)), log)
        self.t.write("build/run-block/%s-%s-guard.txt" % (SHA, stamp(ago)), "execguard: PASS x\n")
        rc, out = self.t.run()
        if refused:
            self.must_refuse(tag, rc, out, "has no `run-block: block exit=` line")
        else:
            self.must_pass(tag, rc, out, "host-test: PASS (1 tests, 0 skipped)")

    def test_a5_block_log_without_its_exit_line(self):
        self.block("S3-A5-block-running", 100, True)
        self.block("S3-A5-block-last-minute", 600 + 180 - 30, True)
        self.block("S3-A5-block-time-passed", 600 + 180 + 30, False)
        self.block("S3-A5-block-ended", 100, False, log="run-block: running\nrun-block: block exit=0\n")
        self.block("S3-A5-block-ended-badly", 100, False, log="x\nrun-block: block exit=124\nrun-block: REFUSED y\n")
        self.block("S3-A5-block-no-copy", 80000, True, timeout=None)
        self.block("S3-A5-block-no-limit-line", 80000, True, timeout="")
        self.block("S3-A5-block-two-limit-lines", 80000, True, timeout="# timeout: 5\n# timeout: 6\n")
        self.block("S3-A5-block-no-copy-day-passed", 86400 + 180 + 30, False, timeout=None)


class OnlyAndFailfast(Base):
    def setUp(self):
        super().setUp()
        for name, folder in (("a", "tests/host"), ("b", "tests/host"), ("a", "docs/evidence/X-01/tools"),
                             ("c", "docs/evidence/X-01/tools")):
            self.t.ok(name, folder=folder)

    def test_only_runs_the_given_modules_and_never_prints_a_host_test_line(self):
        rc, out = self.t.run("--only", "test_b", "docs/evidence/X-01/tools/test_c.py")
        self.must_pass("S3-only", rc, out, "only: PASS (2 tests, 0 skipped): 2 of 4 modules, NOT the full suite")
        self.assertFalse([x for x in self.lines(out) if x.startswith("host-test")], "S3-only: a host-test line\n%s" % out)
        self.assertEqual((self.t.ran("a"), self.t.ran("b"), self.t.ran("c")), (False, True, True), "S3-only: what ran")
        self.assertIn("only (tests/host): PASS (1 tests, 0 skipped)", self.lines(out), "S3-only: folder line\n%s" % out)

    def test_only_names(self):
        rc, out = self.t.run("--only", "test_a")
        self.must_refuse("S3-only-two", rc, out, "--only test_a names 2 test modules")
        rc, out = self.t.run("--only", "test_zz.py")
        self.must_refuse("S3-only-none", rc, out, "--only test_zz.py names 0 test modules")
        rc, out = self.t.run("--only", "tests/host/test_a.py", "tests/host/test_a")
        self.must_pass("S3-only-path", rc, out, "only: PASS (1 tests, 0 skipped): 1 of 4 modules, NOT the full suite")

    def test_only_fails_as_the_full_run_does(self):
        path = self.t.plant("fail")
        rc, out = self.t.run("--only", "test_fail", "test_b")
        self.assertEqual(rc, 1, "S3-only-red: exit %s\n%s" % (rc, out))
        self.assertTrue(last_line(out).startswith("only: FAIL (1 failures, 0 errors; "), "S3-only-red: last\n%s" % out)
        self.assertIn("suite-par: FAIL %s" % path, self.lines(out), "S3-only-red: the module is not named\n%s" % out)

    def test_failfast_starts_nothing_after_the_first_failure(self):
        self.t.plant("fail", name="test_0_fail.py")
        rc, out = self.t.run("--jobs", "1", "--failfast")
        self.assertEqual(rc, 1, "S3-failfast: exit %s\n%s" % (rc, out))
        self.assertIn("stopped (--failfast: tests/host/test_0_fail.py failed), 4 modules not run or not ended",
                      last_line(out), "S3-failfast: last line\n%s" % out)
        self.assertFalse(self.t.ran("a") or self.t.ran("b") or self.t.ran("c"), "S3-failfast: a later module ran")
        rc, out = self.t.run("--jobs", "1")
        self.assertEqual(rc, 1, "S3-failfast-off: exit %s\n%s" % (rc, out))
        self.assertTrue(self.t.ran("a") and self.t.ran("b") and self.t.ran("c"), "S3-failfast-off: modules left out")

    def test_failfast_alone_changes_no_passing_run(self):
        rc, out = self.t.run("--failfast")
        self.must_pass("S3-failfast-pass", rc, out, "host-test: PASS (4 tests, 0 skipped)")


class Pins(Base):
    def setUp(self):
        super().setUp()
        self.t.ok("a")

    def test_changed_run_py_is_refused(self):
        self.t.write("tests/host/run.py", self.t.read("tests/host/run.py") + "# planted\n")
        rc, out = self.t.run()
        self.must_refuse("S3-pin-run", rc, out, "tests/host/run.py is not the text suite-par.py was compared with")

    def test_changed_recipe_is_refused_and_a_change_elsewhere_is_not(self):
        text = self.t.read("Makefile")
        line = "\tpython3 -I tests/host/run.py tests/host\n"
        self.assertEqual(text.count(line), 1, "S3-pin-recipe: the recipe line is not in the Makefile once")
        self.t.write("Makefile", text + "\n# planted, outside the recipe\n")
        rc, out = self.t.run()
        self.must_pass("S3-pin-elsewhere", rc, out, "host-test: PASS (1 tests, 0 skipped)")
        os.remove(self.t.p("home/a.ran"))
        self.t.write("Makefile", text.replace(line, line + "\tpython3 -I tests/host/planted_step.py\n"))
        rc, out = self.t.run()
        self.must_refuse("S3-pin-recipe", rc, out, "the Makefile's host-test recipe is not the text")
        os.remove(self.t.p("Makefile"))
        rc, out = self.t.run()
        self.must_refuse("S3-pin-no-makefile", rc, out, "the Makefile's host-test recipe is not the text")

    def test_the_pins_are_this_trees_run_py_and_recipe(self):
        r = subprocess.run(self.t.cmd("--show-pins"), cwd=ROOT, env=self.t.env(), stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(r.returncode, 0, "S3-pin-tree: exit %s\n%s" % (r.returncode, r.stdout))
        lines = [x for x in r.stdout.split("\n") if x]
        self.assertEqual([x.split()[0] for x in lines], ["recipe", "run.py"], "S3-pin-tree: lines\n%s" % r.stdout)
        self.assertFalse([x for x in lines if "the pin" in x or len(x.split()) != 2 or len(x.split()[1]) != 64],
                         "S3-pin-tree: a pin is not this tree's text\n%s" % r.stdout)


if __name__ == "__main__":
    unittest.main()

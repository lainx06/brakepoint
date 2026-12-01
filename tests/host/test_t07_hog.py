"""T-07 M3 (card scope 5; spec D7.5 (a); R326 item 6; R329 Q-L3, Q-L5, C1): the hog, target/runner/hog.c.

On the host the hog is built with gcc against two small stubs (tests/host/hog_stub/: SchedGet answered from
pthread_getschedparam; libsecpol's declarations, which the hog reaches by dlopen and which fail on the host, so its
record says type=? with the errno) and started as the runner starts it: SIGUSR1 and SIGTERM blocked from the start
(the runner's spawn mask), signals sent to its own pid. Without SCHED_FIFO rights on the host its threads cannot be
created (the record says so, exit 1); with tests/host/hog_stub/shim.c preloaded (the threads keep the host's default
policy) its go, stop and record logic runs: go then SIGTERM (stop_by=signal), go then its wall bound (stop_by=wall,
the stop near wall_ms after start_ns), SIGTERM before go (stop_by=before_go). What QNX does with the priorities and the
type is the block's to show (A5). Source checks: the busy threads spin on one flag and call nothing; the hog prints
nothing until its threads are joined; it opens no device (R329 C1). Each failure message starts with the test's tag."""

import os
import re
import signal
import subprocess
import tempfile
import time
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOG = os.path.join(REPO, "target", "runner", "hog.c")
STUB = os.path.join(REPO, "tests", "host", "hog_stub")
TMP = None
EXE = None
SHIM = None
HOG_RE = re.compile(r"^HOG pid=(\d+) uid=(\d+) gid=(\d+) type=(\S+) type_errno=(\d+) priority=(\d+) threads=(\d+) "
                    r"wall_ms=(\d+) start_ns=(\d+|none) stop_ns=(\d+) stop_by=(signal|wall|before_go|"
                    r"thread_create_failed)$")
THREAD_RE = re.compile(r"^HOG-THREAD (\d+|main) policy=(SCHED_FIFO|SCHED_RR|SCHED_OTHER|\?) priority=(-?\d+) "
                       r"errno=(\d+)$")


def setUpModule():
    global TMP, EXE, SHIM
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "hog")
    SHIM = os.path.join(TMP.name, "shim.so")
    subprocess.run(["gcc", "-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror", "-pthread", "-I", STUB, "-o", EXE, HOG,
                    "-ldl"], check=True, capture_output=True, timeout=120)
    subprocess.run(["gcc", "-shared", "-fPIC", "-O2", "-o", SHIM, os.path.join(STUB, "shim.c")], check=True,
                   capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def blocked():
    signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGUSR1, signal.SIGTERM})


def start(args, shim=True):
    env = {"PATH": "/usr/bin:/bin"}
    if shim:
        env["LD_PRELOAD"] = SHIM
    return subprocess.Popen([EXE] + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, env=env, preexec_fn=blocked)


def finish(p):
    out, _ = p.communicate(timeout=20)
    lines = out.splitlines()
    m = HOG_RE.match(lines[0]) if lines else None
    return p.returncode, m, lines


class TestHogOnTheHost(unittest.TestCase):
    def test_usage(self):
        for args in ([], ["--priority", "0", "--threads", "1", "--wall-ms", "5"],
                     ["--priority", "64", "--threads", "1", "--wall-ms", "5"],
                     ["--priority", "33", "--threads", "3", "--wall-ms", "5"],
                     ["--priority", "33", "--threads", "1", "--wall-ms", "0"],
                     ["--priority", "33", "--threads", "1"], ["--priority", "33", "--priority", "33"],
                     ["--priority", "033", "--threads", "1", "--wall-ms", "5"],
                     ["--priority", "33", "--threads", "1", "--wall-ms", "5", "--bogus", "1"]):
            with self.subTest(args=args):
                rc, m, lines = finish(start(args))
                self.assertEqual(rc, 2, "F7-hog-usage %s: %s" % (args, lines))
                self.assertTrue(lines and lines[0].startswith("hog: "), "F7-hog-usage-line %s: %s" % (args, lines))

    def test_go_then_sigterm(self):
        p = start(["--priority", "33", "--threads", "2", "--wall-ms", "5000"])
        p.send_signal(signal.SIGUSR1)   # blocked from the start, so it waits for the hog's sigwaitinfo
        time.sleep(0.4)
        p.send_signal(signal.SIGTERM)
        rc, m, lines = finish(p)
        self.assertEqual(rc, 0, "F7-hog-term: %s" % lines)
        self.assertTrue(m, "F7-hog-record: %s" % lines)
        self.assertEqual((m.group(6), m.group(7), m.group(8), m.group(11)), ("33", "2", "5000", "signal"),
                         "F7-hog-term-fields: %s" % lines[0])
        self.assertGreaterEqual(int(m.group(10)) - int(m.group(9)), 300000000, "F7-hog-span: %s" % lines[0])
        self.assertEqual([THREAD_RE.match(l).group(1) for l in lines[1:]], ["0", "1", "main"], "F7-hog-threads: %s" % lines)

    def test_go_then_the_wall_bound(self):
        p = start(["--priority", "50", "--threads", "1", "--wall-ms", "300"])
        p.send_signal(signal.SIGUSR1)
        rc, m, lines = finish(p)
        self.assertEqual(rc, 0, "F7-hog-wall: %s" % lines)
        self.assertEqual(m.group(11), "wall", "F7-hog-wall-by: %s" % lines[0])
        span = int(m.group(10)) - int(m.group(9))
        self.assertTrue(300000000 <= span < 1300000000, "F7-hog-wall-span %d: %s" % (span, lines[0]))

    def test_sigterm_before_go(self):
        p = start(["--priority", "20", "--threads", "2", "--wall-ms", "300"])
        time.sleep(0.2)
        p.send_signal(signal.SIGTERM)
        rc, m, lines = finish(p)
        self.assertEqual((rc, m.group(9), m.group(11)), (0, "none", "before_go"), "F7-hog-before-go: %s" % lines)

    def test_no_fifo_right_is_recorded_not_hidden(self):
        if os.geteuid() == 0:
            self.skipTest("root may take SCHED_FIFO on the host")
        p = start(["--priority", "33", "--threads", "2", "--wall-ms", "300"], shim=False)
        rc, m, lines = finish(p)
        self.assertEqual((rc, m.group(11)), (1, "thread_create_failed"), "F7-hog-no-right: %s" % lines)
        self.assertTrue(all(THREAD_RE.match(l) for l in lines[1:]), "F7-hog-no-right-lines: %s" % lines)

    def test_type_unknown_on_the_host_says_so(self):
        p = start(["--priority", "20", "--threads", "1", "--wall-ms", "100"])
        p.send_signal(signal.SIGUSR1)
        rc, m, lines = finish(p)
        self.assertEqual((m.group(4), m.group(5) != "0"), ("?", True), "F7-hog-type: %s" % lines[0])


def strip(text):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', text)


class TestHogSource(unittest.TestCase):
    def setUp(self):
        with open(HOG, encoding="utf-8") as f:
            self.raw = f.read()
        self.code = strip(self.raw)

    def body(self, name):
        m = re.search(r"(?m)^static [\w\s\*]+\b%s\s*\([^)]*\)\s*\{(.*?)\n\}" % name, self.code, re.S)
        self.assertTrue(m, "F7-hog-source: no %s" % name)
        return m.group(1)

    def test_the_spin_calls_nothing_but_the_flag_read(self):
        calls = re.findall(r"\b(\w+)\s*\(", self.body("spin"))
        self.assertEqual([c for c in calls if c != "while"], ["atomic_load_explicit"], "F7-hog-spin: %s" % calls)

    def test_nothing_is_printed_until_the_threads_are_joined(self):
        main = self.code[self.code.index("int main(int argc, char **argv)"):]
        first_print = min(i for i in (main.find("printf("), main.find("puts("), main.find("write(")) if i >= 0)
        self.assertGreater(first_print, main.rindex("pthread_join("), "F7-hog-no-io")
        self.assertNotRegex(self.body("busy"), r"\b(f?printf|puts|write|open)\s*\(", "F7-hog-busy-io")

    def test_it_opens_no_device(self):
        self.assertNotRegex(self.code, r"\b(open|fopen|devctl)\s*\(", "F7-hog-no-device (R329 C1)")
        self.assertNotIn("/dev/sim", self.raw, "F7-hog-no-device-path (R329 C1)")

    def test_the_threads_run_fifo_at_the_asked_priority(self):
        self.assertRegex(self.code, r"pthread_attr_setinheritsched\(&at, PTHREAD_EXPLICIT_SCHED\);\s*"
                                    r"pthread_attr_setschedpolicy\(&at, SCHED_FIFO\);", "F7-hog-fifo")
        self.assertRegex(self.code, r"sp\.sched_priority = \(int\)prio;\s*pthread_attr_setschedparam\(&at, &sp\);",
                         "F7-hog-prio")
        self.assertRegex(self.raw, r"#define HOG_PRIO_MAX 63\b", "F7-hog-prio-max")
        self.assertRegex(self.raw, r"#define HOG_THREADS_MAX 2\b", "F7-hog-threads-max")


if __name__ == "__main__":
    unittest.main()

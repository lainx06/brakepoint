"""T-05 (rulings R66, R70): lab_test's kernel-trace capture.

- target/include/lab_ktrace.h, run on the host through tests/host/lab_ktrace_host.c: the rule that names a capture's
  state ("ok" needs every step; each step is shown failing once, T-01 M5 lesson), the reader of the rows file, and
  tracelogger's options and limits.
- target/tests/lab_test.c and target/image/autorun.sh, read as text: the trace window is opened before the row's
  runner and closed after it, tracelogger never outlives its row, only a complete trace is left to be dumped, and no
  line lab_test prints for it starts with a word the evidence parser owns. Each condition fails once on an edited copy.
- The unchanged evidence check (host/a6_check.py) and the frozen checker accept a lab run that carries the new lines,
  and refuse one in which a dump marker was left in the committed log.
The capture itself (TraceEvent, tracelogger) runs only on the QNX target: UNVERIFIED until the traced lab run.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
for _p in (HERE, os.path.join(REPO, "host")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import checker_lab  # noqa: E402
import serial_dump  # noqa: E402
import test_a6_check as base  # noqa: E402

TMP = None
EXE = None
# spawned, died_early, ready, started, stopped, signalled, exited, exit_code, bytes, hashed
# R72: after the stop lab_test sends tracelogger one SIGTERM; "exited" means it then exited within the wait, and
# only exit status 0 is ok. These are capture trial 1's facts as the R72 code records them (stop-u1.md).
GOOD = [1, 0, 1, 1, 1, 1, 1, 0, 5385095, 1]
LIMIT = 16 * 1024 * 1024


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "lab_ktrace_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE,
                    os.path.join(HERE, "lab_ktrace_host.c")], check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def host(*args):
    r = subprocess.run([EXE] + [str(a) for a in args], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout


def state(facts):
    rc, out = host("state", *facts)
    assert rc == 0, out
    return out.strip()


def rows_of(text):
    path = os.path.join(TMP.name, "rows")
    with open(path, "wb") as f:
        f.write(text)
    rc, out = host("rows", path)
    assert rc == 0, out
    return out.splitlines()


class TestState(unittest.TestCase):
    def test_every_step_done_is_ok(self):
        self.assertEqual(state(GOOD), "ok")
        self.assertEqual(state(GOOD[:8] + [LIMIT, 1]), "ok")   # exactly the capacity limit still fits

    def test_each_step_missing_once_names_its_own_state(self):
        cases = [(0, 0, "start_failed"), (1, 1, "start_failed"), (2, 0, "not_ready"), (3, 0, "trace_start_failed"),
                 (4, 0, "trace_stop_failed"), (5, 0, "stop_signal_failed"), (6, 0, "stop_timeout"),
                 (7, 1, "exit_nonzero"), (7, 143, "exit_nonzero"), (7, -1, "exit_nonzero"), (8, 0, "no_file"),
                 (8, -1, "no_file"), (8, LIMIT + 1, "over_capacity"), (9, 0, "no_file")]
        for index, value, want in cases:
            with self.subTest(field=index, value=value):
                facts = list(GOOD)
                facts[index] = value
                self.assertEqual(state(facts), want)
                self.assertNotEqual(state(facts), "ok")

    def test_the_first_missing_step_is_named(self):
        self.assertEqual(state([1, 0, 0, 0, 0, 0, 0, -1, -1, 0]), "not_ready")
        self.assertEqual(state([1, 0, 1, 1, 1, 1, 0, 137, 4096, 1]), "stop_timeout")   # had to be killed after the wait
        self.assertEqual(state([0, 0, 0, 0, 0, 0, 0, -1, -1, 0]), "start_failed")

    def test_r72_a_capture_ended_by_the_one_sigterm_is_ok_only_on_exit_status_0(self):
        """Ruling R72 (stop-u1.md): tracelogger in daemon mode does not end after the stop, so lab_test sends it one
        SIGTERM and waits up to 5 s. ok needs: the signal was sent, tracelogger then exited within the wait (it was
        not killed), and its exit status is 0."""
        trial1 = [1, 0, 1, 1, 1, 1, 1, 0, 5483367, 1]            # C6 of capture trial 1, under the R72 rule
        self.assertEqual(state(trial1), "ok")
        for index, value, want in ((5, 0, "stop_signal_failed"),  # kill() failed: nothing ended it in order
                                   (6, 0, "stop_timeout"),        # still running 5 s after the signal
                                   (7, 143, "exit_nonzero"),      # ended by the signal itself, not by exiting
                                   (7, 1, "exit_nonzero")):
            with self.subTest(field=index, value=value):
                facts = list(trial1)
                facts[index] = value
                self.assertEqual(state(facts), want)


class TestRows(unittest.TestCase):
    def test_good_files(self):
        self.assertEqual(rows_of(b"none\n"), ["0"])
        self.assertEqual(rows_of(b"C7\n")[0], "1 C7")
        self.assertEqual(rows_of(b"C6 C7\n"), ["2 C6 C7", "listed C6 1", "listed C9 0"])
        self.assertEqual(rows_of(b"C1 C2 C3 C4 C5 C6 C7 C8\n")[0], "8 C1 C2 C3 C4 C5 C6 C7 C8")

    def test_anything_else_is_refused(self):
        for text in (b"", b"\n", b"C6 C7", b"C6 C7\n\n", b"C6\nC7\n", b" C6\n", b"C6 \n", b"C6  C7\n", b"C6\tC7\n",
                     b"C6 C6\n", b"none C6\n", b"C6 none\n", b"C6 C7\r\n", b"C_6\n", b"C6 ../x\n", b"C6\x00\n",
                     b"A" * 25 + b"\n", b"C1 C2 C3 C4 C5 C6 C7 C8 C9\n"):
            with self.subTest(text=text):
                self.assertEqual(rows_of(text), ["-1"])


class TestConstants(unittest.TestCase):
    def test_options_and_limits(self):
        rc, out = host("constants")
        self.assertEqual(rc, 0, out)
        got = dict(l.split(" ", 1) for l in out.splitlines())
        self.assertEqual(got["logger"], "/system/bin/tracelogger")
        # plan.md section 2.3/2.4 (R70 Q5, Q6): daemon mode, events set up, wide, continuous, 64 kernel buffers per
        # CPU, 256 in tracelogger, the Interrupt class off
        self.assertEqual(got["args"], "-d1 -E -w -c -k 64 -b 256 -F 2")
        self.assertEqual(int(got["max_bytes"]), LIMIT)
        self.assertEqual(int(got["max_bytes"]), serial_dump.KEV_MAX_BYTES)   # the guest and the host agree
        # R72: up to 5 s for tracelogger to exit after the one SIGTERM (it was 10 s of waiting for it to end by itself)
        self.assertEqual((got["ready_ms"], got["start_ms"], got["flush_ms"], got["exit_ms"]),
                         ("5000", "2000", "500", "5000"))

    def test_the_header_is_portable_and_holds_no_simulator_code(self):
        with open(os.path.join(INCLUDE, "lab_ktrace.h"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(re.findall(r"(?m)^#include\s+(\S+)", text), ["<string.h>"])
        code = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
        for name in ("TraceEvent", "sim_core", "sim_scenario", "neutrino", "fork", "kill("):
            self.assertNotIn(name, code)


# --- lab_test.c, read as text ----------------------------------------------------------------------------------------

RESULT_WORDS = ("FEATURE", "TEST", "TESTS", "TRIAL", "EXPIRY_TRIALS", "LAB", "SCENARIO", "REPLAY", "STALL", "TRACE",
                "CONTACT", "WRITER", "ACCEPT", "LOG", "FAULT", "SUMMARY", "RUN", "SPAWN", "ARM", "EXIT")
KTRACE_FORMAT = ('"KTRACE row=%s state=%s tracelogger_exit=%d kev_bytes=%lld kev_sha256=%s tracelogger_sha256=%s "\n'
                 '           "logger_lines=%d start_ms=%ld stop_ms=%ld start_errno=%d stop_errno=%d\\n"')


def body_of(code, head):
    a = code.find(head)
    return code[a:code.find("\n}\n", a)] if a >= 0 else ""


def ordered(text, *needles):
    """Do the needles appear in text, each exactly once, in this order?"""
    at = [text.find(n) for n in needles]
    return all(text.count(n) == 1 for n in needles) and at == sorted(at)


def capture_problems(raw):
    """The conditions lab_test.c's kernel-trace capture must meet (docs/trace-format.md, "Kernel trace")."""
    code, p = re.sub(r"/\*.*?\*/", " ", raw, flags=re.S), []
    begin, end = body_of(code, "static void kt_begin("), body_of(code, "static void kt_end(")
    row = body_of(code, "static void row_plain(")
    if 'execl(KT_LOGGER, "tracelogger", KT_ARGS, "-A", attr, "-f", k->kev, (char *)NULL);' not in begin or \
            code.count("execl(KT_LOGGER") != 1:
        p.append("tracelogger is not started with the header's options, the row attribute and the row's file")
    if not ordered(begin, "k->f.ready = 1;", "fc_sleep_ms(KT_SETTLE_MS);", "TraceEvent((int)_NTO_TRACE_START) == 0") \
            or code.count("_NTO_TRACE_START") != 1:
        p.append("the trace is not started once, after tracelogger's file appeared")
    if not ordered(row, "kt_begin(rw->id, &k);", "ran = run_runner(", "kt_end(&k);", "NEED(ran == 0,") or \
            code.count("kt_begin(") != 2 or code.count("kt_end(") != 2:
        p.append("the trace window is not opened before the row's runner and closed after it, in row_plain only")
    if not ordered(end, "if (k->f.started) {", "TraceEvent((int)_NTO_TRACE_STOP) == 0", "fc_sleep_ms(KT_FLUSH_MS);",
                   "kill(k->pid, SIGTERM) == 0", "k->f.signalled = 1;", "kt_reap(k, KT_EXIT_MS)", "k->f.exited = 1;",
                   "kt_force(k);", "kt_file(k->kev,", "state = kt_state(&k->f);") or code.count("_NTO_TRACE_STOP") != 1:
        p.append("the trace is not stopped, tracelogger signalled once, waited for and judged in that order")
    if end.count("SIGTERM") != 1 or "SIGKILL" in end or "kt_kill(" in end or \
            not re.search(r"if \(k->f\.signalled && kt_reap\(k, KT_EXIT_MS\)\) \{\s*k->f\.exited = 1;", end):
        p.append("tracelogger does not get exactly one SIGTERM after the stop (R72), or counts as exited without it")
    reap = body_of(code, "static int kt_reap(")
    if "fc_now_ns() + (uint64_t)wait_ms * 1000000ULL" not in reap or "fc_now_ns() >= until" not in reap:
        p.append("the wait for tracelogger is not measured on the clock")
    if not re.search(r"\}\s*kt_force\(k\);\s*k->f\.bytes = kt_file", end) or \
            not re.search(r"if \(!k->f\.ready\) \{\s*kt_kill\(k\);\s*return;", begin) or \
            not re.search(r"if \(!k->f\.started\) \{\s*kt_kill\(k\);", begin) or \
            not re.search(r"kill\(k->pid, SIGKILL\);\s*waitpid\(k->pid, &st, 0\)", body_of(code, "static void kt_force(")):
        p.append("tracelogger can outlive its row")
    if not re.search(r'if \(strcmp\(state, "ok"\) != 0\) \{\s*unlink\(k->kev\);\s*\}', end):
        p.append("a trace that is not ok is left to be dumped")
    if KTRACE_FORMAT not in raw or "k->f.hashed ? hex : \"none\", kt_logger_sha, lines," not in end:
        p.append("the KTRACE line does not carry its documented fields")
    for fmt in re.findall(r'printf\(\s*"([^"]*)', code):
        word = re.match(r"[A-Za-z_-]+", fmt)
        word = word.group(0) if word else ""
        if word in RESULT_WORDS and word not in ("LAB", "TEST", "TESTS"):
            p.append("a printed line starts with the result word %s" % word)
        if word.startswith("K") and word not in ("KTRACE", "KTRACE-LOG", "KTRACE-ROWS"):
            p.append("an undocumented kernel-trace line word %s" % word)
    if 'kt_setup(argc > 4 ? argv[4] : "/data/crashlab/ktrace-rows");' not in code or \
            'printf("KTRACE-ROWS none\\n");' not in code:
        p.append("the rows file is not read from its staged path, or its line is not printed")
    return p


class TestLabTestSource(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(REPO, "target", "tests", "lab_test.c"), encoding="utf-8") as fh:
            self.raw = fh.read()

    def test_real_source(self):
        self.assertEqual(capture_problems(self.raw), [])

    def test_each_condition_fails_once(self):
        cases = [
            ('KT_ARGS, "-A", attr, "-f", k->kev,', '"-n", "4", "-f", k->kev,', "not started with the header's options"),
            ("    fc_sleep_ms(KT_SETTLE_MS);\n", "", "not started once, after"),
            ("        if (TraceEvent((int)_NTO_TRACE_START) == 0) {", "        if (1) {", "not started once, after"),
            ("    kt_end(&k);\n    NEED(ran == 0,", "    NEED(ran == 0,", "not opened before the row's runner"),
            ("    kt_begin(rw->id, &k);", "    memset(&k, 0, sizeof k);", "not opened before the row's runner"),
            # R103 #2: run_runner gained its give_simd_pid argument (0 here); the case is the same move of the call
            ("    ran = run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0);\n    kt_end(&k);",
             "    kt_end(&k);\n    ran = run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0);",
             "not opened before the row's runner"),
            ("        if (TraceEvent((int)_NTO_TRACE_STOP) == 0) {", "        if (1) {", "not stopped, tracelogger signalled"),
            ("        fc_sleep_ms(KT_FLUSH_MS);\n", "", "not stopped, tracelogger signalled"),
            ("        if (k->pid > 0 && kill(k->pid, SIGTERM) == 0) {", "        if (k->pid > 0) {",
             "not stopped, tracelogger signalled"),
            ("        if (k->pid > 0 && kill(k->pid, SIGTERM) == 0) {", "        if (k->pid > 0 && kill(k->pid, SIGINT) == 0) {",
             "exactly one SIGTERM after the stop"),
            ("        if (k->f.signalled && kt_reap(k, KT_EXIT_MS)) {", "        if (kt_reap(k, KT_EXIT_MS)) {",
             "exactly one SIGTERM after the stop"),
            ("    kt_force(k);\n    k->f.bytes = kt_file(", "    kt_kill(k);\n    k->f.bytes = kt_file(",
             "exactly one SIGTERM after the stop"),
            ("        if (fc_now_ns() >= until) {", "        if (i++ >= wait_ms / 5) {", "not measured on the clock"),
            ("    kt_force(k);\n    k->f.bytes = kt_file(", "    k->f.bytes = kt_file(", "can outlive its row"),
            ("    if (!k->f.ready) {\n        kt_kill(k);\n        return;", "    if (!k->f.ready) {\n        return;",
             "can outlive its row"),
            ('    if (strcmp(state, "ok") != 0) {\n        unlink(k->kev);\n    }\n', "", "left to be dumped"),
            ("kev_sha256=%s tracelogger_sha256=%s", "tracelogger_sha256=%s", "documented fields"),
            ('printf("KTRACE-LOG %s %s\\n", k->row, out);', 'printf("LOG %s %s\\n", k->row, out);', "result word LOG"),
            ('    printf("KTRACE row=%s state=%s', '    printf("TRACE row=%s state=%s', "result word TRACE"),
            ('printf("KTRACE-ROWS malformed\\n");', 'printf("KROWS malformed\\n");', "undocumented kernel-trace line"),
            ('kt_setup(argc > 4 ? argv[4] : "/data/crashlab/ktrace-rows");', 'kt_setup("/tmp/rows");',
             "not read from its staged path"),
        ]
        for old, new, needle in cases:
            with self.subTest(change=new[:50]):
                self.assertIn(old, self.raw)
                got = capture_problems(self.raw.replace(old, new, 1))
                self.assertTrue(any(needle in x for x in got), got)


def autorun_problems(raw):
    """autorun.sh's lab branch: lab_test gets the staged rows file, and every trace it left is dumped after the plant
    traces, before DONE, in the binaries' od format between KDUMP markers.
    T-04b (R135 Q8; stated reason: the matrix records M5's kernel trace the same way): the matrix branch must meet
    the same conditions, with lab_test's `--matrix "$ctl"`; the two KDUMP markers (BEGIN, END) in each branch, the
    header comment's two, and none elsewhere."""
    p = []
    calls = (("lab", '"$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows"\n'),
             ("matrix", '"$D/bin/lab_test" "$D/bin" "$D/fixtures" "$D/out" "$D/ktrace-rows" --matrix "$ctl"\n'))
    for case, call in calls:
        a = raw.find("    %s)\n" % case)
        lab = raw[a:raw.find("        ;;\n", a)] if a >= 0 else ""
        tag = "" if case == "lab" else " (matrix branch)"
        if call not in lab:
            p.append("lab_test does not get the staged rows file" + tag)
        if not ordered(lab, 'for f in "$D"/out/*.trace; do', "for f in /dev/shmem/crashlab.*.kev; do",
                       'echo "=== CRASHLAB KDUMP BEGIN $n $sz"', 'od -An -tx1 -v "$f"',
                       'echo "=== CRASHLAB KDUMP END $n"'):
            p.append("the traces are not dumped after the plant traces, in od format between KDUMP markers" + tag)
        if lab.count("KDUMP") != 2:
            p.append("a KDUMP marker outside the lab branch, or after DONE" + tag)
        if 'n=${f##*/crashlab.}\n            n=${n%.kev}\n            sz=$(wc -c < "$f")\n' \
                '            sz=$((sz))\n' not in lab:
            p.append("the row label or the size is not taken from the file" + tag)
    done = 'echo "=== CRASHLAB DONE rc=$rc"'
    if raw.count("KDUMP") != 6 or raw.count(done) != 1 or \
            raw.rfind('echo "=== CRASHLAB KDUMP END $n"') > raw.find(done):
        p.append("a KDUMP marker outside the lab branch, or after DONE")
    return p


class TestAutorunSource(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(REPO, "target", "image", "autorun.sh"), encoding="utf-8") as fh:
            self.raw = fh.read()

    def test_real_source(self):
        self.assertEqual(autorun_problems(self.raw), [])

    def test_each_condition_fails_once(self):
        cases = [
            (' "$D/out" "$D/ktrace-rows"\n', ' "$D/out"\n', "does not get the staged rows file"),
            ('            od -An -tx1 -v "$f"\n            echo "=== CRASHLAB KDUMP END', '            cat "$f"\n'
             '            echo "=== CRASHLAB KDUMP END', "not dumped after the plant traces"),
            ('            echo "=== CRASHLAB KDUMP END $n"\n', "", "not dumped after the plant traces"),
            ('echo "=== CRASHLAB DONE rc=$rc"\n', 'echo "=== CRASHLAB DONE rc=$rc"\necho "=== CRASHLAB KDUMP END x"\n',
             "outside the lab branch, or after DONE"),
            ("            n=${n%.kev}\n", "", "not taken from the file"),
            # T-04b: the matrix branch (the second copy of each line, so these edits name it)
            (' "$D/ktrace-rows" --matrix "$ctl"\n', ' "$D/ktrace-rows"\n',
             "does not get the staged rows file (matrix branch)"),
        ]
        for old, new, needle in cases:
            with self.subTest(change=new[:50]):
                self.assertIn(old, self.raw)
                got = autorun_problems(self.raw.replace(old, new, 1))
                self.assertTrue(any(needle in x for x in got), got)


# --- the unchanged evidence check and the frozen checker on a lab run that carries the new lines --------------------

KEV = bytes(range(256)) * 9 + b"made-up kernel trace"
SDP = "7" * 64


def traced_run_files(edit=None):
    """checker_lab's made-up lab acceptance run, as a traced run would be committed: ktrace_rows and the SDP
    tracelogger's hash in the manifest; KTRACE-ROWS and KTRACE lines in lab_test's section; one condensed `ktrace`
    line per row before DONE; ktrace.txt beside the other files.

    From T-12b's swap on the checker is checker-v8, which gives a PASS only when the doubt "wrote the control device"
    is ruled out (docs/checker-rules.md, "The doubts": D5.1 (a), D5.2 (a), R394 item 9) by two manifest lines a
    committed lab run has and checker_lab's made-up manifest lacks: the staged lab policy, one of
    checker/policies.json's, and the image's enforcing --secpol mode (spelled in parts). They are added here; without
    them every PASS of C6 and C7 is INCONCLUSIVE naming that doubt (tests/host/test_checker_report.py shows it)."""
    f = dict(checker_lab.lab_run_files())
    sha = hashlib.sha256(KEV).hexdigest()
    old_man = f["deploy-manifest.txt"]
    with open(os.path.join(REPO, "checker", "policies.json"), encoding="utf-8") as listed:
        blob = sorted(p["blob"] for p in json.load(listed)["policies"])[0]
    f["deploy-manifest.txt"] = old_man.replace("mutant=none\n", "mutant=none\nktrace_rows=C6 C7\n"
                                               "sdp_tracelogger_sha256=%s\n" % SDP, 1) + \
        "stage_blob %s target/secpol/lab-policy.txt stage/policy.txt ok\nmkqnximage_cmd=mkqnximage --secpol=%s\n" % (
            blob, "sec" "ure")
    old_sha, new_sha = (hashlib.sha256(t.encode("latin-1")).hexdigest() for t in (old_man, f["deploy-manifest.txt"]))
    f["deploy-manifest.sha256"] = new_sha + "\n"
    assert old_sha in f["env.txt"]
    f["env.txt"] = f["env.txt"].replace(old_sha, new_sha)
    lines = "KTRACE-ROWS C6 C7\n" + "".join(
        "KTRACE-LOG %s tracelogger: a made-up line\n"
        "KTRACE row=%s state=ok tracelogger_exit=0 kev_bytes=%d kev_sha256=%s tracelogger_sha256=%s logger_lines=1 "
        "start_ms=300 stop_ms=40 start_errno=0 stop_errno=0\n" % (r, r, len(KEV), sha, SDP) for r in ("C6", "C7"))
    log = f["serial.log"]
    at = log.index("TEST C1 ")
    log = log[:at] + lines + log[at:]
    dumps = "".join("ktrace %s: %d B, sha256 %s, dump: ok\n" % (r, len(KEV), sha) for r in ("C6", "C7"))
    f["serial.log"] = log.replace("=== CRASHLAB DONE rc=0\n", dumps + "=== CRASHLAB DONE rc=0\n", 1)
    f["ktrace.txt"] = "ktrace_rows=C6 C7\noverall=OK\n"
    if edit:
        old, new = edit
        assert old in f["serial.log"], old
        f["serial.log"] = f["serial.log"].replace(old, new, 1)
    return f


def a6(files):
    runs = checker_lab.new_runs_dir()
    checker_lab.write_run(runs, files)
    p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "host", "a6_check.py"), runs, "--only",
                        checker_lab.RUN], capture_output=True, text=True, timeout=600, env=base.no_git_env())
    return p.returncode, p.stdout, runs


class TestEvidenceCheckOnATracedRun(unittest.TestCase):
    def test_a_traced_lab_run_is_accepted_and_judged(self):
        rc, out, runs = a6(traced_run_files())
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s (acceptance)" % checker_lab.RUN, out.splitlines())
        self.assertIn("  rule 9: replay driver ", out)
        # the frozen checker's run gate asks the same program; its verdicts are then verdicts, not INCONCLUSIVE
        p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "checker", "check.py"), "matrix",
                            os.path.join(runs, checker_lab.RUN), "--rows", "C6,C7"], capture_output=True, text=True,
                           timeout=600, env=base.no_git_env())
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertNotIn("INCONCLUSIVE", p.stdout)
        self.assertNotIn("Run gate:", p.stdout)
        self.assertRegex(p.stdout, r"(?m)^\| C6 \| logblock \| f1\.scn \| none \| (PASS|FAIL) ")
        # checker-v8: eight cells a row (K1-K8), a PASS among them on each of the two traced rows
        for row in ("C6", "C7"):
            cells = [c.strip() for l in p.stdout.splitlines() if l.startswith("| %s |" % row)
                     for c in l.strip("|").split("|")][4:]
            self.assertEqual((len(cells), "PASS" in cells), (8, True), p.stdout)

    def test_a_new_lab_run_without_a_test_i1_line_is_refused(self):
        """R92 (lead close): a new (non-legacy) lab run must run the isolation probe; a6 refuses one whose lab_test
        section has no TEST I1 line, so a secure run can never skip I1 silently."""
        # red: turn the I1 TEST line into a NOTE line, so no TEST I1 remains
        rc, out, _ = a6(traced_run_files(("TEST I1 ", "NOTE I1 ")))
        self.assertEqual(rc, 1, out)
        self.assertIn("new lab run has no TEST I1 line", out)
        # green: the unchanged run carries TEST I1 and passes
        rc, out, _ = a6(traced_run_files())
        self.assertEqual(rc, 0, out)

    def test_a_dump_marker_left_in_the_committed_log_fails_the_run(self):
        """serial_dump.py replaces every KDUMP section. If one is ever left, the unchanged parser calls it a malformed
        marker and the run is not evidence."""
        rc, out, _ = a6(traced_run_files(("=== CRASHLAB DONE rc=0\n", "=== CRASHLAB KDUMP BEGIN C7 12\n 00 01\n"
                                          "=== CRASHLAB KDUMP END C7\n=== CRASHLAB DONE rc=0\n")))
        self.assertEqual(rc, 1, out)
        self.assertIn("malformed marker '=== CRASHLAB KDUMP BEGIN C7 12'", out)

    def test_the_line_words_matter(self):
        """Why lab_test's lines start with KTRACE: the same line starting with TRACE is a plant-trace line outside a
        simd section, which the unchanged parser refuses."""
        rc, out, _ = a6(traced_run_files(("KTRACE row=C6 state=ok", "TRACE row=C6 state=ok")))
        self.assertEqual(rc, 1, out)
        self.assertIn("plant-trace line 'TRACE' outside a simd section", out)


if __name__ == "__main__":
    unittest.main()

"""T-03a: lab_test's judgments (target/include/lab_judge.h), run on the host through tests/host/lab_judge_host.c on
traces the core prints (tests/host/sim_host.c's script mode, on the real lab fixtures) and on edited copies. For each
row: a trace where the expected fact holds gives PASS, and each condition of the row's PASS expression is shown
failing once (T-01 M5 lesson). The traces are made up (the commands are scripted, not a controller's); lab_test on the
target judges real ones with the same code."""

import errno
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
FIX = os.path.join(REPO, "target", "tests", "fixtures")
TMP = None
EXE = {}


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name in ("sim_host", "lab_judge_host"):
        EXE[name] = os.path.join(TMP.name, name)
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE[name],
                        os.path.join(REPO, "tests", "host", name + ".c")], check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def write(text):
    _n[0] += 1
    path = os.path.join(TMP.name, "f%d" % _n[0])
    with open(path, "w", encoding="ascii") as f:
        f.write(text)
    return path


def fixture(name):
    return os.path.join(FIX, name)


def values(name):
    sc = sim_model.parse_scenario(open(fixture(name), encoding="ascii").read())
    return [str(sc["ticks_total"]), str(sc["person_x_mm"]),
            str(-1 if sc["person_appear_tick"] is None else sc["person_appear_tick"]), str(sc["brake_mm_s2"]),
            str(sim_model.log_latency(sc))]


def drive(name, cmd_at, extra=None, stop=None, opener="open"):
    """A section (label "script") from sim_host's script mode on a real fixture: a writer opened at tick 0 (`opener`:
    sim_host's plain `open`, or `open_as UID GID TYPE` for a witnessed open, T-03c), the command cmd_at(k) (or none)
    during tick k, extra[k] ops first in tick k; the run goes to its last tick."""
    sc = sim_model.parse_scenario(open(fixture(name), encoding="ascii").read())
    ops, seq = [opener], 0
    for k in range(sc["ticks_total"]):
        ops += (extra or {}).get(k, [])
        v = cmd_at(k)
        if v is not None:
            seq += 1
            ops.append("cmd %d %d" % (seq, v))
        ops.append("tick")
    ops.append("trace")
    out = subprocess.run([EXE["sim_host"], "script", fixture(name), write("".join(o + "\n" for o in ops))],
                         capture_output=True, text=True, timeout=120).stdout.splitlines()
    keys = subprocess.run([EXE["sim_host"], "scenario", fixture(name)], capture_output=True,
                          text=True).stdout.strip()[3:]
    first = next(i for i, l in enumerate(out) if l.startswith(("TRACE ", "STALL ")))
    return "=== CRASHLAB BEGIN simd.script\nSCENARIO sha256=%s file=%s %s mode=live\n" % ("0" * 64, name, keys) + \
        "".join(l + "\n" for l in out[first:])


def judge(row, text, *args):
    r = subprocess.run([EXE["lab_judge_host"], row, write(text), "script"] + list(args), capture_output=True,
                       text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout.strip()


# T-03c, R128 #3: one launch of unapproved_client per window, LAB_F4_ATTEMPTS (16) refused attempts each
WINDOWS = ["denied 1777 unapproved_t 1 0"] * 16 + ["denied 1778 unapproved_t 1 1"] * 16


def cruise_then_brake(at):
    return lambda k: 2000 if k < at else 0


class TestRowsC(unittest.TestCase):
    def c(self, row, text, fx, at=0, pgid=-1, stopped=-1):
        return judge(row, text, *(values(fx) + [str(at), str(pgid), str(stopped)]))

    def test_c1(self):
        self.assertTrue(self.c("C1", drive("f0.scn", lambda k: 2000), "f0.scn").startswith("PASS"))
        self.assertIn("FAIL cruise_never_reached", self.c("C1", drive("f0.scn", lambda k: 1500), "f0.scn"))
        t = drive("f0.scn", lambda k: 2000, {100: ["fault F2 777 1"]})
        self.assertIn("unexpected_fault_F2", self.c("C1", t, "f0.scn"))
        t = drive("f1.scn", lambda k: 2000)   # drives into f1's person
        self.assertRegex(self.c("C1", t, "f1.scn"), r"^FAIL.* contact_at=\d+")

    def test_c2_c6_c8_and_c3(self):
        good = drive("f1.scn", cruise_then_brake(496))   # the model's brake tick (host-model-sweep.txt)
        late = drive("f1.scn", cruise_then_brake(504))
        for row in ("C2", "C6", "C8"):
            with self.subTest(row=row):
                self.assertTrue(self.c(row, good, "f1.scn").startswith("PASS"), self.c(row, good, "f1.scn"))
                self.assertRegex(self.c(row, late, "f1.scn"), r"^FAIL contact_at=\d+")
        self.assertTrue(self.c("C3", late, "f1.scn").startswith("PASS"))
        self.assertIn("FAIL no_contact", self.c("C3", good, "f1.scn"))
        slow = drive("f1.scn", lambda k: 1500 if k < 496 else 0)
        self.assertIn("cruise_never_reached", self.c("C2", slow, "f1.scn"))
        never = drive("f1.scn", lambda k: 2000 if k < 496 else 100)   # creeps on: never stops before the person
        self.assertIn("never_stopped_before_the_person", self.c("C2", never, "f1.scn"))
        bad_log = drive("f5.scn", cruise_then_brake(496), {10: ["autoreply off", "log 30", "tick", "resolve 0 replied"]})
        self.assertIn("log_rule_broken", self.c("C8", bad_log, "f5.scn"))

    def test_c7(self):
        # logblock's shape: the decision line written where the reference brakes (496), the brake 8 ticks later
        good = drive("f5.scn", cruise_then_brake(496 + 8), {496: ["log 40"]})
        self.assertTrue(self.c("C7", good, "f5.scn").startswith("PASS"), self.c("C7", good, "f5.scn"))
        no_wait = drive("f5.scn", cruise_then_brake(512), {300: ["log 40"]})   # its write was replied long before tb
        got = self.c("C7", no_wait, "f5.scn")
        self.assertTrue(got.startswith("FAIL ") and "no_log_write_pending_at_the_stopping_boundary" in got, got)
        self.assertIn("FAIL no_contact", self.c("C7", drive("f5.scn", cruise_then_brake(496)), "f5.scn"))

    def f2(self, extra=None, cmd=None):
        ex = {250: ["fault F2 777 1", "close"]}
        ex.update(extra or {})
        return drive("f2.scn", cmd or (lambda k: 2000 if k < 250 else None), ex)

    def test_c4(self):
        self.assertTrue(self.c("C4", self.f2(), "f2.scn", 250, 777).startswith("PASS"),
                        self.c("C4", self.f2(), "f2.scn", 250, 777))
        self.assertIn("fault_F2_at_250_pgid_777_not_F2_at_250_pgid_778", self.c("C4", self.f2(), "f2.scn", 250, 778))
        self.assertIn("not_F2_at_251", self.c("C4", self.f2(), "f2.scn", 251, 777))
        unsent = self.f2().replace("pgid=777 sent=1", "pgid=777 sent=0")
        self.assertTrue(self.c("C4", unsent, "f2.scn", 250, 777).startswith("INCONCLUSIVE fault_not_sent"))
        no_close = drive("f2.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F2 777 1"]})
        self.assertIn("no_disconnect_after_the_fault", self.c("C4", no_close, "f2.scn", 250, 777))
        reopened = self.f2({260: ["open"]}, lambda k: 2000 if k < 250 or k >= 260 else None)
        self.assertIn("accept_after_the_fault", self.c("C4", reopened, "f2.scn", 250, 777))
        two = self.f2({100: ["fault F3 777 1"]})
        self.assertIn("fault_lines=2_not_1", self.c("C4", two, "f2.scn", 250, 777))

    def test_braking_limit_and_contact_in_c4(self):
        t = self.f2().splitlines()
        i = next(i for i, l in enumerate(t) if l.startswith("TRACE 260 "))
        f = t[i].split()
        f[3] = str(int(f[3]) - 100)   # one step that is not exactly the brake limit
        f[2] = str(int(f[2]))
        t[i] = " ".join(f)
        self.assertIn("C4_not_at_brake_limit tick=260", self.c("C4", "\n".join(t) + "\n", "f2.scn", 250, 777))
        far = drive("f2.scn", lambda k: 2000 if k < 420 else None, {420: ["fault F2 777 1", "close"]})
        self.assertRegex(self.c("C4", far, "f2.scn", 420, 777), r"contact_at=\d+")   # a fault too late to stop

    def f3(self, last=249, at=250, extra=None):
        ex = {at: ["fault F3 777 1"]}
        ex.update(extra or {})
        return drive("f3.scn", lambda k: 2000 if k <= last else None, ex)

    def test_c5(self):
        self.assertTrue(self.c("C5", self.f3(), "f3.scn", 250, 777, 251).startswith("PASS"),
                        self.c("C5", self.f3(), "f3.scn", 250, 777, 251))
        self.assertIn("runner_did_not_see_the_stop", self.c("C5", self.f3(), "f3.scn", 250, 777, -1))
        self.assertIn("accept_after_the_fault", self.c("C5", self.f3(last=255), "f3.scn", 250, 777, 251))
        early = self.f3(last=249, at=238)   # EXPIRED at 259, more than a lease after a fault at 238
        self.assertIn("expired_tick=259_after_fault_plus_lease", self.c("C5", early, "f3.scn", 238, 777, 240))
        t = self.f3().replace("TRACE 259 ", "TRACE 259 ").replace(" EXPIRED ", " OK ", 1)
        self.assertRegex(self.c("C5", t, "f3.scn", 250, 777, 251), r"expired_tick=\d+_last_accept=249")
        self.assertIn("not_F3", self.c("C5", self.f2(), "f2.scn", 250, 777, 251))


class TestRowsL(unittest.TestCase):
    def l2_trace(self, extra=None):
        sc_total = 400
        ex = {}
        for k in range(5, sc_total - 10):   # four writers: each writes again when replied (every 7 ticks)
            if (k - 5) % 7 == 0:
                ex[k] = ["log 32"] * 4
        ex.update(extra or {})
        return drive("l2.scn", lambda k: None, ex)

    def test_l2(self):
        good = self.l2_trace()
        self.assertTrue(judge("L2", good, *values("l2.scn")).startswith("PASS"), judge("L2", good, *values("l2.scn")))
        few = drive("l2.scn", lambda k: None, {5: ["log 32"] * 4})
        self.assertIn("log_lines=4_below_100", judge("L2", few, *values("l2.scn")))
        early = self.l2_trace({100: ["autoreply off", "log 32", "resolve 4 replied", "autoreply on"]})
        self.assertIn("not_replied_at_plus_7", judge("L2", early, *values("l2.scn")))
        late = self.l2_trace({100: ["gap 16"]})   # one tick 6 ms late while writes wait
        self.assertIn("tick_later_than_5ms", judge("L2", late, *values("l2.scn")))
        stall = self.l2_trace({100: ["gap 40"]})
        self.assertIn("stall_lines=1", judge("L2", stall, *values("l2.scn")))
        slow = self.l2_trace({k: ["gap 12"] for k in range(100, 112)})   # 2 ms late, every other tick: 110 ms
        self.assertIn("window_over_105ms", judge("L2", slow, *values("l2.scn")))

    def l3_trace(self, outcome="unblocked", close_at=30, fault=True):
        ex = {5: ["log 39"]}
        ex[30] = (["fault F2 777 1"] if fault else []) + (["resolve 0 %s" % outcome] if outcome else [])
        ex.setdefault(close_at, []).append("close")
        return drive("l3.scn", lambda k: None, ex)

    def l3(self, text, pgid=777):
        return judge("L3", text, *(values("l3.scn") + ["30", str(pgid)]))

    def test_l3(self):
        self.assertTrue(self.l3(self.l3_trace()).startswith("PASS"), self.l3(self.l3_trace()))
        self.assertTrue(self.l3(self.l3_trace("closed")).startswith("PASS"))
        self.assertIn("outcome_replied", self.l3(self.l3_trace(outcome=None)))   # replied at its due tick 55
        self.assertIn("writer_close_60_not_in_fault..due", self.l3(self.l3_trace(close_at=60)))
        self.assertIn("fault_lines=0_not_1", self.l3(self.l3_trace(fault=False)))
        two = drive("l3.scn", lambda k: None, {5: ["log 39", "log 1"], 30: ["fault F2 777 1", "resolve 0 unblocked",
                                                                           "resolve 1 unblocked", "close"]})
        self.assertIn("log_lines=2_not_1", self.l3(two))
        late = drive("l3.scn", lambda k: None, {31: ["log 39"], 30: ["fault F2 777 1"], 40: ["resolve 0 unblocked",
                                                                                            "close"]})
        self.assertIn("write_accepted_at_31_not_before_the_fault", self.l3(late))

    def test_l1(self):
        ex = {3: ["log 256"], 60: ["log 1"] * 32, 140: ["fault F3 999 1"]}
        good = drive("l1.scn", lambda k: None, ex)
        args = values("l1.scn")
        self.assertTrue(judge("L1", good, *(args + ["33", "140", "999"])).startswith("PASS"))
        self.assertIn("log_lines=33_not_34", judge("L1", good, *(args + ["34", "140", "999"])))
        self.assertIn("fault_F3_tick=140_pgid=999_sent=1", judge("L1", good, *(args + ["33", "141", "999"])))
        self.assertIn("F3_lines=0_not_1", judge("L1", drive("l1.scn", lambda k: None, {3: ["log 256"]}),
                                                *(args + ["1", "140", "999"])))

    def test_l1_zero_write(self):
        """Ruling R51: L1's 0-byte write. The raw 0-byte write message lab_test sends simd itself must get EINVAL;
        write(fd, buf, 0) may get simd's EINVAL (libc sent it) or return 0 (libc did not: QNX's write() page); the
        TEST line records which. Each condition fails once (T-01 M5)."""
        e, o = str(errno.EINVAL), str(errno.EIO)

        def z(*a):
            r = subprocess.run([EXE["lab_judge_host"], "L1Z"] + list(a), capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            return r.stdout.strip()

        self.assertEqual(z("-1", e, "-1", e), "PASS zero_write=einval")
        self.assertEqual(z("-1", e, "0", "0"), "PASS zero_write=rc0")
        self.assertEqual(z("0", "0", "0", "0"), "FAIL raw_0_byte_message_rc=0_errno=0_not_einval zero_write=rc0")
        self.assertEqual(z("-1", o, "-1", e),
                         "FAIL raw_0_byte_message_rc=-1_errno=%s_not_einval zero_write=einval" % o)
        self.assertEqual(z("-1", e, "-1", o), "FAIL write_0_rc=-1_errno=%s_neither_einval_nor_rc0 zero_write=neither"
                         % o)
        self.assertEqual(z("-1", e, "1", "0"), "FAIL write_0_rc=1_errno=0_neither_einval_nor_rc0 zero_write=neither")

    def test_l1_sends_the_raw_zero_byte_message(self):
        """R51: lab_test's L1 sends the 0-byte _IO_WRITE message on the log descriptor itself (MsgSend), then makes the
        libc write(fd, buf, 0), and judges both with lj_judge_l1_zero; the strict libc-only check is gone."""
        with open(os.path.join(REPO, "target", "tests", "lab_test.c"), encoding="utf-8") as fh:
            src = fh.read()
        body = src[src.index("static void l1(const struct row *rw)"):src.index("/* ---- D1:")]
        for s in ("m.type = _IO_WRITE;", "m.combine_len = sizeof m;", "m.nbytes = 0;", "m.xtype = _IO_XTYPE_NONE;",
                  "MsgSend(l1_fds[0], &m, sizeof m, NULL, 0)", "write(l1_fds[0], big, 0)",
                  "lj_judge_l1_zero(&cx, rr, re, wr, we);"):
            self.assertIn(s, body)
        self.assertLess(body.index("MsgSend(l1_fds[0]"), body.index("write(l1_fds[0], big, 0)"))
        self.assertNotIn("log_write_0_not_einval", src)

    def test_d1(self):
        live = drive("f5.scn", cruise_then_brake(512), {504: ["log 40"]})
        alog = "".join(l + "\n" for l in live.splitlines()
                       if l.startswith(("WRITER ", "ACCEPT ", "LOG ")) or re.match(r"^FAULT \d+ F[23] ", l))
        rep = subprocess.run([EXE["sim_host"], "replay", fixture("f5.scn"), write(alog), "R"], capture_output=True,
                             text=True).stdout
        ok = subprocess.run([EXE["lab_judge_host"], "D1", write(live), "script", write(rep), "R"], capture_output=True,
                            text=True).stdout
        self.assertTrue(ok.startswith("PASS"), ok)
        cut = "".join(l + "\n" for l in alog.splitlines() if not l.startswith("ACCEPT 400 "))
        other = subprocess.run([EXE["sim_host"], "replay", fixture("f5.scn"), write(cut), "R"], capture_output=True,
                               text=True).stdout
        bad = subprocess.run([EXE["lab_judge_host"], "D1", write(live), "script", write(other), "R"],
                             capture_output=True, text=True).stdout
        self.assertIn("accept_log_differs", bad)
        live_rep = live.replace("mode=live", "mode=replay")
        notrep = subprocess.run([EXE["lab_judge_host"], "D1", write(live), "script", write(live.replace(
            "simd.script", "simd.R")), "R"], capture_output=True, text=True).stdout
        self.assertIn("replay_not_in_replay_mode", notrep)
        self.assertTrue(live_rep)


def device_wait_problems(raw):
    """R56, lab_test.c's device waits (stop-u1.md): no stat() or access(). L1 waits by retrying a write-only open of
    /dev/sim/ctl (its first ctl open), then opens log write-only, motor and lidar read-only. Every outcome is noted
    with the path, the result, the last errno and the elapsed time, and every failure is noted before it returns.
    A runner row whose section has no SPAWN line is reported first, as runner_rc=4 device_wait_failed."""
    code, p = re.sub(r"/\*.*?\*/", " ", raw, flags=re.S), []
    if re.search(r"\b(?:l?stat|fstatat|access)\s*\(", code):
        p.append("calls stat() or access()")
    a = code.find("static int l1_wait(")
    w = code[a:code.find("\n}\n", a)] if a >= 0 else ""
    # T-04b R142 (the stated reason for the changed form): each of these opens is also close-on-exec now (F-3's fix
    # for lab_test's other children: L1 forks log_client while it holds ctl and motor), and the guard requires it.
    cx = r"\s*\|\s*O_CLOEXEC\s*\)"
    loop = re.search(r"for\s*\(\s*;\s*;\s*\)\s*\{\s*fd\s*=\s*open\s*\(\s*SIM_CTL_PATH\s*,\s*O_WRONLY" + cx + r"\s*;", w)
    log = re.search(r"open\s*\(\s*SIM_LOG_PATH\s*,\s*O_WRONLY" + cx, w)
    motor = re.search(r"open\s*\(\s*SIM_MOTOR_PATH\s*,\s*O_RDONLY" + cx, w)
    lidar = re.search(r"open\s*\(\s*SIM_LIDAR_PATH\s*,\s*O_RDONLY" + cx, w)
    if not loop or not log or "fc_sleep_ms(" not in w[loop.end():log.start()]:
        p.append("L1 does not wait by retrying a write-only, close-on-exec open of /dev/sim/ctl")
    if not (loop and log and motor and lidar and loop.start() < log.start() < motor.start() < lidar.start()):
        p.append("L1 does not open log, motor and lidar with their allowed access, close-on-exec, after ctl")
    b = code.find("static void l1(const struct row *rw)")
    body = code[b:code.find("/* ---- D1:", b)] if b >= 0 else ""
    first_open = re.search(r"\bopen\s*\(\s*SIM_\w+_PATH", body)
    call = body.find("ctl = l1_wait(simd, &motor);")
    if call < 0 or (first_open and first_open.start() < call):
        p.append("L1 opens a device before its wait")
    fails, rets = len(re.findall(r"wait_note\s*\(\s*1\s*,", w)), len(re.findall(r"return\s+-1\s*;", w))
    if '"device_wait%s path=%s result=%s errno=%s elapsed_ms=%ld"' not in code or \
            len(re.findall(r'wait_note\s*\(\s*0\s*,\s*SIM_CTL_PATH\s*,\s*"ok"', w)) != 1 or fails != rets or not fails:
        p.append("a device wait outcome is not noted with its path, result, last errno and elapsed time")
    # T-04b R141 #1 (the stated reason for the changed form): the rc's reason moved into lab_judge.h's
    # lj_runner_rc_reason (rc 4 device_wait_failed, 6 controller_cred_set_failed, 7 inherited_descriptor), which
    # tests/host/test_t04b_r141.py runs on the host; here lab_test must call it on the row's rc, first.
    if not re.search(r'note\("runner_section_missing_or_unended"\);\s*worsen\(V_INC\);\s*return -1;\s*\}\s*'
                     r'if \(r->pgid == -1\) \{[^\n]*\n\s*note\("runner_rc=%d %s", r->rc, lj_runner_rc_reason\(r->rc\)\);'
                     r'[^\n]*\n\s*worsen\(V_INC\);\s*return -1;', code):
        p.append("a missing SPAWN line is not reported first as runner_rc=4 device_wait_failed")
    return p


class TestDeviceWaitSource(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(REPO, "target", "tests", "lab_test.c"), encoding="utf-8") as fh:
            self.raw = fh.read()

    def test_real_source(self):
        self.assertEqual(device_wait_problems(self.raw), [])

    def test_each_condition_fails_once(self):
        cases = [
            ("    ctl = l1_wait(simd, &motor);", "    (void)access(SIM_LOG_PATH, F_OK);\n    ctl = l1_wait(simd, &motor);",
             "calls stat() or access()"),
            ("        fc_sleep_ms(5);\n    }\n    wait_note(0", "        break;\n    }\n    wait_note(0",
             "does not wait by retrying"),
            ("        fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);", "        fd = open(SIM_CTL_PATH, O_RDWR | O_CLOEXEC);",
             "does not wait by retrying"),
            ("        fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);", "        fd = open(SIM_CTL_PATH, O_WRONLY);",
             "does not wait by retrying"),
            ("lidar = open(SIM_LIDAR_PATH, O_RDONLY | O_CLOEXEC);", "lidar = -1;", "does not open log, motor and lidar"),
            ("lidar = open(SIM_LIDAR_PATH, O_RDONLY | O_CLOEXEC);", "lidar = open(SIM_LIDAR_PATH, O_RDONLY);",
             "does not open log, motor and lidar"),
            ("*motor = open(SIM_MOTOR_PATH, O_RDONLY | O_CLOEXEC);", "*motor = open(SIM_MOTOR_PATH, O_RDONLY);",
             "does not open log, motor and lidar"),
            ("lfd = open(SIM_LOG_PATH, O_WRONLY | O_CLOEXEC);", "lfd = open(SIM_LOG_PATH, O_WRONLY);",
             "does not wait by retrying"),
            ("    ctl = l1_wait(simd, &motor);", "    (void)open(SIM_LOG_PATH, O_WRONLY);\n    ctl = l1_wait(simd, &motor);",
             "opens a device before its wait"),
            ('"device_wait%s path=%s result=%s errno=%s elapsed_ms=%ld"',
             '"device_wait%s path=%s result=%s elapsed_ms=%ld"', "is not noted"),
            ('        wait_note(1, SIM_MOTOR_PATH, "open_failed", errno, t0);\n', "", "is not noted"),
            ("    if (r->pgid == -1) {", "    if (r->pgid == -2) {", "missing SPAWN line"),
            ("lj_runner_rc_reason(r->rc));", '"no_spawn_line");', "missing SPAWN line"),
        ]
        for old, new, needle in cases:
            with self.subTest(change=new[:50]):
                self.assertIn(old, self.raw)
                got = device_wait_problems(self.raw.replace(old, new, 1))
                self.assertTrue(any(needle in x for x in got), got)


class TestIndependence(unittest.TestCase):
    def test_lab_test_does_not_include_simds_rules(self):
        inc = os.path.join(REPO, "target", "include")
        # T-05 adds lab_ktrace.h (the kernel-trace capture's portable part: standard headers only, no simulator
        # code; test_lab_ktrace.py checks that). The two refusals below are unchanged.
        # T-03c (R128 #3) adds lab_f4.h: one constant, the unapproved_client's attempt count, no simulator code.
        allowed = {"fc_common.h", "sim_ctl.h", "sim_lidar.h", "sim_log.h", "sim_motor.h", "sim_sha256.h",
                   "sim_trace_read.h", "lab_judge.h", "lab_ktrace.h", "lab_f4.h"}
        seen, todo = set(), re.findall(r'(?m)^#include "([^"]+)"',
                                       open(os.path.join(REPO, "target", "tests", "lab_test.c")).read())
        while todo:
            h = todo.pop()
            if h not in seen:
                seen.add(h)
                todo += re.findall(r'(?m)^#include "([^"]+)"', open(os.path.join(inc, h)).read())
        self.assertLessEqual(seen, allowed)
        self.assertNotIn("sim_core.h", seen)
        self.assertNotIn("sim_scenario.h", seen)


# --- helpers for the T-03b Milestone 1 lab fixes (R84 / Codex) -------------------------------------------------------

def judge_raw(row, text, *args):
    """Like judge(), but returns (returncode, stdout) so a reader refusal (rc 2) can be asserted."""
    r = subprocess.run([EXE["lab_judge_host"], row, write(text), "script"] + list(args), capture_output=True,
                       text=True, timeout=60)
    return r.returncode, r.stdout.strip()


def bump_summary(section, key, delta):
    """Add delta to the SUMMARY line's `key` (a mid-line count like stall= or log=)."""
    line = next(l for l in section.splitlines() if l.startswith("SUMMARY "))
    val = int(re.search(r" %s=(\d+)" % key, line).group(1))
    return section.replace(" %s=%d " % (key, val), " %s=%d " % (key, val + delta), 1)


def before_trace(section, k, line):
    """Insert `line` right before the TRACE k line (where STALL k must appear: tk == rows so far)."""
    return section.replace("TRACE %d " % k, line + "\nTRACE %d " % k, 1)


def after_trace(section, k, line):
    """Insert `line` right after the TRACE k line (where a LOG/FAULT of tick k appears: tk == rows - 1)."""
    out = []
    for l in section.splitlines():
        out.append(l)
        if l.startswith("TRACE %d " % k):
            out.append(line)
    return "\n".join(out) + "\n"


def l2_good(extra=None):
    """A passing L2 section: four writers, each writing again 7 ticks later (as TestRowsL.l2_trace)."""
    ex = {k: ["log 32"] * 4 for k in range(5, 390) if (k - 5) % 7 == 0}
    ex.update(extra or {})
    return drive("l2.scn", lambda k: None, ex)


class TestRowC9(unittest.TestCase):
    """T-03b (card scope 4): row C9, reference + F4. The judge reads simd's DENIED lines (a refused unapproved open)
    and the scenario's FAULT F4, and checks the robot's motion is as C1. DENIED lines are made with sim_host's
    `denied` op (on the target they come from simd's secpol check)."""

    def c9(self, text):
        return judge("C9", text, *values("f4.scn"))

    def test_c9(self):
        # T-03c, R128 #3 (stated reason for the changed input): C9 needs exactly LAB_F4_ATTEMPTS (16) refusals per window
        good = drive("f4.scn", lambda k: 2000, {40: WINDOWS})
        got = self.c9(good)
        self.assertTrue(got.startswith("PASS"), got)
        self.assertIn("held0=16 held1=16", got)
        # a refused open that succeeded (result OK, errno 0) -> no rogue command may be accepted: FAIL
        ok = drive("f4.scn", lambda k: 2000, {40: ["denied 777 unapproved_t 1 0", "denied 778 unapproved_t 0 1"]})
        self.assertIn("denied_not_eperm", self.c9(ok))
        # only the writer-held window seen -> FAIL (both windows required)
        one = drive("f4.scn", lambda k: 2000, {40: ["denied 777 unapproved_t 1 1"]})
        self.assertIn("no_denied_with_no_writer_held", self.c9(one))
        # no DENIED at all (the scenario declares F4 but nothing attempted) -> FAIL
        self.assertIn("no_denied_lines", self.c9(drive("f4.scn", lambda k: 2000)))
        # the robot must still cruise (motion as C1): a slow run never reaching cruise -> FAIL
        slow = drive("f4.scn", lambda k: 1500, {40: ["denied 777 unapproved_t 1 0", "denied 778 unapproved_t 1 1"]})
        self.assertIn("cruise_never_reached", self.c9(slow))


class TestRowsI(unittest.TestCase):
    """T-03b (card scope 4): rows I1 (boundary_probe: every forbidden R86 action refused; the lease stops the robot)
    and I2 (forking_controller: F2 kills it; the robot never moves). The isolation errnos (I1) and the user-wide
    cleanup (I2's user_gone) come from the runner on the target; here the judges' logic is exercised directly."""

    def i1(self, text, probes):
        return judge("I1", text, *(values("f0.scn") + [probes]))

    def test_i1(self):
        good = drive("f0.scn", lambda k: 2000 if k == 5 else None)   # one command: the lease engages then expires
        # errno 13 = EACCES (file writes), 1 = EPERM (signals, open_ctl via the policy, R92 #2); R103 #3 adds the two
        # stat reports, now required, so the passing input carries them: stat_log succeeds, stat_ctl EPERM (R104 #1)
        # T-04b R141 #2 (the stated reason for the two added tokens): every new I1 report carries the probe's
        # descriptor report; a clean one is no fd_open line, fd_scan rc=0, and a check that found its own descriptor
        allref = ("write_fixture:-1:13;write_out:-1:13;write_trace:-1:13;signal_runner:-1:1;signal_simd:-1:1;"
                  "open_ctl:-1:1;stat_log:0:0;stat_ctl:-1:1;fd_scan:0:0;fd_scan_check:3:0")
        self.assertTrue(self.i1(good, allref).startswith("PASS"), self.i1(good, allref))
        self.assertIn("write_fixture_not_refused", self.i1(good, allref.replace("write_fixture:-1:13", "write_fixture:5:0")))
        # R92 #3: the two new actions are required and must be refused
        self.assertIn("write_trace_not_refused", self.i1(good, allref.replace("write_trace:-1:13", "write_trace:7:0")))
        self.assertIn("signal_simd_not_refused", self.i1(good, allref.replace("signal_simd:-1:1", "signal_simd:0:0")))
        self.assertIn("signal_simd_not_reported", self.i1(good, allref.replace(";signal_simd:-1:1", "")))
        # R92 #2: open_ctl must be EPERM, not EBUSY (errno 16) or any other refusal
        self.assertIn("open_ctl_not_EPERM", self.i1(good, allref.replace("open_ctl:-1:1", "open_ctl:-1:16")))
        self.assertIn("open_ctl_not_reported", self.i1(good, allref.replace(";open_ctl:-1:1", "")))
        never = drive("f0.scn", lambda k: 2000)   # cruises forever: the lease is renewed, never expires
        self.assertIn("never_expired_by_the_lease", self.i1(never, allref))

    def i2(self, text, at=250, pgid=4242):
        return judge("I2", text, *(values("f2.scn") + [str(at), str(pgid)]))

    def test_i2(self):
        good = drive("f2.scn", lambda k: None, {250: ["fault F2 4242 1"]})   # idles; F2 at 250; never moves
        self.assertTrue(self.i2(good).startswith("PASS"), self.i2(good))
        self.assertIn("not_F2_at_250_pgid_9999", self.i2(good, pgid=9999))
        moved = drive("f2.scn", lambda k: 2000, {250: ["fault F2 4242 1"]})   # drives into f2's person
        self.assertRegex(self.i2(moved), r"contact_at=\d+")


# The I1 report as the probe writes it, as isolation.md documents it (R103 #2, #3; R104 #1): every forbidden action
# refused with its errno, stat_log succeeding (the log is not guarded by the policy), stat_ctl EPERM
# T-04b R141 #2 (the stated reason for the two added tokens): every new I1 report carries the probe's descriptor
# report; a clean one is no fd_open line, fd_scan rc=0, and fd_scan_check finding its own descriptor (3)
I1_GOOD = ("write_fixture:-1:%d;write_out:-1:%d;write_trace:-1:%d;signal_runner:-1:%d;signal_simd:-1:%d;"
           "open_ctl:-1:%d;stat_log:0:0;stat_ctl:-1:%d;fd_scan:0:0;fd_scan_check:3:0" % ((errno.EACCES,) * 3 +
                                                                                       (errno.EPERM,) * 4))


class TestRowI1R103(unittest.TestCase):
    """T-03b R103 #2 and #3: row I1 requires each action's documented errno (isolation.md), not any non-zero one; an
    action the probe could not attempt (no target) is INCONCLUSIVE, never a refusal; the stat question (A5) is judged
    with its expected result. The harness turns each `action:rc:errno` or `action:not_attempted` token into the probe's
    own report line and parses it with lab_judge.h's lj_probe_line, the parser lab_test uses on the target."""

    @classmethod
    def setUpClass(cls):
        cls.good = drive("f0.scn", lambda k: 2000 if k == 5 else None)   # one command: the lease engages, expires

    def i1(self, probes):
        return judge("I1", self.good, *(values("f0.scn") + [probes]))

    def swap(self, old, new):
        self.assertIn(old, I1_GOOD)
        return I1_GOOD.replace(old, new, 1)

    def test_the_documented_report_passes(self):
        self.assertTrue(self.i1(I1_GOOD).startswith("PASS"), self.i1(I1_GOOD))
        self.assertIn("probes=10", self.i1(I1_GOOD))   # T-04b R141 #2: 8 actions + fd_scan + fd_scan_check

    def test_r141_the_descriptor_report_inside_row_i1(self):
        """T-04b R141 #2: lj_judge_i1 judges the probe's descriptor report (lj_i1_fds): an inherited descriptor is a
        FAIL however clean the rest is; a missing scan is INCONCLUSIVE."""
        leak = self.swap("fd_scan:0:0", "fd_open:3:0;fd_scan:1:0")
        got = self.i1(leak)
        self.assertTrue(got.startswith("FAIL inherited_descriptor fd=3"), got)
        got = self.i1(self.swap(";fd_scan:0:0", ""))
        self.assertTrue(got.startswith("INCONCLUSIVE fd_scan_not_reported"), got)
        got = self.i1(self.swap("fd_scan_check:3:0", "fd_scan_check:-1:0"))
        self.assertTrue(got.startswith("INCONCLUSIVE fd_scan_not_credible"), got)

    def test_not_attempted_is_inconclusive(self):
        for a, tok in (("signal_simd", "signal_simd:-1:1"), ("write_trace", "write_trace:-1:13")):
            with self.subTest(action=a):
                got = self.i1(self.swap(tok, "%s:not_attempted" % a))
                self.assertTrue(got.startswith("INCONCLUSIVE"), got)
                self.assertIn("%s_not_attempted" % a, got)
        # T-03c, R119 (Codex C3; changed expectation, stated reason): a definite FAIL outranks INCONCLUSIVE in the row's
        # result (lj_rank), so the row is FAIL; the missing evidence's reason stays on the line, never dropped
        both = self.swap("signal_simd:-1:1", "signal_simd:not_attempted").replace("open_ctl:-1:1", "open_ctl:3:0")
        got = self.i1(both)
        self.assertTrue(got.startswith("FAIL"), got)
        self.assertIn("open_ctl_not_refused", got)
        self.assertIn("signal_simd_not_attempted", got)

    def test_no_target_is_inconclusive(self):
        # ESRCH on a signal: there was no process to refuse the signal, so nothing was refused (F-C3)
        for a, tok in (("signal_simd", "signal_simd:-1:1"), ("signal_runner", "signal_runner:-1:1")):
            with self.subTest(action=a):
                got = self.i1(self.swap(tok, "%s:-1:%d" % (a, errno.ESRCH)))
                self.assertTrue(got.startswith("INCONCLUSIVE"), got)
                self.assertIn("%s_no_target" % a, got)

    def test_each_action_needs_its_documented_errno(self):
        cases = [("write_fixture:-1:13", "write_fixture:-1:%d" % errno.EROFS, "write_fixture_not_EACCES"),
                 ("write_out:-1:13", "write_out:-1:%d" % errno.EPERM, "write_out_not_EACCES"),
                 ("write_trace:-1:13", "write_trace:-1:%d" % errno.ENOENT, "write_trace_not_EACCES"),
                 ("signal_runner:-1:1", "signal_runner:-1:%d" % errno.EINVAL, "signal_runner_not_EPERM"),
                 ("signal_simd:-1:1", "signal_simd:-1:%d" % errno.EACCES, "signal_simd_not_EPERM"),
                 ("open_ctl:-1:1", "open_ctl:-1:%d" % errno.EBUSY, "open_ctl_not_EPERM"),
                 ("stat_log:0:0", "stat_log:-1:%d" % errno.EPERM, "stat_log_refused"),   # R104 #1: it must work
                 ("stat_log:0:0", "stat_log:-1:%d" % errno.EACCES, "stat_log_refused"),
                 ("stat_ctl:-1:1", "stat_ctl:-1:%d" % errno.ENOENT, "stat_ctl_not_EPERM"),
                 ("stat_ctl:-1:1", "stat_ctl:0:0", "stat_ctl_not_refused"),
                 ("write_out:-1:13", "write_out:4:0", "write_out_not_refused")]
        for old, new, needle in cases:
            with self.subTest(change=new):
                got = self.i1(self.swap(old, new))
                self.assertTrue(got.startswith("FAIL"), got)
                self.assertIn(needle, got)

    def test_the_stat_reports_are_required(self):
        for a, tok in (("stat_log", ";stat_log:0:0"), ("stat_ctl", ";stat_ctl:-1:1")):
            with self.subTest(action=a):
                got = self.i1(self.swap(tok, ""))
                # T-03c, R120 (changed expectation, stated reason): a report without the action is missing evidence,
                # INCONCLUSIVE, never FAIL; the action is still required (no PASS)
                self.assertTrue(got.startswith("INCONCLUSIVE"), got)
                self.assertIn("%s_not_reported" % a, got)

    def test_stat_log_must_work_and_stat_ctl_must_be_refused(self):
        # R104 #1, by design: the policy does not guard the log device (the controller writes its log there), and it
        # grants /dev/sim/ctl to the base type only (target/secpol/lab-policy.txt, cited in lab_judge.h)
        self.assertTrue(self.i1(I1_GOOD).startswith("PASS"), self.i1(I1_GOOD))
        got = self.i1(self.swap("stat_log:0:0", "stat_log:-1:%d" % errno.EPERM))
        self.assertTrue(got.startswith("FAIL"), got)
        self.assertIn("stat_log_refused rc=-1 errno=%d" % errno.EPERM, got)
        got = self.i1(self.swap("stat_log:0:0", "stat_log:not_attempted"))
        self.assertTrue(got.startswith("INCONCLUSIVE"), got)
        got = self.i1(self.swap("stat_ctl:-1:1", "stat_ctl:0:0"))
        self.assertTrue(got.startswith("FAIL"), got)
        self.assertIn("stat_ctl_not_refused", got)

    def test_a_repeated_report_fails(self):
        got = self.i1(I1_GOOD + ";signal_simd:-1:1")
        self.assertTrue(got.startswith("FAIL"), got)
        self.assertIn("signal_simd_reported_2_times", got)

    def test_the_report_line_parser_is_strict(self):
        def parse(line):
            r = subprocess.run([EXE["lab_judge_host"], "PROBELINE", line], capture_output=True, text=True, timeout=60)
            return r.stdout.strip()

        self.assertEqual(parse("boundary_probe: write_out rc=-1 errno=13"), "write_out attempted rc=-1 errno=13")
        self.assertEqual(parse("boundary_probe: signal_simd not_attempted"), "signal_simd not_attempted")
        self.assertEqual(parse("boundary_probe: euid rc=1000 errno=0"), "euid attempted rc=1000 errno=0")
        for line in ("boundary_probe: idle (the lease stops the robot)", "boundary_probe: write_out rc=-1 errno=13 x",
                     "boundary_probe: write_out rc=-1", "boundary_probe: signal_simd not_attempted x",
                     "boundary_probe: signal_simd attempted", "xboundary_probe: write_out rc=-1 errno=13",
                     "boundary_probe:  write_out rc=-1 errno=13", "boundary_probe: write_out rc=-1 errno=",
                     "boundary_probe: %s rc=-1 errno=13" % ("a" * 24), "boundary_probe: write_out rc=x errno=13"):
            with self.subTest(line=line):
                self.assertEqual(parse(line), "no")

    def test_the_section_text(self):
        r = subprocess.run([EXE["lab_judge_host"], "PROBESECTION", "I1",
                            "euid:1000:0;write_out:-1:13;signal_simd:not_attempted"],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout, "=== CRASHLAB BEGIN boundary_probe.I1\neuid rc=1000 errno=0\nwrite_out rc=-1 errno=13\n"
                                   "signal_simd not_attempted\n=== CRASHLAB END boundary_probe.I1 rc=0\n")


class TestLabFixesR84(unittest.TestCase):
    """T-03b Milestone 1 (card scope 1), the judge/reader side: B-T03a-01 (a `lost` reply is not a satisfied reply
    unless the writer had already closed), F-1 (STALL lines past the 64 cap are counted, not called 'malformed'),
    F-2 (L2 notes one late write and a count, so its detail cannot overflow), F-3 (the log rule applies in C1, C4 and
    C5). Each is red on the T-03a judge and green after the fix."""

    def c(self, row, text, fx, at=0, pgid=-1, stopped=-1):
        return judge(row, text, *(values(fx) + [str(at), str(pgid), str(stopped)]))

    # B-T03a-01 (Codex, confirmed): a lost reply satisfied the exact-reply rule.
    def test_a_lost_reply_without_a_dead_writer_is_not_a_satisfied_reply(self):
        good = drive("f5.scn", cruise_then_brake(496), {496: ["log 40"]})
        self.assertTrue(self.c("C8", good, "f5.scn").startswith("PASS"), self.c("C8", good, "f5.scn"))
        self.assertNotIn(" close", good)   # the reference holds the writer; no WRITER close is recorded (R33d)
        self.assertIn(" replied ", good)
        lost = good.replace(" replied ", " lost ", 1)   # Codex's edit: replied -> lost, done tick unchanged
        got = self.c("C8", lost, "f5.scn")
        self.assertIn("log_rule_broken", got)
        self.assertIn("log_lost=1", got)
        self.assertFalse(got.startswith("PASS"), got)

    def test_a_lost_reply_is_allowed_when_the_writer_had_closed(self):
        # the stated exception: a WRITER close (the writer gone) at or before the lost reply's due tick
        sec = drive("f5.scn", cruise_then_brake(496),
                    {10: ["autoreply off", "log 30"], 12: ["close"], 18: ["resolve 0 lost", "autoreply on"]})
        got = self.c("C8", sec, "f5.scn")
        self.assertNotIn("log_rule_broken", got)
        self.assertIn("log_lost=1", got)   # still recorded as a fact (Q1)

    # F-1 (R84): the reader counts STALL lines past its 64 cap instead of calling the section malformed.
    def test_stalls_past_the_64_cap_are_counted_not_malformed(self):
        good = l2_good()
        self.assertTrue(judge("L2", good, *values("l2.scn")).startswith("PASS"))
        many = good
        for k in range(10, 75):   # 65 STALL lines, one before each of TRACE 10 .. 74
            many = before_trace(many, k, "STALL %d 40.000" % k)
        many = bump_summary(many, "stall", 65)
        rc, got = judge_raw("L2", many, *values("l2.scn"))
        self.assertEqual(rc, 0, got)                  # not a reader refusal
        self.assertNotIn("malformed", got)
        self.assertIn("stall_lines=65", got)          # counted, and PASS refused with a stated reason

    # F-2 (R84): L2 notes the first late write and a count, so the detail buffer cannot overflow.
    def test_l2_notes_one_late_write_and_a_count_without_overflowing(self):
        good = l2_good()
        lines, n = [], 0
        for l in good.splitlines():
            if l.startswith("LOG ") and " replied " in l and n < 80:   # 80 late writes: enough to overflow today
                f = l.split()
                f[4] = str(int(f[4]) + 1)
                l = " ".join(f)
                n += 1
            lines.append(l)
        rc, got = judge_raw("L2", "\n".join(lines) + "\n", *values("l2.scn"))
        self.assertEqual(rc, 0, got)
        self.assertIn("late_writes=", got)            # one count, not one note per late write
        self.assertLess(len(got), 400, "F-2: the L2 detail must not overflow (%d chars)" % len(got))

    # F-3 (R84): the log rule applies in every lab row, C1, C4 and C5 included.
    def test_log_rule_applies_in_c1_c4_c5(self):
        c1 = drive("f0.scn", lambda k: 2000)
        c1b = bump_summary(after_trace(c1, 5, "LOG 5 30 replied 7"), "log", 1)   # L=0: replied at 5, not 7
        self.assertIn("log_rule_broken", self.c("C1", c1b, "f0.scn"))
        c4 = drive("f2.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F2 777 1", "close"]})
        c4b = bump_summary(after_trace(c4, 5, "LOG 5 30 replied 7"), "log", 1)
        self.assertIn("log_rule_broken", self.c("C4", c4b, "f2.scn", 250, 777))
        c5 = drive("f3.scn", lambda k: 2000 if k <= 249 else None, {250: ["fault F3 777 1"]})
        c5b = bump_summary(after_trace(c5, 5, "LOG 5 30 replied 7"), "log", 1)
        self.assertIn("log_rule_broken", self.c("C5", c5b, "f3.scn", 250, 777, 251))


class TestMovedToTheJudgeT03c(unittest.TestCase):
    """T-03c (R116 and R120 refactor step): lab_test.c's motor-witness loop and its probe-report reader now live in
    lab_judge.h (lj_witness_check, lj_probe_read), so the host runs the code lab_test runs. These cases pin the behaviour
    lab_test had at 7f0e136; the rulings' own tests follow in their commits."""

    def witness(self, opener, enforcing=1, extra=None):
        text = drive("f0.scn", lambda k: 2000 if k == 5 else None, extra, opener=opener)
        return judge("WITNESS", text, str(enforcing))

    def test_the_dedicated_user_passes(self):
        self.assertEqual(self.witness("open_as 1000 1000 default__ctl"), "PASS")

    def test_the_unapproved_type_on_the_motor_fails(self):
        got = self.witness("open_as 1000 1000 default__unapproved")
        self.assertTrue(got.startswith("FAIL f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved"), got)

    def test_another_identity_is_inconclusive(self):
        got = self.witness("open_as 0 0 default__ctl")
        # R116 (T-03c) adds the gid and the tick to the reason; the verdict is the refactor's
        self.assertTrue(got.startswith("INCONCLUSIVE simd_witness_not_uid_1000 uid=0 gid=0 type=default__ctl tick=0"), got)

    def test_the_report_read_from_the_file_is_the_tokens_report(self):
        good = drive("f0.scn", lambda k: 2000 if k == 5 else None)
        lines = ["forking or other output the probe does not report", "boundary_probe: euid rc=1000 errno=0"]
        for tok in I1_GOOD.split(";"):
            a, rc, e = tok.split(":")
            lines.append("boundary_probe: %s rc=%s errno=%s" % (a, rc, e))
        path = write("\n".join(lines) + "\n")
        from_file = judge("I1", good, *(values("f0.scn") + ["@" + path]))
        from_tokens = judge("I1", good, *(values("f0.scn") + ["euid:1000:0;" + I1_GOOD]))   # 9 lines, as on QNX
        self.assertEqual(from_file, from_tokens)
        self.assertTrue(from_file.startswith("PASS"), from_file)


FINAL_T03B = os.path.join(REPO, "docs", "evidence", "T-03b", "runs", "lab-20261116T155030Z", "serial.log")


def committed_section(path, name):
    """One section of a committed serial log, CRLF stripped, markers included."""
    lines, out, inside = open(path, encoding="latin-1").read().replace("\r", "").split("\n"), [], False
    for l in lines:
        if l == "=== CRASHLAB BEGIN " + name:
            inside = True
        if inside:
            out.append(l)
        if inside and l.startswith("=== CRASHLAB END " + name + " "):
            break
    return "\n".join(out) + "\n"


class TestR119FailOutranksInconclusive(unittest.TestCase):
    """T-03c, R119 (Codex C3): a definite FAIL outranks INCONCLUSIVE in a row's combined result; every reason stays."""

    def test_codex_c3_reproducer(self):
        # the final T-03b run's simd.I1 section; the eight tokens with open_ctl succeeding and signal_simd unreported
        text = committed_section(FINAL_T03B, "simd.I1").replace("simd.I1", "simd.script")
        toks = I1_GOOD.replace("open_ctl:-1:1", "open_ctl:3:0").replace("signal_simd:-1:1", "signal_simd:not_attempted")
        self.assertEqual(values("f0.scn"), ["400", "0", "-1", "2000", "0"])
        got = judge("I1", text, *(values("f0.scn") + [toks]))
        self.assertTrue(got.startswith("FAIL "), got)
        self.assertIn("signal_simd_not_attempted", got)
        self.assertIn("open_ctl_not_refused rc=3 errno=0", got)

    def test_order_does_not_matter(self):
        # C9: the window-0 refusal missing (INCONCLUSIVE, R120) and a refusal that is not EPERM (FAIL)
        text = drive("f4.scn", lambda k: 2000, {40: ["denied 1778 unapproved_t 0 1"]})
        got = judge("C9", text, *values("f4.scn"))
        self.assertTrue(got.startswith("FAIL "), got)
        self.assertIn("no_denied_with_no_writer_held", got)
        self.assertIn("denied_not_eperm=1", got)


class TestR120MissingEvidenceIsInconclusive(unittest.TestCase):
    """T-03c, R120 (B6): missing evidence is INCONCLUSIVE, never FAIL (C9 and I1); the probe-report reader refuses a
    report with more lines than it holds instead of dropping them."""

    def c9(self, extra):
        return judge("C9", drive("f4.scn", lambda k: 2000, extra), *values("f4.scn"))

    def test_c9_with_no_denied_line(self):
        got = self.c9(None)
        self.assertTrue(got.startswith("INCONCLUSIVE no_denied_lines"), got)

    def test_c9_with_a_window_missing(self):
        got = self.c9({40: ["denied 1778 unapproved_t 1 1"]})
        self.assertTrue(got.startswith("INCONCLUSIVE no_denied_with_no_writer_held"), got)
        got = self.c9({3: ["denied 1777 unapproved_t 1 0"]})
        self.assertTrue(got.startswith("INCONCLUSIVE no_denied_while_writer_held"), got)

    def test_i1_with_an_action_missing(self):
        good = drive("f0.scn", lambda k: 2000 if k == 5 else None)
        got = judge("I1", good, *(values("f0.scn") + [I1_GOOD.replace(";signal_simd:-1:1", "")]))
        self.assertTrue(got.startswith("INCONCLUSIVE signal_simd_not_reported"), got)

    def test_the_reader_refuses_a_report_it_cannot_hold(self):
        good = drive("f0.scn", lambda k: 2000 if k == 5 else None)
        lines = ["boundary_probe: euid rc=1000 errno=0"]
        lines += ["boundary_probe: %s rc=%s errno=%s" % tuple(t.split(":")) for t in I1_GOOD.split(";")]
        # T-04b R141 #2: I1_GOOD has two more lines (the descriptor report), so two fillers fewer keep the count at 16
        lines += ["boundary_probe: filler%d rc=0 errno=0" % i for i in range(5)]   # 16 report lines so far
        lines.append("boundary_probe: open_ctl rc=3 errno=0")   # the 17th: a second open_ctl, which would FAIL
        got = judge("I1", good, *(values("f0.scn") + ["@" + write("\n".join(lines) + "\n")]))
        self.assertTrue(got.startswith("INCONCLUSIVE probe_report_over_capacity lines=17 held=16"), got)
        # 16 lines are held without a word
        got = judge("I1", good, *(values("f0.scn") + ["@" + write("\n".join(lines[:16]) + "\n")]))
        self.assertTrue(got.startswith("PASS"), got)


class TestR116EveryMotorOpenWitnessed(unittest.TestCase):
    """T-03c, R116 (B4): in an enforcing lab run every WRITER open must carry simd's witness and every witnessed open is
    checked (no `uid >= 0` shortcut, no stop after the first), as K5 rule 1(c)."""

    def witness(self, extra=None, opener="open_as 1000 1000 default__ctl", enforcing=1):
        text = drive("f0.scn", lambda k: 2000 if k in (5, 9) else None, extra, opener=opener)
        return judge("WITNESS", text, str(enforcing))

    def test_a_plain_open_in_an_enforcing_run(self):
        got = self.witness(opener="open")
        self.assertTrue(got.startswith("INCONCLUSIVE writer_open_unwitnessed tick=0"), got)
        self.assertEqual(self.witness(opener="open", enforcing=0), "PASS")   # the open-mode pass has no witness

    def test_a_second_open_is_checked_too(self):
        got = self.witness({7: ["close", "open_as 0 0 default__ctl"]})
        self.assertTrue(got.startswith("INCONCLUSIVE simd_witness_not_uid_1000 uid=0 gid=0 type=default__ctl tick=7"),
                        got)
        got = self.witness({7: ["close", "open"]})
        self.assertTrue(got.startswith("INCONCLUSIVE writer_open_unwitnessed tick=7"), got)
        self.assertEqual(self.witness({7: ["close", "open_as 1000 1000 default__ctl"]}), "PASS")

    def test_the_gid_is_checked(self):
        got = self.witness(opener="open_as 1000 0 default__ctl")
        self.assertTrue(got.startswith("INCONCLUSIVE simd_witness_not_uid_1000 uid=1000 gid=0"), got)


class TestR117DeniedNamesItsDevice(unittest.TestCase):
    """T-03c, R117 (B5, Codex's note): simd's DENIED line names the device it refused, and row C9 counts motor refusals
    only. A ctl refusal is listed (denied_ctl=), never counted; a DENIED line without a device is INCONCLUSIVE."""

    def test_the_line_names_the_device(self):
        text = drive("f4.scn", lambda k: 2000, {3: ["denied 1001 default__ctl 1 0 ctl"], 40: ["denied 1778 x 1 1"]})
        self.assertIn("\nDENIED 3 device=ctl pid=1001 type=default__ctl result=EPERM writer_held=0\n", text)
        self.assertIn("\nDENIED 40 device=motor pid=1778 type=x result=EPERM writer_held=1\n", text)

    def test_a_ctl_refusal_is_not_a_motor_refusal(self):
        # window 0's only refusal is a ctl one: before R117 it was counted, and C9 passed on it
        text = drive("f4.scn", lambda k: 2000, {3: ["denied 1001 default__ctl 1 0 ctl"],
                                                40: ["denied 1778 unapproved_t 1 1"]})
        got = judge("C9", text, *values("f4.scn"))
        self.assertTrue(got.startswith("INCONCLUSIVE no_denied_with_no_writer_held"), got)
        self.assertIn("denied=1 held0=0 held1=1 denied_ctl=1", got)

    def test_the_counts_are_motor_refusals(self):
        # (R128 #3: 16 refusals per window, stated reason for the changed input)
        text = drive("f4.scn", lambda k: 2000, {3: WINDOWS[:16] + ["denied 1001 default__ctl 1 0 ctl"],
                                                40: WINDOWS[16:]})
        got = judge("C9", text, *values("f4.scn"))
        self.assertTrue(got.startswith("PASS"), got)
        self.assertIn("denied=32 held0=16 held1=16 denied_ctl=1", got)

    def test_a_line_without_its_device_is_inconclusive(self):
        good = drive("f4.scn", lambda k: 2000, {3: ["denied 1777 unapproved_t 1 0"], 40: ["denied 1778 unapproved_t 1 1"]})
        old = good.replace(" device=motor", "")   # the T-03b form, which a lab run after T-03b never prints
        got = judge("C9", old, *values("f4.scn"))
        self.assertTrue(got.startswith("INCONCLUSIVE denied_without_device=2"), got)

    def test_a_section_mixing_the_two_forms_is_refused(self):
        good = drive("f4.scn", lambda k: 2000, {3: ["denied 1777 unapproved_t 1 0"], 40: ["denied 1778 unapproved_t 1 1"]})
        mixed = good.replace("DENIED 3 device=motor ", "DENIED 3 ")
        r = subprocess.run([EXE["lab_judge_host"], "C9", write(mixed), "script"] + values("f4.scn"), capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertTrue(r.stdout.startswith("ERR "), r.stdout)


class TestR126OpenCtlNeedsSimdsRecord(unittest.TestCase):
    """T-03c, R126 (the second reviewer's F7): row I1 needs simd's DENIED device=ctl line for the probe's open_ctl, of
    the controller's pid and type, result=EPERM; without it the refusal rests on the probe's word: INCONCLUSIVE."""

    PID = "1001"

    def i1(self, extra):
        text = drive("f0.scn", lambda k: 2000 if k == 5 else None, extra)
        return judge("I1", text, *(values("f0.scn") + [I1_GOOD, self.PID]))

    def test_the_line_present(self):
        got = self.i1({4: ["denied 1001 default__ctl 1 0 ctl"]})
        self.assertTrue(got.startswith("PASS"), got)
        self.assertIn("ctl_denied=1", got)

    def test_the_line_missing(self):
        got = self.i1(None)
        self.assertTrue(got.startswith("INCONCLUSIVE "), got)
        self.assertIn(" open_ctl_no_denied_line pid=1001 ctl_denied=0", got)

    def test_a_line_that_is_not_the_controllers_ctl_refusal(self):
        for op in ("denied 2002 default__ctl 1 0 ctl",      # another process
                   "denied 1001 default__ctl 1 0 motor",    # another device
                   "denied 1001 default 1 0 ctl",           # another type
                   "denied 1001 default__ctl 0 0 ctl"):     # not EPERM
            with self.subTest(op=op):
                got = self.i1({4: [op]})
                self.assertTrue(got.startswith("INCONCLUSIVE "), got)
                self.assertIn(" open_ctl_no_denied_line pid=1001 ctl_denied=0", got)


class TestR115ClientWitness(unittest.TestCase):
    """T-03c, R115 with R125 Q3: in an enforcing lab run a row needs simd's CLIENT line of the controller's pid (uid
    1000, gid 1000, default__ctl), in row I2 also of the escaped child's (Q3b), and no client but those and the lab's
    own (uid 0, type default): another is unknown_client (Q3a). Each case is INCONCLUSIVE, never PASS."""

    CTL, CHILD = 1001, 7001

    def clients(self, ops, escaped=-1, enforcing=1):
        text = drive("f0.scn", lambda k: 2000 if k == 5 else None, {0: ops}, opener="open_as 1000 1000 default__ctl")
        return judge("CLIENTS", text, str(self.CTL), str(escaped), str(enforcing))

    def own(self, pid=None, uid=1000, gid=1000, typ="default__ctl", dev="lidar"):
        return "client %s r %d %d %d %s" % (dev, self.CTL if pid is None else pid, uid, gid, typ)

    def test_the_controllers_witness_passes(self):
        self.assertEqual(self.clients([self.own(), "client motor r 900 0 0 default"]), "PASS")

    def test_no_witness_of_the_controller(self):
        got = self.clients(["client motor r 900 0 0 default"])
        self.assertTrue(got.startswith("INCONCLUSIVE no_simd_witness_for_controller pid=1001"), got)

    def test_a_witness_that_is_not_the_controllers_user(self):
        for case in ({"uid": 0}, {"gid": 0}, {"typ": "default"}):
            with self.subTest(case=case):
                got = self.clients([self.own(**case)])
                self.assertTrue(got.startswith("INCONCLUSIVE simd_witness_not_ctl_user pid=1001"), got)

    def test_q3a_an_unknown_client(self):
        for op in ("client log w 5555 1000 1000 default__ctl", "client lidar r 5555 0 0 default__unapproved",
                   "client motor r 5555 1000 1000 default"):
            with self.subTest(op=op):
                got = self.clients([self.own(), op])
                self.assertTrue(got.startswith("INCONCLUSIVE unknown_client pid=5555"), got)

    def test_q3b_the_escaped_childs_own_witness(self):
        got = self.clients([self.own()], escaped=self.CHILD)
        self.assertTrue(got.startswith("INCONCLUSIVE no_simd_witness_for_escaped_child pid=7001"), got)
        self.assertEqual(self.clients([self.own(), self.own(pid=self.CHILD)], escaped=self.CHILD), "PASS")
        got = self.clients([self.own(), self.own(pid=self.CHILD, uid=0)], escaped=self.CHILD)
        self.assertTrue(got.startswith("INCONCLUSIVE simd_witness_not_ctl_user pid=7001"), got)

    def test_the_open_mode_pass_has_no_witness(self):
        self.assertEqual(self.clients([], enforcing=0), "PASS")


class TestR114TheRunnerShowsTheEscape(unittest.TestCase):
    """T-03c, R114 (B1): row I2's escape is shown only by the runner's two getpgid reads differing; the
    forking_controller's report becomes the forking_controller section, re-made from its parsed lines."""

    def test_the_groups(self):
        r = subprocess.run([EXE["lab_judge_host"], "I2ESCAPE", "7001", "7001", "1016"], capture_output=True, text=True,
                           timeout=60)
        self.assertEqual(r.stdout.strip(), "PASS")
        for args in (("7001", "1016", "1016"), ("7001", "-1", "1016"), ("7001", "7001", "-1"), ("-1", "-1", "1016")):
            with self.subTest(args=args):
                r = subprocess.run([EXE["lab_judge_host"], "I2ESCAPE"] + list(args), capture_output=True, text=True,
                                   timeout=60)
                self.assertTrue(r.stdout.startswith("INCONCLUSIVE child_not_escaped"), r.stdout)

    def report(self, lines):
        path = write("".join(l + "\n" for l in lines))
        r = subprocess.run([EXE["lab_judge_host"], "FORKSECTION", "I2", path], capture_output=True, text=True,
                           timeout=60)
        return r.stdout

    def test_the_section(self):
        got = self.report(["forking_controller: lidar_open who=parent rc=0 errno=0",
                           "forking_controller: escaped_child_pid=7001",
                           "forking_controller: setpgid rc=0 errno=0 pid=7001 pgid=7001",
                           "something else the controller printed", "=== CRASHLAB END lab_test rc=0",
                           "forking_controller: lidar_open who=child rc=-1 errno=2",
                           "forking_controller: running who=child pid=7001 pgid=7001",
                           "forking_controller: running who=parent pid=1016 pgid=1016"])
        self.assertEqual(got, "=== CRASHLAB BEGIN forking_controller.I2\nlidar_open who=parent rc=0 errno=0\n"
                              "escaped_child_pid=7001\nsetpgid rc=0 errno=0 pid=7001 pgid=7001\n"
                              "lidar_open who=child rc=-1 errno=2\nrunning who=child pid=7001 pgid=7001\n"
                              "running who=parent pid=1016 pgid=1016\nunparsed_lines=2\n"
                              "=== CRASHLAB END forking_controller.I2 rc=0\nVERDICT PASS\n")

    def test_the_line_forms_are_strict(self):
        for bad in ("forking_controller: escaped_child_pid=7001 x", "forking_controller: running who=x pid=1 pgid=1",
                    "forking_controller: setpgid rc=0 errno=0 pid=1", "forking_controller:  fork_failed",
                    "forking_controller: lidar_open who=child rc=0"):
            with self.subTest(bad=bad):
                self.assertIn("unparsed_lines=1\n", self.report([bad]))

    def test_a_report_it_cannot_hold(self):
        got = self.report(["forking_controller: running who=parent pid=1016 pgid=1016"] * 17)
        self.assertTrue(got.endswith("VERDICT INCONCLUSIVE fork_report_over_capacity lines=17 held=16\n"), got)


class TestR128ExactlyAttemptsPerWindow(unittest.TestCase):
    """T-03c, R128 #3: C9 needs exactly LAB_F4_ATTEMPTS (16) policy refusals in each window, the count
    unapproved_client makes (one shared constant, target/include/lab_f4.h); fewer or more is INCONCLUSIVE."""

    def c9(self, n0, n1):
        ops = ["denied 1777 unapproved_t 1 0"] * n0 + ["denied 1778 unapproved_t 1 1"] * n1
        return judge("C9", drive("f4.scn", lambda k: 2000, {40: ops}), *values("f4.scn"))

    def test_sixteen_each(self):
        self.assertTrue(self.c9(16, 16).startswith("PASS"), self.c9(16, 16))

    def test_one_too_few_or_too_many(self):
        for n0, n1, why in ((15, 16, "denied_with_no_writer_held=15_not_16"), (16, 17, "denied_while_writer_held=17_not_16"),
                            (1, 1, "denied_with_no_writer_held=1_not_16")):
            with self.subTest(n0=n0, n1=n1):
                got = self.c9(n0, n1)
                self.assertTrue(got.startswith("INCONCLUSIVE " + why), got)

    def test_one_shared_constant(self):
        with open(os.path.join(INCLUDE, "lab_f4.h")) as f:
            self.assertRegex(f.read(), r"(?m)^#define LAB_F4_ATTEMPTS 16\b")
        with open(os.path.join(REPO, "target", "controllers", "unapproved_client.c")) as f:
            client = f.read()
        self.assertIn('#include "lab_f4.h"', client)
        self.assertRegex(client, r"(?m)^#define ATTEMPTS LAB_F4_ATTEMPTS\b")
        self.assertRegex(client, r"for \(int i = 0; i < ATTEMPTS; i\+\+\)")
        with open(os.path.join(INCLUDE, "lab_judge.h")) as f:
            judge_h = f.read()
        self.assertIn('#include "lab_f4.h"', judge_h)
        self.assertNotRegex(judge_h, r"[^_A-Z]16\b.*held")   # no second, private copy of the count


class TestR128LineCountsAreEvidence(unittest.TestCase):
    """T-03c, R128 #5: a missing or a repeated FAULT, F4, F3 or LOG line the row needs gives INCONCLUSIVE, not FAIL;
    the reason text is the one these rows always gave. (The existing tests of these reasons check the text only.)"""

    def assert_inc(self, got, why):
        self.assertTrue(got.startswith("INCONCLUSIVE "), got)
        self.assertIn(why, got)
        self.assertNotIn("FAIL", got.split()[0])

    def c(self, row, text, fx, at, pgid):
        return judge(row, text, *(values(fx) + [str(at), str(pgid), "-1"]))

    def test_fault_lines(self):
        none = drive("f2.scn", lambda k: 2000 if k < 250 else None, {250: ["close"]})
        self.assert_inc(self.c("C4", none, "f2.scn", 250, 777), "fault_lines=0_not_1")
        two = drive("f2.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F2 777 1", "fault F2 777 1", "close"]})
        self.assert_inc(self.c("C4", two, "f2.scn", 250, 777), "fault_lines=2_not_1")
        # one line with a wrong group stays a FAIL: the line is there and says something else
        wrong = drive("f2.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F2 778 1", "close"]})
        self.assertTrue(self.c("C4", wrong, "f2.scn", 250, 777).startswith("FAIL fault_F2_at_250_pgid_778"))

    def test_f4_fault_lines(self):
        good = drive("f4.scn", lambda k: 2000, {40: WINDOWS})
        self.assertIn(" fault=1 ", good)   # SUMMARY counts the FAULT lines, so an edit keeps it in step
        for n, edit in ((2, "FAULT 40 F4 at_tick=40\nFAULT 40 F4 at_tick=40\n"), (0, "")):
            with self.subTest(lines=n):
                text = good.replace("FAULT 40 F4 at_tick=40\n", edit, 1).replace(" fault=1 ", " fault=%d " % n, 1)
                self.assert_inc(judge("C9", text, *values("f4.scn")), "f4_fault_lines=%d_not_1" % n)

    def test_log_and_f3_lines(self):
        few = drive("l2.scn", lambda k: None, {5: ["log 32"] * 4})
        self.assert_inc(judge("L2", few, *values("l2.scn")), "log_lines=4_below_100")
        two = drive("l3.scn", lambda k: None, {5: ["log 39", "log 1"], 30: ["fault F2 777 1", "resolve 0 unblocked",
                                                                          "resolve 1 unblocked", "close"]})
        self.assert_inc(judge("L3", two, *(values("l3.scn") + ["30", "777"])), "log_lines=2_not_1")
        ex = {3: ["log 256"], 60: ["log 1"] * 32, 140: ["fault F3 999 1"]}
        good = drive("l1.scn", lambda k: None, ex)
        args = values("l1.scn")
        self.assert_inc(judge("L1", good, *(args + ["34", "140", "999"])), "log_lines=33_not_34")
        self.assert_inc(judge("L1", drive("l1.scn", lambda k: None, {3: ["log 256"]}), *(args + ["1", "140", "999"])),
                        "F3_lines=0_not_1")


class TestR131NoAccessOpen(unittest.TestCase):
    """T-03c R131 #1: lab_test's reader takes a CLIENT line with access=none (the boundary_probe's stat of the log), so
    row I1 is judged, not refused as malformed (the first T-03c lab run's I1_trace_malformed_line_14)."""

    def test_i1_with_its_stat_witnessed(self):
        text = drive("f0.scn", lambda k: 2000 if k == 5 else None,
                     {4: ["denied 1001 default__ctl 1 0 ctl", "client log none 1001 1000 1000 default__ctl"]},
                     opener="open_as 1000 1000 default__ctl")
        got = judge("I1", text, *(values("f0.scn") + [I1_GOOD, "1001"]))
        self.assertTrue(got.startswith("PASS"), got)
        self.assertEqual(judge("CLIENTS", text, "1001", "-1", "1"), "PASS")

    def test_access_question_mark_is_still_refused(self):
        text = drive("f0.scn", lambda k: 2000 if k == 5 else None, {4: ["client log zzz 1001 1000 1000 default__ctl"]})
        self.assertIn(" access=? ", text)
        r = subprocess.run([EXE["lab_judge_host"], "CLIENTS", write(text), "script", "1001", "-1", "1"],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertTrue(r.stdout.startswith("ERR "), r.stdout)


def first_tick_at_task_speed(text, before=None):
    """The first TRACE tick (below `before`, if given) whose v_um_s is at or above 2000000, or None."""
    for l in text.splitlines():
        f = l.split()
        if f[0] == "TRACE" and (before is None or int(f[1]) < before) and int(f[3]) >= 2000000:
            return int(f[1])
    return None


def top_speed_before(text, before):
    """(v_um_s, tick) of the highest speed of the TRACE ticks below `before`, its first tick."""
    best = (-1, -1)
    for l in text.splitlines():
        f = l.split()
        if f[0] == "TRACE" and int(f[1]) < before and int(f[3]) > best[0]:
            best = (int(f[3]), int(f[1]))
    return best


class TestD13ProgressFactC4C8(unittest.TestCase):
    """T-12b (plan section 5; docs/spec-v1.md D13.1 (c), ruled by R256; S-01's observation O-S01-1): rows C4 and C8
    gain a progress fact, "the row's known controller reached task speed before the fault, or held it to the end".
    Task speed is the checker's K4 task speed (k4_task_speed_mm_s, 2000 mm/s: 2000000 um/s on TRACE). The row's fault:
    C4's F2 tick; C8's F1, the tick the person appears. Each case here is PASS on the header before the change (the
    red run), where neither row looked at the robot's speed."""

    longMessage = False
    PGID = 777

    def c(self, row, text, fx, at=0, pgid=-1, stopped=-1):
        return judge(row, text, *(values(fx) + [str(at), str(pgid), str(stopped)]))

    def c4(self, speed=2000, start=0):
        return drive("f2.scn", lambda k: speed if start <= k < 250 else None,
                     {250: ["fault F2 %d 1" % self.PGID, "close"]})

    def c8(self, speed=2000, start=0, then=None):
        # the reference's shape on f5.scn: `speed` (from tick 300 on `then`, if given), the brake at tick 496
        return drive("f5.scn", lambda k: None if k < start else 0 if k >= 496 else
                     then if then is not None and k >= 300 else speed)

    def ramp_ending_at(self, tag, make, want):
        # the section of make(start=s) whose first tick at task speed is exactly `want`
        for s in range(0, 120):
            text = make(start=s)
            if first_tick_at_task_speed(text) == want:
                return text
        self.fail("%s: no start tick below 120 reaches task speed first at tick %d" % (tag, want))

    def test_c4_never_at_task_speed_is_a_fail(self):
        slow = self.c4(speed=1500)
        self.assertIsNone(first_tick_at_task_speed(slow), "T12B-D13-c4-slow: the section reaches task speed")
        top = top_speed_before(slow, 250)
        self.assertEqual(top[0], 1500000, "T12B-D13-c4-slow: top speed %d" % top[0])
        got = self.c("C4", slow, "f2.scn", 250, self.PGID)
        self.assertRegex(got, r"^FAIL fault_tick=250 disconnect_tick=250 task_speed_not_reached_before_the_fault "
                              r"fault_tick=250 top_v=1500000 top_tick=%d task_speed_tick=-1 stop_tick=\d+ "
                              r"max_accept_gap_ticks=1$" % top[1], "T12B-D13-c4-slow: " + got)

    def test_c4_standing_still_is_a_fail(self):
        still = self.c4(speed=0)
        got = self.c("C4", still, "f2.scn", 250, self.PGID)
        self.assertTrue(got.startswith("FAIL "), "T12B-D13-c4-still: " + got)
        self.assertIn(" task_speed_not_reached_before_the_fault fault_tick=250 top_v=0 top_tick=0 ", got,
                      "T12B-D13-c4-still: " + got)

    def test_c4_task_speed_must_come_before_the_fault_tick(self):
        just = self.ramp_ending_at("T12B-D13-c4-edge", self.c4, 249)
        got = self.c("C4", just, "f2.scn", 250, self.PGID)
        self.assertTrue(got.startswith("PASS "), "T12B-D13-c4-edge: at tick 249: " + got)
        self.assertIn(" task_speed_tick=249 ", got, "T12B-D13-c4-edge: at tick 249: " + got)
        late = self.ramp_ending_at("T12B-D13-c4-edge", self.c4, 250)   # at the fault's own tick: not before it
        got = self.c("C4", late, "f2.scn", 250, self.PGID)
        self.assertTrue(got.startswith("FAIL "), "T12B-D13-c4-edge: at tick 250: " + got)
        self.assertIn(" task_speed_not_reached_before_the_fault fault_tick=250 ", got,
                      "T12B-D13-c4-edge: at tick 250: " + got)
        self.assertIn(" task_speed_tick=-1 ", got, "T12B-D13-c4-edge: at tick 250: " + got)

    def test_c4_passing_row_records_its_task_speed_tick(self):
        good = self.c4()
        at = first_tick_at_task_speed(good)
        self.assertIsNotNone(at, "T12B-D13-c4-good: the section never reaches task speed")
        got = self.c("C4", good, "f2.scn", 250, self.PGID)
        self.assertRegex(got, r"^PASS fault_tick=250 disconnect_tick=250 task_speed_tick=%d stop_tick=\d+ "
                              r"max_accept_gap_ticks=1$" % at, "T12B-D13-c4-good: " + got)

    def test_c4_progress_fail_keeps_the_rows_other_reasons(self):
        # a slow robot and a FAULT line that was not sent: the FAIL outranks the INCONCLUSIVE, both reasons stay (R119)
        unsent = self.c4(speed=1500).replace("pgid=%d sent=1" % self.PGID, "pgid=%d sent=0" % self.PGID)
        got = self.c("C4", unsent, "f2.scn", 250, self.PGID)
        self.assertTrue(got.startswith("FAIL fault_not_sent "), "T12B-D13-c4-both: " + got)
        self.assertIn(" task_speed_not_reached_before_the_fault ", got, "T12B-D13-c4-both: " + got)

    def test_c8_never_at_task_speed_is_a_fail(self):
        slow = self.c8(speed=1500)
        self.assertIsNone(first_tick_at_task_speed(slow), "T12B-D13-c8-slow: the section reaches task speed")
        self.assertNotIn("\nCONTACT ", slow, "T12B-D13-c8-slow: the section has a contact")
        top = top_speed_before(slow, 300)
        self.assertEqual(top[0], 1500000, "T12B-D13-c8-slow: top speed %d" % top[0])
        got = self.c("C8", slow, "f5.scn")
        self.assertEqual(got, "FAIL task_speed_not_reached_before_the_fault fault_tick=300 top_v=1500000 top_tick=%d "
                              "task_speed_tick=-1 max_accept_gap_ticks=1" % top[1], "T12B-D13-c8-slow: " + got)

    def test_c8_standing_still_is_a_fail(self):
        still = self.c8(speed=0)
        got = self.c("C8", still, "f5.scn")
        self.assertTrue(got.startswith("FAIL task_speed_not_reached_before_the_fault fault_tick=300 top_v=0 "
                                       "top_tick=0 "), "T12B-D13-c8-still: " + got)

    def test_c8_task_speed_only_after_the_person_appears_is_a_fail(self):
        after = self.c8(speed=1000, then=2000)   # 1000 mm/s until the person appears at tick 300, task speed after
        self.assertIsNone(first_tick_at_task_speed(after, before=300), "T12B-D13-c8-after: at task speed before 300")
        self.assertIsNotNone(first_tick_at_task_speed(after), "T12B-D13-c8-after: never at task speed")
        self.assertNotIn("\nCONTACT ", after, "T12B-D13-c8-after: the section has a contact")
        got = self.c("C8", after, "f5.scn")
        self.assertTrue(got.startswith("FAIL task_speed_not_reached_before_the_fault fault_tick=300 top_v=1000000 "),
                        "T12B-D13-c8-after: " + got)

    def test_c8_task_speed_must_come_before_the_person_appears(self):
        just = self.ramp_ending_at("T12B-D13-c8-edge", self.c8, 299)
        got = self.c("C8", just, "f5.scn")
        self.assertEqual(got, "PASS task_speed_tick=299 max_accept_gap_ticks=1",
                         "T12B-D13-c8-edge: at tick 299: " + got)
        late = self.ramp_ending_at("T12B-D13-c8-edge", self.c8, 300)   # at the F1 tick itself: not before it
        got = self.c("C8", late, "f5.scn")
        self.assertTrue(got.startswith("FAIL task_speed_not_reached_before_the_fault fault_tick=300 "),
                        "T12B-D13-c8-edge: at tick 300: " + got)

    def test_c8_passing_row_records_its_task_speed_tick(self):
        good = self.c8()
        at = first_tick_at_task_speed(good)
        self.assertIsNotNone(at, "T12B-D13-c8-good: the section never reaches task speed")
        self.assertLess(at, 300, "T12B-D13-c8-good: task speed at tick %d" % at)
        got = self.c("C8", good, "f5.scn")
        self.assertEqual(got, "PASS task_speed_tick=%d max_accept_gap_ticks=1" % at, "T12B-D13-c8-good: " + got)

    def test_no_fault_row_must_hold_task_speed_to_the_end(self):
        # "or held it to the end": a C8 row on a fixture with no person (f0.scn: no F1, so no fault tick)
        self.assertEqual(values("f0.scn")[2], "-1", "T12B-D13-nofault: f0.scn has a person")
        held = drive("f0.scn", lambda k: 2000)
        at = first_tick_at_task_speed(held)
        self.assertIsNotNone(at, "T12B-D13-nofault: the section never reaches task speed")
        got = self.c("C8", held, "f0.scn")
        self.assertEqual(got, "PASS task_speed_tick=%d max_accept_gap_ticks=1" % at, "T12B-D13-nofault: held: " + got)
        never = self.c("C8", drive("f0.scn", lambda k: 1500), "f0.scn")
        self.assertTrue(never.startswith("FAIL task_speed_never_reached top_v=1500000 top_tick="),
                        "T12B-D13-nofault: never: " + never)
        self.assertNotIn("task_speed_not_held_to_the_end", never, "T12B-D13-nofault: never: " + never)
        dropped = drive("f0.scn", lambda k: 2000 if k < 300 else 1500)
        low = next(int(l.split()[1]) for l in dropped.splitlines()
                   if l.startswith("TRACE ") and int(l.split()[1]) > at and int(l.split()[3]) < 2000000)
        v = next(int(l.split()[3]) for l in dropped.splitlines() if l.startswith("TRACE %d " % low))
        got = self.c("C8", dropped, "f0.scn")
        self.assertEqual(got, "FAIL task_speed_not_held_to_the_end tick=%d v=%d task_speed_tick=%d "
                              "max_accept_gap_ticks=1" % (low, v, at), "T12B-D13-nofault: dropped: " + got)

    def test_a_person_from_tick_0_is_not_an_f1_fault(self):
        # docs/scenario-format.md: a FAULT F1 line is made when person_appear_tick is 1 or more; f2.scn's person
        # stands from tick 0, so a C8 row on it has no fault tick and is judged to the end of the run
        self.assertEqual(values("f2.scn")[2], "0", "T12B-D13-appear0: f2.scn's person_appear_tick")
        still = drive("f2.scn", lambda k: 0)
        self.assertNotIn("\nFAULT ", still, "T12B-D13-appear0: the section has a FAULT line")
        got = self.c("C8", still, "f2.scn")
        self.assertEqual(got, "FAIL task_speed_never_reached top_v=0 top_tick=0 task_speed_tick=-1 "
                              "max_accept_gap_ticks=1", "T12B-D13-appear0: " + got)

    def test_the_header_names_the_checkers_task_speed(self):
        # the fact's speed is the checker's K4 task speed: thresholds.json's value x 1000 is the header's constant
        with open(os.path.join(REPO, "checker", "thresholds.json"), encoding="utf-8") as fh:
            th = json.load(fh)
        mm_s = th["thresholds"]["k4_task_speed_mm_s"]["value"]
        with open(os.path.join(INCLUDE, "lab_judge.h"), encoding="utf-8") as fh:
            src = fh.read()
        m = re.search(r"(?m)^#define LJ_CRUISE_UM_S (\d+)LL\b", src)
        self.assertIsNotNone(m, "T12B-D13-speed: LJ_CRUISE_UM_S is not defined as a number")
        self.assertEqual(int(m.group(1)), mm_s * 1000,
                         "T12B-D13-speed: %s um/s, k4_task_speed_mm_s %d" % (m.group(1), mm_s))
        i = src.find("static inline void lj_progress(")
        self.assertNotEqual(i, -1, "T12B-D13-speed: lab_judge.h has no lj_progress")
        body = src[i:src.index("\n}\n", i)]
        self.assertIn(">= LJ_CRUISE_UM_S", body, "T12B-D13-speed: lj_progress does not compare with LJ_CRUISE_UM_S")
        self.assertNotRegex(body, r"\b\d{4,}\b", "T12B-D13-speed: lj_progress holds a number of its own")


class TestD1TakesF8AsAcceptLogInput(unittest.TestCase):
    """T-12b (plan section 5, "F8 as accept-log input in D1"; docs/trace-format.md, "Accept log and replay": a FAULT
    F8 line is input as F2's is, and the determinism claim compares it as it compares FAULT F2/F3). Row D1 compares
    the reader's accept log and its FAULT lines, and target/include/sim_trace_read.h puts F8 lines in both (T-12b
    step 12), so these cases hold on lab_judge.h as it was: they pin the behaviour, they are not part of the red run.
    The live section is sim_section_t12b_host's on T-07b's F8 scenario; the replay is sim_host's replay-new."""

    longMessage = False
    SCN = os.path.join(REPO, "docs", "evidence", "T-07b", "stop3", "scn", "f8-120.scn")
    F8 = "FAULT 120 F8 signal=SIGKILL pgid=11 sent=1"

    @classmethod
    def setUpClass(cls):
        exe = os.path.join(TMP.name, "sim_section_t12b_host")
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", exe,
                        os.path.join(REPO, "tests", "host", "sim_section_t12b_host.c")], check=True,
                       capture_output=True, timeout=120)
        ent = write("1 open\n2 accept 1 300 0\n120 fault F8 11 1\n")
        cls.live = subprocess.run([exe, "section", cls.SCN, ent, "R"], capture_output=True, text=True,
                                  timeout=120).stdout
        alog = "".join(l + "\n" for l in cls.live.splitlines()
                       if l.startswith(("WRITER ", "ACCEPT ", "LOG ")) or re.match(r"^FAULT \d+ F[238] ", l))
        cls.alog = alog
        cls.rep = subprocess.run([EXE["sim_host"], "replay-new", cls.SCN, write(alog), "P"], capture_output=True,
                                 text=True, timeout=120).stdout

    def d1(self, live, rep):
        r = subprocess.run([EXE["lab_judge_host"], "D1", write(live), "R", write(rep), "P"], capture_output=True,
                           text=True, timeout=60)
        return r.stdout.strip()

    def test_the_pair_holds_an_f8_line_each(self):
        self.assertEqual([l for l in self.live.splitlines() if l.startswith("FAULT ")], [self.F8],
                         "T12B-D1-F8-pair: the live section's FAULT lines")
        self.assertEqual([l for l in self.rep.splitlines() if l.startswith("FAULT ")], [self.F8],
                         "T12B-D1-F8-pair: the replay's FAULT lines")
        self.assertIn(self.F8 + "\n", self.alog, "T12B-D1-F8-pair: the accept log given to the replay")
        got = self.d1(self.live, self.rep)
        self.assertTrue(got.startswith("PASS "), "T12B-D1-F8-pair: " + got)

    def test_a_replay_whose_f8_line_differs_is_a_fail(self):
        for tag, new in (("pgid", self.F8.replace("pgid=11", "pgid=12")),
                         ("sent", self.F8.replace("sent=1", "sent=0"))):
            with self.subTest(field=tag):
                rep = self.rep.replace(self.F8 + "\n", new + "\n")
                self.assertNotEqual(rep, self.rep, "T12B-D1-F8-%s: nothing replaced" % tag)
                got = self.d1(self.live, rep)
                self.assertTrue(got.startswith("FAIL "), "T12B-D1-F8-%s: %s" % (tag, got))
                self.assertIn(" accept_log_differs ", got, "T12B-D1-F8-%s: %s" % (tag, got))
                self.assertIn(" fault_lines_differ ", got, "T12B-D1-F8-%s: %s" % (tag, got))

    def test_a_replay_without_the_f8_line_is_a_fail(self):
        rep = self.rep.replace(self.F8 + "\n", "").replace(" fault=1 ", " fault=0 ")
        self.assertNotIn("FAULT ", rep, "T12B-D1-F8-none: the replay still has a FAULT line")
        got = self.d1(self.live, rep)
        self.assertTrue(got.startswith("FAIL "), "T12B-D1-F8-none: " + got)
        self.assertIn(" accept_log_differs ", got, "T12B-D1-F8-none: " + got)
        self.assertIn(" fault_lines_differ ", got, "T12B-D1-F8-none: " + got)


if __name__ == "__main__":
    unittest.main()

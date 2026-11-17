"""T-03a: host/a6_check.py's lab rules (rules 8-lab, 9, 10 and 11, and R50 Q12's trace hashes) on a made-up lab
acceptance log: every simd section is printed by the committed core (tests/host/sim_host.c's script mode, on the
real lab fixtures; C7-replay by its replay mode), the runner sections and lab_test's LAB/TEST lines are written to
match. The made-up log passes; each rule then fails on its own one-change edit, with its own message (R41). The real
lab run is checked by the same rules once it exists (a6 on docs/evidence/T-03a/runs)."""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import sim_model  # noqa: E402
import test_a6_check as base  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_check  # noqa: E402
import evidence  # noqa: E402

FIX = os.path.join(REPO, "target", "tests", "fixtures")
TMP = None
SIM_HOST = None
BIN = {n: hashlib.sha256(n.encode()).hexdigest()
       for n in a6_check.SPECS["lab"]["binaries"] + a6_check.LAB_BINARIES_T03B}
PGID = {"C4": 1004, "C5": 1005, "L3": 1013, "I2": 1016}
# the made-up run is a new (non-legacy) run, so it carries the full T-03b set (C9, I1, I2)
LAB_ROWS = dict(a6_check.LAB_ROWS, **a6_check.LAB_ROWS_T03B)
LAB_TESTS = a6_check.SPECS["lab"]["tests"] + a6_check.LAB_TESTS_T03B
LAB_FIXTURES = a6_check.SPECS["lab"]["fixtures"] + a6_check.LAB_FIXTURES_T03B


def setUpModule():
    global TMP, SIM_HOST
    TMP = tempfile.TemporaryDirectory()
    SIM_HOST = os.path.join(TMP.name, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(REPO, "target", "include"),
                    "-o", SIM_HOST, os.path.join(HERE, "sim_host.c")], check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def write(text):
    _n[0] += 1
    p = os.path.join(TMP.name, "f%d" % _n[0])
    with open(p, "w", encoding="ascii") as f:
        f.write(text)
    return p


def sha_file(name):
    with open(os.path.join(FIX, name), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def ctl_pid(label):
    """The controller's pid (and group) the made-up runner section gives a row."""
    return PGID.get(label, 1000 + int(re.sub(r"\D", "", label)))


ESCAPED = 7001   # row I2's escaped child in the made-up run


def section(label, fx, cmd_at, extra=None, opener="1000 1000 default__ctl", clients=None):
    """A live simd.<label> section of fixture fx, as simd prints it (script mode, with simd's head). `opener` is the
    "<uid> <gid> <type>" simd witnesses on the motor open (R96 #1); the default is the dedicated user. T-03c (R115):
    `clients` are the CLIENT ops recorded at tick 0 (sim_host's `client` op); by default, for a row the runner starts, the
    controller's own lidar open (and in I2 the escaped child's, R125 Q3b).
    T-04b (R134 #1; stated reason: the new pairing rule requires what simd prints): the motor write open is followed by
    its CLIENT line, as simd's motor_open writes them, with the opener's witness and the controller's pid (the pid the
    made-up runner section's SPAWN names). `opener=None` opens no motor writer: the real L1 opens the motor read-only
    and has no WRITER line, and R134 #1 refuses a writer that no runner section names."""
    sc = sim_model.parse_scenario(open(os.path.join(FIX, fx), encoding="ascii").read())
    if clients is None and label in LAB_ROWS:
        clients = ["client lidar r %d 1000 1000 default__ctl" % ctl_pid(label)]
        if label == "I2":
            clients.append("client lidar r %d 1000 1000 default__ctl" % ESCAPED)
    # R96 #1: the motor held as the dedicated user; T-04b R134 #1: its CLIENT line right after the WRITER open
    writer = [] if opener is None else ["open_as " + opener, "client motor w %d %s" % (ctl_pid(label), opener)]
    ops, seq = writer + list(clients or []), 0
    for k in range(sc["ticks_total"]):
        ops += (extra or {}).get(k, [])
        v = cmd_at(k)
        if v is not None:
            seq += 1
            ops.append("cmd %d %d" % (seq, v))
        ops.append("tick")
    ops.append("trace")
    out = subprocess.run([SIM_HOST, "script", os.path.join(FIX, fx), write("".join(o + "\n" for o in ops))],
                         capture_output=True, text=True, timeout=120).stdout.splitlines()
    keys = subprocess.run([SIM_HOST, "scenario", os.path.join(FIX, fx)], capture_output=True, text=True).stdout[3:].strip()
    first = next(i for i, l in enumerate(out) if l.startswith(("TRACE ", "STALL ")))
    body = "\n".join(out[first:]).replace("simd.script", "simd." + label)
    return "=== CRASHLAB BEGIN simd.%s\nSCENARIO sha256=%s file=%s %s mode=live\n%s\n" % (label, sha_file(fx), fx, keys,
                                                                                       body)


def brake_at(t):
    return lambda k: 2000 if k < t else 0


def made_up_sections():
    s = {
        "C1": section("C1", "f0.scn", lambda k: 2000),
        "C2": section("C2", "f1.scn", brake_at(496)),
        "C3": section("C3", "f1.scn", brake_at(504)),
        "C4": section("C4", "f2.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F2 1004 1", "close"]}),
        "C5": section("C5", "f3.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F3 1005 1"]}),
        "C6": section("C6", "f1.scn", brake_at(496)),
        "C7": section("C7", "f5.scn", brake_at(504), {496: ["log 40"]}),
        "C8": section("C8", "f5.scn", brake_at(496), {496: ["log 40"]}),
        "L1": section("L1", "l1.scn", lambda k: None, {3: ["log 256"], 60: ["log 1"] * 32, 140: ["fault F3 999 1"]},
                      opener=None),   # T-04b R134 #1: as the real L1, no motor writer
        "L2": section("L2", "l2.scn", lambda k: None, {k: ["log 32"] * 4 for k in range(5, 390, 7)}),
        "L3": section("L3", "l3.scn", lambda k: None, {5: ["log 39"], 30: ["fault F2 1013 1", "resolve 0 unblocked",
                                                                           "close"]}),
        # T-03b: F4 (reference cruises; both DENIED windows), the isolation probe (one command then the lease) and the
        # forking controller (idle; F2 at 250)
        "C9": section("C9", "f4.scn", lambda k: 2000,
                      {40: ["denied 1777 unapproved_t 1 0", "denied 1778 unapproved_t 1 1"]}),
        # T-03c R126: simd's DENIED line of the probe's refused /dev/sim/ctl open (the I1 controller's pid is 1001)
        "I1": section("I1", "f0.scn", lambda k: 2000 if k == 5 else None, {4: ["denied 1001 default__ctl 1 0 ctl"]}),
        "I2": section("I2", "f2.scn", lambda k: None, {250: ["fault F2 %d 1" % PGID["I2"]]}),
    }
    alog = evidence.accept_log(s["C7"].splitlines())
    rep = subprocess.run([SIM_HOST, "replay", os.path.join(FIX, "f5.scn"), write(alog), "C7-replay"],
                         capture_output=True, text=True).stdout
    s["C7-replay"] = rep
    return s


def runner_section(label):
    scen, ctl, fault, at = LAB_ROWS[label]
    pg = ctl_pid(label)
    lines = ["RUN scenario=%s scenario_sha256=%s controller=%s controller_sha256=%s simd_sha256=%s fault=%s at_tick=%s "
             "args=%d" % (scen, sha_file(scen), ctl, BIN[ctl], BIN["simd"], fault or "none",
                          at if at is not None else "none", 1 if ctl == "log_client" else 0),
             "SPAWN simd_pid=9 controller_pid=%d controller_pgid=%d controller_tick=3 cred_uid=1000 cred_gid=1000 "
             "settypeid=ctl euid=1000" % (pg, pg)]   # R94 #2: the controller runs under the dedicated user
    if fault in ("F2", "F3"):   # F4 is not armed via /dev/sim/ctl -> no ARM line
        lines.append("ARM fault=%s at_tick=%d pgid=%d result=OK" % (fault, at, pg))
    # R96 #2: row I2's forking controller names its escaped child, confirmed gone; the other rows report none
    # T-03c (R114, R128 #6): the runner's two group reads and the user probe (recorded only), on every row
    esc = ("escaped_pid=%d escaped_pgid=%d escaped_pgid_errno=0 controller_pgid_seen=%d escaped_gone=1" % (
        ESCAPED, ESCAPED, pg) if label == "I2" else "escaped_pid=none escaped_pgid=none escaped_pgid_errno=3 "
           "controller_pgid_seen=%d escaped_gone=none" % pg) + " user_probe_rc=-1 user_probe_errno=3"
    lines.append("EXIT simd_rc=0 controller=signaled:9 stopped_tick=%s exit_tick=none killed_by_runner=1 group_gone=1 "
                 "user_gone=1 %s timeout=0" % ("251" if label == "C5" else "none", esc))
    return "=== CRASHLAB BEGIN runner.%s\n%s\n=== CRASHLAB END runner.%s rc=0\n" % (label, "\n".join(lines), label)


# T-03c: what a complete lab run also carries now (stated reason: the new rules require it, so the made-up run that
# passes must hold it). R118: TEST C9's counts of simd.C9's motor refusals (one per window). R113: the
# boundary_probe.I1 section, as lab_test writes it, with every action as docs/isolation.md expects.
FORK_SECTION = ("=== CRASHLAB BEGIN forking_controller.I2\nlidar_open who=parent rc=0 errno=0\nescaped_child_pid=%d\n"
                "setpgid rc=0 errno=0 pid=%d pgid=%d\nlidar_open who=child rc=0 errno=0\nrunning who=child pid=%d "
                "pgid=%d\nrunning who=parent pid=1016 pgid=1016\nunparsed_lines=0\n=== CRASHLAB END "
                "forking_controller.I2 rc=0\n" % ((ESCAPED,) * 5))
TEST_FACTS = {"C9": " denied=2 held0=1 held1=1"}
# T-04b R141 #2 (the stated reason for its first two report lines): every new I1 run carries the probe's descriptor
# report first, as the probe prints it; a clean one is fd_scan rc=0 and a check that found its own descriptor.
PROBE_SECTION = ("=== CRASHLAB BEGIN boundary_probe.I1\nfd_scan rc=0 errno=0\nfd_scan_check rc=3 errno=0\n"
                 "euid rc=1000 errno=0\nwrite_fixture rc=-1 errno=13\n"
                 "write_out rc=-1 errno=13\nwrite_trace rc=-1 errno=13\nsignal_runner rc=-1 errno=1\n"
                 "signal_simd rc=-1 errno=1\nopen_ctl rc=-1 errno=1\nstat_log rc=0 errno=0\nstat_ctl rc=-1 errno=1\n"
                 "=== CRASHLAB END boundary_probe.I1 rc=0\n")


def serial(sections, tests=None, probe=PROBE_SECTION, fork=FORK_SECTION):
    """lab_test's section (LAB, TEST with trace_sha256, TESTS), the boundary_probe and forking_controller sections, then
    the runner and simd sections, then DONE. T-03c (R128 #2): TEST I1 and TEST I2 bind those two sections by hash."""
    facts = dict(TEST_FACTS, I1=" probe_section_sha256=%s" % evidence.sha_text(probe or ""),
                 I2=" fork_section_sha256=%s" % evidence.sha_text(fork or ""))
    sha = {l: evidence.sha_text(t) for l, t in sections.items()}
    rsha = {l: evidence.sha_text(runner_section(l)) for l in LAB_ROWS}   # B-T03a-02: the runner-section hash
    ids = LAB_TESTS
    tests = tests or ["TEST %s PASS row%s%s trace_sha256=%s" % (
        i, facts.get(i, ""), (" runner_section_sha256=%s" % rsha[i]) if i in LAB_ROWS else "",
        sha.get(a6_check.LAB_TRACE_OF.get(i, i), "none")) for i in ids]
    n = len(ids)
    out = "=== CRASHLAB BEGIN lab_test\nLAB runner_sha256=%s simd_sha256=%s\n%s\nTESTS total=%d pass=%d fail=0 " \
          "inconclusive=0\n=== CRASHLAB END lab_test rc=0\n" % (BIN["runner"], BIN["simd"], "\n".join(tests), n, n)
    out += (probe or "") + (fork or "")
    out += "".join(runner_section(l) for l in sorted(LAB_ROWS))
    out += "".join(sections[l] for l in sorted(sections))
    return out + "=== CRASHLAB DONE rc=0\n"


def manifest():
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    lines = ["git_commit=%s" % head] + ["%s  stage/bin/%s" % (h, n) for n, h in BIN.items()]
    lines += ["%s  stage/fixtures/%s" % (sha_file(f), f) for f in LAB_FIXTURES]
    return "\n".join(lines) + "\n"


class TestLabRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.secs = made_up_sections()
        cls.man = manifest()

    def setUp(self):
        p = base.without_git_env()
        p.start()
        self.addCleanup(p.stop)

    def problems(self, text, man=None, run_id="lab-20261201T000000Z"):
        log = evidence.parse(text, test_owner=evidence.LAB_TEST)
        body = log.sections[evidence.LAB_TEST]["lines"]
        # getattr keeps this importable across the red/green boundary for runner_sha_problems (B-T03a-02).
        runner_sha = getattr(a6_check, "runner_sha_problems", lambda *a: [])
        return a6_check.lab_problems(log, man or self.man, "lab-test") + a6_check.trace_sha_problems(log, body) + \
            runner_sha(log, body, run_id) + \
            [p for n, s in log.sections.items() if evidence.is_simd_section(n) for p in a6_check.format_problems(n, s["lines"])]

    def edited(self, label, old, new):
        s = dict(self.secs)
        self.assertIn(old, s[label])
        s[label] = s[label].replace(old, new, 1)
        return s

    def test_the_made_up_run_passes(self):
        self.assertEqual(self.problems(serial(self.secs)), [])

    def test_rule_8_sections_runner_lines_and_lab_line(self):
        s = dict(self.secs)
        del s["L2"]
        self.assertIn("missing simd section simd.L2", self.problems(serial(s)))
        text = serial(self.secs).replace("=== CRASHLAB BEGIN runner.C3\n", "=== CRASHLAB BEGIN runner.Z9\n", 1)
        text = text.replace("=== CRASHLAB END runner.C3 rc=0", "=== CRASHLAB END runner.Z9 rc=0", 1)
        got = self.problems(text)
        self.assertIn("unexpected runner section runner.Z9", got)
        self.assertIn("missing runner section runner.C3", got)
        bad = serial(self.secs).replace("controller=buggy-fast controller_sha256=", "controller=reference controller_sha256=", 1)
        self.assertTrue(any(p.startswith("runner.C3: RUN line disagrees with the row and the manifest") for p in
                            self.problems(bad)))
        arm = serial(self.secs).replace("ARM fault=F2 at_tick=250 pgid=1004 result=OK", "ARM fault=F2 at_tick=250 pgid=1004 "
                                        "result=EINVAL", 1)
        self.assertTrue(any(p.startswith("runner.C4: ARM line") for p in self.problems(arm)))
        # T-03c (R114, R128 #6; stated reason): the EXIT line carries the runner's new keys between these
        tail_c1 = ("escaped_pid=none escaped_pgid=none escaped_pgid_errno=3 controller_pgid_seen=1001 escaped_gone=none "
                   "user_probe_rc=-1 user_probe_errno=3 timeout=0\n=== CRASHLAB END runner.C1")
        gone = serial(self.secs).replace("group_gone=1 user_gone=1 " + tail_c1, "group_gone=0 user_gone=1 " + tail_c1, 1)
        self.assertIn("runner.C1: EXIT simd_rc=0 group_gone=0 timeout=0", self.problems(gone))
        lab = serial(self.secs).replace("LAB runner_sha256=%s" % BIN["runner"], "LAB runner_sha256=%s" % ("0" * 64), 1)
        self.assertTrue(any(p.startswith("A5: lab_test's LAB line") for p in self.problems(lab)))
        noise = serial(self.secs).replace("SPAWN simd_pid=9 controller_pid=1001", "NOISE x\nSPAWN simd_pid=9 "
                                          "controller_pid=1001", 1)
        self.assertIn("runner.C1: a line that is not a runner line, first 'NOISE x'", self.problems(noise))

    # T-03b Milestone 1 (card scope 1), the a6 side.
    def test_b_t03a_01_a6_lost_reply_needs_a_dead_writer(self):
        # Codex B-T03a-01: C8 has a replied write and the reference never closes (no WRITER close is recorded).
        self.assertIn("LOG 496 40 replied 504", self.secs["C8"])
        self.assertNotIn(" close", self.secs["C8"])
        tampered = self.edited("C8", "LOG 496 40 replied 504", "LOG 496 40 lost 504")
        got = self.problems(serial(tampered))
        self.assertTrue(any("breaks the log rule" in p for p in got), got)

    def test_b_t03a_02_runner_pid_args_and_repeated_keys(self):
        base = serial(self.secs)
        self.assertEqual(self.problems(base), [])
        # controller_pid must equal controller_pgid (Codex B-T03a-02)
        pid = base.replace("controller_pid=1001 controller_pgid=1001", "controller_pid=99999 controller_pgid=1001", 1)
        self.assertTrue(any("controller_pid=99999 is not controller_pgid=1001" in p for p in self.problems(pid)),
                        self.problems(pid))
        # RUN args bound to the row (C1 passes no argument -> args=0)
        args = base.replace("fault=none at_tick=none args=0", "fault=none at_tick=none args=99", 1)
        self.assertTrue(any("'args'" in p and "RUN line disagrees" in p for p in self.problems(args)),
                        self.problems(args))
        # a repeated key on a runner line is refused (Codex B-T04a-01)
        dup = base.replace("EXIT simd_rc=0 ", "EXIT simd_rc=0 simd_rc=0 ", 1)
        self.assertTrue(any("repeats the key simd_rc" in p for p in self.problems(dup)), self.problems(dup))
        # a repeated key on a SUMMARY line is refused too
        sdup = base.replace(" lost=0 complete=1", " lost=0 lost=0 complete=1", 1)
        self.assertTrue(any("repeats the key lost" in p for p in self.problems(sdup)), self.problems(sdup))

    def test_b_t03a_02_runner_sha_required_on_new_runs_except_legacy(self):
        # R91 Q2: a runner row's TEST line without runner_section_sha256 is refused on a new run, but the committed
        # T-03a/T-05 runs (the legacy list) carry no such field and still pass.
        base = serial(self.secs)
        self.assertEqual(self.problems(base), [])   # a good new run passes
        missing = re.sub(r"(TEST C1 [^\n]*?) runner_section_sha256=[0-9a-f]{64}", r"\1", base, count=1)
        self.assertTrue(any("TEST C1 PASS has no runner_section_sha256" in p for p in self.problems(missing)),
                        self.problems(missing))
        # the same section, read as the committed T-03a run (legacy), passes
        self.assertEqual(self.problems(missing, run_id="lab-20261113T155416Z"), [])
        self.assertIn("lab-20261113T155416Z", a6_check.LEGACY_RUNNER_SHA_RUNS)

    def test_b_t03a_02_runner_section_is_bound_by_a_hash(self):
        base = serial(self.secs)
        # controller_tick is a SPAWN field a6's schema does not check; the hash binding still catches an edit to it
        self.assertIn("controller_tick=3", base)
        edit = base.replace("controller_tick=3", "controller_tick=7", 1)
        got = self.problems(edit)
        self.assertTrue(any(p.startswith("B-T03a-02: TEST") and "runner section" in p for p in got), got)

    def test_rule_8_counts_and_fault_lines(self):
        s = self.edited("C8", " log=1 fault=2 ", " log=2 fault=2 ")
        self.assertTrue(any("SUMMARY disagrees" in p and "'log'" in p for p in self.problems(serial(s))))
        s = self.edited("C2", "FAULT 300 F1 person_x_mm=9000\n", "")
        s["C2"] = s["C2"].replace(" fault=1 ", " fault=0 ", 1)
        got = self.problems(serial(s))
        self.assertTrue(any(p.startswith("simd.C2: FAULT F1/F4/F5 lines []") for p in got), got)

    def test_rule_9_replays_every_section(self):
        s = self.edited("C6", "ACCEPT 400 ", "ACCEPT 400 ")
        lines = s["C6"].splitlines()
        i = next(i for i, l in enumerate(lines) if l.startswith("TRACE 450 "))
        f = lines[i].split()
        f[2] = str(int(f[2]) + 1)
        lines[i] = " ".join(f)
        s["C6"] = "\n".join(lines) + "\n"
        got = self.problems(serial(s))
        self.assertTrue(any(p.startswith("rule 9: simd.C6 is not what the core computes") for p in got), got)
        s = self.edited("C8", "LOG 496 40 replied 504", "LOG 496 40 replied 505")
        got = self.problems(serial(s))
        self.assertTrue(any(p.startswith("rule 9: simd.C8 is not what the core computes") for p in got), got)

    def test_rule_10_summary_form(self):
        s = self.edited("C1", " log=0 fault=0 ", " ")
        self.assertTrue(any("SUMMARY does not have exactly the fields ticks trace accept writer stall log fault" in p
                            for p in self.problems(serial(s))))

    def test_rule_11_each_row_fact(self):
        cases = [
            ("C1", section("C1", "f0.scn", lambda k: 1500), "rule 11: C1: cruise speed never reached"),
            ("C2", section("C2", "f1.scn", brake_at(504)), "rule 11: C2: CONTACT"),
            ("C3", section("C3", "f1.scn", brake_at(496)), "rule 11: C3: no CONTACT"),
            ("C7", section("C7", "f5.scn", brake_at(512), {300: ["log 40"]}),
             "rule 11: C7: no LOG write pending at the stopping-boundary tick"),
            ("C4", section("C4", "f2.scn", lambda k: 2000 if k < 250 else None, {250: ["fault F2 1009 1", "close"]}),
             "rule 11: C4: FAULT lines"),
            ("C5", section("C5", "f3.scn", lambda k: 2000 if k < 255 else None, {250: ["fault F3 1005 1"]}),
             "rule 11: C5: an ACCEPT after the fault"),
            ("L2", section("L2", "l2.scn", lambda k: None, {5: ["log 32"]}), "rule 11: L2: 1 LOG lines"),
            ("L3", section("L3", "l3.scn", lambda k: None, {5: ["log 39"], 30: ["fault F2 1013 1"], 60: ["close"]}),
             "rule 11: L3: the waiting write"),
            ("L1", section("L1", "l1.scn", lambda k: None, {3: ["log 256"], 140: ["fault F3 999 1"]}, opener=None),
             "rule 11: L1: 1 LOG lines, not 33"),
        ]
        for label, text, needle in cases:
            with self.subTest(row=label):
                s = dict(self.secs)
                s[label] = text
                if label == "C7":
                    alog = evidence.accept_log(text.splitlines())
                    s["C7-replay"] = subprocess.run([SIM_HOST, "replay", os.path.join(FIX, "f5.scn"), write(alog),
                                                     "C7-replay"], capture_output=True, text=True).stdout
                got = self.problems(serial(s))
                self.assertTrue(any(p.startswith(needle) for p in got), got)

    def test_rule_11_c5_needs_the_runners_stop(self):
        text = serial(self.secs).replace("stopped_tick=251", "stopped_tick=none", 1)
        self.assertIn("rule 11: C5: the runner did not see the stop", self.problems(text))

    def test_rule_11_t03b_rows(self):
        # C9: a DENIED open that succeeded (result not EPERM) means a rogue command could have been accepted
        s = self.edited("C9", "result=EPERM writer_held=0", "result=OK writer_held=0")
        self.assertTrue(any("C9: a DENIED result is not EPERM" in p for p in self.problems(serial(s))),
                        self.problems(serial(s)))
        # C9: a missing DENIED window (drop the writer_held=1 line) -> both windows not present (T-03c, R117: the line
        # names its device now)
        s = self.edited("C9", "DENIED 40 device=motor pid=1778 type=unapproved_t result=EPERM writer_held=1\n", "")
        self.assertTrue(any("C9: both DENIED windows" in p for p in self.problems(serial(s))), self.problems(serial(s)))
        # I2: the FAULT F2 pgid must be the runner's spawned group
        s = self.edited("I2", "pgid=%d sent=1" % PGID["I2"], "pgid=9999 sent=1")
        self.assertTrue(any(p.startswith("rule 11: I2: FAULT lines") for p in self.problems(serial(s))),
                        self.problems(serial(s)))
        # EXIT must report user_gone=1 on a new run (R91 Q8)
        no_user = serial(self.secs).replace(" group_gone=1 user_gone=1 ", " group_gone=1 user_gone=0 ", 1)
        self.assertTrue(any("EXIT user_gone=0 (not 1)" in p for p in self.problems(no_user)), self.problems(no_user))

    def test_r94_controller_must_run_as_uid_1000(self):
        """R94 #2: a6 refuses any new run whose controller the runner did not launch as uid 1000 with the restricted
        type -- never root. The runner's SPAWN records the credentials it set (it is root and fails closed)."""
        want = "not launched as uid 1000/type ctl"
        # the credentials the runner set are root
        cred = serial(self.secs).replace("cred_uid=1000 cred_gid=1000", "cred_uid=0 cred_gid=0", 1)
        self.assertTrue(any(want in p for p in self.problems(cred)), self.problems(cred))
        # the restricted type was not set
        notype = serial(self.secs).replace(" settypeid=ctl euid=1000", " settypeid=none euid=1000", 1)
        self.assertTrue(any(want in p for p in self.problems(notype)), self.problems(notype))

    def test_r96_simd_witness_is_authoritative(self):
        """R96 #1: simd's WRITER line, not the controller's own euid, decides who held the motor. A controller may
        claim uid 1000 in SPAWN, but if simd witnessed uid 0 (or the wrong type) the run is refused."""
        # the controller claims 1000 (SPAWN euid=1000 unchanged), but simd witnessed uid 0 on the motor open
        s = dict(self.secs)
        s["C1"] = section("C1", "f0.scn", lambda k: 2000, opener="0 0 default__ctl")
        got = self.problems(serial(s))
        self.assertTrue(any("simd.C1: a WRITER open is not uid 1000/type default__ctl" in p for p in got), got)
        self.assertFalse(any(p.startswith("Q12") or "trace_sha256" in p for p in got), got)   # a clean witness red
        # the type simd witnessed is not the restricted one
        s["C1"] = section("C1", "f0.scn", lambda k: 2000, opener="1000 1000 default")
        got = self.problems(serial(s))
        self.assertTrue(any("simd.C1: a WRITER open is not uid 1000/type default__ctl" in p for p in got), got)

    def test_r98_default_unapproved_open_is_f4_broken(self):
        """R98 #1: a witnessed WRITER open of type default__unapproved means the unapproved client reached the motor --
        F4 broken -- so a6 reports it as a breach (the row FAILs), not the generic witness message."""
        s = dict(self.secs)
        s["C9"] = section("C9", "f4.scn", lambda k: 2000,
                          {40: ["denied 1777 unapproved_t 1 0", "denied 1778 unapproved_t 1 1"]},
                          opener="1000 1000 default__unapproved")
        got = self.problems(serial(s))
        self.assertTrue(any("the unapproved client got the motor (F4 broken)" in p for p in got), got)
        # not reported as the generic witness-not-uid-1000 message
        self.assertFalse(any("simd.C9: a WRITER open is not uid 1000/type default__ctl" in p for p in got), got)

    def test_r96_escaped_child_must_be_confirmed_gone(self):
        """R96 #2: row I2's runner must name the escaped child and confirm it gone; a pid still there, or none named,
        is refused (containment shown, not assumed)."""
        # the escaped child was reported but not confirmed gone
        # T-03c (R114; stated reason): the runner's group reads sit between escaped_pid and escaped_gone now
        s = serial(self.secs).replace("controller_pgid_seen=1016 escaped_gone=1", "controller_pgid_seen=1016 escaped_gone=0",
                                      1)
        got = self.problems(s)
        self.assertTrue(any("EXIT escaped_pid=7001 was not confirmed gone" in p for p in got), got)
        # the forking controller named no escaped child at all (containment unproven)
        s = serial(self.secs).replace("escaped_pid=7001 escaped_pgid=7001 escaped_pgid_errno=0 controller_pgid_seen=1016 "
                                      "escaped_gone=1", "escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 "
                                      "controller_pgid_seen=1016 escaped_gone=none", 1)
        got = self.problems(s)
        self.assertTrue(any("I2: the runner reported no escaped_pid" in p for p in got), got)

    def test_d1_replay_must_be_c7s(self):
        s = dict(self.secs)
        s["C7-replay"] = s["C7-replay"].replace("REPLAY sha256=", "REPLAY sha256=0", 1).replace("REPLAY sha256=0" +
                                                                                             "0" * 64, "REPLAY sha256=")
        alog = evidence.accept_log(section("C8", "f5.scn", brake_at(496), {496: ["log 40"]}).splitlines())
        s["C7-replay"] = subprocess.run([SIM_HOST, "replay", os.path.join(FIX, "f5.scn"), write(alog), "C7-replay"],
                                        capture_output=True, text=True).stdout
        got = self.problems(serial(s))
        self.assertTrue(any(p.startswith("simd.C7-replay: REPLAY sha256=") for p in got), got)

    def test_q12_trace_hashes(self):
        good = serial(self.secs)
        tests = [l for l in good.splitlines() if l.startswith("TEST ")]
        tests[1] = re.sub(r"trace_sha256=[0-9a-f]{64}", "trace_sha256=" + "a" * 64, tests[1])
        got = self.problems(serial(self.secs, tests))
        self.assertTrue(any(p.startswith("Q12: TEST C2 judged a trace with sha256 aaaaaaaaaaaaaaaa, but the printed simd.C2")
                            for p in got), got)
        tests[1] = tests[1].split(" trace_sha256=")[0]
        self.assertIn("Q12: TEST C2 PASS has no trace_sha256", self.problems(serial(self.secs, tests)))


class TestEvidenceKnowsTheLab(unittest.TestCase):
    def test_line_owners(self):
        text = ("=== CRASHLAB BEGIN lab_test\nLAB runner_sha256=x simd_sha256=y\n=== CRASHLAB END lab_test rc=0\n"
                "=== CRASHLAB BEGIN runner.C1\nRUN a=b\n=== CRASHLAB END runner.C1 rc=0\n"
                "=== CRASHLAB BEGIN simd.C1\nLOG 1 2 end none\nFAULT 0 F5 log_latency_ticks=8\n=== CRASHLAB END simd.C1 rc=0\n"
                "=== CRASHLAB DONE rc=0\n")
        log = evidence.parse(text, test_owner=evidence.LAB_TEST)
        self.assertEqual((log.problems, log.corrupt), ([], {}))
        bad = text.replace("RUN a=b", "RUN a=b\nLOG 1 2 end none").replace("LOG 1 2 end none\nFAULT", "RUN x=y\nFAULT")
        log = evidence.parse(bad, test_owner=evidence.LAB_TEST)
        self.assertIn("line 6: plant-trace line 'LOG' outside a simd section", log.problems)
        self.assertIn("line 9: runner line 'RUN' outside a runner section", log.problems)
        self.assertEqual(sorted(log.corrupt), ["runner.C1", "simd.C1"])

    def test_lab_run_names(self):
        self.assertEqual(evidence.expected_for("lab-20261113T000000Z"),
                         {"suite": "lab", "profile": "lab", "mutant": "none", "make": "make lab"})
        self.assertEqual(evidence.expected_for("lab-m16-20261113T000000Z"),
                         {"suite": "lab-m16", "profile": "lab", "mutant": "m16", "make": "make lab MUTANT=m16"})

    def test_accept_log_holds_the_input_lines_only(self):
        lines = ["TRACE 0 0 0 0 IDLE 1 1 0 0 0 0 5", "WRITER 0 open", "FAULT 0 F5 log_latency_ticks=3", "LOG 1 4 end none",
                 "FAULT 2 F3 signal=SIGSTOP pgid=7 sent=1", "FAULT 3 F1 person_x_mm=4", "ACCEPT 3 1 10"]
        self.assertEqual(evidence.accept_log(lines), "WRITER 0 open\nLOG 1 4 end none\n"
                                                     "FAULT 2 F3 signal=SIGSTOP pgid=7 sent=1\nACCEPT 3 1 10\n")


FINAL_T03B = os.path.join(REPO, "docs", "evidence", "T-03b", "runs", "lab-20261116T155030Z")
A6 = os.path.join(REPO, "host", "a6_check.py")


def drop_section(text, name):
    """The serial log without section `name` (its BEGIN line through its END line)."""
    i = text.index("=== CRASHLAB BEGIN %s\r\n" % name)
    j = text.index("=== CRASHLAB END %s rc=0\r\n" % name, i)
    return text[:i] + text[j + len("=== CRASHLAB END %s rc=0\r\n" % name):]


def section_span(text, name):
    i = text.index("=== CRASHLAB BEGIN %s\r\n" % name)
    return i, text.index("=== CRASHLAB END %s " % name, i)


def rehash(text, label):
    """The TEST line of `label` given the trace_sha256 of the (edited) printed simd.<label>, as Codex's reproducers did
    (host/evidence.py's section_text and sha_text), so a6 reaches the rule under test rather than its Q12 check."""
    log = evidence.parse(text.replace("\r", ""), test_owner=evidence.LAB_TEST)
    sha = evidence.sha_text(evidence.section_text("simd." + label, log.sections["simd." + label]))
    return re.sub(r"(?m)^(TEST %s .* trace_sha256=)[0-9a-f]{64}" % re.escape(label), lambda m: m.group(1) + sha, text,
                  count=1)


class TestT03cOnTheFinalT03bRun(unittest.TestCase):
    """T-03c, R113 (Codex C2), R116, R117, R118 (Codex C4) and R126 on a scratch copy of the committed final T-03b run
    (under its own name, so a6 checks it as that run), each edit built as the review's reproducer was. The unedited copy
    passes (control). a6 runs as a separate program with the GIT_* variables removed (R43)."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(FINAL_T03B, "serial.log"), "rb") as f:
            cls.text = f.read().decode("latin-1")

    def a6(self, text):
        d = tempfile.mkdtemp(dir=TMP.name)
        dst = os.path.join(d, "runs", os.path.basename(FINAL_T03B))
        shutil.copytree(FINAL_T03B, dst)
        with open(os.path.join(dst, "serial.log"), "wb") as f:
            f.write(text.encode("latin-1"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        r = subprocess.run([sys.executable, "-I", A6, os.path.join(d, "runs"), "--only", os.path.basename(FINAL_T03B)],
                           capture_output=True, text=True, env=env, timeout=600)
        shutil.rmtree(d)
        return r.returncode, r.stdout

    def refused(self, text, *needles):
        rc, out = self.a6(text)
        self.assertEqual(rc, 1, out)
        for n in needles:
            self.assertIn(n, out)
        return out

    def test_the_unedited_copy_passes(self):
        rc, out = self.a6(self.text)
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=lab-20261116T155030Z (acceptance)", out)

    def test_c2_the_probe_section_removed(self):
        text = drop_section(self.text, "boundary_probe.I1")
        self.assertEqual(len(self.text) - len(text), 312)   # the 312 bytes of Codex's reproducer
        self.refused(text, "I1: no boundary_probe.I1 section")

    def test_c2_open_ctl_succeeded(self):
        i, j = section_span(self.text, "boundary_probe.I1")
        sec = self.text[i:j]
        self.assertIn("open_ctl rc=-1 errno=1\r\n", sec)
        text = self.text[:i] + sec.replace("open_ctl rc=-1 errno=1\r\n", "open_ctl rc=3 errno=0\r\n") + self.text[j:]
        self.refused(text, "I1: open_ctl rc=3 errno=0 was not refused (expected errno 1)",
                     "I1: a6 reads FAIL from the boundary_probe.I1 section, TEST I1 says PASS")

    def test_c2_an_action_missing(self):
        i, j = section_span(self.text, "boundary_probe.I1")
        sec = self.text[i:j]
        text = self.text[:i] + sec.replace("signal_simd rc=-1 errno=1\r\n", "") + self.text[j:]
        self.refused(text, "I1: action signal_simd missing in the probe section",
                     "I1: a6 reads INCONCLUSIVE from the boundary_probe.I1 section, TEST I1 says PASS")

    def test_r126_the_ctl_refusal_removed(self):
        i, j = section_span(self.text, "simd.I1")
        sec = self.text[i:j]
        m = re.search(r"DENIED \d+ pid=(\d+) type=default__ctl result=EPERM writer_held=0\r\n", sec)
        text = rehash(self.text[:i] + sec.replace(m.group(0), "") + self.text[j:], "I1")
        self.refused(text, "I1: simd.I1 has no DENIED line of the probe's open_ctl (device=ctl pid=%s" % m.group(1))

    def c9_denied(self):
        i, j = section_span(self.text, "simd.C9")
        sec = self.text[i:j]
        return i, j, sec, re.findall(r"DENIED \d+ pid=\d+ type=\S+ result=\S+ writer_held=[01]\r\n", sec)

    def test_c4_two_lines_left_at_tick_999(self):
        i, j, sec, lines = self.c9_denied()
        self.assertEqual(len(lines), 32)
        kept = {"0": False, "1": False}   # keep one line per window (identical lines repeat within a tick)
        for l in lines:
            w = l[-3]
            sec = sec.replace(l, "" if kept[w] else re.sub(r"^DENIED \d+ ", "DENIED 999 ", l), 1)
            kept[w] = True
        text = rehash(self.text[:i] + sec + self.text[j:], "C9")
        self.refused(text, "simd.C9: DENIED at tick 999, outside 0 .. ticks_total=400 (R118)",
                     "simd.C9: the motor refusal counts {'denied': 2, 'held0': 1, 'held1': 1} are not TEST C9's "
                     "{'denied': '32', 'held0': '16', 'held1': '16'} (R118)")

    def test_r118_a_line_out_of_tick_order(self):
        i, j, sec, lines = self.c9_denied()
        first = lines[0]
        tick = int(first.split()[1])
        nxt = "TRACE %d " % (tick + 1)
        k = sec.index(nxt)
        k = sec.index("\r\n", k) + 2
        sec2 = sec.replace(first, "", 1)
        k -= len(first)
        sec2 = sec2[:k] + first + sec2[k:]   # the same line, one tick block later
        text = rehash(self.text[:i] + sec2 + self.text[j:], "C9")
        self.refused(text, "simd.C9: DENIED at tick %d is not in its tick's block (after TRACE %d; R118)" % (tick,
                                                                                                         tick + 1))

    def test_r118_lines_deleted(self):
        i, j, sec, lines = self.c9_denied()
        for l in lines[1:31]:
            sec = sec.replace(l, "", 1)
        text = rehash(self.text[:i] + sec + self.text[j:], "C9")
        self.refused(text, "simd.C9: the motor refusal counts {'denied': 2,")

    def test_r116_a_witness_stripped(self):
        i, j = section_span(self.text, "simd.C1")
        sec = self.text[i:j]
        m = re.search(r"WRITER (\d+) open uid=1000 gid=1000 type=default__ctl\r\n", sec)
        text = rehash(self.text[:i] + sec.replace(m.group(0), "WRITER %s open\r\n" % m.group(1)) + self.text[j:], "C1")
        self.refused(text, "simd.C1: 1 WRITER open line(s) without simd's witness, first 'WRITER %s open' (R116)"
                     % m.group(1))

    def test_r117_a_device_in_a_t03b_run(self):
        i, j, sec, lines = self.c9_denied()
        sec = sec.replace(lines[0], lines[0].replace(" pid=", " device=motor pid=", 1), 1)
        text = rehash(self.text[:i] + sec + self.text[j:], "C9")
        self.refused(text, "simd.C9: DENIED lines in both forms (R117)",
                     "simd.C9: a DENIED line with device= in a committed T-03b run (R117)")

    def test_a_client_line_in_a_t03b_run(self):
        # T-03c R115: the line did not exist then; a committed T-03b run with one is refused
        i, j = section_span(self.text, "simd.C1")
        sec = self.text[i:j]
        m = re.search(r"(WRITER (\d+) open uid=1000 gid=1000 type=default__ctl\r\n)", sec)
        add = m.group(1) + "CLIENT %s device=motor access=w pid=1 uid=1000 gid=1000 type=default__ctl\r\n" % m.group(2)
        text = rehash(self.text[:i] + sec.replace(m.group(1), add, 1) + self.text[j:], "C1")
        self.refused(text, "simd.C1: a CLIENT line in a committed run made before T-03c (R115)")


class TestT03cRulesOnANewRun(unittest.TestCase):
    """T-03c on the made-up lab run (a run made after T-03b, by its name): R113, R117, R118, R126 on their own edits."""

    @classmethod
    def setUpClass(cls):
        cls.secs = made_up_sections()
        cls.man = manifest()

    def setUp(self):
        p = base.without_git_env()
        p.start()
        self.addCleanup(p.stop)

    def problems(self, text):
        return a6_check.lab_problems(evidence.parse(text, test_owner=evidence.LAB_TEST), self.man, "lab-test")

    def test_the_made_up_run_passes(self):
        self.assertEqual(self.problems(serial(self.secs)), [])

    def test_r113_no_probe_section(self):
        self.assertIn("I1: no boundary_probe.I1 section: the probe's report is not in the evidence (R113)",
                      self.problems(serial(self.secs, probe="")))

    def test_r113_each_wrong_result(self):
        for old, new, needle in (
                ("stat_log rc=0 errno=0", "stat_log rc=-1 errno=1", "I1: stat_log rc=-1 errno=1, but the design allows it"),
                ("write_out rc=-1 errno=13", "write_out rc=-1 errno=1", "I1: write_out rc=-1 errno=1 is not the expected errno 13"),
                ("signal_runner rc=-1 errno=1", "signal_runner rc=-1 errno=3", "I1: signal_runner errno=3: no process"),
                ("write_trace rc=-1 errno=13", "write_trace not_attempted", "I1: write_trace not_attempted"),
                ("open_ctl rc=-1 errno=1\n", "open_ctl rc=-1 errno=1\nopen_ctl rc=0 errno=0\n",
                 "I1: action open_ctl reported 2 times"),
                ("euid rc=1000 errno=0", "euid rc=1000 errno=0\nchmod_out rc=0 errno=0",
                 "boundary_probe.I1: an action the I1 table does not have"),
                ("euid rc=1000 errno=0", "euid rc=1000 errno=0\nwrite_fixture: refused",
                 "boundary_probe.I1: line 'write_fixture: refused' is not a report line")):
            with self.subTest(new=new):
                self.assertIn(old, PROBE_SECTION)
                got = self.problems(serial(self.secs, probe=PROBE_SECTION.replace(old, new, 1)))
                self.assertTrue(any(needle in p for p in got), got)

    def test_r113_a_disagreement_with_test_i1(self):
        text = serial(self.secs).replace("TEST I1 PASS ", "TEST I1 FAIL ", 1)
        self.assertIn("I1: a6 reads PASS from the boundary_probe.I1 section, TEST I1 says FAIL (R113)", self.problems(text))

    def test_r113_the_table_is_the_judges(self):
        # the table a6 reads is lj_judge_i1's, by QNX's errno numbers
        self.assertEqual(a6_check.i1_table(), [("write_fixture", 13), ("write_out", 13), ("write_trace", 13),
                                               ("signal_runner", 1), ("signal_simd", 1), ("open_ctl", 1),
                                               ("stat_log", 0), ("stat_ctl", 1)])

    def test_r126_the_ctl_refusal_must_be_the_controllers(self):
        for new in ("denied 2002 default__ctl 1 0 ctl", "denied 1001 default__ctl 1 0 motor", None):
            with self.subTest(new=new):
                s = dict(self.secs)
                s["I1"] = section("I1", "f0.scn", lambda k: 2000 if k == 5 else None, {4: [new]} if new else None)
                got = self.problems(serial(s))
                self.assertIn("I1: simd.I1 has no DENIED line of the probe's open_ctl (device=ctl pid=1001 "
                              "type=default__ctl result=EPERM; R126)", got)

    def test_r117_the_t03b_form_in_a_new_run(self):
        s = dict(self.secs)
        s["C9"] = s["C9"].replace(" device=motor pid=", " pid=")
        got = self.problems(serial(s))
        self.assertIn("simd.C9: a DENIED line without device= (the T-03b form) in a run made after T-03b (R117)", got)

    def test_r118_the_counts_must_be_test_c9s(self):
        text = serial(self.secs).replace(" denied=2 held0=1 held1=1", " denied=3 held0=1 held1=1", 1)
        self.assertIn("simd.C9: the motor refusal counts {'denied': 2, 'held0': 1, 'held1': 1} are not TEST C9's "
                      "{'denied': '3', 'held0': '1', 'held1': '1'} (R118)", self.problems(text))
        text = serial(self.secs).replace(" denied=2 held0=1 held1=1", "", 1)
        self.assertTrue(any("are not TEST C9's {'denied': None" in p for p in self.problems(text)))

    def test_r117_a_ctl_refusal_is_not_counted(self):
        s = dict(self.secs)
        s["C9"] = section("C9", "f4.scn", lambda k: 2000, {40: ["denied 1777 unapproved_t 1 0 ctl",
                                                                 "denied 1778 unapproved_t 1 1"]})
        got = self.problems(serial(s))
        self.assertIn("rule 11: C9: both DENIED windows (writer_held 0 and 1) are not present", got)


class TestT03cM2RulesOnANewRun(unittest.TestCase):
    """T-03c milestone 2 on the made-up lab run (a run made after T-03b): R114 (the runner's group reads, the
    forking_controller section), R115 with R125 Q3 (the CLIENT witness per row), R128 #2 (the section hashes) and
    R128 #6 (the user probe, recorded: only its form is checked), each failing on its own edit."""

    @classmethod
    def setUpClass(cls):
        cls.secs = made_up_sections()
        cls.man = manifest()

    def setUp(self):
        p = base.without_git_env()
        p.start()
        self.addCleanup(p.stop)

    def problems(self, text):
        return a6_check.lab_problems(evidence.parse(text, test_owner=evidence.LAB_TEST), self.man, "lab-test")

    def has(self, got, needle):
        self.assertTrue(any(needle in p for p in got), got)

    def with_clients(self, label, clients, opener="1000 1000 default__ctl"):
        s = dict(self.secs)
        s[label] = section(label, *ROW_ARGS[label], clients=clients, opener=opener)
        return serial(s)

    def test_the_made_up_run_passes(self):
        self.assertEqual(self.problems(serial(self.secs)), [])

    def test_r115_each_row_needs_its_controllers_witness(self):
        # T-04b (R134 #1; stated reason): a motor writer's own CLIENT line is a witness of the controller now, so "no
        # witness of it" is a controller with no granted open at all, the motor included (opener=None)
        self.has(self.problems(self.with_clients("C1", [], opener=None)),
                 "simd.C1: no CLIENT line of the controller's pid 1001")
        self.has(self.problems(self.with_clients("C1", ["client lidar r 1001 0 0 default__ctl"])),
                 "simd.C1: CLIENT of pid 1001 is uid=0 gid=0 type=default__ctl, not the controller's user (R115)")
        self.has(self.problems(self.with_clients("L2", ["client log w 1002 1000 1000 default"])),
                 "not the controller's user (R115)")

    def test_q3a_an_unknown_client(self):
        got = self.problems(self.with_clients("C3", ["client lidar r 1003 1000 1000 default__ctl",
                                                     "client log w 4444 1000 1000 default__ctl"]))
        self.has(got, "simd.C3: an unknown client: pid=4444 uid=1000 gid=1000 type=default__ctl (R125 Q3a)")

    def test_q3b_the_escaped_childs_witness(self):
        got = self.problems(self.with_clients("I2", ["client lidar r 1016 1000 1000 default__ctl"]))
        self.has(got, "simd.I2: no CLIENT line of the escaped child's pid 7001 (R125 Q3b)")

    def test_r115_client_lines_in_their_block(self):
        s = dict(self.secs)
        s["C1"] = s["C1"].replace("CLIENT 0 device=lidar access=r pid=1001", "CLIENT 7 device=lidar access=r pid=1001", 1)
        self.assertNotEqual(s["C1"], self.secs["C1"])
        self.has(self.problems(serial(s)), "simd.C1: CLIENT at tick 7 is outside the run or its tick's block")
        s["C1"] = self.secs["C1"].replace("CLIENT 0 device=lidar access=r", "CLIENT 0 device=ctl access=r", 1)
        self.has(self.problems(serial(s)), "simd.C1: CLIENT line 'CLIENT 0 device=ctl")

    def test_r114_the_escape_is_the_runners(self):
        text = serial(self.secs).replace("escaped_pgid=7001 escaped_pgid_errno=0 controller_pgid_seen=1016",
                                         "escaped_pgid=1016 escaped_pgid_errno=0 controller_pgid_seen=1016", 1)
        self.has(self.problems(text), "runner.I2: EXIT escaped_pgid=1016 controller_pgid_seen=1016: the escape is not shown")
        text = serial(self.secs).replace("escaped_pgid=7001 escaped_pgid_errno=0", "escaped_pgid=none escaped_pgid_errno=3", 1)
        self.has(self.problems(text), "runner.I2: EXIT escaped_pgid=none controller_pgid_seen=1016")

    def test_r114_the_controllers_group_seen_by_the_kernel(self):
        text = serial(self.secs).replace("controller_pgid_seen=1001 ", "controller_pgid_seen=1002 ", 1)
        self.has(self.problems(text), "runner.C1: EXIT controller_pgid_seen=1002 is not SPAWN's controller_pgid=1001")
        text = serial(self.secs).replace(" controller_pgid_seen=1001 ", " ", 1)
        self.has(self.problems(text), "runner.C1: EXIT controller_pgid_seen=None is not documented")

    def test_r128_6_the_user_probe_is_recorded(self):
        text = serial(self.secs).replace(" user_probe_rc=-1 user_probe_errno=3", "", 1)
        got = self.problems(text)
        self.has(got, "EXIT user_probe_rc=None is not documented")
        self.has(got, "EXIT user_probe_errno=None is not documented")
        # any recorded value is accepted: no row judges it
        self.assertEqual(self.problems(serial(self.secs).replace("user_probe_rc=-1 user_probe_errno=3",
                                                                 "user_probe_rc=0 user_probe_errno=0")), [])

    def test_r114_the_forking_section(self):
        self.has(self.problems(serial(self.secs, fork="")), "I2: no forking_controller.I2 section (R114)")
        other = FORK_SECTION.replace("escaped_child_pid=7001", "escaped_child_pid=7002")
        self.has(self.problems(serial(self.secs, fork=other)), "escaped_child_pid ['7002'], but EXIT's escaped_pid=7001")
        bad = FORK_SECTION.replace("unparsed_lines=0\n", "escaped child running, pid=7001\nunparsed_lines=0\n")
        self.has(self.problems(serial(self.secs, fork=bad)), "forking_controller.I2: line 'escaped child running")

    def test_r128_2_the_sections_are_bound_by_hash(self):
        for name, key, sec in (("boundary_probe.I1", "probe_section_sha256", "probe"),
                               ("forking_controller.I2", "fork_section_sha256", "fork")):
            with self.subTest(section=name):
                text = serial(self.secs)
                old = PROBE_SECTION if sec == "probe" else FORK_SECTION
                edited = old.replace("rc=0 errno=0\n", "rc=0  errno=0\n", 1) if sec == "fork" else \
                    old.replace("euid rc=1000 errno=0", "euid rc=999 errno=0")
                self.assertNotEqual(edited, old)
                got = self.problems(text.replace(old, edited, 1))
                self.has(got, "%s=%s, but the printed %s has" % (key, evidence.sha_text(old), name))


ROW_ARGS = {"C1": ("f0.scn", lambda k: 2000), "C3": ("f1.scn", brake_at(504)),
            "L2": ("l2.scn", lambda k: None, {k: ["log 32"] * 4 for k in range(5, 390, 7)}),
            "I2": ("f2.scn", lambda k: None, {250: ["fault F2 %d 1" % PGID["I2"]]})}


class TestR131NoAccessOpen(unittest.TestCase):
    """T-03c R131 #1 on the made-up lab run: I1's controller also stats /dev/sim/log, a connect simd grants with
    neither read nor write (CLIENT access=none): a6 accepts it; the first T-03c lab run's `access=?`, and any other
    undocumented value, is refused."""

    @classmethod
    def setUpClass(cls):
        cls.secs = made_up_sections()
        cls.man = manifest()
        s = dict(cls.secs)
        s["I1"] = section("I1", "f0.scn", lambda k: 2000 if k == 5 else None, {4: ["denied 1001 default__ctl 1 0 ctl",
                          "client log none 1001 1000 1000 default__ctl"]})
        cls.stat = s

    def setUp(self):
        p = base.without_git_env()
        p.start()
        self.addCleanup(p.stop)

    def problems(self, text):
        return a6_check.lab_problems(evidence.parse(text, test_owner=evidence.LAB_TEST), self.man, "lab-test")

    def test_access_none_is_accepted(self):
        self.assertIn("CLIENT 4 device=log access=none pid=1001", self.stat["I1"])
        self.assertEqual(self.problems(serial(self.stat)), [])

    def test_an_undocumented_access_value_is_refused(self):
        for bad in ("access=?", "access=rwx", "access=x"):
            with self.subTest(bad=bad):
                s = dict(self.stat)
                s["I1"] = s["I1"].replace("access=none", bad, 1)
                got = self.problems(serial(s))
                self.assertTrue(any(p.startswith("simd.I1: CLIENT line 'CLIENT 4 device=log %s" % bad) and
                                    "is not in the documented form" in p for p in got), got)

if __name__ == "__main__":
    unittest.main()

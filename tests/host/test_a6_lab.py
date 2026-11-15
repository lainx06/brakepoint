"""T-03a: host/a6_check.py's lab rules (rules 8-lab, 9, 10 and 11, and R50 Q12's trace hashes) on a made-up lab
acceptance log: every simd section is printed by the committed core (tests/host/sim_host.c's script mode, on the
real lab fixtures; C7-replay by its replay mode), the runner sections and lab_test's LAB/TEST lines are written to
match. The made-up log passes; each rule then fails on its own one-change edit, with its own message (R41). The real
lab run is checked by the same rules once it exists (a6 on docs/evidence/T-03a/runs)."""

import hashlib
import os
import re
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


def section(label, fx, cmd_at, extra=None, opener="1000 1000 default__ctl"):
    """A live simd.<label> section of fixture fx, as simd prints it (script mode, with simd's head). `opener` is the
    "<uid> <gid> <type>" simd witnesses on the motor open (R96 #1); the default is the dedicated user."""
    sc = sim_model.parse_scenario(open(os.path.join(FIX, fx), encoding="ascii").read())
    ops, seq = ["open_as " + opener], 0   # R96 #1: the controller holds the motor as the dedicated user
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
        "L1": section("L1", "l1.scn", lambda k: None, {3: ["log 256"], 60: ["log 1"] * 32, 140: ["fault F3 999 1"]}),
        "L2": section("L2", "l2.scn", lambda k: None, {k: ["log 32"] * 4 for k in range(5, 390, 7)}),
        "L3": section("L3", "l3.scn", lambda k: None, {5: ["log 39"], 30: ["fault F2 1013 1", "resolve 0 unblocked",
                                                                           "close"]}),
        # T-03b: F4 (reference cruises; both DENIED windows), the isolation probe (one command then the lease) and the
        # forking controller (idle; F2 at 250)
        "C9": section("C9", "f4.scn", lambda k: 2000,
                      {40: ["denied 1777 unapproved_t 1 0", "denied 1778 unapproved_t 1 1"]}),
        "I1": section("I1", "f0.scn", lambda k: 2000 if k == 5 else None),
        "I2": section("I2", "f2.scn", lambda k: None, {250: ["fault F2 %d 1" % PGID["I2"]]}),
    }
    alog = evidence.accept_log(s["C7"].splitlines())
    rep = subprocess.run([SIM_HOST, "replay", os.path.join(FIX, "f5.scn"), write(alog), "C7-replay"],
                         capture_output=True, text=True).stdout
    s["C7-replay"] = rep
    return s


def runner_section(label):
    scen, ctl, fault, at = LAB_ROWS[label]
    pg = PGID.get(label, 1000 + int(re.sub(r"\D", "", label)))
    lines = ["RUN scenario=%s scenario_sha256=%s controller=%s controller_sha256=%s simd_sha256=%s fault=%s at_tick=%s "
             "args=%d" % (scen, sha_file(scen), ctl, BIN[ctl], BIN["simd"], fault or "none",
                          at if at is not None else "none", 1 if ctl == "log_client" else 0),
             "SPAWN simd_pid=9 controller_pid=%d controller_pgid=%d controller_tick=3 cred_uid=1000 cred_gid=1000 "
             "settypeid=ctl euid=1000" % (pg, pg)]   # R94 #2: the controller runs under the dedicated user
    if fault in ("F2", "F3"):   # F4 is not armed via /dev/sim/ctl -> no ARM line
        lines.append("ARM fault=%s at_tick=%d pgid=%d result=OK" % (fault, at, pg))
    # R96 #2: row I2's forking controller names its escaped child, confirmed gone; the other rows report none
    esc = "escaped_pid=7001 escaped_gone=1" if label == "I2" else "escaped_pid=none escaped_gone=none"
    lines.append("EXIT simd_rc=0 controller=signaled:9 stopped_tick=%s exit_tick=none killed_by_runner=1 group_gone=1 "
                 "user_gone=1 %s timeout=0" % ("251" if label == "C5" else "none", esc))
    return "=== CRASHLAB BEGIN runner.%s\n%s\n=== CRASHLAB END runner.%s rc=0\n" % (label, "\n".join(lines), label)


def serial(sections, tests=None):
    """lab_test's section (LAB, TEST with trace_sha256, TESTS), then the runner and simd sections, then DONE."""
    sha = {l: evidence.sha_text(t) for l, t in sections.items()}
    rsha = {l: evidence.sha_text(runner_section(l)) for l in LAB_ROWS}   # B-T03a-02: the runner-section hash
    ids = LAB_TESTS
    tests = tests or ["TEST %s PASS row%s trace_sha256=%s" % (
        i, (" runner_section_sha256=%s" % rsha[i]) if i in LAB_ROWS else "",
        sha.get(a6_check.LAB_TRACE_OF.get(i, i), "none")) for i in ids]
    n = len(ids)
    out = "=== CRASHLAB BEGIN lab_test\nLAB runner_sha256=%s simd_sha256=%s\n%s\nTESTS total=%d pass=%d fail=0 " \
          "inconclusive=0\n=== CRASHLAB END lab_test rc=0\n" % (BIN["runner"], BIN["simd"], "\n".join(tests), n, n)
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
        gone = serial(self.secs).replace(
            "group_gone=1 user_gone=1 escaped_pid=none escaped_gone=none timeout=0\n=== CRASHLAB END runner.C1",
            "group_gone=0 user_gone=1 escaped_pid=none escaped_gone=none timeout=0\n=== CRASHLAB END runner.C1", 1)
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
            ("L1", section("L1", "l1.scn", lambda k: None, {3: ["log 256"], 140: ["fault F3 999 1"]}),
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
        # C9: a missing DENIED window (drop the writer_held=1 line) -> both windows not present
        s = self.edited("C9", "DENIED 40 pid=1778 type=unapproved_t result=EPERM writer_held=1\n", "")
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
        is refused (containment proven, not assumed)."""
        # the escaped child was reported but not confirmed gone
        s = serial(self.secs).replace("escaped_pid=7001 escaped_gone=1", "escaped_pid=7001 escaped_gone=0", 1)
        got = self.problems(s)
        self.assertTrue(any("EXIT escaped_pid=7001 was not confirmed gone" in p for p in got), got)
        # the forking controller named no escaped child at all (containment unproven)
        s = serial(self.secs).replace("escaped_pid=7001 escaped_gone=1", "escaped_pid=none escaped_gone=none", 1)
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


if __name__ == "__main__":
    unittest.main()

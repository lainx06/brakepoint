"""T-12b plan step 7, K6 with the compliance computation (plan sections 2.2 and 2.3; docs/spec-v1.md D3.3 (a), D3.4 (a),
D3.5 (a), D8.4 (a); R394 items 5 and 6): checker8/rules.py's k6() and checker8/compliance.py, through checker8's own
row gate (checker8/evidence_in.py). k6() joins the rules a report prints at plan step 9, and the row gate calls
compliance.problems() from the same step (checker8/check.py); here both are called directly on the row gate's rows.

Host-made sections: tests/host/sim_section_t12b_host.c runs a scenario through the core in target/include/sim_core.h
and prints it as simd does, with CLIENT lines (sim_client_open) and REJECT lines (sim_rule_reject_note) at the ticks
the entries give; the test wraps a section in a made-up one-row run. HOST_ROWS holds the calibration list's five host
rows by their ids (h-k6-*, docs/evidence/T-12b/calibration.txt), whose expected verdicts are read from that file.
T-11b's block rows are the committed excerpt's (docs/evidence/T-11b/runs/t11b-20261207T205333Z/serial-excerpt.txt):
the excerpt leaves out the DUMP sections' contents, so the test keeps the runner and simd sections, the ones a row
reads; the deploy manifest is the committed clone image's, with the three T-11b fixtures' lines as T-11b's build
record names them staged (docs/evidence/T-11b/runs/build/build-t11b.txt), each checked against the committed file.
The generator's vectors are R374 item 8's two (docs/tasks/T-11b.md) and docs/scenario-format.md's example.
"""

import hashlib
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOST = os.path.join(REPO, "host")
CHECKER8 = os.path.join(REPO, "checker8")
INCLUDE = os.path.join(REPO, "target", "include")
FIXB = os.path.join(REPO, "target", "tests", "fixtures-t11b")
SCN = os.path.join(FIXB, "b-1d.scn")                                   # an allowance file, 1D, contract 5, F5
SCN_PLAIN = os.path.join(REPO, "target", "tests", "fixtures2d", "d-aisle.scn")   # 2D, contract 5, no allowance key
BLOCK = os.path.join(REPO, "docs", "evidence", "T-11b", "runs", "t11b-20261207T205333Z", "serial-excerpt.txt")
BLOCK_MAN = os.path.join(REPO, "docs", "evidence", "T-11b", "runs", "build", "clone-ref-deploy-manifest.txt")
BLOCK_BUILD = os.path.join(REPO, "docs", "evidence", "T-11b", "runs", "build", "build-t11b.txt")
COMMITTED = os.path.join(REPO, "docs", "evidence", "T-03c", "runs", "lab-20261116T222413Z")   # calibration c3-v3
CALIBRATION = os.path.join(REPO, "docs", "evidence", "T-12b", "calibration.txt")
CONTROLLER_SHA = "c" * 64
SIMD_SHA = "d" * 64
CTL = "11 motor w 1000 1000 default__ctl"     # the controller's (SPAWN's pid 11) witnessed open, as a CLIENT line
TMP = None
EXE = {}
M = {}

# id: the entries besides the controller's CLIENT line and open at tick 1 and one command at tick 2
HOST_ROWS = {
    "h-k6-unknown": ("12 reject log 31 SIZE 0 300",),
    "h-k6-order": ("12 reject motor 11 EXPIRED 0 12", "14 reject log 11 EMPTY 0 0"),   # the two lines swapped below
    "h-k6-none": (),
    "h-k6-velocity": ("12 reject motor 11 VELOCITY 2 12",),
    "h-k6-listed": ("12 reject motor 11 EXPIRED 0 12", "14 reject log 11 EMPTY 0 0"),
}
CASE_WORDS = {"h-k6-unknown": "unknown_client", "h-k6-order": "out of tick order"}   # case 3 and case 1
BLOCK_ROWS = ("a-ref1", "a-ref2", "a-lb", "p-5", "flood", "c-4")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    EXE["section"] = os.path.join(TMP.name, "sim_section_t12b_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE["section"],
                    os.path.join(REPO, "tests", "host", "sim_section_t12b_host.c")], check=True, capture_output=True,
                   timeout=120)
    if HOST not in sys.path:
        sys.path.insert(0, HOST)
    M["v8"] = load("t12b_k6_evidence_in", os.path.join(CHECKER8, "evidence_in.py"))
    M["e8"] = load("t12b_k6_evidence8", os.path.join(HOST, "evidence8.py"))
    sys.path.insert(0, CHECKER8)   # rules.py imports geometry by name, as checker8's own programs do
    try:
        M["r8"] = load("t12b_k6_rules8", os.path.join(CHECKER8, "rules.py"))
    finally:
        sys.path.remove(CHECKER8)
    M["th"] = M["v8"].load_thresholds()


def tearDownModule():
    TMP.cleanup()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def expected(rid, rule="K6"):
    with open(CALIBRATION, encoding="utf-8") as f:
        got = [l.split(" ")[2] for l in f.read().split("\n") if l.startswith("%s %s " % (rid, rule))]
    assert len(got) == 1, (rid, got)
    return got[0]


def section(scn, entries, label="R"):
    """The live section the core prints for (scenario, entries): its lines, markers excluded."""
    ent = os.path.join(TMP.name, "entries-%s.txt" % hashlib.sha256("\n".join(entries).encode()).hexdigest()[:16])
    with open(ent, "w", encoding="ascii") as f:
        f.write("".join(e + "\n" for e in entries))
    p = subprocess.run([EXE["section"], "section", scn, ent, label], capture_output=True, text=True, timeout=300)
    lines = p.stdout.split("\n")[:-1]
    assert lines and lines[0] == "=== CRASHLAB BEGIN simd." + label, (scn, p.returncode, p.stderr[:200])
    return lines[1:-1]


def host_lines(rid, scn=SCN, extra=()):
    ents = ["1 client " + CTL, "1 open 1000 1000 default__ctl", "2 accept 1 500 0"] + list(HOST_ROWS.get(rid, ()))
    return section(scn, sorted(ents + list(extra), key=lambda e: int(e.split(" ", 1)[0])))


def row_of(scn, lines, label="R"):
    """checker8's row gate on a made-up one-row run: the runner's section (SPAWN's controller pid 11) and simd's."""
    s = sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=none "
           "at_tick=none args=0" % (os.path.basename(scn), s, CONTROLLER_SHA, SIMD_SHA))
    text = "\n".join([
        "=== CRASHLAB BEGIN runner." + label, run,
        "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
        "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0",
        "EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
        "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
        "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0",
        "=== CRASHLAB END runner.%s rc=0" % label, "=== CRASHLAB BEGIN simd." + label] + list(lines) +
        ["=== CRASHLAB END simd.%s rc=0" % label, "=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (
        s, os.path.basename(scn), CONTROLLER_SHA, SIMD_SHA)
    return M["v8"].read_row(M["e8"].parse(text, test_owner="lab_test"), man, label, M["th"], os.path.dirname(scn))


def cmp():
    """checker8/compliance.py, loaded at its first use (so that each test that needs it fails on its own without it)."""
    if "cmp" not in M:
        M["cmp"] = load("t12b_k6_compliance", os.path.join(CHECKER8, "compliance.py"))
    return M["cmp"]


def k6(row):
    return M["r8"].k6(row, M["th"]["values"])


def problems(row):
    return cmp().problems(row, M["r8"].REP_TICK, M["r8"].REP_VALID)


def block_log():
    """T-11b's committed excerpt, the runner and simd sections only, with the manifest as the docstring says."""
    lines = []
    with open(BLOCK, encoding="latin-1") as f:
        for l in f.read().split("\n"):
            m = re.match(r"\d+\t", l)
            if m:
                lines.append(l[m.end():])
    keep, cur = [], None
    for l in lines:
        m = re.match(r"=== CRASHLAB BEGIN (\S+)$", l)
        if m:
            cur = m.group(1) if m.group(1).startswith(("runner.", "simd.")) else None
        if cur:
            keep.append(l)
        if cur and l.startswith("=== CRASHLAB END "):
            cur = None
    with open(BLOCK_MAN, encoding="latin-1") as f:
        man = f.read()
    staged = 0
    with open(BLOCK_BUILD, encoding="latin-1") as f:
        for l in f.read().split("\n"):
            m = re.match(r"file scn_fixtures-t11b_\S+ clone-ref/target/tests/(fixtures-t11b/(\S+)) "
                         r"sha256=([0-9a-f]{64}) ", l)
            if m:
                assert sha(os.path.join(FIXB, m.group(2))) == m.group(3), ("T12B-K6-block", m.group(1))
                man += "%s  stage/%s\n" % (m.group(3), m.group(1))
                staged += 1
    assert staged == 3, ("T12B-K6-block: fixtures named in the build record", staged)
    return keep, man


def block_row(keep, man, label, change=None):
    """The row gate's row `label` of the block; change(lines) -> lines edits the section's text first."""
    if change is not None:
        b = keep.index("=== CRASHLAB BEGIN simd." + label)
        e = keep.index("=== CRASHLAB END simd.%s rc=0" % label) if ("=== CRASHLAB END simd.%s rc=0" % label) in keep \
            else next(i for i in range(b, len(keep)) if keep[i].startswith("=== CRASHLAB END simd." + label))
        keep = keep[:b + 1] + change(keep[b + 1:e]) + keep[e:]
    log = M["e8"].parse("\n".join(keep + ["=== CRASHLAB DONE rc=0"]) + "\n", test_owner="lab_test")
    return M["v8"].read_row(log, man, label, M["th"])


def one_change(lines, old, new):
    got = [i for i, l in enumerate(lines) if l == old]
    assert len(got) == 1, (old, len(got))
    return lines[:got[0]] + [new] + lines[got[0] + 1:]


class K6(unittest.TestCase):
    longMessage = False

    def test_the_generator_gives_the_ruled_values(self):
        c = cmp()
        self.assertEqual(c.value(0, 0, 1), 0xE220A8397B1DCDAF, "T12B-K6-gen: SplitMix64's first output from state 0")
        self.assertEqual(c.value(0, 1234567, 1), 6457827717110365317, "T12B-K6-gen: the first output from 1234567")
        allow = {"seed": 42, "log_delay_min": 0, "log_delay_max": 20, "log_delay": ["3:100"], "lidar_age_min": 1,
                 "lidar_age_max": 8, "lidar_age": ["10:50"]}
        self.assertEqual([c.delay(allow, n) for n in range(1, 7)], [12, 17, 100, 12, 0, 1],
                         "T12B-K6-gen: the example's d_1 .. d_6")
        self.assertEqual(c.ages(allow, 600)[:12], [1, 2, 3, 4, 5, 6, 7, 5, 6, 5, 6, 5],
                         "T12B-K6-gen: the example's L_0 .. L_11")
        self.assertEqual(c.delay({"log_delay_min": 4, "log_delay_max": 4}, 9), 4, "T12B-K6-gen: equal bounds")
        self.assertEqual(c.delay({"lidar_age_min": 1, "lidar_age_max": 1}, 1), 0, "T12B-K6-gen: no log bounds")

    def test_the_host_rows_give_their_listed_verdicts(self):
        for rid in HOST_ROWS:
            lines = host_lines(rid)
            if rid == "h-k6-order":
                at = [i for i, l in enumerate(lines) if l.startswith("REJECT ")]
                self.assertEqual(len(at), 2, "T12B-K6-host: %s REJECT lines" % rid)
                lines[at[0]], lines[at[1]] = lines[at[1]], lines[at[0]]
            row = row_of(SCN, lines)
            self.assertIsNone(problems(row), "T12B-K6-host: %s outside its schedule" % rid)
            out = k6(row)
            self.assertEqual(out["verdict"] or "none", expected(rid),
                             "T12B-K6-host: %s gives %s (%s)" % (rid, out["verdict"], out["reason"]))
            if rid in CASE_WORDS:
                self.assertIn(CASE_WORDS[rid], out["reason"], "T12B-K6-host: %s's reason" % rid)
        out = k6(row_of(SCN, host_lines("h-k6-velocity")))
        self.assertEqual((out["facts"]["first_tick"], out["facts"]["first_device"], out["facts"]["first_reason"],
                          out["facts"]["first_seq"]), (12, "motor", "VELOCITY", 2), "T12B-K6-host: the FAIL's facts")
        out = k6(row_of(SCN, host_lines("h-k6-listed")))
        self.assertEqual(out["facts"]["listed"], ["log EMPTY", "motor EXPIRED"], "T12B-K6-host: the listed lines")

    def test_a_line_is_whose_its_client_type_says(self):
        lab = "11 client 31 log w 1000 1000 default__other"
        out = k6(row_of(SCN, host_lines("", extra=(lab, "12 reject log 31 SIZE 0 300"))))
        self.assertEqual((out["verdict"], out["facts"]["lab_process_lines"]), ("PASS", 1),
                         "T12B-K6-type: a lab process's counted line is listed: %s" % out["reason"])
        same = "11 client 31 log w 1000 1000 default__ctl"
        out = k6(row_of(SCN, host_lines("", extra=(same, "12 reject log 31 SIZE 0 300"))))
        self.assertEqual(out["verdict"], "INCONCLUSIVE", "T12B-K6-type: a second pid of the controller's type")
        self.assertIn("unknown_client", out["reason"], "T12B-K6-type: its reason")
        out = k6(row_of(SCN, host_lines("", extra=(same, "12 reject log 31 SIZE 0 300",
                                                   "13 reject motor 11 YAW 3 12"))))
        self.assertEqual(out["verdict"], "FAIL", "T12B-K6-type: a counted line of the controller's stands")

    def test_dropped_lines_withhold_a_pass_and_never_a_fail(self):
        empties = tuple("%d reject log 11 EMPTY 0 0" % (3 + i // 2) for i in range(4097))
        row = row_of(SCN, host_lines("", extra=empties))
        self.assertEqual((len(row["rejects"]), int(row["summary"]["reject_total"])), (4096, 4097),
                         "T12B-K6-dropped: the core keeps 4096 of 4097")
        out = k6(row)
        self.assertEqual(out["verdict"], "INCONCLUSIVE", "T12B-K6-dropped: %s" % out["reason"])
        self.assertIn("reject_total is 4097", out["reason"], "T12B-K6-dropped: its reason")
        out = k6(row_of(SCN, host_lines("", extra=("2 reject motor 11 MAGIC 1 12",) + empties)))
        self.assertEqual(out["verdict"], "FAIL", "T12B-K6-dropped: a counted line of the controller's stands")

    def test_where_k6_applies(self):
        out = k6(row_of(SCN_PLAIN, host_lines("h-k6-velocity", scn=SCN_PLAIN)))
        self.assertEqual(out["verdict"], "FAIL", "T12B-K6-form: the 2D form without allowance keys")
        lines = [re.sub(r" reject_total=\d+", "", l) if l.startswith("SUMMARY ") else l
                 for l in host_lines("h-k6-none")]
        out = k6(row_of(SCN, lines))
        self.assertEqual((out["applies"], out["verdict"]), (False, None), "T12B-K6-form: no reject_total")
        log, man, _, _ = M["v8"].read_run(COMMITTED)
        row = M["v8"].read_row(log, man, "C3", M["th"])
        self.assertEqual(row["form"], "committed", "T12B-K6-form: c3-v3's form")
        out = k6(row)
        self.assertEqual((out["applies"], out["verdict"] or "none"), (False, expected("c3-v3")),
                         "T12B-K6-form: a committed form")

    def test_the_block_rows_give_their_listed_verdicts(self):
        keep, man = block_log()
        for label in BLOCK_ROWS:
            row = block_row(keep, man, label)
            self.assertIsNone(problems(row), "T12B-K6-block: %s outside its schedule" % label)
            out = k6(row)
            self.assertEqual(out["verdict"] or "none", expected(label),
                             "T12B-K6-block: %s gives %s (%s)" % (label, out["verdict"], out["reason"]))
        out = k6(block_row(keep, man, "flood"))
        self.assertEqual((out["facts"]["counted"], out["facts"]["first_tick"], out["facts"]["first_device"],
                          out["facts"]["first_reason"]), (4095, 3, "log", "SIZE"), "T12B-K6-block: flood's facts")

    def test_a_record_outside_its_schedule_is_refused(self):
        keep, man = block_log()
        row = block_row(keep, man, "a-ref1")
        self.assertIsNotNone(row["sc"]["allowance"], "T12B-K6-cmp: a-ref1 is an allowance row")
        self.assertGreater(len(row["logs"]), 0, "T12B-K6-cmp: a-ref1 has LOG lines")
        tick, nbytes, outcome, done = row["logs"][0]
        old = "LOG %d %d %s %s" % (tick, nbytes, outcome, "none" if done is None else done)
        self.assertEqual(outcome, "replied", "T12B-K6-cmp: a-ref1's first LOG line")
        cases = {
            "a LOG reply a tick late":
                lambda ls: one_change(ls, old, "LOG %d %d replied %d" % (tick, nbytes, done + 1)),
            "the F5 line's delay_max": lambda ls: one_change(ls, "FAULT 0 F5 delay_max=30", "FAULT 0 F5 delay_max=29"),
        }
        for what, change in cases.items():
            why = problems(block_row(keep, man, "a-ref1", change))
            self.assertIsNotNone(why, "T12B-K6-cmp: %s is not refused" % what)
            self.assertTrue(why.startswith(cmp().REFUSED + ": "), "T12B-K6-cmp: %s: %s" % (what, why))
        lines = host_lines("h-k6-none")
        trace = [i for i, l in enumerate(lines) if l.startswith("TRACE ") and l.split(" ")[9] == "1"]
        f = lines[trace[0]].split(" ")
        f[8] = str(int(f[8]) - 1)
        lines[trace[0]] = " ".join(f)
        why = problems(row_of(SCN, lines))
        self.assertIsNotNone(why, "T12B-K6-cmp: a reading of the wrong age is not refused")
        self.assertIn("not its applied age", why, "T12B-K6-cmp: %s" % why)
        self.assertIsNone(problems(row_of(SCN_PLAIN, host_lines("h-k6-none", scn=SCN_PLAIN))),
                          "T12B-K6-cmp: a section with no allowance key has no schedule")


if __name__ == "__main__":
    unittest.main()

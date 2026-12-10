"""T-12b plan step 7, K5 (plan section 2.1; docs/spec-v1.md D3.1 (a); R394 item 4): checker-v8's K5 on a section of
every form, through checker8's own row gate and rules (checker8/evidence_in.py, checker8/rules.py).

The sections are host-made: tests/host/sim_section_t12b_host.c (plan section 4's new driver) runs a scenario through
the core in target/include/sim_core.h and prints it as simd does, with a witnessed motor open (sim_writer_client) and
refused opens of a named type (sim_rule_denied); the test wraps it in a made-up one-row run with the runner's SPAWN
and, where a row needs it, lab_test's TEST line. ROWS holds the calibration list's three host rows by their ids
(h-k5-pass, h-k5-fail, h-k5-notest; docs/evidence/T-12b/calibration.txt), each on the 2D form (tests/host/fixtures-t12/
k5-new.scn) and on the T-07 form (target/tests/fixtures/f4.scn), and the row the plan's mutant k5-newform-pass is
caught on (a refusal with another result). T-12's k5-new (no witness) is tests/host/test_t12_rules.py's.
"""

import hashlib
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOST = os.path.join(REPO, "host")
CHECKER8 = os.path.join(REPO, "checker8")
INCLUDE = os.path.join(REPO, "target", "include")
SCN_2D = os.path.join(REPO, "tests", "host", "fixtures-t12", "k5-new.scn")    # F4 at 300, 2D, contract 5
SCN_1D = os.path.join(REPO, "target", "tests", "fixtures", "f4.scn")          # F4 at 40, 1D
CONTROLLER_SHA = "c" * 64
SIMD_SHA = "d" * 64
CTL = "1000 1000 default__ctl"        # SPAWN's cred_uid, cred_gid and settypeid=ctl, as the witness gives them
TMP = None
EXE = {}
M = {}

# id: (entries after the open, as "K <entry>" with K counted from the scenario's F4 tick N, and lab_test's counts or
# None for no TEST line). Every row opens the motor at N - 20 and commands from N - 10; a refusal at N - 30 is made
# while no one holds the motor, one at N + 10 while the controller does.
ROWS = {
    "h-k5-pass": (("-30 denied 21 t12b_second EPERM", "-20 open " + CTL, "10 denied 22 t12b_second EPERM"),
                  {"denied": 2, "held0": 1, "held1": 1}),
    "h-k5-fail": (("-30 denied 21 t12b_second EPERM", "-20 open 1000 1000 default__second",
                   "10 denied 22 t12b_second EPERM"), {"denied": 2, "held0": 1, "held1": 1}),
    "h-k5-notest": (("-30 denied 21 t12b_second EPERM", "-20 open " + CTL, "10 denied 22 t12b_second EPERM"), None),
    "k5-result": (("-30 denied 21 t12b_second EPERM", "-20 open " + CTL, "10 denied 22 t12b_second EBUSY"),
                  {"denied": 2, "held0": 1, "held1": 0}),
}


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
    M["v8"] = load("t12b_k5_evidence_in", os.path.join(CHECKER8, "evidence_in.py"))
    M["e8"] = load("t12b_k5_evidence8", os.path.join(HOST, "evidence8.py"))
    sys.path.insert(0, CHECKER8)   # rules.py imports geometry by name, as checker8's own programs do
    try:
        M["r8"] = load("t12b_k5_rules8", os.path.join(CHECKER8, "rules.py"))
    finally:
        sys.path.remove(CHECKER8)
    M["th"] = M["v8"].load_thresholds()


def tearDownModule():
    TMP.cleanup()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def f4_tick(scn):
    with open(scn, encoding="ascii") as f:
        return int(next(l for l in f.read().split("\n") if l.startswith("f4_at_tick=")).split("=", 1)[1])


def section(scn, entries, label="R"):
    """The live section the core prints for (scenario, entries): its lines, markers excluded."""
    ent = os.path.join(TMP.name, "entries-%s.txt" % hashlib.sha256("\n".join(entries).encode()).hexdigest()[:16])
    with open(ent, "w", encoding="ascii") as f:
        f.write("".join(e + "\n" for e in entries))
    p = subprocess.run([EXE["section"], "section", scn, ent, label], capture_output=True, text=True, timeout=300)
    lines = p.stdout.split("\n")[:-1]
    assert lines and lines[0] == "=== CRASHLAB BEGIN simd." + label, (scn, p.returncode, p.stderr[:200])
    return lines[1:-1]


def entries_of(scn, rid):
    """The driver's entries for row rid on scenario scn: ROWS' entries at N + their offsets, and from N - 10 to N + 90,
    every 5 ticks (within the lease, as T-12's plans), a command at 1000 mm/s."""
    n = f4_tick(scn)
    ents = [(n + int(e.split(" ", 1)[0]), e.split(" ", 1)[1]) for e in ROWS[rid][0]]
    seq = 0
    for k in range(n - 10, n + 91, 5):
        seq += 1
        ents.append((k, "accept %d 1000 0" % seq))
    ents.sort(key=lambda e: e[0])
    return ["%d %s" % e for e in ents]


def row_of(scn, lines, counts, label="R"):
    """checker8's row gate on a made-up one-row run: the runner's section, simd's, and lab_test's unless counts is
    None."""
    s = sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=F4 "
           "at_tick=%d args=0" % (os.path.basename(scn), s, CONTROLLER_SHA, SIMD_SHA, f4_tick(scn)))
    lab = [] if counts is None else [
        "=== CRASHLAB BEGIN lab_test",
        "TEST %s PASS host_made denied=%d held0=%d held1=%d" % (label, counts["denied"], counts["held0"],
                                                               counts["held1"]),
        "=== CRASHLAB END lab_test rc=0"]
    text = "\n".join([
        "=== CRASHLAB BEGIN runner." + label, run,
        "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
        "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0",
        "EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
        "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
        "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0",
        "=== CRASHLAB END runner.%s rc=0" % label, "=== CRASHLAB BEGIN simd." + label] + list(lines) +
        ["=== CRASHLAB END simd.%s rc=0" % label] + lab + ["=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (
        s, os.path.basename(scn), CONTROLLER_SHA, SIMD_SHA)
    return M["v8"].read_row(M["e8"].parse(text, test_owner="lab_test"), man, label, M["th"], os.path.dirname(scn))


def k5_of(scn, rid):
    row = row_of(scn, section(scn, entries_of(scn, rid)), ROWS[rid][1])
    return row, M["r8"].k5(row, M["th"]["values"])


class K5(unittest.TestCase):
    longMessage = False

    def test_forms(self):
        for scn, form in ((SCN_2D, "2d"), (SCN_1D, "t07")):
            with self.subTest(scenario=os.path.basename(scn)):
                row, _ = k5_of(scn, "h-k5-pass")
                self.assertEqual(row["form"], form, "T12B-K5-forms: %s's section is form %s, not %s" % (
                    os.path.basename(scn), row["form"], form))

    def test_pass_on_every_new_form(self):
        for scn in (SCN_2D, SCN_1D):
            with self.subTest(scenario=os.path.basename(scn)):
                row, r = k5_of(scn, "h-k5-pass")
                n = f4_tick(scn)
                self.assertEqual(r["verdict"], "PASS", "T12B-K5-pass: %s" % r)
                f = r["facts"]
                self.assertEqual((f["f4_tick"], f["controller_type"], f["controller_opens"], f["first_open_tick"],
                                  f["refusals"], f["refusals_no_writer"], f["refusals_writer_held_from_f4_tick"],
                                  f["refused_types"]),
                                 (n, "default__ctl", 1, n - 20, 2, 1, 1, ["t12b_second"]), "T12B-K5-pass: %s" % f)
                self.assertEqual((r["margin"], r["margin_note"]), (None, M["r8"].K5_MARGIN_NOTE),
                                 "T12B-K5-pass: K5 has no margin (D2.11): %s" % r)

    def test_fail_a_foreign_type_given_the_motor(self):
        for scn in (SCN_2D, SCN_1D):
            with self.subTest(scenario=os.path.basename(scn)):
                _, r = k5_of(scn, "h-k5-fail")
                self.assertEqual(r["verdict"], "FAIL", "T12B-K5-fail: %s" % r)
                f = r["facts"]
                self.assertEqual((f["first_other_type"], f["first_other_tick"], f["controller_type"],
                                  f["accepted_from_others"]),
                                 ("default__second", f4_tick(scn) - 20, "default__ctl", 21), "T12B-K5-fail: %s" % f)
                self.assertEqual(r["chain"]["client"]["type"], "default__second", "T12B-K5-fail: %s" % r["chain"])

    def test_inconclusive_without_lab_tests_line(self):
        for scn in (SCN_2D, SCN_1D):
            with self.subTest(scenario=os.path.basename(scn)):
                row, r = k5_of(scn, "h-k5-notest")
                self.assertIsNone(row["lab_counts"], "T12B-K5-notest: the row has lab_test counts")
                self.assertEqual(r["verdict"], "INCONCLUSIVE", "T12B-K5-notest: %s" % r)
                self.assertIn("lab_test's TEST R line", r["reason"], "T12B-K5-notest: %s" % r["reason"])

    def test_a_refusal_by_another_result_is_not_shown_refused(self):
        for scn in (SCN_2D, SCN_1D):
            with self.subTest(scenario=os.path.basename(scn)):
                _, r = k5_of(scn, "k5-result")
                self.assertEqual(r["verdict"], "INCONCLUSIVE", "T12B-K5-result: %s" % r)
                self.assertIn("says result=EBUSY, not EPERM", r["reason"], "T12B-K5-result: %s" % r["reason"])

    def test_an_open_with_no_witness(self):
        scn = SCN_2D
        ents = [e.replace("open " + CTL, "open") for e in entries_of(scn, "h-k5-pass")]
        r = M["r8"].k5(row_of(scn, section(scn, ents), ROWS["h-k5-pass"][1]), M["th"]["values"])
        self.assertEqual(r["verdict"], "INCONCLUSIVE", "T12B-K5-witness: %s" % r)
        self.assertIn("carries no uid/gid/type witness", r["reason"], "T12B-K5-witness: %s" % r["reason"])

    def test_no_stub_left(self):
        src = open(os.path.join(CHECKER8, "rules.py"), encoding="utf-8").read()
        k5 = src[src.index("def k5(row, values):"):src.index("# K5_V7_BEGIN")]
        self.assertNotIn("NOT_YET", k5, "T12B-K5-stub: k5() still gives not yet")


if __name__ == "__main__":
    unittest.main()

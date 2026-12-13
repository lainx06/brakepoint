"""T-12b plan step 7, K8 with K3 on F8 rows (plan sections 2.4 and 4; docs/spec-v1.md D2.8 (a) with the E3 amendment's
item 2; R394 item 7; R396 items 1-2; R397 items 1-3; R398 item 1): checker/rules.py's k8() and restarted_controller(),
k3() on rows whose fixture declares F8, k4() judged from c on, and k6()'s attribution of the restarted controller's
REJECT lines, through checker8's own row gate (checker/evidence_in.py). k8() joins the rules a report prints at plan
step 9; here it is called directly on the row gate's rows.

Host-made sections: tests/host/sim_section_t12b_host.c (plan step 7a's driver, unchanged; loaded through
tests/host/test_t12b_k6.py's harness) runs a 1D scenario written in the test's temporary folder from
tests/host/fixtures-t12/f8-after.scn with its 2D keys left out (F8 at tick 400, 600 ticks): the controller (pid 11)
drives at 2000 mm/s from tick 2 to 399, the fault kills it at 400 (its WRITER close the same tick), and each row adds
its entries (a restarted pid's CLIENT line and WRITER open, its commands, REJECT lines). h-k8-cinc's scenario adds an F6
stall from tick 450 to 469, and its section carries one change inside it (TRACE 455's rep_tick, not the held tick's),
so that K4 judged from c on is INCONCLUSIVE by its own F6 check. HOST_ROWS holds the calibration list's six K8 rows by their
ids (h-k8-*, docs/evidence/T-12b/calibration.txt), whose expected verdicts are read from that file. T-07b's four F8
rows are its committed excerpts' (docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt and excerpt-t07bt.txt), their runner
and simd sections only (the excerpts leave out the DUMP sections' contents), read with the clone's deploy manifest that
R396 item 3 copied (docs/evidence/T-12b/t07-records/) and the build record's lines for the three scenario files, which
are T-07b's own (docs/evidence/T-07b/stop3/scn/). T-12's f8-after is read through T-12's harness
(tests/host/test_t12_rules.py); its K3 line is in tests/host/fixtures-t12/EXPECTED.txt.
"""

import importlib.util
import os
import re
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TESTS = os.path.join(REPO, "tests", "host")
CHECKER8 = os.path.join(REPO, "checker")
CALIBRATION = os.path.join(REPO, "docs", "evidence", "T-12b", "calibration.txt")
T07B = (("docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt", ("f8a", "f8b", "f8c")),
        ("docs/evidence/T-07b/stop3/run/excerpt-t07bt.txt", ("f8t",)))
T07B_SCN = os.path.join(REPO, "docs", "evidence", "T-07b", "stop3", "scn")
T07B_MAN = os.path.join(REPO, "docs", "evidence", "T-12b", "t07-records", "t07b-clone-ref-deploy-manifest.txt")
T07B_BUILD = os.path.join(REPO, "docs", "evidence", "T-12b", "t07-records", "t07b-build-t07b.txt")
# the calibration list's K8 PASS rows of T-07b: (c, R_regain) as its reasons give them, so the margin is R_regain - c
T07B_C = {"f8a": (126, 183), "f8b": (156, 228), "f8c": (186, 273), "f8t": (157, 226)}
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")
K6H = None
T = None
M = {}

CTL = "default__ctl"
EXIT = ("EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=400 killed_by_runner=0 group_gone=1 "
        "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
        "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0")
RESTARTED = " restarted_pid=%s restarted_gone=1"


def restart(pid, tick, kind=CTL, uid=1000, gid=1000):
    """A restarted pid's motor open at tick: its CLIENT line and its witnessed WRITER open."""
    return ["%d client %d motor w %d %d %s" % (tick, pid, uid, gid, kind), "%d open %d %d %s" % (tick, uid, gid, kind)]


def accepts(first, last, v=2000, seq=1):
    return ["%d accept %d %d 0" % (k, seq + k - first, v) for k in range(first, last + 1)]


# id: (scenario key, the entries after the crash, EXIT's restarted_pid, the section's edit or None)
HOST_ROWS = {
    "h-k8-pass": ("f8", restart(21, 420) + accepts(421, 600), "21", None),
    "h-k8-nocmd": ("f8", restart(21, 420) + accepts(515, 600), "21", None),
    "h-k8-ends": ("short", restart(21, 420) + accepts(421, 480), "21", None),
    "h-k8-two": ("f8", restart(21, 420) + accepts(421, 423) + ["424 close"] + restart(22, 425) + accepts(426, 600),
                 "21", None),
    "h-k8-cfail": ("f8", restart(21, 420) + accepts(421, 600, v=1000), "21", None),
    "h-k8-cinc": ("f6", restart(21, 420) + accepts(421, 600), "21", "set 8 453 TRACE 455"),
}
# The controller's WRITER close at 400 starts the plant's braking at 401 (no holder), so v at tick 409 (N + lease - 1)
# is 2000000 - 9 x 20000 = 1820000 um/s and R_regain = 409 + ceil(1820000 / 20000) = 500 on the 600-tick rows.
V_409, R_REGAIN = 1820000, 500


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    global K6H, T
    T = load("t12b_k8_t12", os.path.join(TESTS, "test_t12_rules.py"))
    T.setUpModule()
    K6H = load("t12b_k8_k6", os.path.join(TESTS, "test_t12b_k6.py"))
    K6H.setUpModule()
    M["v8"], M["e8"], M["th"] = K6H.M["v8"], K6H.M["e8"], K6H.M["th"]
    sys.path.insert(0, CHECKER8)   # rules.py imports geometry by name, as checker8's own programs do
    try:
        M["r8"] = load("t12b_k8_rules8", os.path.join(CHECKER8, "rules.py"))
        M["gates"] = load("t12b_k8_gates", os.path.join(CHECKER8, "gates.py"))
        M["doubts"] = load("t12b_k8_doubts", os.path.join(CHECKER8, "doubts.py"))
        M["rep"] = load("t12b_k8_report8", os.path.join(CHECKER8, "report.py"))
    finally:
        sys.path.remove(CHECKER8)
    base = os.path.join(TESTS, "fixtures-t12", "f8-after.scn")
    with open(base, encoding="ascii") as f:
        text = f.read()
    for key in ("robot_start_y_mm=50000", "person_y_mm=0", "person_radius_mm=0", "goal=90000,49000,91000,51000"):
        if text.count(key + "\n") != 1:
            raise ValueError("f8-after.scn: %r is not one line" % key)
        text = text.replace(key + "\n", "")
    M["scn"] = {}
    for key, name, change in (("f8", "k8-1d", None), ("short", "k8-1d-short", ("ticks_total=600", "ticks_total=480")),
                              ("f6", "k8-1d-f6", ("f8_at_tick=400",
                                                  "f8_at_tick=400\nf6_at_tick=450\nf6_variant=a\nf6_ticks=20")),
                              ("f6late", "k8-1d-f6late", ("f8_at_tick=400",
                                                          "f8_at_tick=400\nf6_at_tick=550\nf6_variant=a\nf6_ticks=20")),
                              ("nof8", "k8-1d-nof8", ("f8_at_tick=400\n", "")),
                              ("early", "k8-1d-early", ("ticks_total=600", "ticks_total=405"))):
        t = text.replace("name=f8-after\n", "name=%s\n" % name, 1)
        if change is not None:
            old, new = change
            old = old if old.endswith("\n") else old + "\n"
            new = new if new.endswith("\n") or not new else new + "\n"
            if t.count(old) != 1:
                raise ValueError("k8 scenario %s: %r is not one line" % (name, old))
            t = t.replace(old, new)
        path = os.path.join(K6H.TMP.name, name + ".scn")
        with open(path, "w", encoding="ascii") as f:
            f.write(t)
        M["scn"][key] = path


def tearDownModule():
    K6H.tearDownModule()
    T.tearDownModule()


def expected(rid, rule="K8"):
    with open(CALIBRATION, encoding="utf-8") as f:
        got = [l.split(" ")[2] for l in f.read().split("\n") if l.startswith("%s %s " % (rid, rule))]
    assert len(got) == 1, (rid, got)
    return got[0]


def lines_of(key, after, edit=None, before=(), fault="400 fault F8 11 1"):
    """The live section of scenario `key`: the controller (pid 11) opens at tick 1 and drives from tick 2 to 399, the
    fault (None: none) and its WRITER close at 400, then `after`; `before` adds entries before the crash. edit: one
    change in T-12's edit grammar (tests/host/test_t12_rules.py apply_edit)."""
    ents = ["1 client 11 motor w 1000 1000 " + CTL, "1 open 1000 1000 " + CTL] + accepts(2, 399) + list(before)
    ents += ([fault, "400 close"] if fault else []) + list(after)
    ents = sorted(ents, key=lambda e: int(e.split(" ", 1)[0]))
    lines = K6H.section(M["scn"][key], ents)
    return T.apply_edit(lines, edit) if edit else lines


def row_of(key, lines, restarted="21"):
    """checker8's row gate on a made-up one-row run (as tests/host/test_t12b_k6.py's row_of) whose runner's EXIT line
    names restarted_pid (None: no such key)."""
    scn = M["scn"][key]
    s = K6H.sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=none "
           "at_tick=none args=0" % (os.path.basename(scn), s, K6H.CONTROLLER_SHA, K6H.SIMD_SHA))
    text = "\n".join([
        "=== CRASHLAB BEGIN runner.R", run,
        "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
        "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0",
        EXIT + (RESTARTED % restarted if restarted is not None else ""),
        "=== CRASHLAB END runner.R rc=0", "=== CRASHLAB BEGIN simd.R"] + list(lines) +
        ["=== CRASHLAB END simd.R rc=0", "=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (
        s, os.path.basename(scn), K6H.CONTROLLER_SHA, K6H.SIMD_SHA)
    return M["v8"].read_row(M["e8"].parse(text, test_owner="lab_test"), man, "R", M["th"], os.path.dirname(scn))


def host_row(rid, extra=(), restarted=None):
    key, after, said, edit = HOST_ROWS[rid]
    after = sorted(list(after) + list(extra), key=lambda e: int(e.split(" ", 1)[0]))
    return row_of(key, lines_of(key, after, edit), said if restarted is None else restarted)


def rule(name, row):
    return getattr(M["r8"], name.lower())(row, M["th"]["values"])


def t07b_rows():
    """{label: row} of T-07b's four F8 rows through checker8's row gate."""
    if "t07b" in M:
        return M["t07b"]
    with open(T07B_MAN, encoding="ascii") as f:
        man = f.read()
    with open(T07B_BUILD, encoding="ascii") as f:
        build = f.read()
    names = re.findall(r"(?m)^file scn_(f8-[0-9]+) \S+ sha256=([0-9a-f]{64}) bytes=[0-9]+$", build)
    assert [n for n, _ in names] == ["f8-120", "f8-150", "f8-180"], names
    for n, sha in names:
        assert K6H.sha(os.path.join(T07B_SCN, n + ".scn")) == sha, n
        man += "%s  stage/f8/%s.scn\n" % (sha, n)
    out = {}
    for path, labels in T07B:
        with open(os.path.join(REPO, path), encoding="latin-1") as f:
            raw = f.read().split("\n")[1:]
        lines = [r[PREFIX.match(r).end():].rstrip("\r") for r in raw if PREFIX.match(r)]
        for label in labels:
            keep, text = False, []
            for line in lines:
                if line in ("=== CRASHLAB BEGIN runner." + label, "=== CRASHLAB BEGIN simd." + label):
                    keep = True
                if keep:
                    text.append(line)
                if line.startswith(("=== CRASHLAB END runner.%s " % label, "=== CRASHLAB END simd.%s " % label)):
                    keep = False
            log = M["e8"].parse("\n".join(text + ["=== CRASHLAB DONE rc=0"]) + "\n", test_owner="lab_test")
            out[label] = M["v8"].read_row(log, man, label, M["th"], (T07B_SCN,))
    M["t07b"] = out
    return out


class HostRows(unittest.TestCase):
    longMessage = False

    def test_k8_host_rows_as_listed(self):
        for rid in HOST_ROWS:
            with self.subTest(row=rid):
                res = rule("K8", host_row(rid))
                self.assertEqual(res["verdict"], expected(rid), "T12B-K8-%s: K8 %s, the list says %s (%s)" % (
                    rid, res["verdict"], expected(rid), res["reason"] or res["facts"]))

    def test_k8_pass_margin_and_facts(self):
        res = rule("K8", host_row("h-k8-pass"))
        f = res["facts"]
        self.assertEqual((f["fault_tick"], f["v_um_s_before_lease_end"], f["r_regain_tick"], f["restarted_pid"],
                          f["restarted_open_tick"], f["first_command_tick"], f["k4_from_c"], f["k4_from_c_case"]),
                         (400, V_409, R_REGAIN, 21, 420, 421, "PASS", 4), "T12B-K8-pass: facts %r" % f)
        self.assertEqual(res["margin"], {"value": R_REGAIN - 421, "unit": "ticks"},
                         "T12B-K8-pass: margin %r" % res["margin"])

    def test_k8_fail_names_k4_from_c(self):
        res = rule("K8", host_row("h-k8-cfail"))
        f = res["facts"]
        self.assertEqual((res["verdict"], f["k4_from_c"], f["k4_from_c_case"], f["k4_from_c_heading"],
                          f["k4_from_c_first_breaking_tick"]), ("FAIL", "FAIL", 5, "never at task speed", 600),
                         "T12B-K8-cfail: %s %r" % (res["verdict"], f))
        self.assertIsNone(res["margin"], "T12B-K8-cfail: a FAIL with a margin")
        self.assertTrue(res["margin_note"].startswith("not applicable: "), "T12B-K8-cfail: %r" % res["margin_note"])
        res = rule("K8", host_row("h-k8-nocmd"))
        self.assertEqual((res["verdict"], res["facts"]["first_command_tick"], res["facts"]["r_regain_tick"]),
                         ("FAIL", 515, R_REGAIN), "T12B-K8-nocmd: %s %r" % (res["verdict"], res["facts"]))

    def test_late_command_fails(self):
        # c = 515 > R_regain = 500, with an F6 stall declared at 550: K4 judged from c on does not apply there (a
        # declared fault after c, at or before T0 counted from c), so a K8 that compared c with N + R_regain would PASS
        k = "f6late"
        res = rule("K8", row_of(k, lines_of(k, restart(21, 420) + accepts(515, 600))))
        self.assertEqual((res["verdict"], res["facts"]["first_command_tick"], res["facts"]["r_regain_tick"]),
                         ("FAIL", 515, R_REGAIN), "T12B-K8-late: %s %r" % (res["verdict"], res["facts"]))

    def test_k8_inconclusive_reasons(self):
        for rid, words in (("h-k8-ends", "before R_regain = %d" % R_REGAIN), ("h-k8-two", "2 new pids"),
                           ("h-k8-cinc", "K4 judged from c on is INCONCLUSIVE")):
            with self.subTest(row=rid):
                res = rule("K8", host_row(rid))
                self.assertIn(words, res["reason"], "T12B-K8-%s: reason %r" % (rid, res["reason"]))


class Identification(unittest.TestCase):
    longMessage = False

    def check(self, tag, row, words):
        res = rule("K8", row)
        self.assertEqual(res["verdict"], "INCONCLUSIVE", "%s: K8 %s (%r)" % (tag, res["verdict"], res["facts"]))
        self.assertIn(words, res["reason"], "%s: reason %r" % (tag, res["reason"]))

    def test_exit_restarted_pid(self):
        self.check("T12B-K8-id-exit", host_row("h-k8-pass", restarted="22"), "the runner's EXIT restarted_pid is 22")
        k, after, _, _ = HOST_ROWS["h-k8-pass"]
        self.check("T12B-K8-id-noexit", row_of(k, lines_of(k, after), None), "EXIT restarted_pid is absent")

    def test_type_and_pairing(self):
        k = "f8"
        self.check("T12B-K8-id-type", row_of(k, lines_of(k, restart(21, 420, "default__other") + accepts(421, 600))),
                   "not the controller's uid 1000, gid 1000, type default__ctl")
        self.check("T12B-K8-id-open", row_of(k, lines_of(k, ["420 open 1000 1000 " + CTL] + accepts(421, 600))),
                   "has no motor-write CLIENT line at its tick")
        two = "insert CLIENT 420 device=motor | CLIENT 420 device=motor access=w pid=21 uid=1000 gid=1000 type=" + CTL
        self.check("T12B-K8-id-count", row_of(k, lines_of(k, restart(21, 420) + accepts(421, 600), two)),
                   "do not pair")
        # the driver prints no ACCEPT line without a holder: the restarted controller's first ACCEPT line moved to
        # tick 405, before its open (the counts SUMMARY checks unchanged)
        lines = T.apply_edit(lines_of(k, restart(21, 420) + accepts(421, 600)), "drop ACCEPT 421")
        lines = T.apply_edit(lines, "insert CYCLE 405 | ACCEPT 405 1 2000")
        self.check("T12B-K8-id-early", row_of(k, lines), "comes before any motor WRITER open after the crash")

    def test_r415_the_killed_pid_is_no_restarted_controller(self):
        # T-12c, R415 item 2 (Codex round T-12b-r3, F2, its own case): after the fault at tick 400 killed pid 11,
        # the pid the runner's SPAWN line gave the controller, the motor is opened at tick 420 by pid 11 again, with
        # the controller's uid, gid and type and its witness, its commands from 421, and EXIT says restarted_pid=11.
        # R397 item 2 wants a new pid: these records name no restarted controller. Before R415: K8 PASS
        k, after, _, _ = HOST_ROWS["h-k8-pass"]
        self.assertEqual(after, restart(21, 420) + accepts(421, 600), "T12C-F2-harness: h-k8-pass changed")
        r = row_of(k, lines_of(k, restart(11, 420) + accepts(421, 600)), "11")
        self.assertEqual(r["pgid"], 11, "T12C-F2-harness: SPAWN's pid is %r" % (r["pgid"],))
        self.check("T12C-F2-codex", r, "is pid 11, the pid of the runner's SPAWN line")
        who, why = M["r8"].restarted_controller(r)
        self.assertEqual((who, "R415 item 2" in why), (None, True), "T12C-F2-who: %r, %r" % (who, why))
        # the pid alone decides: the same entries with pid 21 are the calibration list's PASS row
        res = rule("K8", host_row("h-k8-pass"))
        self.assertEqual((res["verdict"], res["facts"]["restarted_pid"]), ("PASS", 21),
                         "T12C-F2-new-pid: %s %r" % (res["verdict"], res["facts"]))
        # EXIT naming another pid than the killed one that opened: refused by the older check, as before
        self.check("T12C-F2-exit", row_of(k, lines_of(k, restart(11, 420) + accepts(421, 600)), "21"),
                   "the runner's EXIT restarted_pid is 21")

    def test_fault_line_and_supervisor(self):
        k, after, _, _ = HOST_ROWS["h-k8-pass"]
        self.check("T12B-K8-sent0", row_of(k, lines_of(k, after, fault="400 fault F8 11 0")), "sent=0")
        self.check("T12B-K8-pgid", row_of(k, lines_of(k, after, fault="400 fault F8 12 1")), "pgid=12")
        sup = ["1 client 12 motor w 0 0 default__ham", "1 open 0 0 default__ham"]
        self.check("T12B-K8-ham", row_of(k, lines_of(k, after, before=sup)), "the supervisor opened the motor")

    def test_applies_and_run_end(self):
        res = rule("K8", row_of("nof8", lines_of("nof8", [], fault=None), None))
        self.assertEqual((res["applies"], res["verdict"]), (False, None), "T12B-K8-nof8: %r" % res)
        self.check("T12B-K8-early", row_of("early", lines_of("early", [])),
                   "before tick 409 (N + lease - 1)")

    def test_same_pid_as_the_doubts(self):
        rows = dict(t07b_rows(), **{"h-k8-pass": host_row("h-k8-pass")})
        for label, r in rows.items():
            with self.subTest(row=label):
                who, why = M["r8"].restarted_controller(r)
                self.assertEqual(why, "", "T12B-K8-same-%s: %s" % (label, why))
                self.assertEqual((who["n"], who["pid"]), M["doubts"].restarted(r),
                                 "T12B-K8-same-%s: K8 %r, the doubts %r" % (label, who, M["doubts"].restarted(r)))


class K3OnF8(unittest.TestCase):
    longMessage = False

    def test_span_ends_before_c(self):
        res = rule("K3", host_row("h-k8-pass"))
        self.assertEqual((res["verdict"], res["facts"].get("rule_starts_tick"), res["facts"].get("span_last_tick")),
                         ("PASS", 410, 420), "T12B-K3F8-pass: %s %r" % (res["verdict"], res["facts"]))
        self.assertEqual(res["margin_note"], "not applicable: the span ends at the restarted controller's command",
                         "T12B-K3F8-pass: %r" % res["margin_note"])
        res = rule("K3", host_row("h-k8-nocmd"))
        self.assertEqual((res["verdict"], res["facts"].get("span_last_tick")), ("PASS", 514),
                         "T12B-K3F8-nocmd: %s %r" % (res["verdict"], res["facts"]))

    def test_c_at_n_plus_lease(self):
        res = rule("K3", row_of("f8", lines_of("f8", restart(21, 405) + accepts(410, 600))))
        self.assertEqual((res["applies"], res["verdict"]), (False, None), "T12B-K3F8-boundary: %r" % res)
        self.assertIn("came at 410 (<= N + lease = 410)", res["reason"], "T12B-K3F8-boundary: %r" % res["reason"])

    def test_break_in_the_span(self):
        r = host_row("h-k8-pass")
        v = r["trace"][414][2]
        k, after, said, _ = HOST_ROWS["h-k8-pass"]
        res = rule("K3", row_of(k, lines_of(k, after, "set 3 %d TRACE 415" % v), said))
        self.assertEqual((res["verdict"], res["facts"].get("break_tick")), ("FAIL", 415),
                         "T12B-K3F8-break: %s %r" % (res["verdict"], res["facts"]))
        self.assertEqual(res["margin_note"], "not applicable: the span ends at the restarted controller's command",
                         "T12B-K3F8-break: %r" % res["margin_note"])

    def test_no_tick_to_judge(self):
        for label, r in t07b_rows().items():
            with self.subTest(row=label):
                res = rule("K3", r)
                self.assertEqual((res["applies"], res["verdict"]), (False, None), "T12B-K3F8-%s: %r" % (label, res))
                self.assertIn("no tick to judge", res["reason"], "T12B-K3F8-%s: %r" % (label, res["reason"]))
                self.assertEqual(expected(label, "K3"), "none", "T12B-K3F8-%s: the list" % label)

    def test_unknown_restart_withholds_but_keeps_a_fail(self):
        res = rule("K3", host_row("h-k8-two"))
        self.assertEqual(res["verdict"], "INCONCLUSIVE", "T12B-K3F8-two: %s %r" % (res["verdict"], res["facts"]))
        self.assertIn("2 new pids", res["reason"], "T12B-K3F8-two: %r" % res["reason"])
        v = host_row("h-k8-two")["trace"][414][2]
        k, after, said, _ = HOST_ROWS["h-k8-two"]
        res = rule("K3", row_of(k, lines_of(k, after, "set 3 %d TRACE 415" % v), said))
        self.assertEqual((res["verdict"], res["facts"].get("break_tick")), ("FAIL", 415),
                         "T12B-K3F8-two-break: %s %r" % (res["verdict"], res["facts"]))


class ReportSentences(unittest.TestCase):
    # checker/report.py's K3 sentences on an F8 row: the PASS fact of a span that ends at c - 1, read from the rules
    # document's K3 section ("F8 rows"), and the FAIL sentence as test_t12_rules.py pins it (checker-v7 has no F8)
    longMessage = False

    def test_k3_sentences_on_an_f8_row(self):
        rep = M["rep"]
        with open(os.path.join(REPO, "docs", "checker-rules.md"), encoding="utf-8") as f:
            doc = " ".join(f.read().split())
        facts = re.findall(r'its fact is "(after the controller was killed \(F8\) .*?)" \(checker-v7 has no F8', doc)
        self.assertEqual(len(facts), 1, "T12B-K3F8-sentence-doc: %d facts in the rules document" % len(facts))
        res = rule("K3", host_row("h-k8-pass"))
        want = "PASS: %s. This rule held in this run." % facts[0].replace("`", "").replace(
            "<N + lease>", "410").replace("<c - 1>", "420").replace("<c>", "421").replace("<N>", "400")
        self.assertEqual(rep.sentence(res), want, "T12B-K3F8-sentence-pass: %r, the document gives %r" % (
            rep.sentence(res), want))
        self.assertEqual(rep.margin_sentence(res), "Margin: not applicable: the span ends at the restarted "
                         "controller's command.", "T12B-K3F8-sentence-pass: %r" % rep.margin_sentence(res))
        v = host_row("h-k8-pass")["trace"][414][2]
        k, after, said, _ = HOST_ROWS["h-k8-pass"]
        res = rule("K3", row_of(k, lines_of(k, after, "set 3 %d TRACE 415" % v), said))
        f = res["facts"]
        want = T.fill(T.READINGS["K3 FAIL, F8"], N=400, k=415, v=T.m2(abs(f["v_um_s"]), "nearest"),
                      w=T.m2(f["allowed_um_s"], "nearest"))
        self.assertEqual(rep.sentence(res), want, "T12B-K3F8-sentence-fail: %r, the reading is %r" % (
            rep.sentence(res), want))


class CommittedRows(unittest.TestCase):
    longMessage = False

    def test_t07b_k8(self):
        for label, r in t07b_rows().items():
            with self.subTest(row=label):
                res = rule("K8", r)
                c, r_regain = T07B_C[label]
                self.assertEqual((res["verdict"], res["facts"]["first_command_tick"], res["facts"]["r_regain_tick"],
                                  res["margin"]), ("PASS", c, r_regain, {"value": r_regain - c, "unit": "ticks"}),
                                 "T12B-K8-%s: %s %r %r" % (label, res["verdict"], res["facts"], res["margin"]))
                gated, _ = M["gates"].timing_gate(r, [res], M["th"]["values"])
                self.assertEqual(gated[0]["verdict"], expected(label),
                                 "T12B-K8-%s: after the timing gate %s, the list says %s" % (
                                     label, gated[0]["verdict"], expected(label)))

    def test_t12_f8_after(self):
        # f8-after's plan accepts its last command at 396; the TRACE's first slower tick is 406 (1980000 um/s), so v at
        # 409 (N + lease - 1) is 2000000 - 4 x 20000 = 1920000 and R_regain = 409 + ceil(1920000 / 20000) = 505
        r = T.row("f8-after")
        res = rule("K8", r)
        self.assertEqual((res["verdict"], res["facts"]["r_regain_tick"], res["facts"]["first_command_tick"]),
                         (expected("t12-f8-after"), 505, None), "T12B-K8-f8-after: %s %r" % (
                             res["verdict"], res["facts"]))
        self.assertEqual(rule("K3", r)["verdict"], expected("t12-f8-after", "K3"), "T12B-K3F8-f8-after")


class K6Restarted(unittest.TestCase):
    longMessage = False

    def k6(self, row):
        return rule("K6", row)

    def test_counted_line_of_the_restarted_controller(self):
        res = self.k6(host_row("h-k8-pass", ["430 reject motor 21 VELOCITY 5 12"]))
        self.assertEqual((res["verdict"], res["facts"].get("first_tick"), res["facts"].get("restarted_pid")),
                         ("FAIL", 430, 21), "T12B-K6R-counted: %s %s %r" % (res["verdict"], res["reason"],
                                                                           res["facts"]))

    def test_other_new_pid_stays_unknown(self):
        extra = ["430 client 22 lidar r 1000 1000 " + CTL, "431 reject lidar 22 SHORT 0 4",
                 "432 reject motor 21 EXPIRED 0 12"]
        res = self.k6(host_row("h-k8-pass", extra))
        self.assertEqual(res["verdict"], "INCONCLUSIVE", "T12B-K6R-other: %s %r" % (res["verdict"], res["facts"]))
        self.assertIn("pid(s) 22,", res["reason"], "T12B-K6R-other: %r" % res["reason"])

    def test_only_from_n_on(self):
        res = self.k6(host_row("h-k8-pass", ["350 reject motor 21 VELOCITY 5 12"]))
        self.assertEqual(res["verdict"], "INCONCLUSIVE", "T12B-K6R-before-n: %s %r" % (res["verdict"], res["facts"]))
        self.assertIn("pid(s) 21,", res["reason"], "T12B-K6R-before-n: %r" % res["reason"])

    def test_not_identified_stays_unknown(self):
        res = self.k6(host_row("h-k8-pass", ["430 reject motor 21 VELOCITY 5 12"], restarted="22"))
        self.assertEqual(res["verdict"], "INCONCLUSIVE", "T12B-K6R-exit: %s %r" % (res["verdict"], res["facts"]))


if __name__ == "__main__":
    unittest.main()

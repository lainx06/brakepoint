"""T-13a scope 3: `brakepoint diff` (card A3, A4). Stand-in checkers and small serial logs drive the command's
branches; the real checker judges the two AI-patch runs of A3."""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402

LOG_FACT = "log device opened by the controller (a CLIENT device=log line of its pid)"


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        r = fn(*a, **k)
    return r, out.getvalue(), err.getvalue()


def parse(md):
    """{row: {"cells": {rule: (a, b, mark)}, "facts": {fact: (a, b)}}} from diff's Markdown."""
    rows, row, part = {}, None, None
    for line in md.split("\n"):
        m = re.match(r"## Row (\S+)$", line)
        if m:
            row = m.group(1)
            rows[row] = {"cells": {}, "facts": {}}
            continue
        if row is None or not line.startswith("| ") or line.startswith("|---"):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if cols[0] == "Rule":
            part = "cells"
        elif cols[0].startswith("Device-use fact"):
            part = "facts"
        elif part == "cells":
            rows[row]["cells"][cols[0]] = tuple(cols[1:4])
        elif part == "facts":
            rows[row]["facts"][cols[0]] = tuple(cols[1:3])
    return rows


def section(row, lines):
    return ["=== CRASHLAB BEGIN simd.%s" % row] + lines + ["=== CRASHLAB END simd.%s" % row]


def write_log(folder, name, sections_lines, log_name="serial.log"):
    d = os.path.join(folder, name)
    os.makedirs(d)
    with open(os.path.join(d, log_name), "wb") as f:
        f.write(("\r\n".join(sections_lines) + "\r\n").encode())
    return d


class StandIn(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def two(self, rows_a=("R1", "R2"), rows_b=("R1", "R2")):
        a = C.run_folder(os.path.join(self.d, "a"), "matrix-a-20990101T000000Z", rows_a)
        b = C.run_folder(os.path.join(self.d, "b"), "matrix-b-20990101T000000Z", rows_b)
        return a, b

    def test_cells_side_by_side(self):
        a, b = self.two()
        ma = C.matrix({"R1": dict({k: "PASS" for k in C.RULES}, K3=None), "R2": {k: "FAIL" for k in C.RULES}})
        mb = C.matrix({"R1": dict({k: "PASS" for k in C.RULES}, K3=None, K4="INCONCLUSIVE"),
                       "R2": {k: "FAIL" for k in C.RULES}})
        chk = C.stand_in(self.d, by_run={os.path.basename(a): (ma, 0), os.path.basename(b): (mb, 0)})
        code, out, _ = quiet(C.module().diff, a, b, None, chk, 60)
        self.assertEqual(code, 0, "D2: both judged gives exit %r, not 0" % code)
        got = parse(out)
        self.assertEqual(sorted(got), ["R1", "R2"], "D2: rows %r" % sorted(got))
        self.assertEqual(got["R1"]["cells"]["K3"], ("does not apply", "does not apply", "same"), "D2: K3 of R1")
        self.assertEqual(got["R1"]["cells"]["K4"], ("PASS", "INCONCLUSIVE", "differs"), "D2: K4 of R1")
        self.assertEqual(got["R2"]["cells"]["K8"], ("FAIL", "FAIL", "same"), "D2: K8 of R2")
        self.assertEqual(len(got["R1"]["cells"]), 8, "D2: R1 shows %d rules" % len(got["R1"]["cells"]))
        self.assertIn(C.module().FACTS_LINE, out, "D8: the line that facts are not verdicts is missing")

    def test_exit3_when_a_run_is_not_judged(self):
        a, b = self.two()
        m = C.matrix({"R1": {k: "INCONCLUSIVE" for k in C.RULES}, "R2": {k: "INCONCLUSIVE" for k in C.RULES}})
        for why, spec in (("exit 3", (m, 3)), ("no matrix.json", (None, 0)), ("exit 1", (m, 1))):
            with self.subTest(why=why):
                chk = C.stand_in(self.d, by_run={os.path.basename(a): (m, 0), os.path.basename(b): spec})
                code, out, _ = quiet(C.module().diff, a, b, None, chk, 60)
                self.assertEqual(code, 3, "D3: %s for run B gives exit %r, not 3" % (why, code))
                self.assertIn("Exit 3: the checker could not judge a run:", out, "D3: %s: not said" % why)
                if spec[0] is not None:
                    self.assertEqual(parse(out)["R1"]["cells"]["K1"][1], "INCONCLUSIVE",
                                     "D3: %s: B's cells are not shown" % why)

    def test_default_rows_a_then_b(self):
        a, b = self.two(("R1", "R3"), ("R2", "R1"))
        rec = os.path.join(self.d, "rec.json")
        m = C.matrix({r: {k: "PASS" for k in C.RULES} for r in ("R1", "R3", "R2")})
        chk = C.stand_in(self.d, m, record=rec)
        code, out, _ = quiet(C.module().diff, a, b, None, chk, 60)
        self.assertEqual(code, 0, "D6: exit %r" % code)
        self.assertEqual(list(parse(out)), ["R1", "R3", "R2"], "D6: rows %r" % list(parse(out)))

    def test_exit3_bad_arguments(self):
        a, b = self.two()
        bp = C.module()
        for why, argv, said in (("one run", ["diff", a], "run_b"),
                                ("no such run", ["diff", a, os.path.join(self.d, "x")], "no such run folder"),
                                ("bad rows", ["diff", a, b, "--rows", "R 1"], "--rows needs")):
            with self.subTest(why=why):
                code, _, err = quiet(bp.main, argv)
                self.assertEqual(code, 3, "D7: %s gives exit %r, not 3" % (why, code))
                self.assertIn("brakepoint: ", err, "D7: %s: no message" % why)
                self.assertIn(said, err, "D7: %s: the message does not name the problem: %r" % (why, err))

    def test_committed_copy_is_remade(self):
        a = C.run_folder(os.path.join(self.d, "a"), "lab-20990101T000000Z", ("R1",), log_name="serial-log.txt")
        b = C.run_folder(os.path.join(self.d, "b"), "lab-20990102T000000Z", ("R1",))
        rec = os.path.join(self.d, "rec.json")
        chk = C.stand_in(self.d, C.matrix({"R1": {k: "PASS" for k in C.RULES}}), record=rec)
        code, out, _ = quiet(C.module().diff, a, b, None, chk, 60)
        self.assertEqual(code, 0, "D9: exit %r" % code)
        self.assertIn("is a committed copy (serial-log.txt, no serial.log)", out, "D9: not said")
        self.assertEqual(parse(out)["R1"]["facts"]["motor writes accepted (SUMMARY accept)"], ("0", "0"),
                         "D9: the copy's facts are not read")
        self.assertEqual(sorted(os.listdir(a)), ["serial-log.txt"], "D9: the committed copy changed")


class Facts(unittest.TestCase):
    longMessage = False

    def facts(self, simd, runner=None):
        lines = section("R1", simd)
        if runner is not None:
            lines = ["=== CRASHLAB BEGIN runner.R1"] + runner + ["=== CRASHLAB END runner.R1"] + lines
        with tempfile.TemporaryDirectory() as tmp:
            d = write_log(tmp, "lab-20990101T000000Z", lines)
            return dict(C.module().device_facts(C.module().sections(os.path.join(d, "serial.log")), "R1"))

    SPAWN = ["SPAWN simd_pid=6 controller_pid=7 controller_pgid=7 controller_tick=2"]

    def test_log_opened_by_the_controller(self):
        f = self.facts(["CLIENT 1 device=log access=w pid=5 uid=0 gid=0 type=default",
                        "CLIENT 3 device=motor access=w pid=7 uid=1000 gid=1000 type=default__ctl",
                        "CLIENT 4 device=log access=w pid=7 uid=1000 gid=1000 type=default__ctl",
                        "SUMMARY ticks=9 accept=8 log=3", "DENIED 3 device=motor pid=9", "REJECT 5 pid=7 device=log"],
                       self.SPAWN)
        self.assertEqual(f["controller pid (runner SPAWN controller_pid)"], "7", "F1: pid")
        self.assertEqual(f[LOG_FACT], "yes", "F1: log opened")
        self.assertEqual(f["devices granted to the controller (CLIENT lines of its pid: device access)"],
                         "log w, motor w", "F1: devices")
        self.assertEqual(f["motor writes accepted (SUMMARY accept)"], "8", "F1: accept")
        self.assertEqual(f["log writes accepted (SUMMARY log)"], "3", "F1: log")
        self.assertEqual(f["refused opens (DENIED lines)"], "1", "F1: DENIED")
        self.assertEqual(f["refused messages (REJECT lines)"], "1", "F1: REJECT")

    def test_log_opened_by_another_pid_only(self):
        f = self.facts(["CLIENT 1 device=log access=w pid=5 uid=0 gid=0 type=default",
                        "CLIENT 3 device=motor access=w pid=7 uid=1000 gid=1000 type=default__ctl"], self.SPAWN)
        self.assertEqual(f[LOG_FACT], "no", "F2: another pid's log open counted as the controller's")
        self.assertEqual(f["motor opened for writing by the controller (a CLIENT device=motor line of its pid, "
                           "access w or rw)"], "yes", "F2: motor")

    def test_not_recorded(self):
        f = self.facts(["CLIENT 1 device=log access=w pid=7"])
        self.assertTrue(f[LOG_FACT].startswith("not recorded"), "F3: no SPAWN line gives %r" % f[LOG_FACT])
        f = self.facts(["TRACE 0 0"], self.SPAWN)
        self.assertTrue(f[LOG_FACT].startswith("not recorded"), "F3: no CLIENT line gives %r" % f[LOG_FACT])
        self.assertEqual(f["motor writes accepted (SUMMARY accept)"], "not recorded", "F3: no SUMMARY")
        with tempfile.TemporaryDirectory() as tmp:
            d = write_log(tmp, "lab-20990101T000000Z", section("R2", ["TRACE 0 0"]))
            f = dict(C.module().device_facts(C.module().sections(os.path.join(d, "serial.log")), "R1"))
        self.assertTrue(all(v.startswith("not recorded (no simd.R1 section)") for v in f.values()),
                        "F3: a missing section gives %r" % f)


class RealChecker(unittest.TestCase):
    longMessage = False

    def test_a3_ai_patch_pair(self):
        code, out, _ = quiet(C.module().diff, C.AI1, C.AI2, C.REFERENCE_ROWS)
        self.assertEqual(code, 0, "A3: diff exits %r, not 0" % code)
        got = parse(out)
        self.assertEqual(list(got), C.REFERENCE_ROWS, "A3: rows %r" % list(got))
        for row in C.REFERENCE_ROWS:
            self.assertEqual(got[row]["facts"][LOG_FACT], ("no", "yes"), "A3: %s's log fact %r" % (
                row, got[row]["facts"][LOG_FACT]))
        with tempfile.TemporaryDirectory() as tmp:
            for i, run in enumerate((C.AI1, C.AI2)):
                rc, m = C.checker_direct(run, C.REFERENCE_ROWS, os.path.join(tmp, str(i)))
                self.assertEqual(rc, 0, "A3: the checker run directly on %s exits %r" % (run, rc))
                want = {(r["row"], k): ("does not apply" if v["verdict"] is None else v["verdict"])
                        for r in m["rows"] for k, v in r["rules"].items()}
                shown = {(row, k): v[i] for row in got for k, v in got[row]["cells"].items()}
                self.assertEqual(shown, want, "A3: run %d's cells are not the checker's" % i)


if __name__ == "__main__":
    unittest.main()

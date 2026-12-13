"""T-12c, R415 item 3 (Codex round T-12b-r3, finding F3; docs/evidence/reviews/triage-T-12b-r3.md): every CYCLE line's
wall_ns must equal its tick's TRACE wall_ns (target/include/sim_core.h sim_cycle_done() writes the tick's TRACE time
to both); a section where one does not is contradictory evidence: the row gate (checker/evidence_in.py read_row())
refuses the row, so every rule is INCONCLUSIVE for that row, with the tick named.
The cases, on scratch copies of block L's committed L2 run (docs/evidence/T-12b/block-l/l2/, serial-log.txt as
serial.log; rows M1-M5): Codex's own case through checker/check.py (M1's CYCLE 1 with wall_ns=0 and done_ns=0, and the
TEST M1 line's trace_sha256 made the changed section's, so that the run gate accepts the run: before R415 M1's K4 and
K6 were PASS); and the row gate alone on one changed line each (tick 0, tick 1, a middle tick, the last tick; one
nanosecond more, one less, zero), with the unchanged copy as the control and a changed done_ns or deadline_ns, which
is no contradiction of the TRACE line, still read.
R415's items 1 and 2 are tested in tests/host/test_t12b_tie.py and tests/host/test_t12b_k8.py (the test_r415_ tests).
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CHECKER = os.path.join(REPO, "checker")
COPY = os.path.join(REPO, "docs", "evidence", "T-12b", "block-l", "l2", "matrix-reference-20261212T171023Z")
ROWS = ("M1", "M2", "M3", "M4", "M5")
RULES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")
CYCLE = r"^CYCLE %d deadline_ns=([0-9]+) wall_ns=([0-9]+) done_ns=([0-9]+) msgs=([0-9]+)(\r?)$"
# Codex's printed lines (docs/evidence/reviews/raw/T-12b-r3/codex-last-message.txt, F3)
CODEX_OLD = "CYCLE 1 deadline_ns=44680648122 wall_ns=44681391657 done_ns=44681607551 msgs=1"
CODEX_NEW = "CYCLE 1 deadline_ns=44680648122 wall_ns=0 done_ns=0 msgs=1"
CODEX_HASH = ("71793b0af1782f26", "577bee2691abeb35")
M = {}


def setUpModule():
    path_before = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("t12c_r415_evidence_in", os.path.join(CHECKER, "evidence_in.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        M["ev"] = mod
    finally:
        sys.path[:] = path_before
    M["tmp"] = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    M["th"] = M["ev"].load_thresholds()
    with open(os.path.join(COPY, "serial-log.txt"), "rb") as f:
        M["text"] = f.read().decode("latin-1")


def tearDownModule():
    shutil.rmtree(M["tmp"])


def section_span(text, label):
    """(start, end) of the printed section simd.<label> in the serial log's text."""
    begin = re.search(r"^=== CRASHLAB BEGIN simd\.%s\r?$" % re.escape(label), text, re.M)
    end = re.search(r"^=== CRASHLAB END simd\.%s rc=[0-9]+\r?$" % re.escape(label), text[begin.end():], re.M)
    return begin.start(), begin.end() + end.end()


def cycle_of(text, label, tick):
    """The section's CYCLE line of the tick: (start, end, deadline, wall, done, msgs, line end) in the text."""
    a, b = section_span(text, label)
    got = list(re.finditer(CYCLE % tick, text[a:b], re.M))
    assert len(got) == 1, (label, tick, len(got))
    m = got[0]
    return (a + m.start(), a + m.end()) + tuple(int(m.group(i)) for i in range(1, 5)) + (m.group(5),)


def trace_wall(text, label, tick):
    """wall_ns of the section's TRACE line of the tick (its last field, docs/trace-format.md)."""
    a, b = section_span(text, label)
    got = re.findall(r"^TRACE %d (?:\S+ )+([0-9]+)\r?$" % tick, text[a:b], re.M)
    assert len(got) == 1, (label, tick, len(got))
    return int(got[0])


def changed(text, label, tick, deadline=None, wall=None, done=None):
    """The text with the tick's CYCLE line's fields changed (None: kept); the line before and after."""
    s, e, d0, w0, n0, msgs, cr = cycle_of(text, label, tick)
    new = "CYCLE %d deadline_ns=%d wall_ns=%d done_ns=%d msgs=%d" % (
        tick, d0 if deadline is None else deadline, w0 if wall is None else wall, n0 if done is None else done, msgs)
    return text[:s] + new + cr + text[e:], text[s:e].rstrip("\r"), new


def section_sha(text, label):
    """The SHA-256 of the printed section as a TEST line's trace_sha256 names it (host/evidence.py)."""
    hev = M["ev"].evidence
    log = hev.parse(text, test_owner=hev.LAB_TEST)
    return hev.sha_text(hev.section_text("simd." + label, log.sections["simd." + label]))


def run_copy(name, text=None):
    """A scratch copy of the L2 run folder, serial-log.txt as serial.log (text: its content instead)."""
    run = os.path.join(M["tmp"], name, "runs", os.path.basename(COPY))
    shutil.copytree(COPY, run)
    os.rename(os.path.join(run, "serial-log.txt"), os.path.join(run, "serial.log"))
    if text is not None:
        with open(os.path.join(run, "serial.log"), "wb") as f:
            f.write(text.encode("latin-1"))
    return run


def judged(name, text=None):
    """checker/check.py matrix on a scratch copy: (exit, matrix.json, {row: its report's rules by name})."""
    run = run_copy(name, text)
    out = os.path.join(M["tmp"], name, "out")
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(CHECKER, "check.py"), "matrix", run, "--rows",
                        ",".join(ROWS), "--out", out], capture_output=True, text=True, timeout=1800, env=env)
    with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
        matrix = json.load(f)
    rows = {}
    for label in ROWS:
        with open(os.path.join(out, label + ".json"), encoding="utf-8") as f:
            rows[label] = {r["rule"]: r for r in json.load(f)["rules"]}
    return p.returncode, matrix, rows


def cells(matrix):
    return {r["row"]: " ".join(r["rules"].get(k, {}).get("verdict") or "-" for k in RULES) for r in matrix["rows"]}


def gate_rows(text):
    """The row gate on each row of the text: {row: the row, or the Refused reason as a string}."""
    ev = M["ev"]
    run = run_copy("g%d" % len(os.listdir(M["tmp"])), text)
    log, man, _, _ = ev.read_run(run)
    out = {}
    for label in ROWS:
        try:
            out[label] = ev.read_row(log, man, label, M["th"])
        except ev.Refused as e:
            out[label] = str(e)
    return out


class CodexCase(unittest.TestCase):
    longMessage = False

    def test_m1_cycle_1_that_contradicts_its_trace_line(self):
        text, old, new = changed(M["text"], "M1", 1, wall=0, done=0)
        self.assertEqual((old, new), (CODEX_OLD, CODEX_NEW), "T12C-F3-harness: the lines %r, %r" % (old, new))
        h_old, h_new = section_sha(M["text"], "M1"), section_sha(text, "M1")
        self.assertEqual((h_old[:16], h_new[:16]), CODEX_HASH, "T12C-F3-harness: the hashes %s, %s" % (h_old, h_new))
        self.assertEqual(text.count("trace_sha256=" + h_old), 1, "T12C-F3-harness: TEST M1's trace_sha256")
        text = text.replace("trace_sha256=" + h_old, "trace_sha256=" + h_new)
        rc0, control, _ = judged("control")
        rc, matrix, rows = judged("codex", text)
        self.assertEqual((rc0, control["evidence"]["run_gate"], cells(control)["M1"]), (0, [], "- - - PASS - PASS - -"),
                         "T12C-F3-control: exit %d, gate %r, M1 %s" % (rc0, control["evidence"]["run_gate"],
                                                                       cells(control)["M1"]))
        self.assertEqual((rc, matrix["evidence"]["run_gate"]), (0, []),
                         "T12C-F3-codex-gate: the run gate must accept the copy: exit %d, %r" % (
                             rc, matrix["evidence"]["run_gate"]))
        got = cells(matrix)
        self.assertEqual(got["M1"], " ".join(["INCONCLUSIVE"] * 8), "T12C-F3-codex: M1 is %s" % got["M1"])
        for k in RULES:
            reason = rows["M1"][k].get("reason") or ""
            self.assertIn("CYCLE 1 says wall_ns=0, TRACE 1 says wall_ns=44681391657", reason,
                          "T12C-F3-codex-reason: M1 %s's reason is %r" % (k, reason))
        self.assertEqual({r: got[r] for r in ROWS[1:]}, {r: cells(control)[r] for r in ROWS[1:]},
                         "T12C-F3-codex-others: %r" % (got,))


class RowGate(unittest.TestCase):
    longMessage = False

    def test_the_unchanged_copy_is_read(self):
        rows = gate_rows(M["text"])
        for label in ROWS:
            self.assertIsInstance(rows[label], dict, "T12C-F3-control-row: %s: %r" % (label, rows[label]))
            total = rows[label]["sc"]["ticks_total"]
            self.assertEqual(len(rows[label]["cycles"]), total + 1, "T12C-F3-control-row: %s cycles" % label)

    def test_one_changed_wall_ns_refuses_its_row_only(self):
        total = gate_rows(M["text"])["M5"]["sc"]["ticks_total"]
        for label, tick, delta in (("M1", 0, 1), ("M1", 1, -1), ("M2", 7, None), ("M3", total // 2, 1),
                                   ("M5", total, 1), ("M5", total, -1), ("M4", total - 1, 1000000)):
            with self.subTest(row=label, tick=tick, delta=delta):
                w = trace_wall(M["text"], label, tick)
                self.assertEqual(cycle_of(M["text"], label, tick)[3], w, "T12C-F3-harness: %s %d" % (label, tick))
                wall = 0 if delta is None else w + delta
                rows = gate_rows(changed(M["text"], label, tick, wall=wall)[0])
                want = "CYCLE %d says wall_ns=%d, TRACE %d says wall_ns=%d" % (tick, wall, tick, w)
                self.assertIsInstance(rows[label], str, "T12C-F3-tick: %s tick %d with wall_ns=%d was read" % (
                    label, tick, wall))
                self.assertIn(want, rows[label], "T12C-F3-tick: %s: %r" % (label, rows[label]))
                self.assertIn("simd." + label, rows[label], "T12C-F3-tick-name: %r" % rows[label])
                others = [r for r in ROWS if r != label and not isinstance(rows[r], dict)]
                self.assertEqual(others, [], "T12C-F3-others: also refused: %r" % others)

    def test_the_first_contradiction_is_the_one_named(self):
        text = changed(M["text"], "M2", 300, wall=1)[0]
        text = changed(text, "M2", 12, wall=2)[0]
        got = gate_rows(text)["M2"]
        self.assertIsInstance(got, str, "T12C-F3-first: read")
        self.assertIn("CYCLE 12 says wall_ns=2,", got, "T12C-F3-first: %r" % got)

    def test_another_field_is_no_contradiction_of_the_trace_line(self):
        # deadline_ns and done_ns are the CYCLE line's own; only wall_ns is also the TRACE line's
        s, e, d0, w0, n0, _, _ = cycle_of(M["text"], "M3", 40)
        rows = gate_rows(changed(M["text"], "M3", 40, deadline=d0 + 1, done=n0 + 1)[0])
        self.assertIsInstance(rows["M3"], dict, "T12C-F3-own-fields: %r" % (rows["M3"],))


if __name__ == "__main__":
    unittest.main()

"""T-12b plan step 10a (R386 item 2, F-S2-a; R400 item 2): host/a6_forms8.py's rule 10 runs the SUMMARY recompute that
host/a6_check.py skips on every T-03a-form section (its form check reads the SUMMARY line alone). The sections are
committed records: T-03a's lab-20261113T155416Z (simd.C3 with contact=586, simd.C1 with contact=none) and T-02's
sim-20261112T153241Z (simd.S1, a T-02-form section where a6's own recompute runs); each case edits a copy in memory or
in a scratch folder, never the record. Tags T12B-S-* come first in every failure message."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
HOST = os.path.join(REPO, "host")
RUN = "lab-20261113T155416Z"
T03A = os.path.join(REPO, "docs", "evidence", "T-03a", "runs", RUN)
T02 = os.path.join(REPO, "docs", "evidence", "T-02", "runs", "sim-20261112T153241Z", "serial.log")
C3_SUMMARY = "contact=586 max_lateness_ns=428303 "
M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    M["f8"] = load("t12b_summary_a6_forms8", os.path.join(HOST, "a6_forms8.py"))


def section(path, name):
    with open(path, encoding="latin-1") as f:
        log = M["f8"].evidence8.parse(f.read())
    return list(log.sections[name]["lines"])


def edited(lines, old, new):
    """lines with the one line holding old changed to hold new (old must be in exactly one line)."""
    hits = [i for i, l in enumerate(lines) if old in l]
    assert len(hits) == 1, "%r is in %d lines" % (old, len(hits))
    out = list(lines)
    out[hits[0]] = out[hits[0]].replace(old, new)
    return out


def rule10(name, lines):
    """(this gate's rule 10 problems, a6's own) for one section."""
    return M["f8"].stall_summary_problems(name, lines), M["f8"].A6.stall_summary_problems(name, lines)


class Recompute(unittest.TestCase):
    longMessage = False

    def test_the_committed_sections_hold(self):
        for name in ("simd.C1", "simd.C3"):
            got = rule10(name, section(os.path.join(T03A, "serial.log"), name))
            self.assertEqual(got, ([], []), "T12B-S-hold: %s: %r" % (name, got))

    def test_red_max_lateness_ns(self):
        lines = edited(section(os.path.join(T03A, "serial.log"), "simd.C3"), C3_SUMMARY,
                       "contact=586 max_lateness_ns=428304 ")
        got, own = rule10("simd.C3", lines)
        self.assertEqual((got, own), (["simd.C3: SUMMARY max_lateness_ns=428304, recomputed from the TRACE wall times: "
                                       "428303"], []), "T12B-S-lateness: %r, a6's own %r" % (got, own))

    def test_red_contact(self):
        c3 = edited(section(os.path.join(T03A, "serial.log"), "simd.C3"), C3_SUMMARY,
                    "contact=587 max_lateness_ns=428303 ")
        c1 = edited(section(os.path.join(T03A, "serial.log"), "simd.C1"), " contact=none ", " contact=5 ")
        got = (rule10("simd.C3", c3), rule10("simd.C1", c1))
        self.assertEqual(got, ((["simd.C3: SUMMARY contact=587, the first TRACE tick with contact=1 is 586"], []),
                               (["simd.C1: SUMMARY contact=5, the first TRACE tick with contact=1 is None"], [])),
                         "T12B-S-contact: %r" % (got,))

    def test_red_contact_lines(self):
        c3 = [l for l in section(os.path.join(T03A, "serial.log"), "simd.C3") if not l.startswith("CONTACT ")]
        c1 = section(os.path.join(T03A, "serial.log"), "simd.C1")
        at = max(i for i, l in enumerate(c1) if l.startswith("TRACE "))
        c1 = c1[:at] + ["CONTACT 300 9002000 9000000"] + c1[at:]
        got = (rule10("simd.C3", c3), rule10("simd.C1", c1))
        self.assertEqual(got, ((["simd.C3: CONTACT lines [], expected one at tick 586"], []),
                               (["simd.C1: CONTACT lines ['300'], expected none"], [])),
                         "T12B-S-contact-lines: %r" % (got,))

    def test_once_where_a6_recomputes(self):
        lines = section(T02, "simd.S1")
        summary = next(l for l in lines if l.startswith("SUMMARY "))
        old = " max_lateness_ns=%s" % M["f8"].tokens_kv(summary)["max_lateness_ns"]
        got, own = rule10("simd.S1", edited(lines, old, old + "1"))
        self.assertEqual((len(got), got == own, len(own)), (1, True, 1),
                         "T12B-S-once: this gate %r, a6's own %r" % (got, own))

    def test_a_form_problem_is_left_to_a6(self):
        lines = edited(section(os.path.join(T03A, "serial.log"), "simd.C3"), C3_SUMMARY,
                       "contact=586 max_lateness_ns=4x8303 ")
        try:
            got, own = rule10("simd.C3", lines)
        except Exception as e:   # the recompute must not read a value the section's form check refuses
            self.fail("T12B-S-form: %s: %s" % (type(e).__name__, e))
        self.assertEqual(got, own, "T12B-S-form: %r, a6's own %r" % (got, own))


class Gate(unittest.TestCase):
    longMessage = False

    def gate(self, change):
        """(exit status, output) of host/a6_forms8.py on a scratch copy of the T-03a run, serial.log changed by
        change(bytes) -> bytes; the environment is made for it."""
        with tempfile.TemporaryDirectory() as d:
            runs = os.path.join(d, "runs")
            shutil.copytree(T03A, os.path.join(runs, RUN))
            log = os.path.join(runs, RUN, "serial.log")
            with open(log, "rb") as f:
                data = f.read()
            with open(log, "wb") as f:
                f.write(change(data))
            env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), "TMPDIR": d, "LC_ALL": "C"}
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(HOST, "a6_forms8.py"), runs, "--only", RUN],
                               capture_output=True, text=True, timeout=600, env=env, stdin=subprocess.DEVNULL)
            return r.returncode, r.stdout + r.stderr

    def test_the_run_passes_unchanged(self):
        rc, out = self.gate(lambda b: b)
        self.assertEqual((rc, "A6 PASS (1 run(s) checked, 0 failed)" in out), (0, True),
                         "T12B-S-gate-hold: exit %d: %s" % (rc, out[-400:]))

    def test_red_a_planted_summary_edit_is_caught(self):
        old = C3_SUMMARY.encode()

        def change(b):
            assert b.count(old) == 1, "the SUMMARY text is in the log %d times" % b.count(old)
            return b.replace(old, b"contact=586 max_lateness_ns=428304 ")
        rc, out = self.gate(change)
        line = "simd.C3: SUMMARY max_lateness_ns=428304, recomputed from the TRACE wall times: 428303"
        self.assertEqual((rc, line in out), (1, True), "T12B-S-gate: exit %d: %s" % (rc, out[-600:]))


if __name__ == "__main__":
    unittest.main()

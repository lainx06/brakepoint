#!/usr/bin/env python3
"""T-04d R198: tests of plant_identity.py (B1, B2, B3) on committed runs and on edited copies. `make host-test` runs
this folder's tests (Makefile, T-04b R136). Each failure message starts with "R198"."""

import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
import plant_identity as pi  # noqa: E402

EV = os.path.join(REPO, "docs", "evidence")
LAB = os.path.join(EV, "T-04c", "runs", "lab-20261118T222336Z")
SIM = os.path.join(EV, "T-04c", "runs", "sim-20261118T223525Z")
SIM_B = os.path.join(EV, "T-04b", "runs", "sim-20261117T222852Z")
LAB_B = os.path.join(EV, "T-04b", "runs", "lab-20261117T221738Z")


class NoGit(unittest.TestCase):
    def setUp(self):
        saved = {k: v for k, v in os.environ.items() if k.startswith("GIT_")}
        for k in saved:
            del os.environ[k]
        self.addCleanup(os.environ.update, saved)


def edited_copy(tmp, run, section, old, new):
    """A copy of the run folder's serial.log and manifest with `old` replaced by `new` once, inside one section."""
    dst = os.path.join(tmp, os.path.basename(run))
    os.makedirs(dst)
    for f in ("serial.log", "deploy-manifest.txt"):
        shutil.copy2(os.path.join(run, f), os.path.join(dst, f))
    p = os.path.join(dst, "serial.log")
    with open(p, "rb") as f:
        data = f.read()
    a = data.index(b"=== CRASHLAB BEGIN %s\r\n" % section.encode())
    b = data.index(b"=== CRASHLAB END %s rc=" % section.encode(), a)
    assert data[a:b].count(old) == 1, (section, old)
    with open(p, "wb") as f:
        f.write(data[:a] + data[a:b].replace(old, new) + data[b:])
    return dst


class B1(NoGit):
    def test_a_committed_run_is_same_through_both_cores(self):
        ok, out = pi.b1(SIM, ["run", pi.T04C_CLOSE])
        self.assertTrue(ok, "R198: " + "\n".join(out))
        self.assertEqual(sum(l.endswith(": SAME") for l in out), 20, "R198: 10 sections x 2 cores:\n" + "\n".join(out))

    def test_a_seeded_core_change_is_different(self):
        def edit(name, data):
            if name == "sim_core.h":
                assert data.count(b"s->tick == s->sc.person_appear_tick") == 1
                return data.replace(b"s->tick == s->sc.person_appear_tick", b"s->tick == s->sc.person_appear_tick + 1")
            return data
        ok, out = pi.b1(LAB, [pi.T04C_CLOSE], edit=edit)
        self.assertFalse(ok, "R198: a core that moves F1 by one tick must make B1 DIFFERENT")
        self.assertTrue(any("simd.C7 core" in l and "DIFFERENT" in l for l in out), "R198: " + "\n".join(out[:20]))

    def test_an_unusable_section_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            # T-12b swap: the planted line stays a TRACE line (tick 5 becomes a second tick 6). A line kind the parser
            # rules do not list is now refused earlier, by the reader (host/evidence.py, T-12 F-S1-2: "is not a
            # plant-trace line kind"), before this tool counts the ticks; tests/host/test_t12_readers.py tests that.
            run = edited_copy(t, SIM, "simd.S1", b"\r\nTRACE 5 ", b"\r\nTRACE 6 ")
            with self.assertRaisesRegex(pi.Bad, "does not hold TRACE 0 .. ticks_total", msg="R198"):
                pi.b1(run, ["run"])


class B2(NoGit):
    def test_the_committed_runs_are_same(self):
        ok, out = pi.b2(SIM, SIM_B, LAB)
        self.assertTrue(ok, "R198: " + "\n".join(out))
        self.assertEqual(sum(" plant SAME " in l for l in out), 7, "R198: six sim rows and C7-replay")

    def test_one_changed_plant_byte_is_different(self):
        with tempfile.TemporaryDirectory() as t:
            with open(os.path.join(SIM, "serial.log"), "rb") as f:
                raw = f.read()
            sec = raw[raw.index(b"=== CRASHLAB BEGIN simd.S3\r\n"):]
            line = next(l for l in sec.split(b"\r\n") if l.startswith(b"TRACE 100 "))
            fields = line.split(b" ")
            fields[2] = str(int(fields[2]) + 1).encode()
            run = edited_copy(t, SIM, "simd.S3", line + b"\r\n", b" ".join(fields) + b"\r\n")
            ok, out = pi.b2(run, SIM_B, LAB)
        self.assertFalse(ok, "R198: one changed position must make B2 DIFFERENT")
        self.assertTrue(any("simd.S3 (new)" in l and "plant DIFFERENT" in l for l in out), "R198: " + "\n".join(out))

    def test_a_c7_replay_that_is_not_c7_is_different(self):
        with tempfile.TemporaryDirectory() as t:
            run = edited_copy(t, LAB, "simd.C7-replay", b"\r\nACCEPT 600 ", b"\r\nACCEPT 601 ")
            ok, out = pi.b2(SIM, SIM_B, run)
        self.assertFalse(ok, "R198: " + "\n".join(out))


class B3(NoGit):
    def test_reported_and_never_failing(self):
        ok, out = pi.b3(LAB, LAB_B)
        self.assertTrue(ok, "R198: B3 decides nothing")
        self.assertTrue(any(l.startswith("B3 simd.C1 / simd.C1: plant SAME") for l in out), "R198")
        self.assertTrue(any(l.startswith("B3 simd.C3 / simd.C3: plant DIFFERENT") for l in out),
                        "R198: the committed live runs differ (F12)")


if __name__ == "__main__":
    unittest.main()

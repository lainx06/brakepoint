"""T-11b (R373 item 3, R374 item 8; docs/evidence/T-11b/plan.md sections 1 and 6, "Generator"): the generator of
docs/scenario-format.md, "Allowance keys", in simd's C (target/include/sim_allow.h, through tests/host/t11b_host.c)
against tests/host/sim_model.py's, which is written from the document apart from the C. GEN-known: the two reference
values R374 item 8 names (SplitMix64's first output from state 0, and from state 1234567) and the plan's sample
outputs (docs/evidence/T-11b/gen-vectors.txt), each in C and in the model. GEN-doc: the document's example file gives
the delays and ages the document states, and the plan's longer lists (gen-vectors.txt), in C (the core's own rules)
and in the model. GEN-draws: a 1000-seed set, each stream, indices 1 .. 300 and the edge indices 2^32 and 999999999,
ranges 0 .. 0, 0 .. 100, 0 .. 50 and random ones, every value equal. Each failure message starts with its tag."""

import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
DRIVER = os.path.join(REPO, "tests", "host", "t11b_host.c")
DOC = os.path.join(REPO, "docs", "scenario-format.md")
TMP = None
EXE = None

# R374 item 8: SplitMix64's first output from state 0 (Boost's splitmix64_test.cpp) and from state 1234567
# (Rosetta Code, "Pseudo-random numbers/Splitmix64")
REFERENCE = ((0, 1, 0xE220A8397B1DCDAF), (1234567, 1, 6457827717110365317))
# docs/evidence/T-11b/gen-vectors.txt: state 0's outputs 1-3, then (seed, stream) outputs 1-5 from stream x 2^32 + seed
SAMPLES = (
    (0, (0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F)),
    ((1 << 32) + 0, (0xC42C5A1AA3820138, 0x37AD5FDD5756BD3D, 0xAF57978921422AD5, 0x7297D929B3EBAEF5,
                     0x93AFB3EC0CA2FCEF)),
    ((2 << 32) + 0, (0xE7B25AD27BCCB532, 0x042BB6BBD131777C, 0x0F5FC161E4F84718, 0x2CDF9DF58FAA9D2B,
                     0xF557E893CC53FB87)),
    ((1 << 32) + 1, (0x204391A6FD59956F, 0x31EACBA8E9FC3811, 0xDD1573F64CBD37A8, 0xF108B76A50A72AB7,
                     0xF4DB60FECBC62505)),
    ((2 << 32) + 1, (0xC4858308E5949C49, 0xC26D3E335E51BFF9, 0x6354E880E98ECE3D, 0x6F5ABFBAAEAD7A7A,
                     0x64BBBB46B7779841)),
    ((1 << 32) + 999999999, (0xA5C43BD76A7AC1F5, 0xF2D322647E700890, 0x56DC771226B88302, 0xA662FC887424ED77,
                             0x1A38FEB364325EA4)),
    ((2 << 32) + 999999999, (0x96081FDC34A31805, 0x7D50739AC0E4AC6A, 0x9E1D3563FCFEB24B, 0xCA41F0D5AA9BAD03,
                             0xAE109AA048CB0B3E)),
)
# docs/scenario-format.md's example allowance file, with the values it states (d_1 .. d_6, L_0 .. L_11) and the plan's
# longer lists (gen-vectors.txt: d_1 .. d_12, L_0 .. L_15)
EXAMPLE = ("name=allow-example\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=5000\nperson_appear_tick=none\n"
           "accel_mm_s2=1000\nbrake_mm_s2=2000\ncontract_version=5\nseed=42\nlog_delay_min=0\nlog_delay_max=20\n"
           "log_delay=3:100\nlidar_age_min=1\nlidar_age_max=8\nlidar_age=10:50\n")
EXAMPLE_D = (12, 17, 100, 12, 0, 1, 12, 17, 13, 19, 20, 19)
EXAMPLE_L = (1, 2, 3, 4, 5, 6, 7, 5, 6, 5, 6, 5, 1, 2, 3, 4)
SEEDS = 1000
INDICES = tuple(range(1, 301)) + (1 << 32, 999999999)


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = build("t11b_host", DRIVER)


def build(name, src):
    """The driver's path, or "BUILD FAILED: <name>: <its first error line>"."""
    out = os.path.join(TMP.name, name)
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", out, src],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
        return "BUILD FAILED: %s: %s" % (name, errs[0].replace(REPO + os.sep, ""))
    return out


def tearDownModule():
    TMP.cleanup()


def host(*args):
    if EXE.startswith("BUILD FAILED"):
        raise AssertionError("GEN-build: " + EXE)
    p = subprocess.run([EXE] + list(args), capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout.split("\n")[:-1], p.stderr


def write(name, text):
    path = os.path.join(TMP.name, name)
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return path


def sched(text, n):
    """The core's schedule of a scenario file: {"d": [...], "eagain": [d], "L": [...], "age_max": [a]}."""
    rc, lines, err = host("sched", write("sched.scn", text), "%d" % n)
    if rc != 0:
        return {"rc": rc, "out": lines[:3], "err": err.strip()[:300]}
    out = {}
    for l in lines:
        t = l.split(" ")
        if t[0] in ("d", "eagain", "L", "age_max"):
            out[t[0]] = [int(x) for x in t[1:]]
    return out


def seed_set():
    """(seed, the range for its draws), 1000 of them: the edges first, then seeded random ones."""
    rng = M.rng_for(110000)
    seeds = [0, 1, 2, 42, 999999998, 999999999] + [rng.randint(0, 999999999) for _ in range(SEEDS - 6)]
    ranges = [(0, 0), (0, 100), (0, 50), (100, 100), (50, 50), (1, 2)]
    for i, s in enumerate(seeds):
        if i < len(ranges) * 4:
            r = ranges[i % len(ranges)]
        else:
            lo = rng.choice([0, 0, 1, rng.randint(0, 100)])
            r = (lo, rng.choice([lo, 100, rng.randint(lo, 100), min(lo + 1, 100)]))
        yield s, r


class TestGenerator(unittest.TestCase):
    longMessage = False

    def test_known_vectors(self):
        for state, i, want in REFERENCE:
            rc, lines, err = host("splitmix", "%d" % state, "%d" % i)
            self.assertEqual((rc, lines), (0, ["0x%016X %d" % (want, want)]),
                             "GEN-known: C, state %d output %d: %r %r %s" % (state, i, rc, lines, err.strip()[:200]))
            self.assertEqual(M.splitmix(state, i), want, "GEN-known: model, state %d output %d" % (state, i))
        for state, outs in SAMPLES:
            for i, want in enumerate(outs, 1):
                rc, lines, err = host("splitmix", "%d" % state, "%d" % i)
                self.assertEqual((rc, lines), (0, ["0x%016X %d" % (want, want)]),
                                 "GEN-known: C, state %d output %d: %r %r" % (state, i, rc, lines))
                self.assertEqual(M.splitmix(state, i), want, "GEN-known: model, state %d output %d" % (state, i))

    def test_document_example(self):
        with open(DOC, encoding="utf-8") as f:
            doc = f.read()
        self.assertEqual(doc.count("```\n" + EXAMPLE + "```\n"), 1, "GEN-doc: the example file is not in the document")
        said = re.search(r"Its first delays d_1 \.\. d_6 are ([0-9 ]+), and its applied ages L_0 \.\. L_11 are "
                         r"([0-9 ]+)\.", doc)
        self.assertIsNotNone(said, "GEN-doc: the document's stated values are not found")
        self.assertEqual(said.group(1).split(), ["%d" % d for d in EXAMPLE_D[:6]], "GEN-doc: the stated delays")
        self.assertEqual(said.group(2).split(), ["%d" % a for a in EXAMPLE_L[:12]], "GEN-doc: the stated ages")
        sc = M.parse_scenario(EXAMPLE)
        self.assertEqual([M.log_delay(sc, n) for n in range(1, 13)], list(EXAMPLE_D), "GEN-doc: model delays")
        self.assertEqual(M.ages(sc, 15), list(EXAMPLE_L), "GEN-doc: model ages")
        got = sched(EXAMPLE, 12)
        self.assertEqual(got.get("d"), list(EXAMPLE_D), "GEN-doc: C delays: %r" % (got,))
        self.assertEqual(got.get("L", [])[:16], list(EXAMPLE_L), "GEN-doc: C ages: %r" % (got.get("L", [])[:16],))
        self.assertEqual(got.get("L"), M.ages(sc, 600), "GEN-doc: C ages of the whole run")
        self.assertEqual(got.get("eagain"), [M.log_delay(sc, 33)], "GEN-doc: C, the write after an EAGAIN")

    def test_seed_set(self):
        lines, want = [], []
        for seed, (lo, hi) in seed_set():
            for stream in (1, 2):
                for i in INDICES:
                    lines.append("%d %d %d %d %d" % (seed, stream, i, lo, hi))
                    want.append("%d" % M.draw(seed, stream, i, lo, hi))
        self.assertEqual(len(want), SEEDS * 2 * len(INDICES), "GEN-draws: the set's size")
        rc, got, err = host("draws", write("draws.txt", "".join(l + "\n" for l in lines)))
        self.assertEqual(rc, 0, "GEN-draws: rc %d %s" % (rc, err.strip()[:300]))
        bad = next((j for j in range(max(len(got), len(want))) if got[j:j + 1] != want[j:j + 1]), None)
        self.assertIsNone(bad, "GEN-draws: %d values (model %d); first difference at %r: C %r, model %r" % (
            len(got), len(want), bad is not None and lines[bad], bad is not None and got[bad:bad + 1],
            bad is not None and want[bad:bad + 1]))


if __name__ == "__main__":
    unittest.main()

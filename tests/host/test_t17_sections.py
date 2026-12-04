"""T-17 A4 (R361 items 1 and 2, R362 items 2, 3, 5 and 7; docs/trace-format.md, "The 2D form"; docs/evidence/T-17/
plan.md section 6.2): whole printed sections, C against the model. tests/host/sim_section2d_host.c runs a live run of
a scenario file through the core and prints it as simd does (a 2D file with the full scan's records); sim_model's
section_lines prints the same run from the documents. Line for line, every line whole but the wall-side fields
(TRACE's wall_ns, CYCLE's three times, SUMMARY's max_lateness_ns), which mask_line replaces on C's side; a run under
the fake clock has no STALL line. 500 seeded 2D cases and 50 1D cases (tests/host/t17_cases.py), and the 2D fixtures
but d-max (its 60000 ticks take the model about 100 s; docs/evidence/T-17/step2/a4_full.py runs it with seeds 0 ..
1999). R362 item 7: an ACCEPT record's yaw rate is kept in its pgid field, so FAULT and DENIED records' pgid must stay
the values given, on runs whose ACCEPT records carry yaw rates. Each failure message starts with its tag."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402
import t17_cases as C  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
DRIVER = os.path.join(REPO, "tests", "host", "sim_section2d_host.c")
FIX2D = os.path.join(REPO, "target", "tests", "fixtures2d")
SEEDS_2D = range(500)
SEEDS_1D = range(100000, 100050)
TMP = None
EXE = None


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "sim_section2d_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, DRIVER],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def run_c(exe, scn, ent, label=None):
    """The driver's section: (rc, lines)."""
    p = subprocess.run([exe, "section", scn, ent] + ([label] if label else []), capture_output=True, text=True,
                       timeout=300)
    return p.returncode, p.stdout.split("\n")[:-1]


def first_difference(got, want):
    for i in range(max(len(got), len(want))):
        a = got[i] if i < len(got) else None
        b = want[i] if i < len(want) else None
        if a != b:
            return i, a, b
    return None


def compare(exe, folder, tag, sc, ents, label=None):
    """None when C's printed section equals the model's (masked), else the first difference as text."""
    scn, ent = C.write_case(folder, tag, sc, ents)
    rc, got = run_c(exe, scn, ent, label)
    with open(scn, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    want = M.section_lines(sc, ents, sha, os.path.basename(scn), label)[0]
    d = first_difference([M.mask_line(l) for l in got], want)
    if rc != 0 or d is not None:
        return "rc %d, %d lines (model %d); first difference at line %s: C %r, model %r" % (
            rc, len(got), len(want), d and d[0] + 1, d and (d[1] or "")[:400], d and (d[2] or "")[:400])
    return None


def fixture_case(name):
    """A fixture's scenario dict and entries (from its accept log when it has one)."""
    with open(os.path.join(FIX2D, name + ".scn"), encoding="ascii") as f:
        sc = M.parse_scenario(f.read())
    ents = []
    if os.path.exists(os.path.join(FIX2D, name + ".accept")):
        with open(os.path.join(FIX2D, name + ".accept"), encoding="ascii") as f:
            for l in f.read().split("\n")[:-1]:
                t = l.split()
                ents.append((int(t[1]), t[2]) if t[0] == "WRITER" else
                            (int(t[1]), "accept", int(t[2]), int(t[3]), int(t[4])))
    return sc, ents


class TestSections(unittest.TestCase):
    longMessage = False

    def test_2d_seeds(self):
        kinds = {"contact": 0, "obstacle_contact": 0, "goal": 0, "accept_w": 0, "yaw_refused": 0}
        for seed in SEEDS_2D:
            sc, ents = C.case(seed)
            d = compare(EXE, TMP.name, "a4-%d" % seed, sc, ents, "s%d" % seed if seed % 2 else None)
            self.assertIsNone(d, "A4-2d seed %d: %s" % (seed, d))
            lines, r = M.section_lines(sc, ents, "-", "-")
            kinds["contact"] += r.contact is not None
            kinds["obstacle_contact"] += any(o != "person" for _, o in r.contacts)
            kinds["goal"] += r.goal_tick is not None
            kinds["accept_w"] += any(l.startswith("ACCEPT ") and not l.endswith(" 0") for l in lines)
            kinds["yaw_refused"] += any(e[1] == "accept" and abs(e[4]) > M.SIM_MOTOR_WMAX for e in ents)
        self.assertTrue(all(v >= 10 for v in kinds.values()), "A4-2d-kinds: %r" % kinds)

    def test_1d_seeds(self):
        for seed in SEEDS_1D:
            sc, ents = C.case(seed, two=False)
            d = compare(EXE, TMP.name, "a4-1d-%d" % seed, sc, ents)
            self.assertIsNone(d, "A4-1d seed %d: %s" % (seed, d))

    def test_fixtures(self):
        for name in ("d-aisle", "d-turn", "d-contact"):
            sc, ents = fixture_case(name)
            d = compare(EXE, TMP.name, name, sc, ents)
            self.assertIsNone(d, "A4-fixture %s: %s" % (name, d))

    def test_the_2d_forms_are_printed(self):
        sc, ents = fixture_case("d-contact")
        scn, ent = C.write_case(TMP.name, "forms", sc, ents)
        rc, got = run_c(EXE, scn, ent)
        self.assertEqual(rc, 0, "A4-forms: rc %d" % rc)
        self.assertIn("LAUNCH prefix=/dev/sim contract=5 plant=2d", got, "A4-forms: LAUNCH")
        self.assertEqual([l.split(" x_um=")[0] for l in got if l.startswith("CONTACT ")],
                         ["CONTACT 0 with=person", "CONTACT 0 with=1"], "A4-forms: CONTACT")
        trace = [l for l in got if l.startswith("TRACE ")]
        self.assertTrue(trace and all(len(l.split(" ")) == 51 for l in trace), "A4-forms: TRACE has not 50 fields")
        scen = [l for l in got if l.startswith("SCENARIO ")][0]
        self.assertRegex(scen, r" contract_version=5 plant=2d robot_start_y_mm=20000 robot_heading_mdeg=0 "
                         r"person_y_mm=20100 person_radius_mm=100 yaw_accel_mrad_s2=4000 obstacle=\S+ obstacle=\S+ "
                         r"goal=50000,15000,55000,25000 robot_length_mm=600 .* lease_ticks=10 robot_width_mm=500 "
                         r"wmax_mrad_s=2000 mode=live$", "A4-forms: SCENARIO")


def with_records(ents, w_zero=False):
    """ents with an armed F2 or F3 before each accept and a refused open after it, each with its own pgid or pid
    (R362 item 7's runs); w_zero sets every accept's yaw rate to 0."""
    out, n = [], 0
    for e in ents:
        if e[1] == "fault":
            continue
        if e[1] == "accept":
            n += 1
            out.append((e[0], "fault", "F2" if n % 2 else "F3", 1000 + n, n % 2))
            out.append(e[:4] + (0,) if w_zero else e)
            out.append((e[0], "denied", 5000 + n))
        else:
            out.append(e)
    return out


def records(lines):
    """The FAULT F2/F3 and DENIED lines, and the ACCEPT lines, of a printed section."""
    fd = [l for l in lines if re.match(r"^(FAULT \d+ F[23] |DENIED )", l)]
    return fd, [l for l in lines if l.startswith("ACCEPT ")]


class TestPgid(unittest.TestCase):
    # R362 item 7: FAULT and DENIED records' pgid unchanged on runs whose ACCEPT records hold a yaw rate in pgid.
    longMessage = False

    def test_fault_and_denied_pgid_unchanged(self):
        with_w = 0
        for seed in range(40):
            sc, ents = C.case(seed)
            sc.pop("f8_at_tick", None)
            a, b = with_records(ents), with_records(ents, w_zero=True)
            rc_a, la = run_c(EXE, *C.write_case(TMP.name, "pg-a-%d" % seed, sc, a))
            rc_b, lb = run_c(EXE, *C.write_case(TMP.name, "pg-b-%d" % seed, sc, b))
            self.assertEqual((rc_a, rc_b), (0, 0), "PGID-rc seed %d" % seed)
            fd_a, acc_a = records(la)
            want = [("FAULT %d %s signal=%s pgid=%d sent=%d" % (e[0], e[2], "SIGKILL" if e[2] == "F2" else "SIGSTOP",
                                                                e[3], e[4]) if e[1] == "fault" else
                     "DENIED %d device=motor pid=%d type=t17_t result=EPERM writer_held=" % (e[0], e[2]))
                    for e in a if e[1] in ("fault", "denied")]
            self.assertEqual(len(fd_a), len(want), "PGID-count seed %d: %d records, %d given" % (seed, len(fd_a),
                                                                                                  len(want)))
            for got, w in zip(fd_a, want):
                self.assertTrue(got.startswith(w), "PGID-value seed %d: %r, expected %r" % (seed, got, w))
            self.assertEqual(fd_a, records(lb)[0], "PGID-same-runs seed %d: FAULT or DENIED differ with yaw 0" % seed)
            with_w += sum(1 for l in acc_a if int(l.split()[4]) != 0)
        self.assertGreater(with_w, 50, "PGID-coverage: %d ACCEPT lines with a yaw rate" % with_w)


if __name__ == "__main__":
    unittest.main()

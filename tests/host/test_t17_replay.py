"""T-17 A5 (R361 items 2 and 3, R362 item 6; docs/trace-format.md, "The 2D form" and "Accept log and replay";
docs/evidence/T-17/plan.md section 6.3): the 2D replay. Each A4 case's live section (tests/host/sim_section2d_host.c)
gives its accept log by the extraction pattern (WRITER, ACCEPT, LOG and FAULT F2/F3/F8 lines); tests/host/sim_replay2d.c
replays it from the scenario file and the log, and the two sections must be equal by the determinism claim's fields:
every line but the replay's REPLAY line, with SCENARIO compared without its mode and the wall-side fields masked
(TRACE's wall_ns, CYCLE's times, SUMMARY's max_lateness_ns); the REPLAY line names the log's hash and entry count.
Seeds S1-S5, each caught: S1 an ACCEPT's yaw rate changed by 100, S2 a dropped ACCEPT line, S3 a dropped WRITER line,
S4 the 1D tests/host/sim_replay.c (unedited) given a 2D log (rc 2), S5 a 2D log's ACCEPT line cut to the 1D form
(rc 2). On 1D inputs sim_replay2d prints what tests/host/sim_host.c's replay-new prints, byte for byte. R362 item 6
(Q-L6): a caller that gives a 2D run no full scan (the unedited sim_host) loses every tick: rc 3, lost= every TRACE
line, complete=0, the 1D TRACE form beside a 2D SCENARIO line; R363 (Q-S2-1): such a run prints no CONTACT line (the
robot's y and heading at a tick are not kept), its contact tick staying in SUMMARY's contact= and TRACE's contact
field. Each failure message starts with its tag."""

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
HOST = os.path.join(REPO, "tests", "host")
FIX2D = os.path.join(REPO, "target", "tests", "fixtures2d")
SEEDS_2D = range(500)
SEEDS_1D = range(100000, 100050)
EXTRACT = re.compile(r"^(WRITER \d+ (open|close)$|ACCEPT |LOG |FAULT \d+ F[238] )")
TMP = None
EXE = {}


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name in ("sim_section2d_host", "sim_replay2d", "sim_replay", "sim_host"):
        EXE[name] = os.path.join(TMP.name, name)
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE[name],
                        os.path.join(HOST, name + ".c")], check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def run(args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout.split("\n")[:-1], p.stderr


def live(tag, sc, ents, label):
    """The live section and its accept log's path: (rc, lines, scenario path, log path)."""
    scn, ent = C.write_case(TMP.name, tag, sc, ents)
    rc, lines, _ = run([EXE["sim_section2d_host"], "section", scn, ent, label])
    log = os.path.join(TMP.name, tag + ".log")
    with open(log, "w", encoding="ascii", newline="") as f:
        f.write("".join(l + "\n" for l in lines if EXTRACT.match(l)))
    return rc, lines, scn, log


def write_log(tag, lines):
    path = os.path.join(TMP.name, tag + ".log")
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write("".join(l + "\n" for l in lines))
    return path


def claim_lines(lines):
    """A section's lines as the determinism claim compares them: masked, without REPLAY, SCENARIO without its mode."""
    out = []
    for l in lines:
        if l.startswith("REPLAY "):
            continue
        if l.startswith("SCENARIO "):
            l = re.sub(r" mode=(live|replay)$", "", l)
        out.append(M.mask_line(l))
    return out


def replay_difference(scn, log, live_rc, live_lines, label):
    """None when sim_replay2d's section of (scn, log) equals the live one by the claim's fields, else the reason."""
    rc, lines, err = run([EXE["sim_replay2d"], scn, log, "-", label])
    with open(log, "rb") as f:
        body = f.read()
    n = sum(1 for l in body.decode("ascii").split("\n") if l)
    want_replay = "REPLAY sha256=%s file=%s entries=%d" % (hashlib.sha256(body).hexdigest(), os.path.basename(log), n)
    if [l for l in lines if l.startswith("REPLAY ")] != [want_replay]:
        return "rc %d, REPLAY line %r, expected %r (%s)" % (rc, [l for l in lines if l.startswith("REPLAY ")],
                                                            want_replay, err.strip()[:200])
    if [l for l in lines if l.startswith("SCENARIO ")] != [l.replace(" mode=live", " mode=replay") for l in live_lines
                                                          if l.startswith("SCENARIO ")]:
        return "the SCENARIO lines differ beyond the mode"
    a, b = claim_lines(live_lines), claim_lines(lines)
    if rc != live_rc or a != b:
        i = next((i for i in range(max(len(a), len(b))) if (a[i:i + 1] or [None]) != (b[i:i + 1] or [None])), None)
        return "rc %d (live %d); first difference at line %s: live %r, replay %r (%s)" % (
            rc, live_rc, i, (a[i] if i is not None and i < len(a) else "")[:300],
            (b[i] if i is not None and i < len(b) else "")[:300], err.strip()[:200])
    return None


def fixture(name):
    with open(os.path.join(FIX2D, name + ".scn"), encoding="ascii") as f:
        sc = M.parse_scenario(f.read())
    ents = []
    accept = os.path.join(FIX2D, name + ".accept")
    if os.path.exists(accept):
        with open(accept, encoding="ascii") as f:
            for l in f.read().split("\n")[:-1]:
                t = l.split()
                ents.append((int(t[1]), t[2]) if t[0] == "WRITER" else
                            (int(t[1]), "accept", int(t[2]), int(t[3]), int(t[4])))
    return sc, ents


class TestReplay(unittest.TestCase):
    longMessage = False

    def test_2d_seeds(self):
        accepts = 0
        for seed in SEEDS_2D:
            sc, ents = C.case(seed)
            label = "L%d" % seed
            rc, lines, scn, log = live("r%d" % seed, sc, ents, label)
            self.assertEqual(rc, 0, "A5-live seed %d: rc %d" % (seed, rc))
            d = replay_difference(scn, log, rc, lines, label)
            self.assertIsNone(d, "A5-2d seed %d: %s" % (seed, d))
            accepts += sum(1 for l in lines if l.startswith("ACCEPT ") and not l.endswith(" 0"))
        self.assertGreater(accepts, 1000, "A5-coverage: %d ACCEPT lines with a yaw rate" % accepts)

    def test_1d_seeds_and_replay_new(self):
        for seed in SEEDS_1D:
            sc, ents = C.case(seed, two=False)
            rc, lines, scn, log = live("r1d%d" % seed, sc, ents, "L")
            d = replay_difference(scn, log, rc, lines, "L")
            self.assertIsNone(d, "A5-1d seed %d: %s" % (seed, d))
            a = subprocess.run([EXE["sim_replay2d"], scn, log, "-", "L"], capture_output=True, timeout=300)
            b = subprocess.run([EXE["sim_host"], "replay-new", scn, log, "L"], capture_output=True, timeout=300)
            self.assertEqual((a.returncode, a.stdout), (b.returncode, b.stdout),
                             "A5-replay-new seed %d: sim_replay2d differs from sim_host replay-new" % seed)

    def test_fixtures(self):
        for name in ("d-aisle", "d-turn", "d-contact", "d-max"):
            sc, ents = fixture(name)
            rc, lines, scn, log = live("fx-" + name, sc, ents, "F")
            d = replay_difference(scn, log, rc, lines, "F")
            self.assertIsNone(d, "A5-fixture %s: %s" % (name, d))
        # the committed accept log itself replays to the section its entries make live
        rc, lines, scn, log = live("fx-turn2", *fixture("d-turn"), "F")
        with open(log, "rb") as f, open(os.path.join(FIX2D, "d-turn.accept"), "rb") as g:
            self.assertEqual(f.read(), g.read(), "A5-fixture d-turn: the extracted log is not d-turn.accept")

    def test_a_2d_run_without_the_full_scan_is_incomplete(self):
        empty = os.path.join(TMP.name, "empty.log")
        with open(empty, "w", encoding="ascii") as f:
            f.write("")
        for name in ("d-aisle", "d-contact"):
            rc, lines, err = run([EXE["sim_host"], "replay", os.path.join(FIX2D, name + ".scn"), empty, "T"])
            self.assertEqual(rc, 3, "A5-nofull %s: rc %d, stderr %r" % (name, rc, err[:200]))
            trace = [l for l in lines if l.startswith("TRACE ")]
            summary = [l for l in lines if l.startswith("SUMMARY ")]
            scenario = [l for l in lines if l.startswith("SCENARIO ")]
            self.assertTrue(len(trace) > 1 and all(len(l.split(" ")) == 13 for l in trace),
                            "A5-nofull %s: not 1D-form TRACE lines" % name)
            self.assertEqual(len(summary), 1, "A5-nofull %s: %d SUMMARY lines" % (name, len(summary)))
            self.assertTrue(summary[0].endswith(" lost=%d complete=0" % len(trace)),
                            "A5-nofull %s: %r, %d TRACE lines" % (name, summary[0], len(trace)))
            self.assertTrue(len(scenario) == 1 and " plant=2d " in scenario[0], "A5-nofull %s: SCENARIO" % name)
            contact = [l for l in lines if l.startswith("CONTACT ")]
            self.assertEqual(contact, [], "A5-nofull %s: CONTACT lines %r" % (name, contact[:3]))
            tick = "0" if name == "d-contact" else "none"
            self.assertIn(" contact=%s " % tick, summary[0], "A5-nofull %s: SUMMARY's contact" % name)
            flags = [l.split(" ")[11] for l in trace]
            self.assertEqual(flags, ["1" if name == "d-contact" else "0"] * len(trace),
                             "A5-nofull %s: TRACE's contact field" % name)

    def test_seeds_are_caught(self):
        caught = {"S1": 0, "S2": 0, "S3": 0, "S4": 0, "S5": 0}
        for seed in range(30):
            sc, ents = C.case(seed)
            rc, lines, scn, log = live("s%d" % seed, sc, ents, "S")
            with open(log, encoding="ascii") as f:
                entries = f.read().split("\n")[:-1]
            acc = [i for i, l in enumerate(entries) if l.startswith("ACCEPT ")]
            wri = [i for i, l in enumerate(entries) if l.startswith("WRITER ")]
            if not acc or not wri:
                continue
            i = acc[len(acc) // 2]
            t = entries[i].split(" ")
            w = int(t[4])
            s1 = entries[:i] + [" ".join(t[:4] + [str(w + 100 if w + 100 <= 2000 else w - 100)])] + entries[i + 1:]
            s2 = entries[:i] + entries[i + 1:]
            j = wri[-1]
            s3 = entries[:j] + entries[j + 1:]
            s5 = entries[:i] + [" ".join(t[:4])] + entries[i + 1:]
            for name, body in (("S1", s1), ("S2", s2), ("S3", s3)):
                d = replay_difference(scn, write_log("s%d-%s" % (seed, name), body), rc, lines, "S")
                self.assertIsNotNone(d, "A5-%s seed %d: not caught" % (name, seed))
                caught[name] += 1
            r4 = run([EXE["sim_replay"], scn, log, "-", "S"])
            self.assertEqual(r4[0], 2, "A5-S4 seed %d: the 1D sim_replay took a 2D log (rc %d)" % (seed, r4[0]))
            self.assertIn("accept log: line %d: not 'WRITER" % (acc[0] + 1), r4[2], "A5-S4 seed %d: %r" % (seed, r4[2]))
            caught["S4"] += 1
            r5 = run([EXE["sim_replay2d"], scn, write_log("s%d-S5" % seed, s5), "-", "S"])
            self.assertEqual(r5[0], 2, "A5-S5 seed %d: a 4-field ACCEPT taken in a 2D log (rc %d)" % (seed, r5[0]))
            self.assertIn("accept log: line %d: not " % (i + 1), r5[2], "A5-S5 seed %d: %r" % (seed, r5[2]))
            caught["S5"] += 1
        self.assertTrue(all(v >= 15 for v in caught.values()), "A5-seeds: %r" % caught)


if __name__ == "__main__":
    unittest.main()

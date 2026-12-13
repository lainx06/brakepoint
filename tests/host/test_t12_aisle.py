"""T-12 step 7, A5 (R384 item 4, R350 item 5; plan section 6, Q-A5 = R385 item 18; R390): a straight 2D aisle with the
person on the path gives the 1D verdicts of the same scenario, row by row.

The six files tests/host/fixtures-t12/a-f<i>.scn are target/tests/fixtures/f<i>.scn's keys, then contract 5, y 0,
heading 0, the person on the path (y 0, radius 0), no obstacle and a goal (D1.7): 4000,0,100000,1000 for the cruise
fixtures f0 and f4, 60000,0,65000,1000 (never reached) for f1, f2, f3 and f5. Every committed recorded row (each
docs/evidence/*matrix.json and checker-v7's tests/baseline/verdicts.json, read from its commit: tests/host/v7_side.py)
ran one of f0-f5 and is paired with its 2D file. R390
item 1: the 2D section is the one tests/host/sim_section2d_host.c (step 5's live driver; a perfect 10 ms clock) makes
from the row's accept log (host/evidence.py's accept_log: WRITER open and close, ACCEPT with yaw rate 0, FAULT F2
and F3; a LOG line has no entry form), put in the row's own run in place of its simd section (its RUN line naming the
2D file and its sha256, the manifest given that file's line). Checked on it: the 1D TRACE fields tick by tick without
wall_ns (checker/evidence_in.py's parse_section), the 2D fields y, heading, w and cmd_w 0 on every tick, and the
person's CONTACT ticks and x; then K1-K4 and K7 by checker8's row gate and rules, equal to checker-v8-pre's on the
committed 1D row, which equal every record's K1-K4 cells. K4's two cases are named (Q-A5): a 1D case 4 (cruise) pairs
with a 2D case 2, on f0 and f4 only; every other row has the same case on both sides (R390 item 3: the rows I1 and I2
of four lab runs are case 5, FAIL on both). The further field check (R390 item 1): tests/host/sim_replay2d.c's
section from the same accept log and the row's recorded wall times has the same 1D fields, wall_ns included. Each
failure message starts with its tag (CLAUDE.md, T-04c).
"""

import collections
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOST = os.path.join(REPO, "host")
CHECKER8 = os.path.join(REPO, "checker")
FIX = os.path.join(REPO, "tests", "host", "fixtures-t12")
FIX1D = os.path.join(REPO, "target", "tests", "fixtures")
AISLE = ("a-f0.scn", "a-f1.scn", "a-f2.scn", "a-f3.scn", "a-f4.scn", "a-f5.scn")
CRUISE_GOAL = "4000,0,100000,1000"
OTHER_GOAL = "60000,0,65000,1000"
CRUISE = ("f0", "f4")
RULES = ("K1", "K2", "K3", "K4", "K7")
TMP = None
EXE = {}
M = {}
PAIRS = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name in ("sim_section2d_host", "sim_replay2d"):
        EXE[name] = os.path.join(TMP.name, name)
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I",
                        os.path.join(REPO, "target", "include"), "-o", EXE[name],
                        os.path.join(REPO, "tests", "host", name + ".c")], check=True, capture_output=True, timeout=120)
    if HOST not in sys.path:
        sys.path.insert(0, HOST)
    M["v8"] = load("t12_aisle_evidence_in", os.path.join(CHECKER8, "evidence_in.py"))
    M["e8"] = load("t12_aisle_evidence8", os.path.join(HOST, "evidence.py"))
    # checker/rules.py imports geometry by name: the folder is on sys.path only while it loads (test_t12_rules.py)
    sys.path.insert(0, CHECKER8)
    try:
        M["r8"] = load("t12_aisle_rules8", os.path.join(CHECKER8, "rules.py"))
    finally:
        sys.path.remove(CHECKER8)
    M["th"] = M["v8"].load_thresholds()


def tearDownModule():
    TMP.cleanup()


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True, check=True,
                          timeout=120).stdout


def key_lines(path):
    with open(path, encoding="ascii") as f:
        return [line for line in f.read().split("\n") if line and not line.startswith("#")]


def recorded_rows():
    """run -> label -> [(record path, {rule: (applies, verdict)})], every committed verdict record."""
    out = collections.defaultdict(dict)
    for path in git("ls-files", "-z", "--", "docs/evidence/*matrix.json").split("\0"):
        if path:
            with open(os.path.join(REPO, path), encoding="utf-8") as f:
                d = json.load(f)
            for row in d["rows"]:
                out[d["run"]].setdefault(row["row"], []).append(
                    (path, {r: (c["applies"], c["verdict"]) for r, c in row["rules"].items()}))
    # T-12b swap: checker-v7's baseline, from the owner's checker-v7 baseline commit (the tree's file becomes
    # checker-v8's at the owner's baseline step, and is then no record of checker-v7's verdicts)
    here = os.path.dirname(os.path.realpath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import v7_side
    d = json.loads(v7_side.baseline_text())
    cells = {}
    for c in d["rows"]:
        cells.setdefault(c["row"], {})[c["rule"]] = (c["applies"], c["verdict"])
    for label, c in cells.items():
        out[os.path.basename(d["run"]["path"].rstrip("/"))].setdefault(label, []).append(
            ("tests/baseline/verdicts.json at %s" % v7_side.BASELINE_COMMIT[:7], c))
    return out


def run_folders():
    out = {}
    for path in git("ls-files", "-z", "--", "docs/evidence/*/runs/*/serial.log").split("\0"):
        name = os.path.basename(os.path.dirname(path))
        if path and name.startswith(("lab-", "matrix-")):
            out[name] = os.path.dirname(path)
    return out


def splice(text, label, section_lines, run_line):
    """The run's text with simd.<label>'s lines (BEGIN kept) replaced by section_lines and runner.<label>'s RUN line
    by run_line."""
    s0 = text.index("=== CRASHLAB BEGIN simd.%s\n" % label)
    e0 = text.index("=== CRASHLAB END simd.%s " % label, s0)
    t = text[:s0] + "\n".join(section_lines) + "\n" + text[e0:]
    rl = t.index("\nRUN ", t.index("=== CRASHLAB BEGIN runner.%s\n" % label)) + 1
    return t[:rl] + run_line + t[t.index("\n", rl):]


def judge(log, man, label, dirs):
    """{rule: (applies, verdict, K4's case)} of checker8's row gate and rules, or the row gate's reason."""
    try:
        row = M["v8"].read_row(log, man, label, M["th"], dirs)
    except M["v8"].Refused as e:
        return str(e)
    res = {name: rule(row, M["th"]["values"]) for name, rule in M["r8"].RULES}
    return {k: (res[k]["applies"], res[k]["verdict"], res[k]["facts"].get("case") if k == "K4" else None)
            for k in RULES}


def driver(name, args):
    p = subprocess.run([EXE[name]] + list(args), capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout.split("\n")[:-1]


def pair(run, label, text, log, man, lines):
    """The facts of one pair: its fixture, both sections' checks and both sides' verdicts."""
    fx = re.search(r" file=(f[0-5])\.scn ", lines[0]).group(1)
    scn = os.path.join(FIX, "a-%s.scn" % fx)
    with open(scn, "rb") as f:
        scn_sha = hashlib.sha256(f.read()).hexdigest()
    alog = [l + " 0" if l.startswith("ACCEPT ") else l for l in M["e8"].accept_log(lines).split("\n")[:-1]]
    ents = []
    for l in alog:
        f = l.split(" ")
        if f[0] == "WRITER":
            ents.append("%s %s" % (f[1], f[2]))
        elif f[0] == "ACCEPT":
            ents.append("%s accept %s %s %s" % (f[1], f[2], f[3], f[4]))
        elif f[0] == "FAULT":
            kv = dict(x.split("=", 1) for x in f[3:])
            ents.append("%s fault %s %s %s" % (f[1], f[2], kv["pgid"], kv["sent"]))
    base = os.path.join(TMP.name, "pair")
    for ext, body in (("ent", ents), ("log", alog),
                      ("walls", [l.split(" ")[-1] for l in lines if l.startswith("TRACE ")])):
        with open("%s.%s" % (base, ext), "w", encoding="ascii") as f:
            f.write("".join(x + "\n" for x in body))
    live_rc, live = driver("sim_section2d_host", ["section", scn, base + ".ent", label])
    replay_rc, replay = driver("sim_replay2d", [scn, base + ".log", base + ".walls", label])
    one = M["v8"].parse_section("simd." + label, lines)
    two = M["v8"].parse_section("simd." + label, live[1:-1])
    rep = M["v8"].parse_section("simd." + label, [l for l in replay[1:-1] if not l.startswith("REPLAY ")])
    run_line = next(l for l in log.sections["runner." + label]["lines"] if l.startswith("RUN "))
    run2 = re.sub(r" scenario=\S+ scenario_sha256=[0-9a-f]{64} ", " scenario=a-%s.scn scenario_sha256=%s " % (
        fx, scn_sha), run_line)
    log2 = M["e8"].parse(splice(text, label, live[:-1], run2), test_owner=M["e8"].LAB_TEST)
    return {"fixture": fx, "live_rc": live_rc, "replay_rc": replay_rc, "run2": run2 != run_line,
            "fields": [t[:-1] for t in two["trace"]] == [t[:-1] for t in one["trace"]],
            "replay_fields": rep["trace"] == one["trace"],
            "flat": len(two["trace2d"]) == len(two["trace"]) and all(t[:4] == (0, 0, 0, 0) for t in two["trace2d"]),
            "contacts": ([(c[0], c[1]) for c in one["contacts"]],
                         [(c[0], c[2]) for c in two["contacts2d"] if c[1] == "person"]),
            "others": [c for c in two["contacts2d"] if c[1] != "person"],
            "one": judge(log, man, label, M["v8"].FIXTURE_DIRS),
            "two": judge(log2, man + "%s  stage/fixtures/a-%s.scn\n" % (scn_sha, fx), label, (FIX,))}


def pairs():
    """[(run, label, records, facts)] for every committed recorded row, made once (facts None: not an f0-f5 row or
    no run folder)."""
    if PAIRS:
        return PAIRS
    recs, folders = recorded_rows(), run_folders()
    for run in sorted(recs):
        if run not in folders:
            PAIRS.extend((run, label, recs[run][label], None) for label in sorted(recs[run]))
            continue
        log, man, _, _ = M["v8"].read_run(os.path.join(REPO, folders[run]))
        with open(os.path.join(REPO, folders[run], "serial.log"), "rb") as f:
            text = "\n".join(l.rstrip("\r") for l in f.read().decode("latin-1").split("\n"))
        for label in sorted(recs[run]):
            sec = log.sections.get("simd." + label)
            lines = sec["lines"] if sec else []
            ok = bool(lines) and re.search(r" file=f[0-5]\.scn ", lines[0]) is not None
            PAIRS.append((run, label, recs[run][label], pair(run, label, text, log, man, lines) if ok else None))
    return PAIRS


def k4_counts():
    """(fixture, 1D case, 2D case, 1D verdict) -> rows: the K4 cases Q-A5 names, for step 7's record."""
    c = collections.Counter()
    for _, _, _, f in pairs():
        if f is not None and not isinstance(f["one"], str) and not isinstance(f["two"], str):
            c[(f["fixture"], f["one"]["K4"][2], f["two"]["K4"][2], f["one"]["K4"][1])] += 1
    return dict(sorted(c.items()))


class Aisle(unittest.TestCase):
    longMessage = False

    def test_files_follow_the_recipe(self):
        self.assertEqual(sorted(f for f in os.listdir(FIX) if f.startswith("a-f")), list(AISLE),
                         "T12-A5-files: the aisle files in %s" % FIX)
        for name in AISLE:
            fx = name[2:4]
            want = key_lines(os.path.join(FIX1D, fx + ".scn")) + [
                "contract_version=5", "robot_start_y_mm=0", "robot_heading_mdeg=0", "person_y_mm=0",
                "person_radius_mm=0", "goal=" + (CRUISE_GOAL if fx in CRUISE else OTHER_GOAL)]
            self.assertEqual(key_lines(os.path.join(FIX, name)), want, "T12-A5-files: %s is not %s's keys and the "
                                                                       "plan's 2D lines" % (name, fx))

    def test_every_recorded_row_is_paired(self):
        rows = pairs()
        self.assertGreater(len(rows), 0, "T12-A5-rows: no recorded row")
        missing = ["%s %s" % (run, label) for run, label, _, f in rows if f is None]
        self.assertEqual(missing, [], "T12-A5-rows: recorded rows with no f0-f5 section or run folder: %r" % missing)
        self.assertEqual(sorted({f["fixture"] for _, _, _, f in rows}), ["f0", "f1", "f2", "f3", "f4", "f5"],
                         "T12-A5-rows: a fixture with no recorded row")

    def test_1d_fields_equal_tick_by_tick(self):
        for run, label, _, f in pairs():
            with self.subTest(run=run, row=label):
                tag = "T12-A5-fields %s %s %s" % (run, label, f["fixture"])
                self.assertTrue(f["run2"], "%s: the RUN line was not rewritten" % tag)
                self.assertEqual(f["live_rc"], f["replay_rc"], "%s: the live driver exits %d, the replay %d" % (
                    tag, f["live_rc"], f["replay_rc"]))
                self.assertTrue(f["fields"], "%s: the live section's 1D fields (without wall_ns) differ" % tag)
                self.assertTrue(f["replay_fields"], "%s: the replayed section's 1D fields differ" % tag)
                self.assertTrue(f["flat"], "%s: a 2D field y, heading, w or cmd_w is not 0" % tag)
                self.assertEqual(f["contacts"][1], f["contacts"][0], "%s: the person's contacts differ" % tag)
                self.assertEqual(f["others"], [], "%s: a contact with an obstacle" % tag)

    def test_verdicts_equal_row_by_row(self):
        for run, label, records, f in pairs():
            with self.subTest(run=run, row=label):
                tag = "T12-A5-verdicts %s %s %s" % (run, label, f["fixture"])
                self.assertNotIsInstance(f["one"], str, "%s: the 1D row refused: %s" % (tag, f["one"]))
                self.assertNotIsInstance(f["two"], str, "%s: the 2D row refused: %s" % (tag, f["two"]))
                got1 = {k: f["one"][k][:2] for k in RULES}
                got2 = {k: f["two"][k][:2] for k in RULES}
                self.assertEqual(got2, got1, "%s: 2D %r, 1D %r" % (tag, got2, got1))
                for path, cells in records:
                    rec = {k: tuple(cells[k]) for k in ("K1", "K2", "K3", "K4") if k in cells}
                    self.assertEqual({k: got1[k] for k in rec}, rec, "%s: checker-v8-pre's 1D cells are not %s's" % (
                        tag, path))

    def test_k4_cases_named(self):
        for run, label, _, f in pairs():
            with self.subTest(run=run, row=label):
                tag = "T12-A5-k4 %s %s %s" % (run, label, f["fixture"])
                c1, c2 = f["one"]["K4"][2], f["two"]["K4"][2]
                if c1 == 4:
                    self.assertIn(f["fixture"], CRUISE, "%s: case 4 on a fixture with a person" % tag)
                    self.assertEqual(c2, 2, "%s: a 1D cruise row (case 4) whose 2D row is case %r" % (tag, c2))
                else:
                    self.assertEqual(c2, c1, "%s: 1D case %r, 2D case %r" % (tag, c1, c2))


if __name__ == "__main__":
    unittest.main()

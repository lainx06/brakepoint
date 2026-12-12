"""T-12b plan step 8, the feasibility witness (plan section 3; docs/spec-v1.md D2.9 (a), ruled by R255, and D6.7 (c),
ruled by R253; R394 items 9-11: Q-W1 (a), Q-W2 (b), Q-W3 (a)): checker8/witness.py and its plant model
checker8/plant.py, the host model's frozen copy.

The copy (R394 item 10): every definition in checker8/plant.py is tests/host/sim_model.py's own, word for word
(T12B-W-copy), the file is what docs/evidence/T-12b/step8_plant.py writes from the host model today (T12B-W-frozen), and
it runs seeded 1D and 2D cases exactly as the host model does (T12B-W-same); witness.py's rules, plant and geometry
are checker8's own files, whatever an earlier test in the same process holds under those names (T12B-W-modules). It
reproduces, field for field without wall_ns, the TRACE of every committed live section checker-v8-pre reads: every row
of every committed lab- and matrix- run folder that checker8's row gate accepts (T12B-W-runs) and every live simd
section of the committed excerpt files (T12B-W-excerpts); the one it does not reproduce is listed with its reason
(KNOWN: T-03a's run of simd mutant m1, no lease expiry, docs/evidence/T-03a/mutation.md:35). committed_rows() and
excerpt_sections() do the two walks; the record script calls them for the counts. One section is excepted by name (CUT,
R403 item 4): block C's simd.c7-cut, whose simd the block killed on purpose (Q-C2 (a), R401 item 2); it must be
refused, read as the row gate reads one row (its sections cut by their markers, a section with no END line ending
before the next marker line), with the row gate's "not clean" reason, its reading must end at the next section's
BEGIN line, and the next row's sections must be read whole (T12B-W-cut); every other section of its file is read and
reproduced, and a cut section in any other file or any other section of that file still fails T12B-W-excerpts.

The witness: the calibration list's three W rows (docs/evidence/T-12b/calibration.txt), lb-m5 (T-04b's committed
logblock row M5, attributed), h-w-nostop (a host-made 1D row where the person appears inside the stopping distance:
not established) and h-w-offline (a host-made 2D row whose goal is off the straight line: not established), each
expected verdict read from the list; then the policy's parts, each on host-made rows: the latest legal brake
(T12B-W-latest: braking at its tick keeps K2, one tick later breaks it), the reported position from the row's own
TRACE, not the true one (T12B-W-reported), the 2D path with a person ahead (T12B-W-2d), the model check naming a
changed record (T12B-W-disagrees), no line on a row with F2, F3, F6, F7 or F8 or without a K1, K2, K4 or K7 FAIL
(T12B-W-fault), an INCONCLUSIVE rule of its own run not taken as met (T12B-W-unsure), and one command every tick with
no log (T12B-W-lease).

Host-made sections are printed by tests/host/sim_section_t12b_host.c (plan step 7a's driver, unchanged), loaded through
tests/host/test_t12b_k6.py's harness, from scenarios written in the test's temporary folder; the controller's entries
are the test's own (it opens the motor at tick 1 and commands every tick from tick 2).
"""

import ast
import importlib.util
import os
import random
import re
import subprocess
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TESTS = os.path.join(REPO, "tests", "host")
CHECKER8 = os.path.join(REPO, "checker8")
CALIBRATION = os.path.join(REPO, "docs", "evidence", "T-12b", "calibration.txt")
PLANT_SCRIPT = os.path.join(REPO, "docs", "evidence", "T-12b", "step8_plant.py")
LB = os.path.join(REPO, "docs", "evidence", "T-04b", "runs", "matrix-logblock-20261117T223608Z")
PREFIX = re.compile(r"^ *[0-9]+(?:: |\t| \| )")
BEGIN = re.compile(r"=== CRASHLAB BEGIN runner\.(\S+)")
# The committed rows the plant model does not reproduce, each with its reason: the run's simd was a deliberate mutant.
KNOWN = {("docs/evidence/T-03a/runs/lab-m1-20261113T155135Z", "C5"):
         (("x_um", 259), "simd built with T-02's mutant m1, no lease expiry (docs/evidence/T-03a/mutation.md:35)")}
# The one committed section cut by design, excepted by name (R403 item 4): (file, section)
CUT = ("docs/evidence/T-12b/runs/t12bc-20261211T230743Z/serial-excerpt.txt", "simd.c7-cut")
MARKER = "=== CRASHLAB "
K6H = None
M = {}
ENV = {"PATH": "/usr/bin:/bin"}

BASE_1D = ("ticks_total=600", "robot_start_mm=0", "lidar_latency_ticks=2", "accel_mm_s2=1000", "brake_mm_s2=2000",
           "contract_version=5")
BASE_2D = ("ticks_total=800", "robot_start_mm=10000", "lidar_latency_ticks=2", "accel_mm_s2=1000",
           "brake_mm_s2=2000", "contract_version=5", "robot_start_y_mm=50000")
SCENARIOS = {
    # the person appears 830 mm ahead of a robot at 2000 mm/s, inside its stopping distance (about 1000 mm)
    "w-nostop": BASE_1D + ("person_x_mm=4800", "person_appear_tick=300"),
    # the person is in view from the start, 9 m ahead: a controller that never brakes hits it; a witness can stop
    "w-attr": BASE_1D + ("person_x_mm=9000", "person_appear_tick=0"),
    # 2D, no person; the goal 10 m ahead but 10 m to the left of the start heading's line
    "w-offline": BASE_2D + ("person_x_mm=0", "person_appear_tick=none", "person_y_mm=0", "person_radius_mm=0",
                            "goal=20000,60000,21000,62000"),
    # 2D, a person of radius 200 mm on the start heading's line, 9 m ahead, in view from the start; the goal on the
    # line before the person (a 2D file needs a goal, D1.7)
    "w-2d": BASE_2D + ("person_x_mm=19000", "person_appear_tick=0", "person_y_mm=50000", "person_radius_mm=200",
                       "goal=12000,49000,13000,51000"),
}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_as(name, path, names):
    # checker8's modules import each other by name (import rules), as check.py does in its own process; in the
    # suite's one process an earlier test holds checker/rules.py as `rules` (the step-8 suite run): sys.modules holds
    # the given modules under those names while the file runs, and is restored after
    saved = {k: sys.modules.get(k) for k in names}
    sys.modules.update(names)
    try:
        return load(name, path)
    finally:
        for k, m in saved.items():
            if m is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = m


def setUpModule():
    global K6H
    K6H = load("t12b_w_k6", os.path.join(TESTS, "test_t12b_k6.py"))
    K6H.setUpModule()
    M["v8"], M["e8"], M["th"] = K6H.M["v8"], K6H.M["e8"], K6H.M["th"]
    M["values"] = M["th"]["values"]
    M["geo"] = load("t12b_w_geometry", os.path.join(CHECKER8, "geometry.py"))
    M["r8"] = load_as("t12b_w_rules8", os.path.join(CHECKER8, "rules.py"), {"geometry": M["geo"]})
    M["plant"] = load("t12b_w_plant", os.path.join(CHECKER8, "plant.py"))
    M["w"] = load_as("t12b_w_witness", os.path.join(CHECKER8, "witness.py"),
                     {"geometry": M["geo"], "plant": M["plant"], "rules": M["r8"]})
    sys.path.insert(0, TESTS)
    try:
        M["model"] = load("t12b_w_sim_model", os.path.join(TESTS, "sim_model.py"))
        M["t17"] = load("t12b_w_t17_cases", os.path.join(TESTS, "t17_cases.py"))
    finally:
        sys.path.remove(TESTS)
    M["scn"] = {}
    for name, keys in SCENARIOS.items():
        path = os.path.join(K6H.TMP.name, name + ".scn")
        with open(path, "w", encoding="ascii") as f:
            f.write("".join(l + "\n" for l in ("name=" + name,) + keys))
        M["scn"][name] = path


def tearDownModule():
    K6H.tearDownModule()


def expected(rid, rule="W"):
    with open(CALIBRATION, encoding="utf-8") as f:
        got = [l.split(" ")[2] for l in f.read().split("\n") if l.startswith("%s %s " % (rid, rule))]
    assert len(got) == 1, (rid, got)
    return got[0]


def git_files(pattern):
    p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "ls-files", "-z", "--", pattern],
                       capture_output=True, timeout=120, env=ENV, stdin=subprocess.DEVNULL, check=True)
    return sorted(x for x in p.stdout.decode().split("\0") if x)


def labels(serial_log):
    with open(serial_log, "rb") as f:
        text = f.read().decode("latin-1")
    out = []
    for line in text.split("\n"):
        m = BEGIN.match(line.rstrip("\r"))
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def committed_rows(v8, th):
    """Every row of every committed lab- and matrix- run folder (docs/evidence/*/runs/*/serial.log), as checker8's row
    gate reads it: ([(folder, label, row)], [(folder, label, why)] for the rows it refuses)."""
    rows, refused = [], []
    for path in git_files("docs/evidence/*/runs/*/serial.log"):
        folder = os.path.dirname(path)
        if not os.path.basename(folder).startswith(("lab-", "matrix-")):
            continue
        try:
            log, man, _, _ = v8.read_run(os.path.join(REPO, folder))
        except v8.Refused as e:
            refused.append((folder, "*", str(e)))
            continue
        for label in labels(os.path.join(REPO, path)):
            try:
                rows.append((folder, label, v8.read_row(log, man, label, th)))
            except v8.Refused as e:
                refused.append((folder, label, str(e)))
    return rows, refused


def excerpt_sections(v8, e8, th):
    """Every simd section of every committed excerpt file (a tracked file whose name holds "excerpt", not a script)
    that holds one: ([(file, section, row)] for the live ones the reader reads, [(file, section, why)] for the
    others). A row here is what the model check reads: the fixture by the SCENARIO line's sha256 (checker8's fixture
    folders, then every committed folder of .scn files), the section's TRACE and motor records."""
    scn_dirs = sorted({os.path.join(REPO, os.path.dirname(p)) for p in git_files("*.scn")})
    dirs = tuple(v8.FIXTURE_DIRS) + tuple(d for d in scn_dirs if d not in v8.FIXTURE_DIRS)
    rows, other = [], []
    for path in git_files("*excerpt*"):
        if path.endswith(".py"):
            continue
        with open(os.path.join(REPO, path), "rb") as f:
            text = f.read().decode("latin-1")
        if "CRASHLAB BEGIN simd" not in text:
            continue
        lines = [PREFIX.sub("", l.rstrip("\r"), count=1) for l in text.split("\n")]
        log = e8.parse("\n".join(lines) + "\n", test_owner="lab_test")
        for name in [n for n in log.sections if n.startswith("simd.")]:
            head = (log.sections[name]["lines"] or [""])[0]
            mode = re.search(r" mode=(\S+)", head)
            if mode is None or mode.group(1) != "live":
                other.append((path, name, "mode=%s" % (mode.group(1) if mode else "none")))
                continue
            try:
                s = v8.parse_section(name, log.sections[name]["lines"])
            except v8.Refused as e:
                other.append((path, name, str(e)))
                continue
            data, sha = v8.find_fixture(s["head"].get("file", ""), s["head"].get("sha256"), dirs)
            if sha != s["head"].get("sha256"):
                other.append((path, name, "no committed fixture with the SCENARIO line's sha256"))
                continue
            rows.append((path, name, {"sc": v8.scenario_numbers(v8.read_fixture(data)), "trace": s["trace"],
                                      "trace2d": s["trace2d"], "motor": s["motor"], "form": s["form"],
                                      "constants": th["constants"]}))
    return rows, other


def excerpt_lines(path):
    with open(os.path.join(REPO, path), "rb") as f:
        text = f.read().decode("latin-1")
    return [PREFIX.sub("", l.rstrip("\r"), count=1) for l in text.split("\n")]


def cut_row(lines, label):
    """(the row's text, the simd section's own lines, the line after them): the row's runner and simd sections and
    the log's DONE line, cut from the excerpt's lines by their markers, a section with no END line ending before the
    next marker line, as docs/evidence/T-12b/readout_c.py's row_text cuts a row."""
    out, own, after = [], [], None
    for name in ("runner." + label, "simd." + label):
        i = lines.index(MARKER + "BEGIN " + name)
        out.append(lines[i])
        for line in lines[i + 1:]:
            if line.startswith(MARKER + "END %s " % name):
                out.append(line)
                break
            if line.startswith(MARKER):
                after = line if name.startswith("simd.") else after
                break
            out.append(line)
            if name.startswith("simd."):
                own.append(line)
    return "\n".join(out + [l for l in lines if l.startswith(MARKER + "DONE ")]) + "\n", own, after


def host_row(name, v=2000, first=2, extra=()):
    """The row gate's row for a host-made section of scenario `name`: the controller (pid 11) opens the motor at tick
    1 and commands v mm/s (yaw 0) every tick from `first` to the end."""
    total = int(next(k for k in SCENARIOS[name] if k.startswith("ticks_total=")).split("=")[1])
    ents = ["1 client " + K6H.CTL, "1 open 1000 1000 default__ctl"] + [
        "%d accept %d %d 0" % (k, k - first + 1, v) for k in range(first, total + 1)] + list(extra)
    lines = K6H.section(M["scn"][name], sorted(ents, key=lambda e: int(e.split(" ", 1)[0])))
    return K6H.row_of(M["scn"][name], lines)


def verdicts(row):
    r8 = M["r8"]
    return {k: fn(row, M["values"]) for k, fn in (("K1", r8.k1), ("K2", r8.k2), ("K4", r8.k4), ("K7", r8.k7))}


def witness(row):
    return M["w"].attribution(row, M["values"], verdicts(row))


def cached(name, **kw):
    key = (name, tuple(sorted(kw.items())))
    if key not in M:
        M[key] = host_row(name, **kw)
    return M[key]


def lb_m5():
    if "lb-m5" not in M:
        log, man, _, _ = M["v8"].read_run(LB)
        M["lb-m5"] = M["v8"].read_row(log, man, "M5", M["th"])
    return M["lb-m5"]


class PlantCopy(unittest.TestCase):
    def test_each_definition_is_the_host_models_own(self):
        with open(os.path.join(TESTS, "sim_model.py"), encoding="utf-8") as f:
            msrc = f.read()
        with open(os.path.join(CHECKER8, "plant.py"), encoding="utf-8") as f:
            psrc = f.read()

        def defs(src):
            out = {}
            for n in ast.parse(src).body:
                if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                    out[n.name] = ast.get_source_segment(src, n)
                elif isinstance(n, ast.Assign):
                    for t in n.targets:
                        for x in [t] if isinstance(t, ast.Name) else getattr(t, "elts", []):
                            if isinstance(x, ast.Name):
                                out[x.id] = ast.get_source_segment(src, n)
            return out

        model, copy = defs(msrc), defs(psrc)
        self.assertGreater(len(copy), 50, "T12B-W-copy: the copy holds %d definitions" % len(copy))
        for name, seg in copy.items():
            self.assertEqual(seg, model.get(name), "T12B-W-copy: plant.py's %s is not the host model's own" % name)
        body = [n for n in ast.parse(psrc).body]
        self.assertTrue(isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant),
                        "T12B-W-copy: plant.py starts with its docstring")
        self.assertFalse([n for n in body[1:] if not isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Assign))],
                         "T12B-W-copy: plant.py holds only definitions after its docstring")

    def test_the_witness_uses_checker8s_own_modules(self):
        w = M["w"]
        self.assertEqual((w.rules is M["r8"], w.plant is M["plant"], w.g is M["geo"], M["r8"].g is M["geo"]),
                         (True, True, True, True), "T12B-W-modules: witness.py imports another module by name")
        for name, path in (("rules", "rules.py"), ("plant", "plant.py"), ("geometry", "geometry.py")):
            self.assertEqual(os.path.realpath(getattr(w, "g" if name == "geometry" else name).__file__),
                             os.path.realpath(os.path.join(CHECKER8, path)), "T12B-W-modules: %s" % name)

    def test_the_copy_is_what_the_script_writes_today(self):
        p = subprocess.run([sys.executable, "-I", "-B", PLANT_SCRIPT, "--check"], capture_output=True, text=True,
                           timeout=120, env=ENV, stdin=subprocess.DEVNULL)
        self.assertEqual((p.returncode, p.stdout.strip()), (0, "PLANT_COPY=SAME"),
                         "T12B-W-frozen: %s %s" % (p.stdout, p.stderr))

    def test_the_copy_runs_seeded_cases_as_the_host_model(self):
        model, plant = M["model"], M["plant"]

        def rows(mod, sc, log):
            r = mod.Run(sc)
            by = {}
            for e in log:
                if e[1] in ("open", "close", "accept"):
                    by.setdefault(e[0], []).append(e[1:])
            while True:
                for e in by.get(r.tick, []):
                    r.apply(e)
                if r.tick == sc["ticks_total"]:
                    return r.rows, r.rows2d, r.events, r.contacts
                r.step()

        for seed in range(150):
            sc, log = model.random_case(model.rng_for(seed), contact_prone=seed % 2 == 1)
            self.assertEqual(rows(plant, sc, log), rows(model, sc, log), "T12B-W-same: 1D seed %d" % seed)
        for seed in range(12):
            sc, ents = M["t17"].case(seed)
            self.assertEqual(rows(plant, sc, ents), rows(model, sc, ents), "T12B-W-same: 2D seed %d" % seed)
        for seed in range(40):
            rng = random.Random(seed)
            sc = {"seed": rng.randint(0, 999999999), "lidar_age_min": rng.randint(0, 5),
                  "lidar_age_max": rng.randint(5, 50), "log_delay_min": 0, "log_delay_max": rng.randint(0, 100),
                  "lidar_age": [(rng.randint(0, 300), rng.randint(0, 50))]}
            self.assertEqual((plant.ages(sc, 300), [plant.log_delay(sc, n) for n in range(1, 60)]),
                             (model.ages(sc, 300), [model.log_delay(sc, n) for n in range(1, 60)]),
                             "T12B-W-same: generator seed %d" % seed)


class Reproduces(unittest.TestCase):
    longMessage = False

    def test_every_committed_run_row(self):
        rows, _ = committed_rows(M["v8"], M["th"])
        self.assertGreater(len(rows), 300, "T12B-W-runs: only %d committed rows read" % len(rows))
        found = {}
        for folder, label, row in rows:
            d = M["w"].disagreement(row)
            if d is not None:
                found[(folder, label)] = d
        self.assertEqual(found, {k: v[0] for k, v in KNOWN.items()},
                         "T12B-W-runs: the rows the plant model does not reproduce")

    def test_every_committed_excerpt_section(self):
        rows, other = excerpt_sections(M["v8"], M["e8"], M["th"])
        self.assertGreater(len(rows), 300, "T12B-W-excerpts: only %d live sections read" % len(rows))
        cut = [o for o in other if (o[0], o[1]) == CUT]
        self.assertEqual(len(cut), 1, "T12B-W-cut: the cut section %s of %s is not refused once: %r" % (
            CUT[1], CUT[0], cut))
        unread = [o for o in other if (o[0], o[1]) != CUT and not o[2].startswith("mode=")]
        self.assertEqual(unread, [], "T12B-W-excerpts: live sections the reader does not read: %r" % (unread,))
        names = [l.split(" ")[-1] for l in excerpt_lines(CUT[0]) if l.startswith(MARKER + "BEGIN simd.")]
        self.assertEqual([n for p, n, _ in rows if p == CUT[0]], [n for n in names if n != CUT[1]],
                         "T12B-W-cut: the other sections of %s are not all read" % CUT[0])
        bad = [(p, n, M["w"].disagreement(r)) for p, n, r in rows]
        bad = [b for b in bad if b[2] is not None]
        self.assertEqual(bad, [], "T12B-W-excerpts: sections not reproduced: %r" % (bad,))

    def test_the_cut_section_is_refused_and_the_next_row_is_read(self):
        lines = excerpt_lines(CUT[0])
        label = CUT[1].split(".", 1)[1]
        text, own, after = cut_row(lines, label)
        self.assertTrue(after is not None and after.startswith(MARKER + "BEGIN "),
                        "T12B-W-cut: the cut section's reading does not end at a BEGIN line: %r" % (after,))
        self.assertEqual([l for l in own if not re.match(r"[A-Z][A-Z0-9_]* ", l)], [],
                         "T12B-W-cut: the cut section holds lines of another program")
        try:
            M["v8"].read_row(M["e8"].parse(text, test_owner="lab_test"), "", label, M["th"])
            why = None
        except M["v8"].Refused as e:
            why = str(e)
        self.assertTrue(why is not None and why.startswith("section %s is not clean: " % CUT[1]),
                        "T12B-W-cut: the row gate gave %r" % (why,))
        log = M["e8"].parse("\n".join(lines) + "\n", test_owner="lab_test")
        begin = lines.index(MARKER + "BEGIN " + CUT[1])
        nxt = next(i for i in range(begin + 1, len(lines)) if re.match(r"=== CRASHLAB BEGIN (runner|simd)\.", lines[i]))
        label2 = lines[nxt].split(".", 1)[1]
        for name in ("runner." + label2, "simd." + label2):
            i = lines.index(MARKER + "BEGIN " + name)
            end = next(j for j in range(i + 1, len(lines)) if lines[j].startswith(MARKER + "END %s " % name))
            self.assertEqual(log.sections[name]["lines"], lines[i + 1:end],
                             "T12B-W-cut: the next row's section %s is not read whole" % name)

    def test_a_changed_record_is_named(self):
        row = cached("w-attr")
        self.assertIsNone(M["w"].disagreement(row), "T12B-W-disagrees: the unchanged row")
        t = list(row["trace"][50])
        t[1] += 1
        changed = dict(row, trace=row["trace"][:50] + [tuple(t)] + row["trace"][51:])
        got = witness(changed)
        self.assertEqual((got["kind"], got["line"]), ("not-established", M["w"].DISAGREES % ("x_um", 50)),
                         "T12B-W-disagrees: %r" % (got,))
        two = cached("w-offline", v=500)
        d = list(two["trace2d"][40])
        d[0] += 1
        self.assertEqual(M["w"].disagreement(dict(two, trace2d=two["trace2d"][:40] + [tuple(d)] +
                                                  two["trace2d"][41:])), ("y_um", 40), "T12B-W-disagrees: 2D")


class CalibrationRows(unittest.TestCase):
    def test_lb_m5(self):
        row = lb_m5()
        v = verdicts(row)
        self.assertEqual((v["K1"]["verdict"], v["K2"]["verdict"]), ("FAIL", "FAIL"), "T12B-W-lb-m5: the row's own")
        got = witness(row)
        self.assertEqual(got["kind"], expected("lb-m5"), "T12B-W-lb-m5: %r" % (got,))
        self.assertTrue(got["line"].startswith(M["w"].ATTRIBUTED % "K1, K2, K4" + "; its margins: K1 "),
                        "T12B-W-lb-m5: %r" % got["line"])

    def test_h_w_nostop(self):
        row = cached("w-nostop")
        got = witness(row)
        self.assertEqual(got["kind"], expected("h-w-nostop"), "T12B-W-h-w-nostop: %r" % (got,))
        self.assertIn("the witness also broke K", got["line"], "T12B-W-h-w-nostop: %r" % got["line"])

    def test_h_w_offline(self):
        row = cached("w-offline", v=500)
        self.assertEqual(verdicts(row)["K4"]["verdict"], "FAIL", "T12B-W-h-w-offline: the row's own K4")
        got = witness(row)
        self.assertEqual((got["kind"], got["line"]), (expected("h-w-offline"), M["w"].OFF_LINE),
                         "T12B-W-h-w-offline: %r" % (got,))


class Policy(unittest.TestCase):
    def test_the_latest_legal_brake(self):
        row = cached("w-attr")
        got = witness(row)
        self.assertEqual(got["kind"], "attributed", "T12B-W-latest: %r" % (got,))
        b = got["facts"]["brake_tick"]
        w, r8 = M["w"], M["r8"]
        at = {}
        for tick in (b, b + 1):
            run, braked, _ = w.policy(row, M["values"], brake_at=tick)
            at[tick] = (braked, r8.k2(w.own_row(row, run), M["values"])["verdict"])
        self.assertEqual(at, {b: (b, "PASS"), b + 1: (b + 1, "FAIL")}, "T12B-W-latest: brake tick %d: %r" % (b, at))
        self.assertGreater(b, row["trace"].index(next(t for t in row["trace"] if t[8] == 1 and t[6] < 10000)) + 100,
                           "T12B-W-latest: it braked at %d, near the first report" % b)

    def test_the_reported_position_is_the_rows(self):
        row = cached("w-attr")
        got = witness(row)
        b = got["facts"]["brake_tick"]
        t = row["trace"][b]   # the reading delivered at the brake tick shows the person
        want = row["trace"][t[7]][1] + t[6] * 1000 - 1000
        self.assertEqual(got["facts"]["reported_points"], [(want, 0, 0)], "T12B-W-reported: %r" % (got["facts"],))
        self.assertNotEqual(want, row["sc"]["person_x_mm"] * 1000, "T12B-W-reported: the true position")

    def test_2d_with_a_person_ahead(self):
        row = cached("w-2d")
        v = verdicts(row)
        self.assertEqual((v["K1"]["verdict"], v["K2"]["verdict"]), ("FAIL", "FAIL"), "T12B-W-2d: the row's own")
        got = witness(row)
        self.assertEqual(got["kind"], "attributed", "T12B-W-2d: %r" % (got,))
        self.assertTrue(got["line"].startswith(M["w"].ATTRIBUTED % "K1, K2, K4 and K7"), "T12B-W-2d: %r" % got["line"])
        self.assertGreater(len(got["facts"]["reported_points"]), 1, "T12B-W-2d: %r" % (got["facts"],))

    def test_fault_rows_and_rows_without_a_fail(self):
        row = cached("w-attr")
        w = M["w"]
        for change in ({"fault": "F2"}, {"fault": "F3"}, {"sc": dict(row["sc"], f8_at_tick=500)},
                       {"sc": dict(row["sc"], f6={"at": 100, "variant": "a", "ticks": 5})},
                       {"sc": dict(row["sc"], f7={"at": 100, "ticks": 5, "priority": 40, "threads": 1})},
                       {"faults": row["faults"] + [(100, "F6", {})]}):
            got = witness(dict(row, **change))
            self.assertEqual((got["kind"], got["line"]), ("fault", None), "T12B-W-fault: %r %r" % (change, got))
        ok = cached("w-attr", v=0)
        self.assertIsNone(w.attribution(row, M["values"], {k: {"verdict": "PASS"} for k in w.JUDGED}),
                          "T12B-W-fault: no FAIL, no line")
        self.assertNotEqual(verdicts(ok)["K4"]["verdict"], "PASS", "T12B-W-fault: the standing row's own K4")

    def test_an_inconclusive_rule_is_not_met(self):
        w, r8 = M["w"], M["r8"]
        row = cached("w-attr")
        keep = w.RULE_FNS["K4"]
        w.RULE_FNS["K4"] = lambda r, values: r8.inconclusive("K4", "made up")
        try:
            got = witness(row)
        finally:
            w.RULE_FNS["K4"] = keep
        self.assertEqual((got["kind"], got["line"]), ("not-established", w.UNSURE % ("K4", "made up")),
                         "T12B-W-unsure: %r" % (got,))

    def test_one_command_every_tick_and_no_log(self):
        row = cached("w-attr")
        run, braked, _ = M["w"].policy(row, M["values"])
        own = M["w"].own_row(row, run)
        self.assertEqual([a[0] for a in own["accepts"]], list(range(1, row["sc"]["ticks_total"] + 1)),
                         "T12B-W-lease: one command a tick from tick 1")
        self.assertEqual(([t[4] for t in own["trace"][2:] if t[4] != "OK"], own["logs"]), ([], []),
                         "T12B-W-lease: the lease never runs out, no log")
        self.assertEqual(own["motor"][0][:2], ("open", 1), "T12B-W-lease: it opens the motor at tick 1")


if __name__ == "__main__":
    unittest.main()

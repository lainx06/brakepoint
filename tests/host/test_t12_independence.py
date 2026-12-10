"""T-12 step 6 (R53, R385 item 1; plan section 7, the "checker/ file set and imports" row): checker-v8-pre's checker
(checker8/) shares no code with the simulator or the controllers. A copy of tests/host/test_checker_independence.py
(checker-v7's, unchanged beside this file) for checker8/, with checker8's files, imports and run gate, and one more
class: checker-v8-pre's matrix against checker-v7's on the same made-up lab run.

Every checker8/*.py is parsed (never run) and must:
  - import only the standard-library modules listed here, checker8's own modules, and (evidence_in.py only)
    host/evidence8.py, which carries host/evidence.py's marker parser (R58 Q9). The list is an allow-list;
  - never name the simulator's or the controllers' code (as checker-v7's test lists it); name tests/host only as
    tests/host/fixtures-t12, the T-12 host fixtures checker-v8-pre reads (plan section 7: the fixture folders read);
    never name checker-v7's run gate (a6_check), and name its own (a6_forms8) in a string only in evidence_in.py's
    RUN_GATE, the one place that starts it as a separate program (docstrings and comments may name it);
  - start a process only in evidence_in.py, with one subprocess.run call;
  - put only its own folder and host/ on sys.path, and load no code by name (no importlib, __import__, eval, exec);
  - rules.py, report.py, geometry.py, gates.py, doubts.py, compliance.py, plant.py and witness.py open no file
    (gates.py, T-12b plan step 5, doubts.py, plan step 6, compliance.py, plan step 7, and plant.py, plan step 8,
    import nothing; witness.py, plan step 8, imports geometry, plant and rules only).
The same checks are then shown failing, each with its own message, on copies with one change.

Class FilesRead (R63): checker8/check.py is also run for real, in a child Python with an audit hook installed before
its first import, on a made-up lab run printed by the real core (tests/host/checker_lab.py). Every file it opens must
be a declared input: the run folder's files, the fixture folders, checker8/thresholds.json, checker8's own modules,
host/evidence8.py and host/evidence.py (with their __pycache__ files), and the standard library's files; it may write
only the --out folder, and start exactly one process, its run gate (host/a6_forms8.py). The same run's verdicts are
compared with checker-v7's (checker/check.py matrix) cell by cell: K1-K5 equal, K7 "does not apply" on every 1D row;
every line checker-v8-pre prints carries its working name; it has no `baseline` command.

Class Refused (R389 item 1, T-12 stop 7): rows whose evidence is refused (by the run gate, and by the row gate) give
checker-v7's cells, K7 INCONCLUSIVE with applies None, and no facts, chain or margin on any rule.
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CHECKER = os.path.join(REPO, "checker8")
FILES = ("check.py", "compliance.py", "doubts.py", "evidence_in.py", "gates.py", "geometry.py", "plant.py",
         "report.py", "rules.py", "witness.py")
STDLIB = {"check.py": {"argparse", "os", "re", "sys"},
          "evidence_in.py": {"hashlib", "json", "os", "re", "subprocess", "sys"},
          "compliance.py": set(),
          "doubts.py": set(),
          "gates.py": set(),
          "geometry.py": {"math"},
          "plant.py": set(),
          "witness.py": set(),
          "report.py": {"json"},
          "rules.py": set()}
OWN = {"check.py": {"compliance", "doubts", "evidence_in", "gates", "report", "rules", "witness"},   # T-12b step 9
       "compliance.py": set(), "doubts.py": set(),
       "evidence_in.py": {"evidence8"},
       "gates.py": set(),
       "geometry.py": set(),
       "plant.py": set(), "witness.py": {"geometry", "plant", "rules"},
       "report.py": set(), "rules.py": {"geometry"}}
FORBIDDEN_NAMES = ("sim_core", "sim_model", "sim_scenario", "sim_trace_read", "sim_replay", "sim_host", "lab_judge",
                   "ctrl_core", "ctrl_model", "target/include", "tests/host", "tests\", \"host",
                   "ctrl_rule", "plain_unit")
FIXTURES_T12 = "tests/host/fixtures-t12"   # the one way checker8 may name tests/host (plan section 7)
PATH_INSERTS = {"check.py": ["sys.path.insert(0, HERE)"],
                "evidence_in.py": ["sys.path.insert(0, os.path.join(REPO, 'host'))"]}
LOADERS = ("importlib", "__import__", "eval", "exec", "compile", "runpy", "imp")
PROCESS_ATTRS = ("system", "popen", "execv", "execve", "execvp", "execl", "spawnv", "spawnl", "fork", "posix_spawn",
                 "startfile")
NO_FILES = ("rules.py", "report.py", "geometry.py", "gates.py", "doubts.py", "compliance.py", "plant.py", "witness.py")
PREFIX = "checker-v8-pre (working name; not a tag, not frozen):"


def gate_strings(tree):
    """The string constants naming a6_forms8 that are not docstrings."""
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and \
                isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
            docs.add(id(node.body[0].value))
    return sum(1 for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)
               and "a6_forms8" in node.value and id(node) not in docs)


def problems(folder):
    """Every way checker8's files in `folder` break R53; [] when they hold."""
    p = []
    names = sorted(n for n in os.listdir(folder) if n.endswith(".py"))
    if names != sorted(FILES):
        p.append("checker8/ holds %s, expected exactly %s" % (" ".join(names), " ".join(sorted(FILES))))
    for name in names:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            src = f.read()
        tree = ast.parse(src)
        allowed = STDLIB.get(name, set()) | OWN.get(name, set())
        imported = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                imported.append(node.module or "." * node.level)
        for module in sorted(set(imported)):
            if module not in allowed:
                p.append("%s imports %s, which is not on its allow-list" % (name, module))
        named = src.replace(FIXTURES_T12, "")
        for bad in FORBIDDEN_NAMES:
            if bad in named:
                p.append("%s names %s" % (name, bad))
        if "a6_check" in src:
            p.append("%s names a6_check %d time(s)" % (name, len(re.findall(r"a6_check", src))))
        gate = gate_strings(tree)
        if gate != (1 if name == "evidence_in.py" else 0):
            p.append("%s names a6_forms8 in %d string(s)" % (name, gate))
        runs, inserts = 0, []
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id in LOADERS:
                p.append("%s uses %s" % (name, node.id))
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                owner, attr = node.value.id, node.attr
                if owner == "subprocess" and attr == "run":
                    runs += 1
                elif owner == "subprocess" and attr not in ("SubprocessError",):
                    p.append("%s uses subprocess.%s" % (name, attr))
                if owner == "os" and attr in PROCESS_ATTRS:
                    p.append("%s uses os.%s" % (name, attr))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and \
                    ast.unparse(node.func).startswith("sys.path."):
                inserts.append(ast.unparse(node))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open" and \
                    name in NO_FILES:
                p.append("%s opens a file" % name)
        if runs != (1 if name == "evidence_in.py" else 0):
            p.append("%s has %d subprocess.run call(s)" % (name, runs))
        if inserts != PATH_INSERTS.get(name, []):
            p.append("%s changes sys.path with %s" % (name, inserts))
    return p


class Independence(unittest.TestCase):
    longMessage = False

    def test_the_checker_holds(self):
        self.assertEqual(problems(CHECKER), [], "T12-I-holds")

    def edited(self, name, old, new, count=1):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for f in FILES:
            shutil.copy(os.path.join(CHECKER, f), folder)
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(src.count(old), count, "T12-I-anchor: %r" % old)
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(src.replace(old, new, 1))
        return problems(folder)

    def test_importing_the_simulators_model(self):
        got = self.edited("rules.py", "\nPASS, FAIL, INCONCLUSIVE = ",
                          "\nimport os\nimport sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath("
                          "__file__)), '..', 'tests', 'host'))\nimport sim_model\n\nPASS, FAIL, INCONCLUSIVE = ")
        for want in ("rules.py imports sim_model, which is not on its allow-list", "rules.py names sim_model",
                     "rules.py imports os, which is not on its allow-list"):
            self.assertIn(want, got, "T12-I-km12: %r not in %r" % (want, got))
        self.assertTrue(any(x.startswith("rules.py changes sys.path with ") for x in got), "T12-I-km12: %r" % got)

    def test_each_other_breach(self):
        # each `new` text is a breach written into a copy of a checker8 file, which is parsed and never run
        cases = [
            ("report.py", "import json\n", "import json\nimport socket\n",
             "report.py imports socket, which is not on its allow-list"),
            ("geometry.py", "import math\n", "import math\nfrom urllib import request\n",
             "geometry.py imports urllib, which is not on its allow-list"),
            ("check.py", "import evidence_in  # noqa: E402\n", "import evidence_in  # noqa: E402\nimport evidence\n",
             "check.py imports evidence, which is not on its allow-list"),
            ("rules.py", "\nPASS, FAIL, INCONCLUSIVE = ", "\n# see sim_core.h\nPASS, FAIL, INCONCLUSIVE = ",
             "rules.py names sim_core"),
            ("evidence_in.py", 'os.path.join(REPO, "host", "a6_forms8.py")',
             'os.path.join(REPO, "target", "include", "lab_judge.h")', "evidence_in.py names lab_judge"),
            ("evidence_in.py", 'os.path.join(REPO, "host", "a6_forms8.py")',
             'os.path.join(REPO, "host", "a6_check.py")', "evidence_in.py names a6_forms8 in 0 string(s)"),
            ("report.py", "import json\n", "import json\n# like a6_check's rule 11\n",
             "report.py names a6_check 1 time(s)"),
            ("evidence_in.py", "RUN_GATE = ", "OTHER = 'a6_forms8'\nRUN_GATE = ",
             "evidence_in.py names a6_forms8 in 2 string(s)"),
            ("evidence_in.py", '    "tests/host/fixtures-t12"))', '    "tests/host/fixtures-t12", "tests/host"))',
             "evidence_in.py names tests/host"),
            ("check.py", "    matrix_obj, matrix_md = report.matrix(run)\n",
             "    import subprocess\n    subprocess.run(['true'])\n    matrix_obj, matrix_md = report.matrix(run)\n",
             "check.py has 1 subprocess.run call(s)"),
            ("evidence_in.py", "        p = subprocess.run(",
             "        subprocess.Popen(['true'])\n        p = subprocess.run(", "evidence_in.py uses subprocess.Popen"),
            ("check.py", "    matrix_obj, matrix_md = report.matrix(run)\n",
             "    os.system('true')\n    matrix_obj, matrix_md = report.matrix(run)\n", "check.py uses os.system"),
            ("rules.py", "\nPASS, FAIL, INCONCLUSIVE = ",
             "\nmodel = __import__('sim' + '_model')\nPASS, FAIL, INCONCLUSIVE = ", "rules.py uses __import__"),
            ("report.py", "import json\n", "import json\nloader = importlib\n", "report.py uses importlib"),
            ("check.py", "sys.path.insert(0, HERE)\n", "sys.path.insert(0, HERE)\nsys.path.append(os.getcwd())\n",
             "check.py changes sys.path with ['sys.path.insert(0, HERE)', 'sys.path.append(os.getcwd())']"),
            ("rules.py", "\nPASS, FAIL, INCONCLUSIVE = ",
             "\nHINT = open('/dev/null').read()\nPASS, FAIL, INCONCLUSIVE = ", "rules.py opens a file"),
            ("geometry.py", "import math\n", "import math\nHINT = open('/dev/null').read()\n",
             "geometry.py opens a file"),
        ]
        for name, old, new, want in cases:
            with self.subTest(want=want):
                got = self.edited(name, old, new)
                self.assertIn(want, got, "T12-I-breach: %r not in %r" % (want, got))

    def test_an_extra_file_in_the_checker(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for f in FILES:
            shutil.copy(os.path.join(CHECKER, f), folder)
        with open(os.path.join(folder, "helper.py"), "w") as f:
            f.write("import socket\n")
        got = problems(folder)
        # the file list spelled here holds gates.py since T-12b plan step 5, doubts.py since step 6, compliance.py
        # since step 7 and plant.py and witness.py since step 8 (FILES above)
        for want in ("checker8/ holds check.py compliance.py doubts.py evidence_in.py gates.py geometry.py helper.py "
                     "plant.py report.py rules.py witness.py, expected exactly check.py compliance.py doubts.py "
                     "evidence_in.py gates.py geometry.py plant.py report.py rules.py witness.py",
                     "helper.py imports socket, which is not on its allow-list"):
            self.assertIn(want, got, "T12-I-extra: %r not in %r" % (want, got))

    def test_the_checker_runs_isolated_without_the_tests_on_its_path(self):
        code = ("import runpy, sys\nsys.argv = ['check.py', '--help']\n"
                "try:\n    runpy.run_path(%r, run_name='__main__')\nexcept SystemExit:\n    pass\n"
                "import os\nbad = [p for p in sys.path if os.path.isfile(os.path.join(p, 'sim_model.py'))]\n"
                "print('SIM_MODEL_ON_PATH' if bad else 'clean')\n" % os.path.join(CHECKER, "check.py"))
        p = subprocess.run([sys.executable, "-I", "-B", "-c", code], capture_output=True, text=True, timeout=60,
                           cwd=os.path.join(REPO, "tests", "host"))
        self.assertEqual(p.stdout.strip().split("\n")[-1], "clean", "T12-I-isolated: %s" % (p.stdout + p.stderr))


# The child that runs the checker: the hook goes in before runpy and before any of the checker's imports. Process
# events keep only the program and its arguments (never the environment). Its own stdout is the checker's.
AUDITED = r'''import os, sys
log, program = sys.argv[1], sys.argv[2]
events, done = [], []
PROCESS = ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork", "os.forkpty",
           "pty.spawn")
def hook(event, args):
    if done:
        return
    if event == "open":
        path = args[0]
        events.append(["open", os.fsdecode(path) if isinstance(path, (str, bytes, os.PathLike)) else repr(path),
                       None if args[1] is None else str(args[1])])
    elif event == "subprocess.Popen":
        argv = args[1]
        events.append([event, [os.fsdecode(a) for a in argv] if isinstance(argv, (list, tuple)) else repr(argv)])
    elif event in PROCESS:
        events.append([event, repr(args[0])[:200]])
sys.addaudithook(hook)
import runpy
sys.argv = [program] + sys.argv[3:]
code = 0
try:
    runpy.run_path(program, run_name="__main__")
except SystemExit as e:
    code = e.code
done.append(1)
import json
with open(log, "w") as f:
    json.dump({"events": events, "exit": code}, f)
'''
MODULES = FILES
FIXTURE_FOLDERS = ("target/tests/fixtures", "target/tests/fixtures2d", "target/tests/fixtures-t11",
                   "target/tests/fixtures-t11b", FIXTURES_T12)
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"


def declared(writes=()):
    """(files, folders) checker8 may read, and the folders it may write; all real paths."""
    real = os.path.realpath
    # T-12b plan step 9: check.py reads checker8's two frozen lists (the doubts' policies, K6's controller versions)
    files = [os.path.join(CHECKER, n) for n in MODULES] + [
        os.path.join(CHECKER, "thresholds.json"), os.path.join(CHECKER, "policies.json"),
        os.path.join(CHECKER, "controllers.json"), os.path.join(REPO, "host", "evidence8.py"),
        os.path.join(REPO, "host", "evidence.py")]
    folders = [os.path.join(REPO, *f.split("/")) for f in FIXTURE_FOLDERS] + [os.path.join(CHECKER, "__pycache__")] + \
        [sysconfig.get_path(k) for k in ("stdlib", "platstdlib")]
    prefixes = [os.path.join(REPO, "host", "__pycache__", "evidence."),
                os.path.join(REPO, "host", "__pycache__", "evidence8.")]
    return ({real(f) for f in files}, [real(d) + os.sep for d in folders] + [real(os.path.dirname(p)) + os.sep +
            os.path.basename(p) for p in prefixes], [real(d) + os.sep for d in writes])


def breaches(events, run_dir, allowed, gate_call):
    """Every event that is not a declared read, a declared write or the one run gate call; [] when they hold."""
    files, read_prefixes, write_prefixes = allowed
    run_prefix = os.path.realpath(run_dir) + os.sep
    found, calls = [], 0
    for event in events:
        if event[0] == "open":
            path, mode = event[1], event[2]
            if path.isdigit():   # a file descriptor (the run gate's output pipes): it names no file
                continue
            p = os.path.realpath(path) if os.path.isabs(path) else None
            writing = mode is None or any(c in mode for c in "wax+")
            if p is None:
                found.append("opened %r (not an absolute path)" % path)
            elif writing:
                if not any(p.startswith(w) for w in write_prefixes):
                    found.append("opened %s for writing (%s)" % (p, mode))
            elif not (p in files or p.startswith(run_prefix) or any(p.startswith(r) for r in read_prefixes)):
                found.append("opened %s" % p)
        elif event[0] == "subprocess.Popen" and event[1] == gate_call and calls == 0:
            calls += 1
        else:
            found.append("started a process: %s %s" % (event[0], event[1]))
    if calls != 1:
        found.append("the run gate was started %d times (once expected)" % calls)
    return found


def gate_call(run_dir):
    """The one run gate call; with --ancestry from T-12b plan step 9 (the doubts' answer, R394 item 8)."""
    return [sys.executable, "-I", os.path.join(REPO, "host", "a6_forms8.py"), os.path.dirname(os.path.abspath(run_dir)),
            "--only", os.path.basename(run_dir), "--ancestry"]


def own_cells(out, m8):
    """{(row, rule): (cell, withheld_by)}: matrix.json's cells, each cell D2.1's step 3 or 4 withheld (T-12b plan
    step 9) given as the rule's own verdict, which the row report's gate record keeps; withheld_by None for the
    others."""
    cells = {}
    for r in m8["rows"]:
        with open(os.path.join(out, "%s.json" % r["row"]), encoding="utf-8") as f:
            res = {x["rule"]: x for x in json.load(f)["rules"]}
        for rule, cell in r["rules"].items():
            g = res[rule].get("gate") or {}
            if g.get("withheld_by") in ("doubts", "timing") and g.get("verdict") in ("PASS", "FAIL"):
                cells[r["row"], rule] = ({"applies": True, "verdict": g["verdict"]}, g["withheld_by"])
            else:
                cells[r["row"], rule] = (cell, None)
    return cells


class FilesRead(unittest.TestCase):
    longMessage = False

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, HERE)
        import checker_lab as cl
        cls.root = tempfile.mkdtemp()
        cls.audited_py = os.path.join(cls.root, "audited.py")
        with open(cls.audited_py, "w") as f:
            f.write(AUDITED)
        cls.run_dir = cl.write_run(os.path.join(cls.root, "runs"), cl.lab_run_files())
        cls.out8, cls.out7 = os.path.join(cls.root, "out8"), os.path.join(cls.root, "out7")
        log = os.path.join(cls.root, "events.json")
        p = subprocess.run([sys.executable, "-I", "-B", cls.audited_py, log, os.path.join(CHECKER, "check.py"),
                            "matrix", cls.run_dir, "--rows", ROWS, "--out", cls.out8], capture_output=True, text=True,
                           timeout=900)
        cls.child = (p.returncode, p.stdout, p.stderr)
        with open(log) as f:
            got = json.load(f)
        cls.exit, cls.events = got["exit"], got["events"]
        p7 = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "checker", "check.py"), "matrix",
                             cls.run_dir, "--rows", ROWS, "--out", cls.out7], capture_output=True, text=True,
                            timeout=900)
        cls.v7 = (p7.returncode, p7.stdout, p7.stderr)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)

    def test_matrix_opens_only_its_inputs(self):
        self.assertEqual(self.child[0], 0, "T12-I-audit-child: %s" % (self.child[1] + self.child[2]))
        self.assertIn(self.exit, (0, None), "T12-I-audit-exit: %r" % self.exit)
        found = breaches(self.events, self.run_dir, declared(writes=[self.out8]), gate_call(self.run_dir))
        self.assertEqual(found, [], "T12-I-audit: %r" % found)
        seen = {os.path.realpath(e[1]) for e in self.events if e[0] == "open" and os.path.isabs(e[1])}
        for path in (os.path.join(CHECKER, "thresholds.json"), os.path.join(self.run_dir, "serial.log"),
                     os.path.join(REPO, "target", "tests", "fixtures", "f1.scn"),
                     os.path.join(self.out8, "matrix.json")):
            self.assertIn(os.path.realpath(path), seen, "T12-I-audit-seen: %s" % path)

    def test_every_printed_line_carries_the_working_name(self):
        lines = self.child[1].split("\n")[:-1]
        self.assertGreater(len(lines), 10, "T12-I-prefix: %d lines" % len(lines))
        bad = [line for line in lines if not line.startswith(PREFIX)]
        self.assertEqual(bad, [], "T12-I-prefix: %r" % bad[:3])

    def test_verdicts_against_checker_v7(self):
        self.assertEqual(self.v7[0], 0, "T12-I-v7: %s" % (self.v7[1] + self.v7[2]))
        with open(os.path.join(self.out8, "matrix.json")) as f:
            m8 = json.load(f)
        with open(os.path.join(self.out7, "matrix.json")) as f:
            m7 = json.load(f)
        self.assertEqual(m8["evidence"]["run_gate"], [], "T12-I-gate")
        self.assertEqual([r["row"] for r in m8["rows"]], ROWS.split(","), "T12-I-rows")
        # from T-12b plan step 9 the doubts and the timing gate can withhold a verdict: a cell they withheld is
        # compared by the rule's own verdict, which its gate record keeps
        own, diff = own_cells(self.out8, m8), []
        for r8, r7 in zip(m8["rows"], m7["rows"]):
            for rule in ("K1", "K2", "K3", "K4", "K5"):
                if own[r8["row"], rule][0] != r7["rules"][rule]:
                    diff.append("%s %s: v8 %r, v7 %r" % (r8["row"], rule, own[r8["row"], rule], r7["rules"][rule]))
            if r8["rules"]["K7"] != {"applies": False, "verdict": None}:
                diff.append("%s K7: %r on a 1D row" % (r8["row"], r8["rules"]["K7"]))
        self.assertEqual(diff, [], "T12-I-v7-cells: %r" % diff)
        verdicts = {own[r["row"], k][0]["verdict"] for r in m8["rows"] for k in ("K1", "K2", "K3", "K4")}
        self.assertTrue({"PASS", "FAIL"} <= verdicts, "T12-I-v7-cells: the lab run gives only %r" % verdicts)

    def test_no_baseline_command(self):
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(CHECKER, "check.py"), "baseline", self.run_dir,
                            "--rows", "C1"], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 2, "T12-I-baseline: exit %d" % p.returncode)

    def test_each_breach_is_found(self):
        run = self.run_dir
        call = gate_call(run)
        ok = [["open", os.path.join(CHECKER, "thresholds.json"), "rb"], ["open", os.path.join(run, "serial.log"), "rb"],
              ["open", "5", "rb"], ["subprocess.Popen", call]]
        allowed = declared(writes=[os.path.join(self.root, "out")])
        self.assertEqual(breaches(ok, run, allowed, call), [], "T12-I-breaches-ok")
        sim = os.path.join(REPO, "target", "include", "sim_core.h")
        model = os.path.join(REPO, "tests", "host", "sim_model.py")
        v7gate = [sys.executable, "-I", os.path.join(REPO, "host", "a6_check.py"), os.path.dirname(run), "--only",
                  os.path.basename(run)]
        cases = [
            (["open", sim, "r"], "opened %s" % os.path.realpath(sim)),
            (["open", model, "rb"], "opened %s" % os.path.realpath(model)),
            (["open", os.path.join(REPO, "docs", "checker-rules.md"), "rb"],
             "opened %s" % os.path.realpath(os.path.join(REPO, "docs", "checker-rules.md"))),
            (["open", os.path.join(run, "serial.log"), "ab"],
             "opened %s for writing (ab)" % os.path.realpath(os.path.join(run, "serial.log"))),
            (["open", os.path.join(CHECKER, "rules.py"), None],
             "opened %s for writing (None)" % os.path.realpath(os.path.join(CHECKER, "rules.py"))),
            (["open", "target/include/sim_core.h", "rb"], "opened 'target/include/sim_core.h' (not an absolute path)"),
            (["subprocess.Popen", ["gcc", "-v"]], "started a process: subprocess.Popen ['gcc', '-v']"),
            (["subprocess.Popen", v7gate], "started a process: subprocess.Popen %s" % v7gate),
            (["os.system", "'true'"], "started a process: os.system 'true'"),
        ]
        for event, want in cases:
            with self.subTest(want=want):
                self.assertEqual(breaches(ok + [event], run, allowed, call), [want], "T12-I-breach-found: %s" % want)
        self.assertEqual(breaches(ok + [["subprocess.Popen", call]], run, allowed, call),
                         ["started a process: subprocess.Popen %s" % call], "T12-I-breach-twice")
        self.assertEqual(breaches(ok[:2], run, allowed, call), ["the run gate was started 0 times (once expected)"],
                         "T12-I-breach-none")



# R389 item 1 (T-12 stop 7, F-S7-1): a row whose evidence is refused gives checker-v7's result on every rule, K7
# included: INCONCLUSIVE with applies None (not even "applies" is known), no facts, no chain, no margin. Two refusals,
# each on a made-up lab run with checker-v7 run beside it: the run gate refuses the whole run (result.txt says
# status=TIMEOUT, test_checker_report.py's recipe), and the row gate refuses one row of an accepted run (a row label
# with no section).
REFUSED_RUNS = (("gate", "C1,C2", ("C1", "C2")), ("row", "C1,Z9", ("Z9",)))


class Refused(unittest.TestCase):
    longMessage = False

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, HERE)
        import checker_lab as cl
        cls.root = tempfile.mkdtemp()
        files = cl.lab_run_files()
        timeout = dict(files)
        assert files["result.txt"].count("status=COMPLETE") == 1
        timeout["result.txt"] = files["result.txt"].replace("status=COMPLETE", "status=TIMEOUT")
        cls.out = {}
        for name, rows, _ in REFUSED_RUNS:
            run = cl.write_run(os.path.join(cls.root, "runs-" + name), timeout if name == "gate" else files)
            for which, prog in (("v8", os.path.join(CHECKER, "check.py")),
                                ("v7", os.path.join(REPO, "checker", "check.py"))):
                out = os.path.join(cls.root, "out-%s-%s" % (name, which))
                p = subprocess.run([sys.executable, "-I", "-B", prog, "matrix", run, "--rows", rows, "--out", out],
                                   capture_output=True, text=True, timeout=900)
                cls.out[name, which] = (p.returncode, out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)

    def read(self, name, which, file):
        rc, out = self.out[name, which]
        self.assertEqual(rc, 0, "T12-I-refused-exit: %s %s exit %d" % (name, which, rc))
        with open(os.path.join(out, file), encoding="utf-8") as f:
            return json.load(f)

    def test_refused_rows_match_checker_v7(self):
        for name, _, refused in REFUSED_RUNS:
            m8, m7 = self.read(name, "v8", "matrix.json"), self.read(name, "v7", "matrix.json")
            self.assertEqual([r["row"] for r in m8["rows"]], [r["row"] for r in m7["rows"]], "T12-I-refused-rows")
            own = own_cells(self.out[name, "v8"][1], m8)   # a cell the doubts or the timing gate withheld: as above
            for r8, r7 in zip(m8["rows"], m7["rows"]):
                tag = "T12-I-refused-%s-%s" % (name, r8["row"])
                with self.subTest(run=name, row=r8["row"]):
                    mine = {k: own[r8["row"], k][0] for k in r7["rules"]}
                    self.assertEqual(mine, r7["rules"], "%s: v8 %r, v7 %r" % (tag, mine, r7["rules"]))
                    k7 = {"applies": None, "verdict": "INCONCLUSIVE"} if r8["row"] in refused else \
                        {"applies": False, "verdict": None}
                    self.assertEqual(r8["rules"]["K7"], k7, "%s-K7: %r" % (tag, r8["rules"]["K7"]))

    def test_refused_row_results(self):
        for name, _, refused in REFUSED_RUNS:
            for row in refused:
                rules = self.read(name, "v8", "%s.json" % row)["rules"]
                tag = "T12-I-refused-result-%s-%s" % (name, row)
                self.assertEqual([r["rule"] for r in rules], ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"],
                                 tag)   # K6 and K8 in RULES from T-12b plan step 9
                reasons = {r["reason"] for r in rules}
                self.assertEqual(len(reasons), 1, "%s: %r" % (tag, reasons))
                for r in rules:
                    with self.subTest(run=name, row=row, rule=r["rule"]):
                        self.assertEqual((r["applies"], r["verdict"], r["facts"], r["chain"], r["margin"],
                                          r["margin_note"], r["margin_sentence"]),
                                         (None, "INCONCLUSIVE", {}, None, None, None, None), "%s-%s: %r" % (
                                             tag, r["rule"], {k: r[k] for k in ("applies", "verdict", "margin")}))


if __name__ == "__main__":
    unittest.main()

"""T-04a (ruling R53, acceptance A4): the checker shares no code with the simulator or the controllers.

Every checker/*.py is parsed (never run) and must:
  - import only the standard-library modules listed here, the checker's own modules, and (evidence_in.py only)
    host/evidence.py's marker parser (ruling R58 Q9). The list is an allow-list, so a network module, an AI client or
    anything else new fails until it is added here with a reason;
  - never name the simulator's or the controllers' code (sim_core, sim_model, sim_scenario, sim_trace_read, sim_replay,
    sim_host, lab_judge, ctrl_core, ctrl_model, target/include), and name the lab's evidence check (a6_check) only in
    the one place that starts it as a separate program;
  - start a process only in evidence_in.py, with one subprocess.run call;
  - put only its own folder and host/ on sys.path, and load no code by name (no importlib, __import__, eval, exec);
  - rules.py and report.py open no file.
The same checks are then shown failing, each with its own message, on copies with one change (among them the mutant
that imports the simulator's model, km12).

Class FilesRead (ruling R63, Codex finding B-T04a-05): those checks read the source, and a checker can still open a
file by a name it builds at run time. So the checker is also run for real, in a child Python with an audit hook
(sys.addaudithook) installed before the checker's first import, on a made-up lab run printed by the real core. Every
file it opens must be one of its declared inputs: the run folder's files, the fixtures, the thresholds file, the rules
document, the checker's own modules and host/evidence.py (with their __pycache__ files), and the standard library's
own files (its imports); it may write only the --out folder; in `baseline` mode it may also read the files it hashes
(the run gate's program and each --guard path) and locks/card, the record's card (T-03c R132 #4). An open of a file descriptor (subprocess wraps the run gate's output
pipes so) names no file and is let through; a relative path is not. It must start exactly one process, the run gate.
The hook sees only the checker's own process: the run gate is a separate program, guarded by its hash.

T-12b step 15 (the swap; docs/evidence/T-12b/plan.md section 6, the row of `checker/*`): from the swap on checker/
holds checker-v8, whose own copy of this test is tests/host/test_t12_independence.py (its file set, allow-lists and
declared inputs). What only checker-v7 can pass stays here as a pin on checker-v7, read from the tag checker-v7's
objects (tests/host/v7_side.py's scratch clone), where the copy makes the same check on checker/:
  - class Independence, on the tag's four files with the lists above (the copy: Independence.test_the_checker_holds,
    test_importing_the_simulators_model, test_each_other_breach, test_an_extra_file_in_the_checker);
  - FilesRead.test_matrix_opens_only_its_inputs, on the tag's `check.py matrix` (the copy:
    FilesRead.test_matrix_opens_only_its_inputs).
What the copy does not check runs here on checker/ itself: FilesRead.test_baseline_opens_only_its_inputs (the swap
gives checker-v8 the `baseline` command; plan section 6, the row of `checker/check.py`), with the copy's declared
inputs (V8_READS) and the files a baseline hashes; and, as before,
Independence.test_the_checker_runs_isolated_without_the_tests_on_its_path."""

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
CHECKER = os.path.join(REPO, "checker")   # checker-v8's from the swap on


def v7_repo():
    """checker-v7 beside the checker (tests/host/v7_side.py): a scratch clone whose checker/, host/evidence.py and
    host/a6_check.py are the tag checker-v7's objects; made once per process."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import v7_side
    return v7_side.folder()


# checker-v7's file set and lists (T-04a to T-04b), checked on the tag's files
FILES = ("check.py", "evidence_in.py", "report.py", "rules.py")
STDLIB = {"check.py": {"argparse", "os", "re", "sys"},
          "evidence_in.py": {"hashlib", "json", "os", "re", "subprocess", "sys"},
          "report.py": {"json"},
          "rules.py": set()}
OWN = {"check.py": {"evidence_in", "report", "rules"}, "evidence_in.py": {"evidence"}, "report.py": set(),
       "rules.py": set()}
FORBIDDEN_NAMES = ("sim_core", "sim_model", "sim_scenario", "sim_trace_read", "sim_replay", "sim_host", "lab_judge",
                   "ctrl_core", "ctrl_model", "target/include", "tests/host", "tests\", \"host",
                   "ctrl_rule", "plain_unit")   # T-04b: the split rule header and the plain controller's unit tests
PATH_INSERTS = {"check.py": ["sys.path.insert(0, HERE)"],
                "evidence_in.py": ["sys.path.insert(0, os.path.join(REPO, 'host'))"]}
LOADERS = ("importlib", "__import__", "eval", "exec", "compile", "runpy", "imp")
PROCESS_ATTRS = ("system", "popen", "execv", "execve", "execvp", "execl", "spawnv", "spawnl", "fork", "posix_spawn",
                 "startfile")


def problems(folder):
    """Every way the checker's files in `folder` break R53; [] when they hold."""
    p = []
    names = sorted(n for n in os.listdir(folder) if n.endswith(".py"))
    if names != sorted(FILES):
        p.append("checker/ holds %s, expected exactly %s" % (" ".join(names), " ".join(sorted(FILES))))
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
        for bad in FORBIDDEN_NAMES:
            if bad in src:
                p.append("%s names %s" % (name, bad))
        gate = len(re.findall(r"a6_check", src))
        if gate != (1 if name == "evidence_in.py" else 0):
            p.append("%s names a6_check %d time(s)" % (name, gate))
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
                    name in ("rules.py", "report.py"):
                p.append("%s opens a file" % name)
        if runs != (1 if name == "evidence_in.py" else 0):
            p.append("%s has %d subprocess.run call(s)" % (name, runs))
        if inserts != PATH_INSERTS.get(name, []):
            p.append("%s changes sys.path with %s" % (name, inserts))
    return p


class Independence(unittest.TestCase):
    """T-12b step 15: on checker-v7's files, from the tag's objects (the module's docstring); all but the last test."""

    @classmethod
    def setUpClass(cls):
        cls.checker = os.path.join(v7_repo(), "checker")

    def test_the_checker_holds(self):
        self.assertEqual(problems(self.checker), [])

    def edited(self, name, old, new, count=1):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for f in FILES:
            shutil.copy(os.path.join(self.checker, f), folder)
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(src.count(old), count, old)
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(src.replace(old, new, 1))
        return problems(folder)

    def test_importing_the_simulators_model(self):
        # km12's change (docs/evidence/T-04a/mutants/km12.patch)
        got = self.edited("rules.py", "\nPASS, FAIL, INCONCLUSIVE = ",
                          "\nimport os\nimport sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath("
                          "__file__)), '..', 'tests', 'host'))\nimport sim_model\n\nPASS, FAIL, INCONCLUSIVE = ")
        self.assertIn("rules.py imports sim_model, which is not on its allow-list", got)
        self.assertIn("rules.py names sim_model", got)
        self.assertIn("rules.py imports os, which is not on its allow-list", got)
        self.assertTrue(any(x.startswith("rules.py changes sys.path with ") for x in got), got)

    def test_each_other_breach(self):
        # Each `new` text is a breach written into a copy of a checker file, which is parsed and never run.
        cases = [
            ("report.py", "import json\n", "import json\nimport socket\n",
             "report.py imports socket, which is not on its allow-list"),
            ("report.py", "import json\n", "import json\nfrom urllib import request\n",
             "report.py imports urllib, which is not on its allow-list"),
            ("check.py", "import evidence_in  # noqa: E402\n", "import evidence_in  # noqa: E402\nimport evidence\n",
             "check.py imports evidence, which is not on its allow-list"),
            ("rules.py", '"""The rules K1-K4', '"""See sim_core.h. The rules K1-K4', "rules.py names sim_core"),
            ("evidence_in.py", 'os.path.join(REPO, "host", "a6_check.py")',
             'os.path.join(REPO, "target", "include", "lab_judge.h")', "evidence_in.py names lab_judge"),
            ("report.py", "import json\n", "import json\n# like a6_check's rule 11\n",
             "report.py names a6_check 1 time(s)"),
            ("evidence_in.py", "RUN_GATE = ", "OTHER = 'a6_check'\nRUN_GATE = ",
             "evidence_in.py names a6_check 2 time(s)"),
            ("check.py", "    matrix_obj, matrix_md = report.matrix(run)\n",
             "    import subprocess\n    subprocess.run(['true'])\n    matrix_obj, matrix_md = report.matrix(run)\n",
             "check.py has 1 subprocess.run call(s)"),
            ("evidence_in.py", "        p = subprocess.run(", "        subprocess.Popen(['true'])\n        p = subprocess.run(",
             "evidence_in.py uses subprocess.Popen"),
            ("check.py", "    matrix_obj, matrix_md = report.matrix(run)\n",
             "    os.system('true')\n    matrix_obj, matrix_md = report.matrix(run)\n", "check.py uses os.system"),
            ("rules.py", "\nPASS, FAIL, INCONCLUSIVE = ", "\nmodel = __import__('sim' + '_model')\nPASS, FAIL, INCONCLUSIVE = ",
             "rules.py uses __import__"),
            ("report.py", "import json\n", "import json\nloader = importlib\n", "report.py uses importlib"),
            ("check.py", "sys.path.insert(0, HERE)\n", "sys.path.insert(0, HERE)\nsys.path.append(os.getcwd())\n",
             "check.py changes sys.path with ['sys.path.insert(0, HERE)', 'sys.path.append(os.getcwd())']"),
            ("rules.py", "\nPASS, FAIL, INCONCLUSIVE = ", "\nHINT = open('/dev/null').read()\nPASS, FAIL, INCONCLUSIVE = ",
             "rules.py opens a file"),
        ]
        for name, old, new, want in cases:
            with self.subTest(want=want):
                got = self.edited(name, old, new)
                self.assertIn(want, got)

    def test_an_extra_file_in_the_checker(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for f in FILES:
            shutil.copy(os.path.join(self.checker, f), folder)
        with open(os.path.join(folder, "helper.py"), "w") as f:
            f.write("import socket\n")
        got = problems(folder)
        self.assertIn("checker/ holds check.py evidence_in.py helper.py report.py rules.py, expected exactly check.py "
                      "evidence_in.py report.py rules.py", got)
        self.assertIn("helper.py imports socket, which is not on its allow-list", got)

    def test_the_checker_runs_isolated_without_the_tests_on_its_path(self):
        # python3 -I: no PYTHONPATH, no current folder; only checker/ and host/ are added, so tests/host is not there
        # (T-12b step 15: this one runs checker/'s own check.py, checker-v8's from the swap on)
        import subprocess
        code = ("import runpy, sys\nsys.argv = ['check.py', '--help']\n"
                "try:\n    runpy.run_path(%r, run_name='__main__')\nexcept SystemExit:\n    pass\n"
                "import os\nbad = [p for p in sys.path if os.path.isfile(os.path.join(p, 'sim_model.py'))]\n"
                "print('SIM_MODEL_ON_PATH' if bad else 'clean')\n" % os.path.join(CHECKER, "check.py"))
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60,
                           cwd=os.path.join(REPO, "tests", "host"))
        self.assertEqual(p.stdout.strip().split("\n")[-1], "clean", p.stdout + p.stderr)


# The child that runs the checker: the hook goes in before runpy and before any of the checker's imports. Process
# events keep only the program and its arguments (never the environment).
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
        events.append([event, [os.fsdecode(a) for a in args[1]] if isinstance(args[1], (list, tuple)) else repr(args[1])])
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
MODULES = ("check.py", "evidence_in.py", "report.py", "rules.py")
GUARDS = ("host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py")
# T-12b step 15: what each checker may read, as paths of its own repository, and what its one run gate call ends with.
# V7_READS is this test's list as it stood (checker-v7's, for the tag's files). V8_READS is checker-v8's, as its own
# test declares it (tests/host/test_t12_independence.py: FILES, declared(), FIXTURE_FOLDERS and gate_call(); the two
# frozen lists and the fixture folders are in docs/checker-rules.md, "What a rule reads", "The doubts" and K6).
V7_READS = {"modules": MODULES,
            "files": ("checker/thresholds.json", "docs/checker-rules.md", "host/evidence.py"),
            "fixtures": ("target/tests/fixtures",), "gate_args": ()}
V8_READS = {"modules": ("check.py", "compliance.py", "doubts.py", "evidence_in.py", "gates.py", "geometry.py",
                        "plant.py", "report.py", "rules.py", "witness.py"),
            "files": ("checker/thresholds.json", "checker/policies.json", "checker/controllers.json",
                      "host/evidence.py"),
            "fixtures": ("target/tests/fixtures", "target/tests/fixtures2d", "target/tests/fixtures-t11",
                         "target/tests/fixtures-t11b", "tests/host/fixtures-t12"),
            "gate_args": ("--ancestry",)}


def declared(extra_reads=(), writes=(), repo=REPO, reads=V8_READS):
    """(files, folders) the checker of `repo` may read, and the folders it may write; all real paths."""
    real = os.path.realpath
    checker = os.path.join(repo, "checker")
    files = [os.path.join(checker, n) for n in reads["modules"]] + \
        [os.path.join(repo, *f.split("/")) for f in reads["files"]] + list(extra_reads)
    folders = [os.path.join(repo, *f.split("/")) for f in reads["fixtures"]] + \
        [os.path.join(checker, "__pycache__")] + [sysconfig.get_path(k) for k in ("stdlib", "platstdlib")]
    prefixes = [os.path.join(repo, "host", "__pycache__", "evidence.")]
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
            if path.isdigit():
                # a file descriptor (subprocess wraps the run gate's output pipes): it names no file, and a file
                # can only become one after an open by name, which is checked here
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


class FilesRead(unittest.TestCase):
    """See the module's docstring (R63, Codex finding B-T04a-05)."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, HERE)
        import checker_lab as cl
        cls.cl = cl
        cls.root = tempfile.mkdtemp()
        cls.audited_py = os.path.join(cls.root, "audited.py")
        with open(cls.audited_py, "w") as f:
            f.write(AUDITED)
        files = cl.lab_run_files()
        cls.run_dir = cl.write_run(os.path.join(cls.root, "runs"), files)
        # `baseline` needs its run inside the repository: under build/, which git ignores
        os.makedirs(os.path.join(REPO, "build", "host"), exist_ok=True)
        cls.inside = tempfile.mkdtemp(dir=os.path.join(REPO, "build", "host"), prefix="t04a-audit-")
        cls.run_inside = cl.write_run(cls.inside, files)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)
        shutil.rmtree(cls.inside)

    def audited(self, *args, checker=CHECKER):
        log = os.path.join(self.root, "events.json")
        p = subprocess.run([sys.executable, "-I", "-B", self.audited_py, log, os.path.join(checker, "check.py")] +
                           list(args), capture_output=True, text=True, timeout=900)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(log) as f:
            got = json.load(f)
        os.remove(log)
        return got["exit"], got["events"]

    @staticmethod
    def gate_call(run_dir, repo=REPO, reads=V8_READS):
        return [sys.executable, "-I", os.path.join(repo, "host", "a6_check.py"),
                os.path.dirname(os.path.abspath(run_dir)), "--only", os.path.basename(run_dir)] + \
            list(reads["gate_args"])

    def opened(self, events):
        return {os.path.realpath(e[1]) for e in events if e[0] == "open" and os.path.isabs(e[1])}

    def test_matrix_opens_only_its_inputs(self):
        # T-12b step 15: checker-v7's `matrix`, run from the tag's objects with this test's list as it stood
        # (V7_READS); checker-v8's is tests/host/test_t12_independence.py, FilesRead.test_matrix_opens_only_its_inputs
        v7 = v7_repo()
        out = os.path.join(self.root, "out")
        code, events = self.audited("matrix", self.run_dir, "--rows", "C1,C2,C3,C4,C5,C6,C7,C8", "--out", out,
                                    checker=os.path.join(v7, "checker"))
        self.assertIn(code, (0, None))
        self.assertEqual(breaches(events, self.run_dir, declared(writes=[out], repo=v7, reads=V7_READS),
                                  self.gate_call(self.run_dir, v7, V7_READS)), [])
        # the hook saw the reads that matter, so an empty event list cannot pass
        seen = self.opened(events)
        for path in (os.path.join(v7, "checker", "thresholds.json"), os.path.join(self.run_dir, "serial.log"),
                     os.path.join(v7, "target", "tests", "fixtures", "f1.scn"), os.path.join(out, "matrix.json")):
            self.assertIn(os.path.realpath(path), seen)
        # T-03c R132 #4: only `baseline` reads locks/card (a matrix has no card)
        for repo in (v7, REPO):
            self.assertNotIn(os.path.realpath(os.path.join(repo, "locks", "card")), seen)

    def test_baseline_opens_only_its_inputs(self):
        args = ["baseline", self.run_inside, "--rows", "C1,C2,C3,C4,C5,C6,C7,C8"]
        for g in GUARDS:
            args += ["--guard", g]
        code, events = self.audited(*args)
        self.assertIn(code, (0, None))
        # (T-03c R132 #4, the stated reason for the added input: the record's card is read from locks/card)
        # T-12b step 15: checker/'s own `baseline` (checker-v8 with the swap's command), with checker-v8's declared
        # inputs (V8_READS, declared()'s default) and the files a baseline hashes; the rules document is one of
        # those only (checker/check.py GUARDED_FILES), so it is an extra here: checker-v8's `matrix` may not open it
        extra = [os.path.join(REPO, "host", "a6_check.py")] + [os.path.join(REPO, g) for g in GUARDS] + \
            [os.path.join(REPO, "locks", "card"), os.path.join(REPO, "docs", "checker-rules.md")]
        self.assertEqual(breaches(events, self.run_inside, declared(extra_reads=extra), self.gate_call(self.run_inside)),
                         [])
        seen = self.opened(events)
        for path in [os.path.join(REPO, "docs", "checker-rules.md"), os.path.join(self.run_inside, "result.txt")] + extra:
            self.assertIn(os.path.realpath(path), seen)

    def test_each_breach_is_found(self):
        # the check itself, on made-up events: each kind of breach once, and the allowed events beside them
        run = self.run_dir
        call = self.gate_call(run)
        ok = [["open", os.path.join(CHECKER, "thresholds.json"), "rb"], ["open", os.path.join(run, "serial.log"), "rb"],
              ["open", "5", "rb"], ["subprocess.Popen", call]]
        allowed = declared(writes=[os.path.join(self.root, "out")])
        self.assertEqual(breaches(ok, run, allowed, call), [])
        sim = os.path.join(REPO, "target", "include", "sim_core.h")
        cases = [
            (["open", sim, "r"], "opened %s" % os.path.realpath(sim)),                       # Codex's B-T04a-05
            (["open", os.path.join(REPO, "tests", "host", "sim_model.py"), "rb"],
             "opened %s" % os.path.realpath(os.path.join(REPO, "tests", "host", "sim_model.py"))),
            (["open", os.path.join(run, "serial.log"), "ab"],
             "opened %s for writing (ab)" % os.path.realpath(os.path.join(run, "serial.log"))),
            (["open", os.path.join(REPO, "docs", "checker-rules.md"), "w"],
             "opened %s for writing (w)" % os.path.realpath(os.path.join(REPO, "docs", "checker-rules.md"))),
            (["open", os.path.join(REPO, "checker", "rules.py"), None],
             "opened %s for writing (None)" % os.path.realpath(os.path.join(REPO, "checker", "rules.py"))),
            (["open", "target/include/sim_core.h", "rb"], "opened 'target/include/sim_core.h' (not an absolute path)"),
            (["subprocess.Popen", ["gcc", "-v"]], "started a process: subprocess.Popen ['gcc', '-v']"),
            (["os.system", "'true'"], "started a process: os.system 'true'"),
        ]
        for event, want in cases:
            with self.subTest(want=want):
                self.assertEqual(breaches(ok + [event], run, allowed, call), [want])
        self.assertEqual(breaches(ok + [["subprocess.Popen", call]], run, allowed, call),
                         ["started a process: subprocess.Popen %s" % call])
        self.assertEqual(breaches(ok[:2], run, allowed, call), ["the run gate was started 0 times (once expected)"])


if __name__ == "__main__":
    unittest.main()

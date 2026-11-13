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
that imports the simulator's model, km12)."""

import ast
import os
import re
import shutil
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CHECKER = os.path.join(REPO, "checker")

FILES = ("check.py", "evidence_in.py", "report.py", "rules.py")
STDLIB = {"check.py": {"argparse", "os", "re", "sys"},
          "evidence_in.py": {"hashlib", "json", "os", "re", "subprocess", "sys"},
          "report.py": {"json"},
          "rules.py": set()}
OWN = {"check.py": {"evidence_in", "report", "rules"}, "evidence_in.py": {"evidence"}, "report.py": set(),
       "rules.py": set()}
FORBIDDEN_NAMES = ("sim_core", "sim_model", "sim_scenario", "sim_trace_read", "sim_replay", "sim_host", "lab_judge",
                   "ctrl_core", "ctrl_model", "target/include", "tests/host", "tests\", \"host")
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
    def test_the_checker_holds(self):
        self.assertEqual(problems(CHECKER), [])

    def edited(self, name, old, new, count=1):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        for f in FILES:
            shutil.copy(os.path.join(CHECKER, f), folder)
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
            shutil.copy(os.path.join(CHECKER, f), folder)
        with open(os.path.join(folder, "helper.py"), "w") as f:
            f.write("import socket\n")
        got = problems(folder)
        self.assertIn("checker/ holds check.py evidence_in.py helper.py report.py rules.py, expected exactly check.py "
                      "evidence_in.py report.py rules.py", got)
        self.assertIn("helper.py imports socket, which is not on its allow-list", got)

    def test_the_checker_runs_isolated_without_the_tests_on_its_path(self):
        # python3 -I: no PYTHONPATH, no current folder; only checker/ and host/ are added, so tests/host is not there
        import subprocess
        code = ("import runpy, sys\nsys.argv = ['check.py', '--help']\n"
                "try:\n    runpy.run_path(%r, run_name='__main__')\nexcept SystemExit:\n    pass\n"
                "import os\nbad = [p for p in sys.path if os.path.isfile(os.path.join(p, 'sim_model.py'))]\n"
                "print('SIM_MODEL_ON_PATH' if bad else 'clean')\n" % os.path.join(CHECKER, "check.py"))
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60,
                           cwd=os.path.join(REPO, "tests", "host"))
        self.assertEqual(p.stdout.strip().split("\n")[-1], "clean", p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()

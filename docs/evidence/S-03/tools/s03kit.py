"""s03kit.py (S-03): a scratch tree for tools/loop/suite-par.py's tests and for docs/evidence/S-03/a2_red.py.

A Tree is a temporary folder (under TMPDIR, never in the repository) that holds copies of this tree's
tools/loop/suite-par.py, tests/host/run.py and Makefile (suite-par.py's two pins are read from them), an empty
tools/loop/serial-modules.txt, and bin/pgrep, a stand-in that finds no process, first on a PATH of bin, /usr/bin and
/bin. Planted test modules go into its tests/host or docs/evidence/<X>/tools; nothing planted is ever committed to
tests/host. Not lab code.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))

HEAD = "import os\nimport time\nimport unittest\n\nHOME = os.environ['HOME']\n\n\n"
OK = HEAD + "class Ok(unittest.TestCase):\n    def test_one(self):\n        open(HOME + '/%s.ran', 'w').close()\n"
OK_SKIP = OK + "\n    @unittest.skip('planted')\n    def test_skipped(self):\n        pass\n"
PLANTS = {
    # the card's A2: each must give FAIL, a non-zero exit, and the module's name
    "fail": HEAD + "class P(unittest.TestCase):\n    def test_planted(self):\n        self.assertEqual(1, 2)\n",
    "error": HEAD + "class P(unittest.TestCase):\n    def test_planted(self):\n        raise RuntimeError('planted')\n",
    "import": HEAD + "import s03_no_such_module\n\n\nclass P(unittest.TestCase):\n    def test_planted(self):\n"
                     "        pass\n",
    "hang": HEAD + "import subprocess\n\n\nclass P(unittest.TestCase):\n    def test_planted(self):\n"
                   "        p = subprocess.Popen(['sleep', '600'])\n"
                   "        with open(HOME + '/hang.pids', 'w') as f:\n"
                   "            f.write('%d %d' % (os.getpid(), p.pid))\n        time.sleep(600)\n",
    "empty": HEAD + "class NotATest:\n    def test_planted(self):\n        pass\n",
    # more ways to lose a result
    "exit0": HEAD + "class P(unittest.TestCase):\n    def test_planted(self):\n        os._exit(0)\n",
    "setupclass": HEAD + "class P(unittest.TestCase):\n    @classmethod\n    def setUpClass(cls):\n"
                         "        raise RuntimeError('planted')\n\n    def test_planted(self):\n        pass\n",
    "atexit3": HEAD + "import atexit\n\n\nclass P(unittest.TestCase):\n    def test_planted(self):\n"
                      "        atexit.register(lambda: os._exit(3))\n",
    "atexit0": HEAD + "import atexit\n\n\nclass P(unittest.TestCase):\n    def test_planted(self):\n"
                      "        atexit.register(lambda: os._exit(0))\n        self.assertEqual(1, 2)\n",
    "stop": HEAD + "class P(unittest.TestCase):\n    def test_1_planted(self):\n        self._outcome.result.stop()\n\n"
                   "    def test_2_never_runs(self):\n        pass\n",
    "skipall": HEAD + "def setUpModule():\n    raise unittest.SkipTest('planted')\n\n\n"
                      "class P(unittest.TestCase):\n    def test_planted(self):\n        pass\n",
    "unexpected": HEAD + "class P(unittest.TestCase):\n    @unittest.expectedFailure\n    def test_planted(self):\n"
                         "        pass\n",
}


def gone(pid):
    """True when the process is no longer there (or is only waiting to be reaped)."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            return f.read().rsplit(")", 1)[1].split()[0] == "Z"
    except (OSError, IndexError):
        return True


def wait_until(test, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.05)
    return test()


class Tree:
    def __init__(self):
        self.top = tempfile.mkdtemp(prefix="s03-")
        for d in ("tools/loop", "tests/host", "bin", "home", "tmp"):
            os.makedirs(os.path.join(self.top, d))
        for rel in ("tools/loop/suite-par.py", "tests/host/run.py", "Makefile"):
            shutil.copyfile(os.path.join(ROOT, rel), os.path.join(self.top, rel))
        self.write("tools/loop/serial-modules.txt", "# none\n")
        self.pgrep("exit 1")
        self.path = "%s/bin:/usr/bin:/bin" % self.top

    def p(self, rel):
        return os.path.join(self.top, rel)

    def write(self, rel, text, mode=0o644):
        os.makedirs(os.path.dirname(self.p(rel)), exist_ok=True)
        with open(self.p(rel), "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(self.p(rel), mode)

    def read(self, rel):
        with open(self.p(rel), encoding="utf-8") as f:
            return f.read()

    def ok(self, name, folder="tests/host", skip=False):
        """A passing module <folder>/test_<name>.py that leaves home/<name>.ran."""
        self.write("%s/test_%s.py" % (folder, name), (OK_SKIP if skip else OK) % name)

    def plant(self, kind, name=None, folder="tests/host"):
        name = name or "test_%s.py" % kind
        self.write("%s/%s" % (folder, name), PLANTS[kind])
        return "%s/%s" % (folder, name)

    def ran(self, name):
        return os.path.exists(self.p("home/%s.ran" % name))

    def pgrep(self, body):
        self.write("bin/pgrep", "#!/bin/sh\n%s\n" % body, 0o755)

    def env(self):
        return {"PATH": self.path, "HOME": self.p("home"), "TMPDIR": self.p("tmp"), "LANG": "C.UTF-8"}

    def cmd(self, *args):
        return [sys.executable, "-I", "tools/loop/suite-par.py"] + list(args)

    def run(self, *args, timeout=180):
        r = subprocess.run(self.cmd(*args), cwd=self.top, env=self.env(), stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
        return r.returncode, r.stdout

    def run_py(self, start="tests/host"):
        """tests/host/run.py itself on one folder of the tree: what the serial suite says."""
        r = subprocess.run([sys.executable, "-I", "tests/host/run.py", start], cwd=self.top, env=self.env(),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           timeout=180)
        return r.returncode, r.stdout

    def close(self):
        shutil.rmtree(self.top, ignore_errors=True)


def last_line(out):
    lines = [x for x in out.split("\n") if x]
    return lines[-1] if lines else ""

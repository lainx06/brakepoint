#!/usr/bin/env python3
"""throwaway, not product code (T-13a): runs named test modules of docs/evidence/T-13a/tools as the suite's run.py
discovers them (`discover(<folder>, pattern=<module file>, top_level_dir=<folder>)`, verbosity 2, -W
ignore::ResourceWarning) in a child `python3 -I -B`, stdin /dev/null, and writes its output to OUT with the
repository's path written `<repo>`, the home folder `<home>` and the login name `<login>` (a record holds no absolute
path or login name, host/a5-check.sh item 4); then `exit=<n>` as the last line. Usage (repository root):
    python3 -I -B docs/evidence/T-13a/tests_run.py OUT test_t13a_grade.py [test_t13a_diff.py ...]
stdlib only; writes only OUT. Exit: the child's exit.
"""
import os
import pwd
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
TOOLS = os.path.join(REPO, "docs", "evidence", "T-13a", "tools")
CHILD = ("import sys, unittest\n"
         "suite = unittest.TestSuite()\n"
         "for p in sys.argv[2:]:\n"
         "    suite.addTests(unittest.defaultTestLoader.discover(sys.argv[1], pattern=p, top_level_dir=sys.argv[1]))\n"
         "r = unittest.TextTestRunner(verbosity=2, stream=sys.stdout).run(suite)\n"
         "sys.exit(0 if r.wasSuccessful() and r.testsRun > 0 else 1)\n")


def main(argv):
    if len(argv) < 2 or not all(re.fullmatch(r"test_t13a_[a-z0-9_]+\.py", m) for m in argv[1:]):
        print("usage: tests_run.py OUT test_t13a_<name>.py ...", file=sys.stderr)
        return 2
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-c", CHILD, TOOLS] + argv[1:],
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=REPO,
                       timeout=3000)
    text = p.stdout.decode("utf-8", "replace").replace(REPO, "<repo>").replace(os.path.expanduser("~"), "<home>")
    login = pwd.getpwuid(os.getuid()).pw_name
    text = re.sub(r"\b%s\b" % re.escape(login), "<login>", text)
    with open(argv[0], "w", encoding="utf-8") as f:
        f.write(text + ("" if text.endswith("\n") else "\n") + "exit=%d\n" % p.returncode)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

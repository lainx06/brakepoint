"""P-01 (stricter than asked): every file P-01 adds passes A5 item 4's text searches, run here on every suite.

The plan's first commit (a18aa3f) quoted A5's own absolute-path pattern and so failed A5 item 4; this test makes that
check mechanical for P-01's paths. The patterns are read from host/a5-check.sh's own `counts abs_path` line, never
written here (a copy here would match itself). The home folder, the login name (as a word) and git's user.email are
read at run time, as A5 reads them. Searched with GNU grep (/usr/bin/grep), as A5 runs it.
"""

import os
import re
import subprocess
import unittest

from loopkit import ROOT

P01_PATHS = ("tools/loop", "docs/evidence/P-01", "docs/evidence/S-01/part1d")


def a5_abs_pattern():
    with open(os.path.join(ROOT, "host", "a5-check.sh"), encoding="utf-8") as f:
        for line in f:
            m = re.search(r"counts abs_path -IE -e '([^']+)'", line)
            if m:
                return m.group(1)
    raise AssertionError("P01-A5: host/a5-check.sh has no `counts abs_path -IE -e '...'` line")


def p01_files():
    out = []
    for top in P01_PATHS:
        full = os.path.join(ROOT, top)
        for d, dirs, files in os.walk(full):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            out += [os.path.join(d, n) for n in files]
    return sorted(out)


def grep_count(args, path):
    r = subprocess.run(["/usr/bin/grep", "-c", *args, "--", path], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=30)
    return int(r.stdout.strip() or "0")


class A5OnP01Files(unittest.TestCase):
    def test_p01_files_have_no_absolute_path_home_login_or_email(self):
        files = p01_files()
        self.assertTrue(any(f.endswith("plan.md") for f in files), "P01-A5: plan.md not found")
        searches = [("abs_path", ["-IE", "-e", a5_abs_pattern()]),
                    ("home", ["-IF", "-e", os.path.expanduser("~")])]
        login = subprocess.run(["id", "-un"], capture_output=True, text=True, timeout=10).stdout.strip()
        if login:
            searches.append(("login", ["-Iw", "-e", login]))
        email = subprocess.run(["git", "-C", ROOT, "config", "user.email"], capture_output=True, text=True,
                               timeout=10).stdout.strip()
        if email:
            searches.append(("email", ["-IF", "-e", email]))
        hits = []
        for f in files:
            for kind, args in searches:
                n = grep_count(args, f)
                if n:
                    hits.append("%s: %s on %d line(s)" % (os.path.relpath(f, ROOT), kind, n))
        self.assertEqual(hits, [], "P01-A5: A5 item 4 would fail on: %s" % hits)

    def test_the_search_sees_a_seeded_hit(self):
        # the check is shown failing once: a scratch file holding the home folder is found
        d = os.path.join(ROOT, "build", "p01-tests", "a5-seed")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "seed.txt")
        with open(p, "w") as f:
            f.write("path %s/x\n" % os.path.expanduser("~"))
        self.assertEqual(grep_count(["-IF", "-e", os.path.expanduser("~")], p), 1, "P01-A5: seeded hit missed")
        self.assertEqual(grep_count(["-IE", "-e", a5_abs_pattern()], p),
                         1 if re.search(a5_abs_pattern(), os.path.expanduser("~")) else 0)


if __name__ == "__main__":
    unittest.main()

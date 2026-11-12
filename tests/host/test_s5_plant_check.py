"""docs/evidence/T-02/s5-plant-check.sh (T-02 R37 point 4; Codex finding B-T02-03, ruling R39): it compiles only
git objects of the run's own commit, so an uncommitted edit of the working tree's core changes nothing; and it still
notices an S5 plant trace that is not what the core computes from the run's accept log."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RUN = "docs/evidence/T-02/runs/sim-20261112T162255Z"
CODEX = "    s->x_um += (gap > 20000000u && gap < SIM_STALL_NS && s->v_um_s != 0) ? 1 : 0;\n"


class TestS5PlantCheck(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.clone = os.path.join(self._t.name, "repo")
        subprocess.run(["git", "clone", "-q", REPO, self.clone], check=True, capture_output=True, timeout=120)
        # the script under test is this checkout's (the clone holds the committed history and runs it reads)
        subprocess.run(["cp", os.path.join(REPO, "docs", "evidence", "T-02", "s5-plant-check.sh"),
                        os.path.join(self.clone, "docs", "evidence", "T-02", "s5-plant-check.sh")], check=True)

    def tearDown(self):
        self._t.cleanup()

    def run_check(self, *runs, env=None):
        """As its callers run it since R43: with every GIT_* variable removed (then env applied)."""
        e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        e.update(env or {})
        return subprocess.run([os.path.join(self.clone, "docs", "evidence", "T-02", "s5-plant-check.sh")] + list(runs),
                              cwd=self.clone, capture_output=True, text=True, timeout=300, env=e)

    def blob(self, commit, path):
        return subprocess.run(["git", "-C", self.clone, "rev-parse", "%s:%s" % (commit, path)], check=True,
                              capture_output=True, text=True).stdout.strip()

    def test_a_working_tree_edit_of_the_core_changes_nothing(self):
        core = os.path.join(self.clone, "target", "include", "sim_core.h")
        with open(core, encoding="utf-8") as f:
            text = f.read()
        old = "    s->last_wall_ns = wall;\n}"
        self.assertEqual(text.count(old), 1)
        with open(core, "w", encoding="utf-8") as f:
            f.write(text.replace(old, CODEX + old))
        r = self.run_check(RUN)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("EQUAL  sim-20261112T162255Z: mutant=none core=7f579c5:target/include;", r.stdout)
        want = self.blob("7f579c5", "target/include/sim_core.h")[:12]
        self.assertRegex(r.stdout, r"target/include/sim_core\.h at 7f579c5: blob %s " % want)
        compiled = os.path.join(self.clone, "build", "s5-plant", "sim-20261112T162255Z", "target", "include",
                                "sim_core.h")
        h = subprocess.run(["git", "hash-object", compiled], check=True, capture_output=True, text=True).stdout.strip()
        self.assertEqual(h, self.blob("7f579c5", "target/include/sim_core.h"))

    def test_a_forged_s5_trace_differs(self):
        log = os.path.join(self.clone, RUN, "serial.log")
        with open(log, encoding="latin-1") as f:
            text = f.read()
        i = text.index("=== CRASHLAB BEGIN simd.S5")
        m = re.compile(r"(?m)^TRACE 100 (-?\d+) ").search(text, i)
        self.assertIsNotNone(m)
        text = text[:m.start(1)] + "123456789" + text[m.end(1):]
        with open(log, "w", encoding="latin-1") as f:
            f.write(text)
        r = self.run_check(RUN)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("DIFFER  sim-20261112T162255Z", r.stdout)

    # Codex round 2, R2-02 (R42/R43)
    def test_any_git_variable_is_refused(self):
        for env, names in (({"GIT_DIR": os.path.join(self.clone, ".git")}, "GIT_DIR"),
                           ({"GIT_ASKPASS": "x", "GIT_CONFIG_COUNT": "0"}, "GIT_ASKPASS GIT_CONFIG_COUNT")):
            with self.subTest(names=names):
                r = self.run_check(RUN, env=env)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertEqual(r.stdout, "s5 plant check: refused, GIT_* variables are set (%s); run it with them "
                                           "removed (R43)\n" % names)

    def test_a_replace_ref_in_the_repositorys_own_git_changes_nothing(self):
        def full(c):
            return subprocess.run(["git", "-C", self.clone, "rev-parse", c + "^{commit}"], check=True,
                                  capture_output=True, text=True).stdout.strip()
        new, old = full("41c8e3d"), full("2eaa949")
        want, other = self.blob(new, "target/include/sim_core.h"), self.blob(old, "target/include/sim_core.h")
        self.assertNotEqual(want, other)
        subprocess.run(["git", "-C", self.clone, "replace", new, old], check=True, capture_output=True)
        r = self.run_check("docs/evidence/T-02/runs/sim-20261112T184819Z")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("  target/include/sim_core.h at 41c8e3d: blob %s " % want[:12], r.stdout)
        self.assertNotIn(other[:12], r.stdout)
        self.assertIn("EQUAL  sim-20261112T184819Z", r.stdout)


if __name__ == "__main__":
    unittest.main()

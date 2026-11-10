"""host/features_table.py: one row per check; missing or inconsistent evidence is INCONCLUSIVE, never PASS."""

import os
import subprocess
import sys
import tempfile
import unittest

HOST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host")
SCRIPT = os.path.join(HOST_DIR, "features_table.py")
sys.path.insert(0, HOST_DIR)
import features_table  # noqa: E402

PROGS = [(p, fid) for p, fid, _, _ in features_table.CHECKS]


def section(prog, fid, verdict="PASS", rc=None, extra="k=v", feature_lines=1, ended=True):
    rc = features_table.EXIT_FOR[verdict] if rc is None else rc
    s = "=== CRASHLAB BEGIN %s\r\n" % prog
    for _ in range(feature_lines):
        s += "FEATURE %s %s reason=because %s\r\n" % (fid, verdict, extra)
    if ended:
        s += "=== CRASHLAB END %s rc=%d\r\n" % (prog, rc)
    return s


class RunDir:
    def __init__(self, log, status="COMPLETE", dumps="OK"):
        self._t = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._t.name, "features-20261110T000000Z")
        os.makedirs(self.path)
        self.put("serial.log", log)
        self.put("result.txt", "status=%s\nreason=x\n" % status)
        self.put("dumps.txt", "raw_serial_log_sha256=00\noverall=%s\n" % dumps)
        self.put("deploy-manifest.txt", "profile=features\nmutant=none\n")
        self.put("deploy-manifest.sha256", "abcdef0123456789" + "0" * 48 + "\n")

    def put(self, name, text):
        with open(os.path.join(self.path, name), "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def close(self):
        self._t.cleanup()


def all_pass_log():
    return "boot noise\r\n" + "".join(section(p, fid) for p, fid in PROGS) + "=== CRASHLAB DONE rc=0\r\n"


class TestRows(unittest.TestCase):
    def verdicts(self, log, **kw):
        d = RunDir(log, **kw)
        try:
            table, image, problem = features_table.rows(d.path)
        finally:
            d.close()
        return [v for _, v, _, _ in table], [x for _, _, x, _ in table], image

    def test_all_pass(self):
        v, detail, image = self.verdicts(all_pass_log())
        self.assertEqual(v, ["PASS"] * len(PROGS))
        self.assertEqual(detail[0], "reason=because k=v")
        self.assertEqual(image, "profile features, manifest abcdef012345")

    def test_fail_and_not_available_are_kept(self):
        log = section(*PROGS[0], verdict="FAIL") + section(*PROGS[1], verdict="NOT_AVAILABLE") + \
            "".join(section(p, f) for p, f in PROGS[2:])
        v, _, _ = self.verdicts(log)
        self.assertEqual(v[:3], ["FAIL", "NOT_AVAILABLE", "PASS"])

    def test_missing_section_is_inconclusive(self):
        log = "".join(section(p, f) for p, f in PROGS[1:])
        v, detail, _ = self.verdicts(log)
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("no complete BEGIN/END", detail[0])

    def test_unended_section_is_inconclusive(self):
        log = section(*PROGS[0], ended=False)
        v, _, _ = self.verdicts(log)
        self.assertEqual(v, ["INCONCLUSIVE"] * len(PROGS))

    def test_no_feature_line_is_inconclusive(self):
        log = section(*PROGS[0], feature_lines=0) + "".join(section(p, f) for p, f in PROGS[1:])
        v, detail, _ = self.verdicts(log)
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("0 FEATURE lines", detail[0])

    def test_two_feature_lines_are_inconclusive(self):
        log = section(*PROGS[0], feature_lines=2) + "".join(section(p, f) for p, f in PROGS[1:])
        v, _, _ = self.verdicts(log)
        self.assertEqual(v[0], "INCONCLUSIVE")

    def test_wrong_id_is_inconclusive(self):
        log = section(PROGS[0][0], "something_else") + "".join(section(p, f) for p, f in PROGS[1:])
        v, detail, _ = self.verdicts(log)
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("expected %s" % PROGS[0][1], detail[0])

    def test_pass_with_nonzero_exit_is_inconclusive(self):
        log = section(*PROGS[0], verdict="PASS", rc=1) + "".join(section(p, f) for p, f in PROGS[1:])
        v, detail, _ = self.verdicts(log)
        self.assertEqual(v[0], "INCONCLUSIVE")
        self.assertIn("exit code 1", detail[0])

    def test_feature_line_outside_its_section_does_not_count(self):
        log = "FEATURE %s PASS reason=stray\r\n" % PROGS[0][1] + "".join(section(p, f) for p, f in PROGS[1:])
        v, _, _ = self.verdicts(log)
        self.assertEqual(v[0], "INCONCLUSIVE")

    def test_run_not_complete_makes_every_row_inconclusive(self):
        v, detail, _ = self.verdicts(all_pass_log(), status="INCONCLUSIVE")
        self.assertEqual(v, ["INCONCLUSIVE"] * len(PROGS))
        self.assertIn("run status INCONCLUSIVE", detail[0])

    def test_dump_problem_makes_every_row_inconclusive(self):
        v, _, _ = self.verdicts(all_pass_log(), dumps="PROBLEM")
        self.assertEqual(v, ["INCONCLUSIVE"] * len(PROGS))


class TestCli(unittest.TestCase):
    def run_cli(self, log, *extra):
        d = RunDir(log)
        try:
            p = subprocess.run([sys.executable, "-I", SCRIPT, d.path, *extra], capture_output=True, text=True,
                               timeout=30)
        finally:
            d.close()
        return p

    def test_markdown_and_exit_0(self):
        p = self.run_cli(all_pass_log(), "--pending", "secpol:M5")
        self.assertEqual(p.returncode, 0, p.stderr)
        lines = p.stdout.splitlines()
        self.assertEqual(len(lines), 2 + len(PROGS) + 1)
        self.assertIn("| PASS |", lines[2])
        self.assertIn("runs/features-20261110T000000Z", lines[2])
        self.assertIn("https://www.qnx.com/developers/docs/8.0/", lines[2])
        self.assertEqual(lines[-1], "| secpol | not run yet | M5 | - | - |")

    def test_exit_3_when_any_row_inconclusive(self):
        p = self.run_cli("".join(section(p, f) for p, f in PROGS[1:]))
        self.assertEqual(p.returncode, 3)

    def test_every_doc_link_is_on_www_qnx_com(self):
        for _, _, _, pages in features_table.CHECKS:
            for page in pages:
                self.assertTrue((features_table.DOCS + page).startswith("https://www.qnx.com/developers/docs/8.0/"))


if __name__ == "__main__":
    unittest.main()

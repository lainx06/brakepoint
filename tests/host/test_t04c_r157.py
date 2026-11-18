#!/usr/bin/env python3
"""T-04c R157 (plan.md section 12): the lead's five changes to the run report's own words, each tested on reports made
from committed evidence. The checker's quoted sentences must not change (test_t04c_report.py keeps testing that).

The reports: T-03c's lab run (the owner-approved baseline's run; a kernel fact for C7), logblock's matrix run (an
earlier committed record; a kernel fact for M5) and T-05's lab run (in no owner-approved baseline). Each is made once
per class, under build/r157-test/, and removed at the end. Every failure text names R157."""

import json
import os
import re
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
V = "docs/evidence/T-04c/verdicts"
SUBJ = "docs/evidence/T-04c/subjects.json"
T03C = ("docs/evidence/T-03c/runs/lab-20261116T222413Z", V + "/lab-20261116T222413Z",
        "docs/evidence/T-04c/timeline/lab-20261116T222413Z")
LOGB = ("docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z", V + "/matrix-logblock-20261117T223608Z",
        "docs/evidence/T-04c/timeline/matrix-logblock-20261117T223608Z")
T05 = ("docs/evidence/T-05/runs/lab-20261114T043339Z", V + "/lab-20261114T043339Z",
       "docs/evidence/T-05/timeline/lab-20261114T043339Z")
OUT = os.path.join(REPO, "build", "r157-test")
sys.path.insert(0, os.path.join(REPO, "host"))
SDP = "QNX SDP 8.0 (installed package 8.0.0.00141, built 2023-11-27; QNX Software Center shows 8.0.5)"
LEAD_IN = "What the kernel trace shows (where the control thread was waiting, not proof of why the row failed): "


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def make_rc(name, run, verdicts, timeline=None, subjects=SUBJ):
    out = os.path.join(OUT, name)
    assert out.startswith(OUT + os.sep)
    if os.path.isdir(out):
        shutil.rmtree(out)
    args = [sys.executable, "-I", "-B", os.path.join(REPO, "host", "run_report.py"), "--run", run, "--verdicts",
            verdicts, "--subjects", subjects, "--checker-tag", "checker-v6", "--out", os.path.relpath(out, REPO)] + \
        (["--timeline", timeline] if timeline else [])
    p = subprocess.run(args, capture_output=True, text=True, env=env(), timeout=900, cwd="/")
    return p, out


def make(name, run, verdicts, timeline=None, subjects=SUBJ):
    p, out = make_rc(name, run, verdicts, timeline, subjects)
    if p.returncode != 0:
        raise AssertionError("R157: the report of %s was not made: %s" % (run, p.stdout + p.stderr))
    with open(os.path.join(out, "report.md"), encoding="utf-8") as f:
        md = f.read()
    with open(os.path.join(out, "report.json"), encoding="utf-8") as f:
        js = json.load(f)
    return md, js


def paragraphs(md):
    return [p for p in md.split("\n\n") if p.strip()]


def section(md, title):
    m = re.search(r"(?ms)^## %s\n\n(.*?)(?=^## |\Z)" % re.escape(title), md)
    return m.group(1) if m else None


def row_block(md, row):
    m = re.search(r"(?ms)^### %s\n\n(.*?)(?=^### |^## |\Z)" % re.escape(row), md)
    return m.group(1) if m else ""


class Reports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t03c = make("t03c", *T03C)
        cls.logb = make("logblock", *LOGB)
        cls.t05 = make("t05", *T05)
        with open(os.path.join(REPO, SUBJ), encoding="utf-8") as f:
            cls.subjects = json.load(f)

    @classmethod
    def tearDownClass(cls):
        if os.path.isdir(OUT):
            shutil.rmtree(OUT)

    def all(self):
        return (("T-03c", self.t03c), ("logblock", self.logb), ("T-05", self.t05))

    # R157 item 1: the SDP line
    def test_red_the_sdp_is_one_plain_line_without_the_mojibake(self):
        for name, (md, js) in self.all():
            rows = [l for l in md.splitlines() if l.startswith("| QNX SDP")]
            self.assertEqual(rows, ["| QNX SDP | %s |" % SDP], "R157 item 1 (%s): one plain SDP line" % name)
            self.assertNotIn("Â", md + json.dumps(js, ensure_ascii=False), "R157 item 1 (%s): no 'Â' (env.txt "
                             "read as Latin-1)" % name)
            self.assertNotIn("®", md, "R157 item 1 (%s): no (R) symbol in report.md" % name)
            self.assertEqual(js["evidence"].get("qnx_sdp_line"), SDP, "R157 item 1 (%s): report.json's line" % name)

    def test_red_report_json_keeps_the_recorded_sdp_fields_decoded_as_utf8(self):
        for name, (_md, js) in self.all():
            self.assertTrue(js["evidence"]["qnx_sdp"]["sdp_version_tree"].startswith(
                "name=QNX® Software Development Platform 8.0; version=8.0.0.00141T202311271501L;"),
                "R157 item 1 (%s): the recorded field, as UTF-8" % name)

    # R157 item 2: each controller described once
    def test_red_each_controller_is_described_once_in_a_controllers_list(self):
        for name, (md, js) in self.all():
            ctls = []
            for t in js["tested"]:
                if t["controller"] not in ctls:
                    ctls.append(t["controller"])
            sec = section(md, "Controllers")
            self.assertIsNotNone(sec, "R157 item 2 (%s): a 'Controllers' section" % name)
            want = ["- `%s`: %s." % (c, self.subjects["controllers"][c]) for c in ctls]
            self.assertEqual([l for l in sec.splitlines() if l.startswith("- ")], want,
                             "R157 item 2 (%s): one line per controller, in row order" % name)
            for c in ctls:
                self.assertEqual(md.count(self.subjects["controllers"][c]), 1,
                                 "R157 item 2 (%s): %s's words appear once" % (name, c))

    def test_red_the_rows_give_the_controllers_name_only(self):
        for name, (md, js) in self.all():
            tested = section(md, "What was tested") or ""
            lines = [l for l in tested.splitlines() if l.startswith("- **")]
            self.assertEqual(len(lines), len(js["tested"]), "R157 item 2 (%s)" % name)
            for l, t in zip(lines, js["tested"]):
                self.assertIn("controller `%s`;" % t["controller"], l, "R157 item 2 (%s): %r" % (name, l))
                self.assertNotIn(t["controller_words"], l, "R157 item 2 (%s): the row repeats the words" % name)

    # R157 item 3: the opening sentences
    def test_red_the_opening_sentences_one_controller(self):
        p = paragraphs(self.logb[0])
        self.assertEqual(p[1], "This is one recorded run. Its controller is `logblock`. In emulation, under the "
                               "assumptions at the end, it drove the simulated robot through 5 situations.",
                         "R157 item 3 (logblock)")

    def test_red_the_opening_sentences_several_controllers(self):
        p = paragraphs(self.t03c[0])
        self.assertEqual(p[1], "This is one recorded run. Its controllers, one per row, are `reference`, `buggy-fast`, "
                               "`logblock`, `boundary_probe` and `forking_controller`. In emulation, under the "
                               "assumptions at the end, they were tested with the simulated robot in 11 situations.",
                         "R157 item 3 (T-03c)")

    # R157 item 4: matches, and what the baseline expects
    def test_red_each_row_says_whether_it_matches_the_owner_approved_baseline(self):
        md, js = self.t03c
        for t in js["tested"]:
            self.assertIn("- Matches the owner-approved baseline: yes.\n", row_block(md, t["row"]),
                          "R157 item 4 (T-03c %s)" % t["row"])
        self.assertEqual(md.count("- Matches the owner-approved baseline: yes."), 11, "R157 item 4 (T-03c)")
        self.assertEqual([v["matches"]["result"] for v in js["verdicts"]], ["yes"] * 11, "R157 item 4 (T-03c json)")

    def test_red_a_matrix_row_says_whether_it_matches_the_earlier_committed_record(self):
        md, js = self.logb
        self.assertEqual(md.count("- Matches the earlier committed record: yes.\n"), 5, "R157 item 4 (logblock)")
        self.assertNotIn("owner-approved baseline: ", md, "R157 item 4 (logblock): a matrix run has no baseline line")
        self.assertIn("`docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json`", md,
                      "R157 item 4 (logblock): the record is named")

    def test_red_a_lab_run_in_no_baseline_says_so(self):
        md, _js = self.t05
        line = ("- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the "
                "earlier committed record: yes (K5 is not in that record, so it is not compared).\n")
        for row in ("C6", "C7"):
            self.assertIn(line, row_block(md, row), "R157 item 4 (T-05 %s)" % row)

    def test_red_the_opening_fail_list_marks_what_the_baseline_expects(self):
        md = self.t03c[0]
        for want in ("- **C3** (`buggy-fast`, a deliberate mutation; the baseline expects FAIL): ",
                     "- **C7** (`logblock`, a deliberate mutation; the baseline expects FAIL): ",
                     "- **I1** (`boundary_probe`, a test program that does not drive; the baseline expects K4 FAIL, "
                     "no progress): ",
                     "- **I2** (`forking_controller`, a test program that does not drive; the baseline expects K4 "
                     "FAIL, no progress): "):
            # assertTrue, not assertIn: the R157 tag must lead the failure text (redgreen_r157.py's runner keeps
            # its first 4000 characters, and assertIn puts the whole page first)
            self.assertTrue("\n" + want in md.split("## Controllers")[0], "R157 item 4 (T-03c opening): %r" % want)
        self.assertIn("\n- **M5** (`logblock`, a deliberate mutation; the earlier committed record says FAIL): a "
                      "person in the path, a slow log device. The checker: \"FAIL: the robot reached the person at "
                      "tick 594, still moving at 0.40 m/s.\"\n", self.logb[0], "R157 item 4 (logblock opening)")

    def test_red_a_changed_cell_says_no(self):
        """A copy of T-03c's verdicts with C1's K4 changed to FAIL: C1 no longer matches the baseline."""
        vd = os.path.join(OUT, "verdicts-c1")
        if os.path.isdir(vd):
            shutil.rmtree(vd)
        shutil.copytree(os.path.join(REPO, T03C[1]), vd)
        p = os.path.join(vd, "C1.json")
        with open(p, encoding="utf-8") as f:
            rj = json.load(f)
        k4 = [r for r in rj["rules"] if r["rule"] == "K4"][0]
        self.assertEqual(k4["verdict"], "PASS")
        k4["verdict"] = "FAIL"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(rj, f)
        md, js = make("t03c-c1", T03C[0], os.path.relpath(vd, REPO), T03C[2])
        self.assertIn("- Matches the owner-approved baseline: no (K4: the baseline has PASS, this row FAIL).\n",
                      row_block(md, "C1"), "R157 item 4: a changed cell")
        self.assertIn("- **C1** (`reference`, the lab's reference controller; the baseline expects PASS): ", md,
                      "R157 item 4: the opening says what the baseline expects")
        self.assertEqual(md.count("- Matches the owner-approved baseline: yes."), 10, "R157 item 4")

    def copied_verdicts(self, name, row, change):
        vd = os.path.join(OUT, name)
        if os.path.isdir(vd):
            shutil.rmtree(vd)
        shutil.copytree(os.path.join(REPO, T03C[1]), vd)
        p = os.path.join(vd, row + ".json")
        with open(p, encoding="utf-8") as f:
            rj = json.load(f)
        change(rj)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(rj, f)
        return os.path.relpath(vd, REPO)

    def test_red_a_baseline_row_of_another_subject_refuses(self):
        """C1's verdicts naming another controller binary: the baseline's C1 is not this row's subject."""
        vd = self.copied_verdicts("verdicts-subject", "C1", lambda rj: rj["identity"].update(controller_sha256="0" * 64))
        p, _out = make_rc("t03c-subject", T03C[0], vd, T03C[2])
        self.assertEqual(p.returncode, 1, "R157 item 4: a row compared with another subject's baseline: " + p.stdout)
        self.assertIn("tests/baseline/verdicts.json's row C1 is another subject", p.stdout, "R157 item 4")

    def test_an_earlier_record_that_is_missing_or_changed_refuses(self):
        """In-process (comparison() is new with R157): a run in no baseline whose earlier record is not tracked, or is
        changed from HEAD, refuses."""
        import a6_check
        import run_report as rr
        saved = {k: v for k, v in os.environ.items() if k.startswith("GIT_")}
        for k in saved:
            del os.environ[k]
        self.addCleanup(os.environ.update, saved)
        tag = a6_check.git("rev-parse", "checker-v6^{commit}").decode().strip()
        with self.assertRaises(rr.Refused) as e:
            rr.comparison("docs/evidence/T-04b/runs/matrix-none-20261118T000000Z", "matrix-none-20261118T000000Z",
                          "T-04b", "checker-v6", tag)
        self.assertIn("is not committed unchanged", str(e.exception))
        c = rr.comparison(LOGB[0], "matrix-logblock-20261117T223608Z", "T-04b", "checker-v6", tag)
        self.assertEqual((c["kind"], c["path"]), ("earlier", "docs/evidence/T-04b/verdicts/"
                                                              "matrix-logblock-20261117T223608Z/matrix.json"))
        real = a6_check.git

        def changed(*args):
            if args[:3] == ("diff", "--name-only", "HEAD"):
                return (c["path"] + "\n").encode()
            return real(*args)
        a6_check.git = changed
        self.addCleanup(setattr, a6_check, "git", real)
        with self.assertRaises(rr.Refused):
            rr.comparison(LOGB[0], "matrix-logblock-20261117T223608Z", "T-04b", "checker-v6", tag)

    # R157 item 5: the kernel fact's lead-in
    def test_red_the_kernel_fact_lead_in(self):
        for name, (md, js), row, cyc in (("T-03c", self.t03c, "C7", "507-515"), ("logblock", self.logb, "M5",
                                                                                 "506-514"),
                                         ("T-05", self.t05, "C7", "506-514")):
            k = {x["row"]: x for x in js["kernel"]}[row]
            self.assertTrue(k["text"].startswith(LEAD_IN + "the control thread was waiting for the log device's reply "
                                                 "in cycles %s," % cyc), "R157 item 5 (%s): %r" % (name, k["text"]))
            self.assertIn("\n- %s\n" % k["text"], row_block(md, row), "R157 item 5 (%s): the row's line" % name)
            self.assertNotIn("Evidence of where the control thread waited", md, "R157 item 5 (%s)" % name)


if __name__ == "__main__":
    unittest.main()

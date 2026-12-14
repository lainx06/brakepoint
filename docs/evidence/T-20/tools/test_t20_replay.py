"""T-20 item 2 (NEXT 140; R423, R424 items 1-2): docs/evidence/T-20/replay_page.py and the page it wrote, in Python only
(host-test stays Python-only, Q78-4; the page's script under nodejs is page_check.py's, run by hand into
r424/page-check.txt). The committed page is what the script writes again, byte for byte; the generator's two tables
hold K1-K4 again after every call, written or refused; the page names nothing outside itself and holds f1's checker-v8
verdicts and titles, rows C6 then C7, and the name Brakepoint in its <title> and header only. Planted reds: a heading
missing from the checker's report, a heading twice, a file the script does not write in its work folder, a build holding
the old name a third time, a build without the <title> text (each refused, no page written), a network reference
(OFFLINE's patterns count it)."""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.dirname(HERE))
import page_check  # noqa: E402
import replay_page as R  # noqa: E402

H = R.hero_page
PAGE = os.path.join(REPO, page_check.PAGE)
K1_K4 = ["K1", "K2", "K3", "K4"]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Replay(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        self.cwd = os.getcwd()
        self.out = os.path.join(self.d, "hero.html")
        self.work = os.path.join(self.d, "work")
        self.build_file = os.path.join(self.d, "build.html")

    def build(self):
        """The script's printing is kept (self.said), off the test runner's output."""
        self.said = io.StringIO()
        with contextlib.redirect_stdout(self.said), contextlib.redirect_stderr(self.said):
            return R.main(["--out", self.out, "--work", self.work, "--build", self.build_file])

    def restored(self):
        self.assertEqual((sorted(H.RULE_TITLES), sorted(H.RULE_BROKEN)), (K1_K4, K1_K4), "the tables were left changed")
        self.assertEqual(os.getcwd(), self.cwd, "the working folder was left changed")

    def plant_headings(self, old, new):
        with open(os.path.join(REPO, R.HEADINGS), encoding="utf-8") as f:
            s = f.read()
        self.assertEqual(s.count(old), 1)
        p = os.path.join(self.d, "C7.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, new))
        saved = R.HEADINGS
        R.HEADINGS = p          # absolute: os.path.join(REPO, p) is p
        self.addCleanup(setattr, R, "HEADINGS", saved)

    def test_page_is_written_again_the_same(self):
        self.assertEqual(self.build(), 0)
        self.assertEqual(sha(self.out), sha(PAGE), "the committed page is not what the script writes")
        self.restored()

    def test_page_data(self):
        with open(PAGE, encoding="utf-8") as f:
            d = page_check.data_of(f.read())
        self.assertEqual((d["run"], [r["row"] for r in d["rows"]], d["checker"]),
                         (os.path.basename(R.RUN), ["C6", "C7"], "checker-v8"))
        self.assertIn("in emulation", d["footer"])
        self.assertIn("checker-v8", d["footer"])
        heads = R.headings()
        for r in d["rows"]:
            with open(os.path.join(REPO, R.VERDICTS, r["row"] + ".json"), encoding="utf-8") as f:
                want = [(x["rule"], x["verdict"]) for x in json.load(f)["rules"]]
            self.assertEqual([(x["rule"], x["verdict"]) for x in r["rules"]], want, r["row"])
            self.assertEqual([x["title"] for x in r["rules"]], [heads[x["rule"]][0] for x in r["rules"]], r["row"])

    def test_page_name(self):
        with open(PAGE, encoding="utf-8") as f:
            html = f.read()
        self.assertEqual((re.findall(r"<title>(.*?)</title>", html), html.count("Crash-Test Lab")), (["Brakepoint"], 0))
        self.assertEqual(html.count('L.text("header","name",48,62,"Brakepoint",'), 1)

    def plant_build(self, change):
        real = H.build_html
        H.build_html = lambda data: change(real(data))
        self.addCleanup(setattr, H, "build_html", real)

    def test_old_name_a_third_time(self):
        self.plant_build(lambda html: html.replace("</body>", "<p>Crash-Test Lab</p></body>", 1))
        self.assertEqual(self.build(), 2)
        self.assertIn("'Crash-Test Lab' left in the page: 1 (wanted 0)", self.said.getvalue())
        self.assertFalse(os.path.exists(self.out), "a page was written")
        self.restored()

    def test_title_text_missing(self):
        self.plant_build(lambda html: html.replace("<title>Crash-Test Lab</title>", "<title>Lab</title>"))
        self.assertEqual(self.build(), 2)
        self.assertIn("0 time(s) in the build (wanted 1)", self.said.getvalue())
        self.assertFalse(os.path.exists(self.out), "a page was written")
        self.restored()

    def test_page_names_nothing_outside(self):
        with open(PAGE, encoding="utf-8") as f:
            html = f.read()
        self.assertEqual({p: len(re.findall(p, html, re.I)) for p in page_check.NET},
                         {p: 0 for p in page_check.NET})

    def test_network_reference_is_counted(self):
        planted = '<img src="https://example.invalid/a.png"><link rel="stylesheet" href="x.css">'
        self.assertGreaterEqual(sum(len(re.findall(p, planted, re.I)) for p in page_check.NET), 3)

    def test_heading_missing(self):
        self.plant_headings("## K7 No obstacle contact\n", "## No obstacle contact\n")
        self.assertEqual(self.build(), 2)
        self.assertIn("has no heading of K7: refused", self.said.getvalue())
        self.assertFalse(os.path.exists(self.out), "a page was written")
        self.restored()

    def test_heading_twice(self):
        self.plant_headings("## K6 Refused messages\n", "## K6 Refused messages\n## K6 Refused messages\n")
        with self.assertRaises(SystemExit):
            self.build()
        self.assertFalse(os.path.exists(self.out), "a page was written")
        self.restored()

    def test_stranger_in_work_folder(self):
        os.makedirs(self.work)
        with open(os.path.join(self.work, "notes.txt"), "w") as f:
            f.write("not the script's\n")
        self.assertEqual(self.build(), 2)
        self.assertIn("holds files this script does not write (notes.txt): refused", self.said.getvalue())
        self.assertFalse(os.path.exists(self.out), "a page was written")
        self.assertTrue(os.path.exists(os.path.join(self.work, "notes.txt")), "a file the script did not write is gone")
        self.restored()


if __name__ == "__main__":
    unittest.main()

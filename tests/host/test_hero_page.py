"""T-05 scope 3 and 5: host/hero_page.py, the hero page generator (rulings R67, R68, R70 Q9 and Q10), on the committed
evidence of capture trial 2 (docs/evidence/T-05: runs/, verdicts/, timeline/ of lab-20261114T043339Z) and on edited
copies of it.

- The output is deterministic: the same inputs give the same bytes; no clock, no absolute path, no network
  reference, no library.
- It shows the checker's verdicts exactly as its JSON says, and only PASS / FAIL / INCONCLUSIVE as verdict words;
  it lands on the checker's K2 first break tick; the stopping line comes from the checker's K2 numbers.
- The kernel lane of a row is in the page only when that row's trace is complete, its cross-check says AGREE and
  its conditions passed; otherwise the page carries an INCONCLUSIVE notice with the reason and no lane data.
- Readability guards: no font size under 22 px on the 1920x1080 stage, every text colour at least 7:1 against its
  background, no size set from the script.
What the page looks like in a browser is not tested here (this machine has none): UNVERIFIED until the owner opens it.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import hero_page  # noqa: E402

RUN = "lab-20261114T043339Z"
EV = os.path.join(REPO, "docs", "evidence", "T-05")
RUN_DIR = os.path.join(EV, "runs", RUN)
TL = os.path.join(EV, "timeline", RUN)
VER = os.path.join(EV, "verdicts", RUN)
PAGE = os.path.join(EV, "hero", "hero.html")
SCRIPT = os.path.join(REPO, "host", "hero_page.py")
BANNED = ("safe", "secure", "guaranteed", "guarantee", "certified", "real-time", "realtime", "proven", "verified",
          "compliant", "no bugs")
BASE = {}


def setUpModule():
    BASE["data"] = hero_page.load(RUN_DIR, ["C7", "C6"], VER, TL, "checker-v1")
    BASE["html"] = hero_page.build_html(BASE["data"])


def page_data(html):
    return json.loads(re.search(r"<script>var DATA=(.*?);</script>", html, re.S).group(1).replace("<\\/", "</"))


def timeline_copy(edit):
    """A copy of the timeline folder's small files (not the filtered texts), edited by `edit(folder)`."""
    root = tempfile.mkdtemp()
    for name in os.listdir(TL):
        if name.endswith((".align.json", ".crosscheck.txt")) or name == "decode.txt":
            shutil.copy2(os.path.join(TL, name), os.path.join(root, name))
    edit(root)
    return root


def replace_in(folder, name, old, new):
    path = os.path.join(folder, name)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    assert text.count(old) == 1, (name, old, text.count(old))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace(old, new))


def luminance(colour):
    v = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


class TestDeterminism(unittest.TestCase):
    def test_the_same_inputs_give_the_same_bytes(self):
        again = hero_page.build_html(hero_page.load(RUN_DIR, ["C7", "C6"], VER, TL, "checker-v1"))
        self.assertTrue(BASE["html"])
        self.assertEqual(again, BASE["html"])

    def test_the_committed_page_is_what_the_program_writes(self):
        with open(PAGE, encoding="utf-8", newline="") as f:
            committed = f.read()
        self.assertTrue(committed)
        self.assertEqual(committed, BASE["html"])

    def test_the_cli_writes_the_same_file_from_another_folder(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "hero.html")
            p = subprocess.run([sys.executable, "-I", SCRIPT, "--run", os.path.relpath(RUN_DIR, d), "--rows", "C7,C6",
                                "--verdicts", VER, "--timeline", TL, "--out", out, "--checker-label", "checker-v1"],
                               capture_output=True, text=True, timeout=120, cwd=d)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(out, encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), BASE["html"])
            self.assertRegex(p.stdout, r"^wrote hero\.html \(\d+ bytes, sha256 [0-9a-f]{64}\)\n$")

    def test_no_clock_no_path_no_network_no_library(self):
        html = BASE["html"]
        # the two home-folder prefixes are put together here so that this file itself passes host/a5-check.sh
        for needle in (REPO, os.path.expanduser("~"), "/" + "home" + "/", "/" + "Users" + "/", "http:", "https:", "//",
                       "@import", "url(",
                       "src=", "<link", "<img", "<iframe", "Date(", "Math.random", "fetch(", "XMLHttpRequest",
                       "localStorage", "import("):
            self.assertNotIn(needle, html.replace("</", "<"), needle)
        with open(SCRIPT, encoding="utf-8") as f:
            source = f.read()
        self.assertEqual(sorted(set(re.findall(r"(?m)^(?:import|from) (\w+)", source))),
                         ["argparse", "evidence", "hashlib", "json", "os", "re", "sys"])
        for name in ("datetime", "time.", "random.", "subprocess", "socket", "urllib", "sim_core", "sim_model",
                     "a6_check", "rules.py", "check.py"):
            self.assertNotIn(name, source.split('"""', 2)[2], name)


class TestWhatItShows(unittest.TestCase):
    def test_the_verdicts_are_the_checkers(self):
        data = page_data(BASE["html"])
        self.assertEqual([r["row"] for r in data["rows"]], ["C7", "C6"])
        for row in data["rows"]:
            with open(os.path.join(VER, "%s.json" % row["row"]), encoding="utf-8") as f:
                verdict = json.load(f)
            self.assertEqual([(r["rule"], r["verdict"], r["sentence"]) for r in row["rules"]],
                             [(r["rule"], r["verdict"], r["sentence"]) for r in verdict["rules"]])
            self.assertEqual(row["assumptions"], [[a["name"], a["value"]] for a in verdict["assumptions"]])
            self.assertEqual(row["timing"], "in emulation, under these assumptions")
            for r in verdict["rules"]:
                self.assertIn(json.dumps(r["sentence"]), BASE["html"])
        c7, c6 = data["rows"]
        self.assertEqual((c7["worst"], c6["worst"]), ("FAIL", "PASS"))
        self.assertEqual([r["verdict"] for r in c7["rules"]], ["FAIL", "FAIL", None, "PASS"])
        self.assertEqual([r["verdict"] for r in c6["rules"]], ["PASS", "PASS", None, "PASS"])
        self.assertEqual((c7["headline"], c6["headline"]), ("K2", "K2"))

    def test_only_the_three_verdict_words(self):
        data = page_data(BASE["html"])
        for row in data["rows"]:
            self.assertIn(row["worst"], ("PASS", "FAIL", "INCONCLUSIVE"))
            for r in row["rules"]:
                self.assertIn(r["verdict"], ("PASS", "FAIL", "INCONCLUSIVE", None))
        text = re.sub(r"<script>var DATA=.*?;</script>", "", BASE["html"], flags=re.S)
        self.assertEqual(set(re.findall(r"\b(?:PASS|FAIL|INCONCLUSIVE|PASSED|FAILED|ERROR|PROVEN|VERIFIED|OK)\b", text)),
                         {"PASS", "FAIL", "INCONCLUSIVE"})

    def test_the_worst_word_rule(self):
        def rules(*words):
            return [{"verdict": w} for w in words]
        self.assertEqual(hero_page.worst(rules("PASS", None, "PASS")), "PASS")
        self.assertEqual(hero_page.worst(rules("PASS", "INCONCLUSIVE", "PASS")), "INCONCLUSIVE")
        self.assertEqual(hero_page.worst(rules("PASS", "INCONCLUSIVE", "FAIL")), "FAIL")
        self.assertEqual(hero_page.worst(rules(None, None)), "INCONCLUSIVE")      # nothing judged is never PASS

    def test_no_claim_word(self):
        low = BASE["html"].lower()
        for word in BANNED:
            self.assertIsNone(re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(word), low), word)

    def test_the_jump_and_the_stopping_line_come_from_the_checkers_numbers(self):
        c7, c6 = BASE["data"]["rows"]
        with open(os.path.join(VER, "C7.json"), encoding="utf-8") as f:
            k2 = next(r for r in json.load(f)["rules"] if r["rule"] == "K2")
        self.assertEqual(c7["jump"], k2["facts"]["first_break_tick"])
        self.assertEqual(c7["jump"], 510)
        self.assertEqual(c7["line_um"], 9000000 - (k2["facts"]["first_break_gap_um"] +
                                                   k2["facts"]["first_break_shortfall_um"]))
        self.assertEqual((c7["line_um"], c7["line_tick"], c7["line_v"]), (7960000, 510, 2000000))
        with open(os.path.join(VER, "C6.json"), encoding="utf-8") as f:
            k2 = next(r for r in json.load(f)["rules"] if r["rule"] == "K2")
        self.assertEqual(c6["jump"], k2["facts"]["smallest_slack_tick"])
        self.assertEqual(c6["line_um"], c6["x"][c6["line_tick"]] + k2["facts"]["smallest_slack_um"])
        self.assertEqual(c6["line_v"], 2000000)
        self.assertEqual(c6["line_um"], c7["line_um"])          # the same speed, the same person: the same line

    def test_the_chain_is_the_checkers(self):
        c7 = BASE["data"]["rows"][0]
        self.assertEqual(c7["chain"], [
            "Rule K2 (Stops within the envelope) broke at tick 510.",
            "Last command accepted before that: tick 505, 2000 mm/s.",
            "The robot then: front at 7970 mm, 2000 mm/s, lidar reporting 1070 mm.",
            "Braking started: tick 515.",
            "Log write waiting for its reply at that tick: 53 bytes, accepted at tick 506, replied at tick 514 "
            "(listed by the checker as a fact, not as the cause)."])
        self.assertEqual(BASE["data"]["rows"][1]["chain"], [])

    def test_the_plant_is_the_runs(self):
        c7, c6 = BASE["data"]["rows"]
        self.assertEqual((len(c7["x"]), len(c7["v"]), c7["ticks"]), (701, 701, 700))
        self.assertEqual((c7["x"][510], c7["v"][510], c7["x"][594], c7["contact"]), (7970000, 2000000, 9002000, 594))
        self.assertEqual((c6["contact"], c6["x"][700], c6["person_um"], c6["appear"]), (None, 8880000, 9000000, 300))
        self.assertEqual((c7["controller"], c7["mutation"], c7["log_latency"], c6["log_latency"]),
                         ("logblock", "a deliberate mutation", 8, 0))

    def test_the_kernel_lane_and_the_blocked_write(self):
        c7, c6 = BASE["data"]["rows"]
        self.assertTrue(c7["kernel"]["ok"] and c6["kernel"]["ok"])
        self.assertEqual([(b["accept"], b["reply"], b["bytes"]) for b in c7["kernel"]["blocks"]],
                         [(4, 12, 56), (506, 514, 53)])
        block = c7["kernel"]["blocks"][1]
        self.assertTrue(506000 <= block["from"] < 507000 and 514000 <= block["to"] < 515000)
        self.assertTrue(block["accept"] <= c7["jump"] < block["reply"])
        self.assertEqual(c6["kernel"]["blocks"], [])
        self.assertEqual(c7["kernel"]["path"], "/dev/sim/log")
        self.assertEqual(c7["kernel"]["tolerated"], 1)
        self.assertTrue(any(n.startswith("send not delivered, tolerated (R74): ") for n in c7["kernel"]["notes"]))
        for lane in ("control", "simd"):
            iv = c7["kernel"]["lanes"][lane]
            # in order and never overlapping; an interval shorter than a thousandth of a tick has equal ends
            self.assertTrue(all(a <= b for a, b, _ in iv) and all(x[1] <= y[0] for x, y in zip(iv, iv[1:])))
            self.assertTrue(all(0 <= s < len(hero_page.STATES) for _, _, s in iv))

    def test_the_labels_r68(self):
        html = BASE["html"]
        for text in ("Plant trace recorded by simd", "verdict by the checker, checker-v1",
                     "kernel events recorded by QNX tracelogger, decoded by QNX traceprinter",
                     "in emulation, under these assumptions", "a deliberate mutation",
                     "simplified one-dimensional software-in-the-loop test plant", "QEMU 8.2.2", "TCG"):
            self.assertIn(text, html)
        foot = re.search(r'<div id="foot">(.*?)</div>', html).group(1)
        self.assertNotIn("Ubuntu", foot)                        # R70 Q10: the host's details only in the closed section
        self.assertIn("Ubuntu", re.search(r'<div id="more">(.*?)</div></div>\n<script>', html, re.S).group(1))
        self.assertIn("#more{", html)
        self.assertRegex(html, r"#more\{[^}]*display:none")


class TestKernelLaneOnlyWhenTheRecordsAgree(unittest.TestCase):
    """R67, R72: no lane without a complete trace, an AGREE and passed conditions; the page then says INCONCLUSIVE."""

    def without_lane(self, edit, needle, row="C7"):
        folder = timeline_copy(edit)
        self.addCleanup(shutil.rmtree, folder)
        data = hero_page.load(RUN_DIR, ["C7", "C6"], VER, folder, "checker-v1")
        shown = next(r for r in data["rows"] if r["row"] == row)
        other = next(r for r in data["rows"] if r["row"] != row)
        self.assertFalse(shown["kernel"]["ok"])
        self.assertIn(needle, shown["kernel"]["reason"])
        self.assertNotIn("lanes", shown["kernel"])
        self.assertNotIn("blocks", shown["kernel"])
        self.assertTrue(other["kernel"]["ok"])
        html = hero_page.build_html(data)
        self.assertEqual(len(page_data(html)["rows"]), 2)
        self.assertIn("INCONCLUSIVE: the kernel trace of this row is not shown. ", html)
        self.assertEqual(shown["worst"], BASE["data"]["rows"][0 if row == "C7" else 1]["worst"])   # the verdict stands
        return shown

    def test_a_disagreement(self):
        """The stop state's own report (before R74) in the place of today's: DISAGREE, so no lane."""
        self.without_lane(lambda d: shutil.copy2(os.path.join(TL, "before-r74", "C7.crosscheck.txt"),
                                                 os.path.join(d, "C7.crosscheck.txt")),
                          "the kernel trace and simd's LOG lines do not agree (crosscheck: DISAGREE)")

    def test_an_incomplete_trace(self):
        def edit(d):
            with open(os.path.join(d, "C7.crosscheck.txt"), "w", encoding="utf-8") as f:
                f.write("kernel trace of row C7\ntrace: INCONCLUSIVE: the CONTROL buffer numbers are not consecutive\n"
                        "A2 INCONCLUSIVE: no tick alignment\n")
        self.without_lane(edit, "trace: INCONCLUSIVE: the CONTROL buffer numbers are not consecutive")

    def test_a_failed_condition(self):
        self.without_lane(lambda d: replace_in(d, "C7.crosscheck.txt", "A4 PASS block_covers_break",
                                               "A4 FAIL block_covers_break"),
                          "a condition of the trace check did not pass (A4 FAIL block_covers_break")
        self.without_lane(lambda d: replace_in(d, "C6.crosscheck.txt", "A2 PASS", "A2 FAIL"),
                          "a condition of the trace check did not pass (A2 FAIL", row="C6")

    def test_a_missing_alignment_file(self):
        self.without_lane(lambda d: os.remove(os.path.join(d, "C7.align.json")), "the row has no alignment file")

    def test_files_that_do_not_belong_together_are_refused(self):
        cases = [
            (lambda d: replace_in(d, "C7.align.json", '"crosscheck": "AGREE"', '"crosscheck": "DISAGREE"'),
             "the alignment file of row C7 is not about this run, this trace or these LOG lines"),
            (lambda d: replace_in(d, "C7.align.json", '"serial_log_sha256": "0796', '"serial_log_sha256": "1796'),
             "the alignment file of row C7 is not about this run"),
            (lambda d: replace_in(d, "C7.align.json", '{"bytes":53,"done_tick":514', '{"bytes":53,"done_tick":515'),
             "these LOG lines"),
            (lambda d: replace_in(d, "C7.crosscheck.txt", "decoded text sha256: 0", "decoded text sha256: 1"),
             "this trace"),
            (lambda d: shutil.copy2(os.path.join(TL, "C6.align.json"), os.path.join(d, "C7.align.json")),
             "the alignment file of row C7 is not about"),
            (lambda d: replace_in(d, "C7.align.json", '"lanes": {', '"lines": {'),
             "is not what host/ktrace.py writes"),
        ]
        for edit, needle in cases:
            with self.subTest(needle=needle):
                folder = timeline_copy(edit)
                self.addCleanup(shutil.rmtree, folder)
                with self.assertRaises(hero_page.Refused) as c:
                    hero_page.load(RUN_DIR, ["C7", "C6"], VER, folder, "checker-v1")
                self.assertIn(needle, str(c.exception))

    def test_a_verdict_of_another_run_is_refused_and_nothing_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("C6.json", "C7.json"):
                shutil.copy2(os.path.join(VER, name), os.path.join(d, name))
            replace_in(d, "C7.json", '"run": "%s"' % RUN, '"run": "lab-20261114T041215Z"')
            out = os.path.join(d, "hero.html")
            p = subprocess.run([sys.executable, "-I", SCRIPT, "--run", RUN_DIR, "--rows", "C7,C6", "--verdicts", d,
                                "--timeline", TL, "--out", out], capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
            self.assertIn("hero_page: the verdict file of row C7 is not about this run's serial.log", p.stdout)
            self.assertFalse(os.path.exists(out))
            p = subprocess.run([sys.executable, "-I", SCRIPT, "--run", RUN_DIR, "--rows", "C7,C7", "--verdicts", VER,
                                "--timeline", TL, "--out", out], capture_output=True, text=True, timeout=120)
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
            self.assertFalse(os.path.exists(out))


class TestReadability(unittest.TestCase):
    """Guards, not intentions (plan section 6.2): they fail mechanically."""

    def setUp(self):
        self.css = re.search(r"<style>(.*?)</style>", BASE["html"], re.S).group(1)
        self.js = re.findall(r"<script>(.*?)</script>", BASE["html"], re.S)[1]

    def test_no_font_under_the_minimum(self):
        sizes = [int(x) for x in re.findall(r"font-size:\s*(\d+)px", self.css)]
        self.assertGreaterEqual(len(sizes), 10)
        self.assertGreaterEqual(min(sizes), hero_page.MIN_FONT_PX)
        self.assertEqual(hero_page.MIN_FONT_PX, 22)
        self.assertEqual(re.findall(r"font-size:\s*[\d.]+(?!\d|px)\w*", self.css), [])       # no em, rem or percent
        self.assertIn("svg text{font-size:22px", self.css)
        for needle in ("font-size", "fontSize", "font:", ".font"):
            self.assertNotIn(needle, self.js)                                                # sizes come from the CSS only
        self.assertIn("width:1920px;height:1080px", self.css)
        self.assertEqual(hero_page.STAGE, (1920, 1080))

    def test_every_text_colour_has_contrast_7_against_its_background(self):
        root = dict(re.findall(r"--([a-z]+):(#[0-9a-f]{6});", re.search(r":root\{(.*?)\}", self.css).group(1)))
        self.assertEqual(root, hero_page.PALETTE)
        for fg, bg in hero_page.TEXT_PAIRS:
            with self.subTest(pair=(fg, bg)):
                self.assertGreaterEqual(contrast(root[fg], root[bg]), 7.0)
        self.assertLess(contrast("#ff5a4f", root["bg"]), 7.0)       # the guard can fail: the line's red is not for text
        # every colour the CSS gives to text is the foreground of a listed pair
        text_colours = set(re.findall(r"(?<![-\w])color:var\(--([a-z]+)\)", self.css)) | \
            set(re.findall(r"fill:var\(--([a-z]+)\)", self.css))
        self.assertTrue(text_colours)
        self.assertLessEqual(text_colours, {fg for fg, _ in hero_page.TEXT_PAIRS})
        used = set(re.findall(r"var\(--([a-z]+)\)", self.css + self.js))
        self.assertLessEqual(used, set(root))

    def test_nothing_is_shown_only_on_hover_and_the_state_is_in_the_fragment(self):
        self.assertNotIn(":hover", self.css)
        self.assertNotIn("title=", BASE["html"].split("<body>")[1].split("<script>")[0])
        self.assertNotIn("mouseover", self.js)
        self.assertIn('"#row="+S.mode+"&tick="+S.tick', self.js)
        for key in ('" "', '"ArrowRight"', '"ArrowLeft"', '"f"', '"b"'):
            self.assertIn("e.key===" + key, self.js)


if __name__ == "__main__":
    unittest.main()

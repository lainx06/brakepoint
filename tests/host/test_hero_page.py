"""T-05 scope 3 and 5: host/hero_page.py, the hero page generator (rulings R67, R68, R70 Q9 and Q10, and R78 with the
answers Q78-1 .. Q78-6), on the committed evidence of capture trial 2 (docs/evidence/T-05: runs/, verdicts/,
timeline/ of lab-20261114T043339Z) and on edited copies of it. Python only; what the page's script does with this
data at every tick is tested under nodejs by `make hero-test` (tests/hero).

- The output is deterministic: the same inputs give the same bytes; no clock, no absolute path, no network
  reference, no library.
- It shows the checker's verdicts exactly as its JSON says, and only PASS / FAIL / INCONCLUSIVE as verdict words.
- R78: everything that appears at a tick (the findings, the flags, the "brake by here" marker, the braking tick,
  the whole-run strip, the comparison clauses, the demo schedule) is in the data block with its tick and comes from
  the records; the comparison wording says only what plan section 14.1 confirmed.
- The kernel lane of a row is in the page only when that row's trace is complete, its cross-check says AGREE and
  its conditions passed; otherwise the page carries an INCONCLUSIVE notice with the reason and no lane data.
- Readability guards (R78): no font size under 20 px on the 1920x1080 stage, key numbers 56 px, tabular figures,
  R78's palette, every text colour at least 7:1 against its background, transitions on opacity only and at most
  300 ms.
What the page looks like in a browser is not tested here (this machine has none): UNVERIFIED until it is seen.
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
                         ("logblock", "a controller broken on purpose", 8, 0))      # R78 item 3: the plain label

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
            self.assertTrue(all(0 <= s < len(hero_page.CLASSES) for _, _, s in iv))
        # R78 item 3, Q78-5: running, waiting for log reply, sleeping, brief waits; never more of "waiting for log
        # reply" than the control thread's own log writes
        self.assertEqual(hero_page.CLASSES, ["run", "logwait", "sleep", "brief"])
        for row, spans in ((c7, [(4, 12), (506, 514)]), (c6, [(5, 5), (499, 499)])):
            self.assertEqual([(a // 1000, b // 1000) for a, b, s in row["kernel"]["lanes"]["control"] if s == 1], spans)
            self.assertEqual([s[:2] for s in row["kernel"]["sends"]], [list(x) for x in spans])
            self.assertEqual(sorted({s for _, _, s in row["kernel"]["lanes"]["control"]}), [0, 1, 2, 3])
            self.assertEqual(sorted({s for _, _, s in row["kernel"]["lanes"]["simd"]}), [0, 2, 3])
        self.assertEqual((c7["kernel"]["cover"]["control"][0], c6["kernel"]["cover"]["control"][0]), (1515, 1497))
        self.assertEqual([b["label"] for b in c7["kernel"]["blocks"]], ["8 ticks · 80 ms of simulated time"] * 2)

    def test_the_labels_r68_as_r78_places_them(self):
        html = BASE["html"]
        main = html.split('<div id="ev"')[0]
        panel = re.search(r'<div id="ev" class="fade">(.*?)</div></div>\n<script>', html, re.S).group(1)
        # on the main view (R78 items 1 and 3, Q78-6)
        for text in ('<div id="title">Crash-Test Lab</div>',
                     "A recorded QNX test run, in emulation: a person steps out in front of a warehouse robot driven by "
                     "logblock, a controller broken on purpose.",
                     "QNX kernel trace: what the controller was doing",
                     '<div id="foot">Recorded in emulation (QEMU, TCG) · checker-v1 · press E for evidence</div>',
                     "Running", "Waiting for log reply", "Sleeping between cycles",
                     "Brief waits (ready, sending, short device replies)", "No trace coverage",
                     "recorded tick · simulated seconds"):
            self.assertIn(text, main)
        self.assertNotIn("Ubuntu", main)                        # R70 Q10: the host's details only in the closed panel
        self.assertNotIn("deliberate mutation", html)           # R78 item 3 replaces the label
        # in the evidence panel (R68, R78 item 6): sources, the checker's chain and K1-K4, assumptions, hashes
        for text in ("Plant trace recorded by simd", "Verdict by the checker, checker-v1",
                     "Kernel events recorded by QNX tracelogger, decoded by QNX traceprinter",
                     "in emulation, under these assumptions", "simplified one-dimensional software-in-the-loop test plant",
                     "QEMU emulator version 8.2.2", "Ubuntu", "Evidence: the whole-run record",
                     "Rule K2 (Stops within the envelope) broke at tick 510.", "K1 No contact", "K4 Progress",
                     "from the recorded speed", BASE["data"]["sources"]["serial_log"],
                     BASE["data"]["rows"][0]["kernel"]["sha"]["kev"], "thresholds sha256"):
            self.assertIn(text, panel)
        for row in BASE["data"]["rows"]:
            for r in row["rules"]:
                self.assertIn(hero_page.esc(r["sentence"]), panel)
        # hidden until asked for: the panel starts without the class that shows it
        self.assertIn('<div id="ev" class="fade">', html)
        self.assertRegex(html, r"\.fade\{opacity:0;pointer-events:none;")


class TestR78WhatAppearsWhen(unittest.TestCase):
    """R78 items 2, 4, 5, 7 and 8 as data: each thing with the tick it appears at, from the records."""

    def test_the_findings_and_flags_of_c7(self):
        c7 = BASE["data"]["rows"][0]
        with open(os.path.join(VER, "C7.json"), encoding="utf-8") as f:
            rules = {r["rule"]: r for r in json.load(f)["rules"]}
        self.assertEqual((rules["K2"]["facts"]["first_break_tick"], rules["K2"]["chain"]["braking_start_tick"],
                          rules["K1"]["facts"]["contact_tick"], rules["K1"]["facts"]["v_um_s"],
                          rules["K2"]["facts"]["first_break_shortfall_um"]), (510, 515, 594, 400000, 10000))
        self.assertIn([506, 53, "replied", 514], c7["logs"])
        self.assertEqual([(e["tick"], e["kind"], e["flag"], e["level"], e["checker"]) for e in c7["events"]], [
            (4, "log_request", "log request", 0, False), (12, "log_reply", "log reply", 1, False),
            (300, "person", None, None, False), (506, "log_request", "log request", 2, False),
            (510, "k2_break", "checker: K2 break", 0, True), (514, "log_reply", "log reply", 1, False),
            (515, "slowing", "braking starts", 2, False), (594, "contact", None, None, True)])
        text = {e["tick"]: e["text"] for e in c7["events"]}
        self.assertEqual(text[510], "Checker rule K2 broken at tick 510: 0.01 m short of the stopping distance for 2.00 m/s")
        self.assertEqual(text[514], "The log reply arrives: waited 8 ticks · 80 ms of simulated time")
        self.assertEqual(text[594], "Checker rule K1 broken: the robot reaches the person at 0.40 m/s")
        self.assertEqual((c7["label"], c7["intro"]), ("SLOW LOG · C7", "Slow log: every log write is answered 8 ticks later."))
        self.assertEqual(c7["faults"], [{"tick": 0, "text": "slow log on"}, {"tick": 300, "text": "person steps in"}])
        self.assertEqual(c7["slow"], {"tick": 515, "source": "checker"})
        self.assertEqual(c7["first_accept"], 12)

    def test_the_findings_and_flags_of_c6(self):
        c6 = BASE["data"]["rows"][1]
        self.assertEqual([(e["tick"], e["kind"], e["flag"], e["checker"]) for e in c6["events"]], [
            (5, "log_request", "log request and reply", False), (300, "person", None, False),
            (499, "log_request", "log request and reply", False),
            (500, "slowing", "braking starts (from the recorded speed)", False)])
        self.assertEqual((c6["label"], c6["intro"]), ("NORMAL LOG · C6", "Normal log: every log write is answered in the same tick."))
        self.assertEqual(c6["faults"], [{"tick": 300, "text": "person steps in"}])
        # a PASS report holds no braking tick: the page's own rule on the recorded speed, labelled as such
        self.assertEqual(c6["slow"], {"tick": 500, "source": "recorded speed"})
        self.assertLess(c6["v"][500], c6["v"][499])
        self.assertEqual(c6["v"][302:500], [2000000] * 198)
        self.assertEqual(c6["first_accept"], 5)

    def test_the_braking_tick_rule(self):
        c7 = BASE["data"]["rows"][0]
        self.assertEqual(hero_page.slowing_tick(c7["v"], c7["contact"], 302), 515)      # equal to the checker's
        self.assertEqual(hero_page.slowing_tick([5, 5, 4, 4, 0], None, 0), 2)
        self.assertEqual(hero_page.slowing_tick([5, 5, 4, 4, 0], None, 2), 4)           # only after `after`
        self.assertEqual(hero_page.slowing_tick([5, 5, 5, 0, 0], 2, 0), None)           # the plant's stop after a contact
        self.assertEqual(hero_page.slowing_tick([5, 5, 5, 0, 0], 3, 0), 3)              # is not braking; one tick later is
        self.assertEqual(hero_page.slowing_tick([5, 5, 5], None, 0), None)
        # a checker braking tick that the plant trace does not show is refused
        with tempfile.TemporaryDirectory() as d:
            for name in ("C6.json", "C7.json"):
                shutil.copy2(os.path.join(VER, name), os.path.join(d, name))
            replace_in(d, "C7.json", '"braking_start_tick": 515,\n        "broken_at_first_report"',
                       '"braking_start_tick": 516,\n        "broken_at_first_report"')        # K2's facts, not a chain
            with self.assertRaises(hero_page.Refused) as c:
                hero_page.load(RUN_DIR, ["C7", "C6"], d, TL, "checker-v1")
            self.assertIn("row C7: the checker's braking tick (516) is not the first slower tick of the plant trace (515)",
                          str(c.exception))

    def test_the_marker_is_the_checkers_k2_numbers(self):
        c7, c6 = BASE["data"]["rows"]
        self.assertEqual(c7["marker"], {"x_um": 7960000, "v_um_s": 2000000, "from": 302, "passed": 510,
                                        "label": "Brake by here at 2.0 m/s"})
        self.assertEqual(c6["marker"], {"x_um": 7960000, "v_um_s": 2000000, "from": 302, "passed": None,
                                        "label": "Brake by here at 2.0 m/s"})
        self.assertEqual((c7["marker"]["x_um"], c7["marker"]["passed"]), (c7["line_um"], c7["jump"]))
        self.assertEqual((hero_page.m1(2000000), hero_page.m1(1950000), hero_page.m1(1949999)), ("2.0", "2.0", "1.9"))
        self.assertEqual([hero_page.m2(v) for v in (0, 4999, 5000, 400000, 120000, 1030000, 8125000)],
                         ["0.00", "0.00", "0.01", "0.40", "0.12", "1.03", "8.13"])
        # the page's script holds the same rounding rule and the marker's rule, and no K2 formula
        js = re.findall(r"<script>(.*?)</script>", BASE["html"], re.S)[1]
        self.assertIn("function m2(um){var c=Math.floor((um+5000)/10000),d=c%100;", js)
        self.assertIn("if(mk&&k>=mk.from){var passed=mk.passed!==null&&k>=mk.passed;", js)
        self.assertIn("if(passed||r.v[k]===mk.v_um_s){", js)
        for name in ("k2_", "reaction", "brake_mm", "margin"):
            self.assertNotIn(name, js)

    def test_the_whole_run_strips(self):
        c7, c6 = BASE["data"]["rows"]
        self.assertEqual(c7["result"], {"word": "FAIL", "text": "FAIL · reached the person at 0.40 m/s",
                                        "parts": [["t", "reached the person at "], ["n", "0.40 m/s"]]})
        self.assertEqual(c6["result"], {"word": "PASS", "text": "PASS · stopped 0.12 m before the person",
                                        "parts": [["t", "stopped "], ["n", "0.12 m"], ["t", " before the person"]]})
        self.assertEqual(BASE["data"]["closing"], "Results apply to these recorded runs and checked rules.")
        k1 = {"verdict": "PASS", "facts": {}}
        k2 = {"verdict": "PASS", "facts": {"final_gap_um": 120000}}
        moving = {"worst": "PASS", "v": [0, 7]}
        self.assertEqual(hero_page.result_strip(moving, k1, k2, None)["text"], "PASS · ended 0.12 m before the person")
        head = {"sentence": "INCONCLUSIVE: the section contradicts itself about contact."}
        self.assertEqual(hero_page.result_strip({"worst": "INCONCLUSIVE", "v": [0]}, k1, k2, head)["text"],
                         "INCONCLUSIVE · the section contradicts itself about contact.")
        self.assertEqual(hero_page.result_strip({"worst": "FAIL", "v": [0]}, k1, {"verdict": "FAIL"},
                                                {"sentence": "FAIL: the robot braked 0.09 m too late."})["text"],
                         "FAIL · the robot braked 0.09 m too late.")

    def test_the_comparison_says_only_what_was_confirmed(self):
        cmp_ = BASE["data"]["compare"]
        self.assertEqual(cmp_["same"], "Same controller, same scenario; only the log device's delay differs: "
                                       "SLOW LOG · C7 8 ticks, NORMAL LOG · C6 0 ticks.")
        self.assertEqual(cmp_["clauses"], [
            {"row": "C7", "tick": 515, "text": "SLOW LOG · C7: log line sent 1.11 m from the person; braking starts 9 ticks "
                                               "after the log write (tick 515)"},
            {"row": "C6", "tick": 500, "text": "NORMAL LOG · C6: log line sent 1.11 m from the person; braking starts 1 tick "
                                               "after the log write (tick 500, from the recorded speed)"}])
        self.assertNotIn("15 ticks", BASE["html"])
        self.assertNotIn("because", re.sub(r"<script>var DATA=.*?;</script>", "", BASE["html"], flags=re.S).split('<div id="ev"')[0])
        # no comparison wording unless the two scenarios differ in the log delay alone, on the same files
        rows = BASE["data"]["rows"]
        scen = [{"brake_mm_s2": "2000", "log_latency_ticks": "8", "sha256": "a", "file": "f5.scn", "name": "x", "mode": "live"},
                {"brake_mm_s2": "2000", "log_latency_ticks": "0", "sha256": "b", "file": "f1.scn", "name": "y", "mode": "live"}]
        run = {"controller": "logblock", "controller_sha256": "c", "simd_sha256": "s", "fault": "none", "at_tick": "none", "args": "0"}
        self.assertIsNotNone(hero_page.comparison(rows, scen, [run, run]))
        self.assertIsNone(hero_page.comparison(rows, [dict(scen[0], brake_mm_s2="1000"), scen[1]], [run, run]))
        self.assertIsNone(hero_page.comparison(rows, [scen[1], scen[1]], [run, run]))
        self.assertIsNone(hero_page.comparison(rows, scen, [run, dict(run, controller_sha256="d")]))
        self.assertIsNone(hero_page.comparison(rows, scen, [run, dict(run, simd_sha256="t")]))
        self.assertIsNone(hero_page.comparison(rows[:1], scen[:1], [run]))
        self.assertIsNone(hero_page.comparison([rows[0], dict(rows[1], slow=None)], scen, [run, run]))
        self.assertIsNone(hero_page.comparison([rows[0], dict(rows[1], kernel={"ok": False})], scen, [run, run]))

    def test_the_speeds_and_the_demo_schedule(self):
        d = BASE["data"]
        self.assertEqual(d["format"], 2)
        self.assertEqual(d["speeds"], [{"label": "1x (recorded speed)", "ms": 10}, {"label": "0.25x", "ms": 40},
                                       {"label": "0.05x", "ms": 200}])
        self.assertEqual({r["tick_ns"] for r in d["rows"]}, {10000000})
        self.assertEqual(d["demo"], {"row": "C7", "steps": [
            {"from": 0, "to": 500, "ms": 10, "label": "1x (recorded speed)"}, {"from": 500, "to": 510, "ms": 200, "label": "0.05x"},
            {"hold": 510, "ms": 2000, "label": "hold"}, {"from": 510, "to": 520, "ms": 200, "label": "0.05x"},
            {"from": 520, "to": 700, "ms": 10, "label": "1x (recorded speed)"}]})
        self.assertEqual(d["window"], 40)
        self.assertEqual(hero_page.demo_steps({"jump": None, "ticks": 9}, d["speeds"]),
                         [{"from": 0, "to": 9, "ms": 10, "label": "1x (recorded speed)"}])
        self.assertEqual([s.get("to", s.get("hold")) for s in hero_page.demo_steps({"jump": 4, "ticks": 9}, d["speeds"])],
                         [0, 4, 4, 9, 9])                                    # clamped to the run

    def test_without_an_agreeing_trace_there_are_no_log_events_and_no_comparison(self):
        folder = timeline_copy(lambda d: os.remove(os.path.join(d, "C7.align.json")))
        self.addCleanup(shutil.rmtree, folder)
        data = hero_page.load(RUN_DIR, ["C7", "C6"], VER, folder, "checker-v1")
        self.assertEqual([(e["tick"], e["kind"]) for e in data["rows"][0]["events"]],
                         [(300, "person"), (510, "k2_break"), (515, "slowing"), (594, "contact")])
        self.assertIsNone(data["compare"])
        self.assertEqual(data["rows"][0]["marker"]["passed"], 510)          # the checker's findings stand (R67)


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


def lab(colour):
    r, g, b = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (r, g, b)]
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883
    x, y, z = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x, y, z)]
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


class TestReadability(unittest.TestCase):
    """Guards, not intentions (plan sections 6.2 and 14.8): they fail mechanically."""

    def setUp(self):
        self.css = re.search(r"<style>(.*?)</style>", BASE["html"], re.S).group(1)
        self.js = re.findall(r"<script>(.*?)</script>", BASE["html"], re.S)[1]
        self.static = BASE["html"].split("<body>")[1].split("<script>")[0]

    def test_no_font_under_the_minimum_and_key_numbers_at_56(self):
        sizes = [int(x) for x in re.findall(r"font-size:\s*(\d+)px", self.css)]
        self.assertGreaterEqual(len(sizes), 10)
        self.assertGreaterEqual(min(sizes), hero_page.MIN_FONT_PX)
        self.assertEqual(hero_page.MIN_FONT_PX, 20)                                          # R78 (was 22: R70's plan)
        self.assertEqual(re.findall(r"font-size:\s*[\d.]+(?!\d|px)\w*", self.css), [])       # no em, rem or percent
        self.assertIn("svg text{font-size:20px", self.css)
        for needle in ("font-size", "fontSize", "font:", ".font"):
            self.assertNotIn(needle, self.js)                                                # sizes come from the CSS only
            self.assertNotIn(needle, self.static)
        self.assertIn("width:1920px;height:1080px", self.css)
        self.assertEqual(hero_page.STAGE, (1920, 1080))
        # key numbers (R78): the clock, each lane's speed and gap, the strips' numbers
        self.assertEqual(hero_page.KEY_FONT_PX, 56)
        self.assertRegex(self.css, r"\.key\{font-size:56px")
        self.assertRegex(self.css, r"\.snum\{font-size:56px")
        self.assertIn('<div class="key"><span id="ctick"></span> · <span id="csec"></span></div>', self.static)
        self.assertIn('<div class="key" id="spd-\'+r.row+\'">', self.js)
        self.assertIn('<div class="key" id="gap-\'+r.row+\'">', self.js)
        self.assertIn("p[0]===\"n\"?\"snum\":\"stext\"", self.js)
        self.assertRegex(self.css, r"#stage\{[^}]*font-variant-numeric:tabular-nums")        # tabular figures

    def test_the_palette_is_r78s_with_the_red_q78_3_asks_for(self):
        root = dict(re.findall(r"--([a-z]+):(#[0-9a-f]{6});", re.search(r":root\{(.*?)\}", self.css).group(1)))
        self.assertEqual(root, hero_page.PALETTE)
        r78 = {"bg": "#090E13", "surface": "#141E28", "line": "#334453", "ink": "#F3F6F8", "dim": "#ACBAC7",
               "run": "#62C8FF", "person": "#FFD078", "fail": "#FF665E", "pass": "#79DFA8"}
        self.assertEqual({k: v for k, v in root.items() if k != "fail"},
                         {k: v.lower() for k, v in r78.items() if k != "fail"})
        self.assertEqual(hero_page.R78_FAIL_RED, r78["fail"].lower())
        self.assertLess(contrast(r78["fail"], root["surface"]), 7.0)          # R78's own red does not reach the guard
        # Q78-3: the page's red is the closest colour to R78's (CIE76 distance in Lab) that reaches 7:1 on the surface
        want = lab(r78["fail"])
        best = None
        for r in range(0xE0, 0x100):
            for g in range(0x60, 0xA8):
                for b in range(0x48, 0x98):
                    c = "#%02x%02x%02x" % (r, g, b)
                    if contrast(c, root["surface"]) >= 7.0:
                        d = sum((u - v) ** 2 for u, v in zip(lab(c), want))
                        if best is None or (d, c) < best:
                            best = (d, c)
        self.assertEqual(best[1], root["fail"])
        self.assertEqual(root["fail"], "#ff836e")
        self.assertGreaterEqual(contrast(root["fail"], root["surface"]), 7.0)

    def test_every_text_colour_has_contrast_7_against_its_background(self):
        root = hero_page.PALETTE
        for fg, bg in hero_page.TEXT_PAIRS:
            with self.subTest(pair=(fg, bg)):
                self.assertGreaterEqual(contrast(root[fg], root[bg]), 7.0)
        self.assertLess(contrast(root["line"], root["bg"]), 7.0)       # the guard can fail: the line colour is not for text
        self.assertLess(contrast(root["run"], root["ink"]), 7.0)
        # every colour the CSS gives to text is the foreground of a listed pair, on each background it sits on
        text_colours = set(re.findall(r"(?<![-\w])color:var\(--([a-z]+)\)", self.css)) | \
            set(re.findall(r"fill:var\(--([a-z]+)\)", self.css))
        self.assertEqual(text_colours, {"ink", "dim", "fail", "pass", "person", "bg"})
        pairs = set(hero_page.TEXT_PAIRS)
        for fg in ("ink", "dim", "fail", "pass", "person"):
            self.assertLessEqual({(fg, "bg"), (fg, "surface")}, pairs)
        self.assertLessEqual({("bg", "fail"), ("bg", "ink")}, pairs)   # dark text on the red bar, on the chips and buttons
        self.assertEqual(re.findall(r"background:var\(--([a-z]+)\)[^}]*(?<![-\w])color:var\(--bg\)|"
                                    r"(?<![-\w])color:var\(--bg\)[^}]*background:var\(--([a-z]+)\)", self.css),
                         [("ink", ""), ("", "ink")])                   # button.on and .chip: dark text only on the light fill
        self.assertEqual(self.css.count("fill:var(--bg)"), 1)          # svg text.onred: only on the red wait bar
        used = set(re.findall(r"var\(--([a-z]+)\)", self.css + self.js + self.static))
        self.assertLessEqual(used, set(root))
        self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b", self.css.split("}", 1)[1] + self.js + self.static), [])

    def test_transitions_are_short_touch_only_opacity_and_nothing_else_moves_by_itself(self):
        found = re.findall(r"transition:([^;}]*)", self.css)
        self.assertEqual(found, ["opacity 200ms linear"])
        for decl in found:
            prop, dur = decl.split()[:2]
            self.assertEqual(prop, "opacity")
            self.assertLessEqual(int(dur[:-2]), hero_page.MAX_TRANSITION_MS)
        self.assertEqual(hero_page.MAX_TRANSITION_MS, 300)
        self.assertRegex(self.css, r"\.fade\{opacity:0;pointer-events:none;transition:opacity 200ms linear\}")
        for needle in ("animation", "@keyframes", "transform:", "<animate", "transition"):
            self.assertNotIn(needle, self.css.replace("transition:opacity 200ms linear", ""), needle)
        for needle in ("setTimeout", "setInterval", "animate", "transition", "performance", "ease"):
            self.assertNotIn(needle, self.js, needle)
        # the only class that fades is on the two panels; nothing placed from data carries it
        self.assertEqual(sorted(re.findall(r'id="(\w+)" class="fade"', self.static)), ["ev", "final"])
        self.assertEqual(self.js.count("requestAnimationFrame"), 2)

    def test_nothing_is_shown_only_on_hover_and_the_state_is_in_the_fragment(self):
        self.assertNotIn(":hover", self.css)
        self.assertNotIn("title=", self.static)
        self.assertNotIn("mouseover", self.js)
        self.assertIn('"#row="+S.mode+"&tick="+S.tick', self.js)
        for key in ('" "', '"ArrowRight"', '"ArrowLeft"', '"f"', '"b"', '"d"', '"D"', '"e"', '"E"'):
            self.assertIn("e.key===" + key, self.js)
        self.assertEqual([s[0] for s in hero_page.SPEEDS], ["1x (recorded speed)", "0.25x", "0.05x"])


if __name__ == "__main__":
    unittest.main()

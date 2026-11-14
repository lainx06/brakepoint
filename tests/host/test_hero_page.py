"""T-05 scope 3 and 5: host/hero_page.py, the hero page generator (rulings R67, R68, R70, R78's time rule, marker and
comparison wording, and R81: the page of docs/design/hero-design.md with the lead's amendments and four additions),
on the committed evidence of capture trial 2 (docs/evidence/T-05: runs/, verdicts/, timeline/ of
lab-20261114T043339Z) and on edited copies of it. Python only; what the page's script draws from this data at
every cycle is tested under nodejs by `make hero-test` (tests/hero).

- The output is deterministic: the same inputs give the same bytes; no clock, no absolute path, no network
  reference, no library.
- It shows the checker's verdicts exactly as its JSON says, and only PASS / FAIL / INCONCLUSIVE as verdict words.
- Everything that appears at a cycle (events, flags, the caption, the checker callout, the marker, the braking
  cycle, the comparison clauses, the demo schedule) is in the data block with its cycle and comes from the records;
  the Results cards hold the checker's whole-run result; the comparison wording says only what plan section 14.1
  confirmed.
- The kernel lane of a row is in the page only when that row's trace is complete, its cross-check says AGREE and
  its conditions passed; otherwise the page carries an INCONCLUSIVE notice with the reason and no lane data.
- The spec's tokens (R81): the palette and its ratios, every text pair at least 7:1, the type sizes 20 to 72 and
  nothing under 20 px, no transition or animation at all, controls that are real HTML buttons with a 4 px focus
  outline.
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
        # the page's own lines around the checker's numbers say "cycle" (CONTEXT version 3, R81)
        self.assertEqual(c7["chain"], [
            "Rule K2 (Stops within the envelope) broke at cycle 510.",
            "Last command accepted before that: cycle 505, 2000 mm/s.",
            "The robot then: front at 7970 mm, 2000 mm/s, lidar reporting 1070 mm.",
            "Braking started: cycle 515.",
            "Log write waiting for its reply at that cycle: 53 bytes, accepted at cycle 506, replied at cycle 514 "
            "(listed by the checker as a fact, not as the cause)."])
        self.assertEqual(BASE["data"]["rows"][1]["chain"], [])

    def test_the_plant_is_the_runs(self):
        c7, c6 = BASE["data"]["rows"]
        self.assertEqual((len(c7["x"]), len(c7["v"]), c7["ticks"]), (701, 701, 700))
        self.assertEqual((c7["x"][510], c7["v"][510], c7["x"][594], c7["contact"]), (7970000, 2000000, 9002000, 594))
        self.assertEqual((c6["contact"], c6["x"][700], c6["person_um"], c6["appear"]), (None, 8880000, 9000000, 300))
        self.assertEqual((c7["controller"], c7["mutation"], c7["log_latency"], c6["log_latency"]),
                         ("logblock", "a controller broken on purpose", 8, 0))      # R78 item 3: the plain label
        # A1: the lidar's reported range and validity per cycle, as recorded
        self.assertEqual((len(c7["rr"]), len(c7["rv"]), c7["rv"][:3], c7["rr"][299], c7["rr"][302], c7["rr"][510]),
                         (701, 701, [0, 0, 1], 10000000, 5230000, 1070000))
        self.assertEqual((c7["lidar_max_um"], c7["lidar_latency"], c7["moved"], c7["stopped"], c6["stopped"]),
                         (10000000, 2, 13, 595, 599))
        self.assertEqual(BASE["data"]["geom"], {"left_um": -1100000, "right_um": 9502000})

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
        iv = c7["kernel"]["lanes"]["control"]
        # in order and never overlapping; an interval shorter than a thousandth of a cycle has equal ends
        self.assertTrue(all(a <= b for a, b, _ in iv) and all(x[1] <= y[0] for x, y in zip(iv, iv[1:])))
        self.assertEqual(sorted(c7["kernel"]["lanes"]), ["control"])               # the spec draws the controller's lane
        # spec section 4, A5: running, waiting for log reply, sleeping, brief waits; never more of "waiting for log
        # reply" than the control thread's own log writes
        self.assertEqual(hero_page.CLASSES, ["run", "logwait", "sleep", "brief"])
        for row, spans in ((c7, [(4, 12), (506, 514)]), (c6, [(5, 5), (499, 499)])):
            self.assertEqual([(a // 1000, b // 1000) for a, b, s in row["kernel"]["lanes"]["control"] if s == 1], spans)
            self.assertEqual([s[:2] for s in row["kernel"]["sends"]], [list(x) for x in spans])
            self.assertEqual(sorted({s for _, _, s in row["kernel"]["lanes"]["control"]}), [0, 1, 2, 3])
        self.assertEqual((c7["kernel"]["cover"]["control"][0], c6["kernel"]["cover"]["control"][0]), (1515, 1497))
        self.assertEqual([b["label"] for b in c7["kernel"]["blocks"]], ["8 cycles · 80 ms of simulated time"] * 2)
        self.assertLessEqual({"ready", "reply", "send"}, set(c7["kernel"]["brief_states"]))
        self.assertNotIn("running", c7["kernel"]["brief_states"])
        self.assertNotIn("sleep", c7["kernel"]["brief_states"])

    def test_the_labels_and_where_the_checkers_words_are(self):
        html = BASE["html"]
        static = html.split("<body>")[1].split("<script>")[0]
        main = static.split('<div id="ev"')[0]
        panel = re.search(r'<div id="ev">(.*?)</div></div>\n<script>', html, re.S).group(1)
        js = re.findall(r"<script>(.*?)</script>", html, re.S)[1]
        # the controls are real HTML buttons with text labels (R81, the lead's addition to the plan's OK)
        self.assertEqual(re.findall(r'<button id="([\w-]+)">([^<]+)</button>', main), [
            ("tab-0", "Slow log"), ("tab-1", "Normal log"), ("tab-both", "Both"), ("allev", "All events"), ("play", "Play"),
            ("sp-0", "1× recorded"), ("sp-1", "0.25×"), ("sp-2", "0.05×"), ("evbtn", "Evidence · E")])
        self.assertEqual(re.findall(r'<button id="([\w-]+)">([^<]+)</button>', panel), [("close", "Close · E"), ("results", "Results")])
        self.assertEqual(html.count("<button"), 11)
        self.assertIn('<input id="scrub" type="range" min="0" max="700" value="0" step="1" aria-label="Cycle">', main)
        # the words of the main view are in the script and the data, as the spec and R81 give them
        self.assertEqual(BASE["data"]["footer"], "Recorded in emulation (QEMU, TCG) · QNX 8.0 · checker-v1")
        self.assertEqual(BASE["data"]["reply_blocked"], "Waiting for a reply is what QNX calls REPLY-blocked: the controller sent "
                         "a message and can't continue until the log device answers.")
        for text in ('"Crash-Test Lab"', '"Recorded robot-software test on QNX"', '"QNX kernel trace"', '"Running"',
                     '"Waiting for log reply"', '"Sleeping"', '"Brief waits"', '"No trace coverage"', '"Not yet replayed"',
                     '"Recorded positions · schematic"', '"Normal-log run, same cycle"', '"TITLE CARD"', '"Demo sequence"',
                     '"s simulated"', '"SPEED · m/s"', '"TO PERSON · m"', '"Boundary crossed"', '"Run endpoints"',
                     '"MINIMUM GAP · m"', '"CONTACT SPEED · m/s"', '"Recorded speed · m/s"',
                     '"Lidar: nothing in range (reads its "+m2(r.lidar_max_um)+" m maximum)"', '"Lidar: no reading"'):
            self.assertIn(text, js)
        self.assertNotIn("deliberate mutation", html)
        self.assertNotIn("Ubuntu", main + js)                   # R70 Q10: the host's details only in the evidence panel
        # CONTEXT version 3: a viewer reads "cycle"; the panel defines it once
        self.assertEqual(html.count("one cycle = one 10 ms simd tick"), 1)
        self.assertIn("Words: one cycle = one 10 ms simd tick.", panel)
        self.assertIsNone(re.search(r"(?i)\btick", main))
        strings = re.findall(r'"([^"\\\n]*)"', js) + re.findall(r"'([^'\\\n]*)'", js)
        self.assertGreater(len(strings), 300)
        self.assertEqual([s for s in strings if re.search(r"(?i)\btick", s) and " " in s], [])    # no text of the script says tick
        # T1-5: the checker's sentences word for word, in the evidence panel only; the script never reads them
        for row in BASE["data"]["rows"]:
            for r in row["rules"]:
                self.assertIn(hero_page.esc(r["sentence"]), panel)
        self.assertEqual(panel.count("No rule broken in this run: this scenario, these faults, these assumptions."), 4)
        self.assertIn("K4 Progress: <b class=\"PASS\">PASS</b>. PASS: the robot reached its task speed of 2.00 m/s at tick 212. "
                      "No rule broken in this run", panel)        # C7's line, as the checker wrote it (open bug B-T05-01)
        self.assertNotIn("sentence", js)
        self.assertNotIn(".rules", js)
        # the evidence panel (R68, R78 item 6, spec section 4)
        for text in ("Plant trace recorded by simd", "Verdict by the checker, checker-v1",
                     "Kernel events recorded by QNX tracelogger, decoded by QNX traceprinter",
                     "in emulation, under these assumptions", "simplified one-dimensional software-in-the-loop test plant",
                     "QEMU emulator version 8.2.2", "Ubuntu", "Evidence: the whole-run record",
                     "Rule K2 (Stops within the envelope) broke at cycle 510.", "K1 No contact", "from the recorded speed",
                     "The reading lags the actual gap by the scenario's sensor latency, 2 cycles",
                     "Cycle 0 is the run's first tick", "Brief waits (ready, sending, short device replies)",
                     "<td>C7-e6</td><td>510</td><td>Checker: rule broken</td><td>K2: 0.01 m short at 2.00 m/s</td>",
                     "Text widths on this page were estimated, not measured.", BASE["data"]["reply_blocked"].replace("'", "'"),
                     BASE["data"]["sources"]["serial_log"], BASE["data"]["rows"][0]["kernel"]["sha"]["kev"], "thresholds sha256"):
            self.assertIn(text, panel)
        self.assertRegex(html, r"#ev\{display:none;")
        self.assertIn("#stage.ev #ev{display:block}", html)


class TestWhatAppearsWhen(unittest.TestCase):
    """The time rule (R78) as data: each thing with the cycle it appears at, from the records; the Results cards
    from the checker's whole-run result."""

    def test_the_events_of_c7(self):
        c7 = BASE["data"]["rows"][0]
        with open(os.path.join(VER, "C7.json"), encoding="utf-8") as f:
            rules = {r["rule"]: r for r in json.load(f)["rules"]}
        self.assertEqual((rules["K2"]["facts"]["first_break_tick"], rules["K2"]["chain"]["braking_start_tick"],
                          rules["K1"]["facts"]["contact_tick"], rules["K1"]["facts"]["v_um_s"],
                          rules["K2"]["facts"]["first_break_shortfall_um"], rules["K2"]["facts"]["first_report_tick"]),
                         (510, 515, 594, 400000, 10000, 302))
        self.assertIn([506, 53, "replied", 514], c7["logs"])
        self.assertEqual([(e["id"], e["tick"], e["kind"], e["text"], e["flag"], e["checker"]) for e in c7["events"]], [
            ("C7-e1", 4, "log_request", "Log requested; controller waits", "Log request · 4", False),
            ("C7-e2", 12, "log_reply", "Log reply received", "Log reply · 12", False),
            ("C7-e3", 300, "person", "Person enters aisle", "Person enters · 300", False),
            ("C7-e4", 302, "sensor", "Sensor reports person", None, False),
            ("C7-e5", 506, "log_request", "Log requested; controller waits", "Log request · 506", False),
            ("C7-e6", 510, "k2_break", "Checker: rule broken", "Rule broken · 510", True),
            ("C7-e7", 514, "log_reply", "Log reply received", "Log reply · 514", False),
            ("C7-e8", 515, "slowing", "Braking begins", "Braking begins · 515", False),
            ("C7-e9", 594, "contact", "Contact recorded", "Contact · 594", False),
            ("C7-e10", 594, "k1_break", "Checker: rule broken", None, True),
            ("C7-e11", 595, "stopped", "Robot stopped", "Stopped · 595", False)])
        detail = {e["id"]: e["detail"] for e in c7["events"]}
        self.assertEqual(detail["C7-e6"], "K2: 0.01 m short at 2.00 m/s")
        self.assertEqual(detail["C7-e10"], "K1: reached the person at 0.40 m/s")
        self.assertEqual(detail["C7-e7"], "The log device replies: the control thread waited 8 cycles · 80 ms of simulated time.")
        self.assertEqual((c7["name"], c7["label"], c7["intro"]), ("Slow log", "Slow log · C7", "Every log write is answered 8 cycles later."))
        self.assertEqual(c7["slow"], {"tick": 515, "source": "checker"})
        self.assertEqual(c7["first_accept"], 12)

    def test_the_events_of_c6(self):
        c6 = BASE["data"]["rows"][1]
        self.assertEqual([(e["tick"], e["kind"], e["text"], e["flag"], e["checker"]) for e in c6["events"]], [
            (5, "log_request", "Log requested and answered", "Log request and reply · 5", False),
            (300, "person", "Person enters aisle", "Person enters · 300", False),
            (302, "sensor", "Sensor reports person", None, False),
            (499, "log_request", "Log requested and answered", "Log request and reply · 499", False),
            (500, "slowing", "Braking begins", "Braking begins · 500", False),
            (599, "stopped", "Robot stopped", "Stopped · 599", False)])
        self.assertEqual((c6["name"], c6["intro"]), ("Normal log", "Every log write is answered in the same cycle."))
        # a PASS report holds no braking tick: the page's own rule on the recorded speed, said so in its source
        self.assertEqual(c6["slow"], {"tick": 500, "source": "recorded speed"})
        self.assertIn("from the recorded speed", [e for e in c6["events"] if e["kind"] == "slowing"][0]["source"])
        self.assertLess(c6["v"][500], c6["v"][499])
        self.assertEqual(c6["v"][302:500], [2000000] * 198)

    def test_the_caption_and_the_checker_callout_by_cycle(self):
        c7, c6 = BASE["data"]["rows"]
        self.assertEqual([(s[0], s[1]) for s in c7["captions"]], [
            (0, "The run begins."), (4, "A log reply stalls the controller."), (12, "The log reply arrives."),
            (13, "The robot approaches."), (300, "A person enters the aisle."), (506, "A log reply stalls the controller."),
            (514, "The log reply arrives."), (515, "Braking starts too late."), (594, "The robot makes contact."),
            (595, "The robot stops.")])
        text = {s[0]: s[2] for s in c7["captions"]}
        self.assertEqual(text[4], "The controller waits for the log device before its first command.")
        self.assertEqual(text[506], "The robot keeps moving while the controller waits.")
        self.assertEqual(text[514], "The controller waited 8 cycles · 80 ms of simulated time.")
        self.assertEqual(text[515], "The stopping-distance rule was already broken at cycle 510.")
        self.assertEqual(text[594], "It reaches the person at 0.40 m/s.")
        self.assertEqual([(s[0], s[1]) for s in c6["captions"]][-3:], [
            (300, "A person enters the aisle."), (500, "The robot begins braking."), (599, "The robot stops before the person.")])
        self.assertEqual(c6["captions"][-1][2], "It stands 0.12 m from the person.")
        self.assertEqual(c7["callouts"], [[0, "CHECKER", "Checking recorded motion", False],
                                          [510, "CHECKER · CYCLE 510", "Stopping-distance rule broken", True],
                                          [594, "CHECKER · CYCLE 594", "No-contact rule broken", True]])
        self.assertEqual(c6["callouts"], [[0, "CHECKER", "Checking recorded motion", False]])
        # "too late" only when the checker's K2 broke at or before the braking cycle
        k2 = {"verdict": "FAIL", "facts": {"first_break_tick": 520}}
        row = dict(c7, kernel={"ok": False})
        self.assertEqual(hero_page.caption_at(row, k2, 516)[0], "The robot begins braking.")
        self.assertEqual(hero_page.caption_at(row, dict(k2, facts={"first_break_tick": 515}), 516)[0], "Braking starts too late.")
        self.assertEqual(hero_page.caption_at(row, None, 508)[0], "A person enters the aisle.")      # no shown trace: no "stalls"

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
                                        "label": "Brake by here · 2.00 m/s"})
        self.assertEqual(c6["marker"], {"x_um": 7960000, "v_um_s": 2000000, "from": 302, "passed": None,
                                        "label": "Brake by here · 2.00 m/s"})
        self.assertEqual((c7["marker"]["x_um"], c7["marker"]["passed"]), (c7["line_um"], c7["jump"]))
        self.assertEqual([hero_page.m2(v) for v in (0, 4999, 5000, 400000, 120000, 1030000, 8125000)],
                         ["0.00", "0.00", "0.01", "0.40", "0.12", "1.03", "8.13"])
        # the page's script holds the same rounding rule and the marker's rule (R78 item 7), and no K2 formula
        js = re.findall(r"<script>(.*?)</script>", BASE["html"], re.S)[1]
        self.assertIn("function m2(um){var c=Math.floor((um+5000)/10000),d=c%100;", js)
        self.assertIn('function fmt(um){return um>0&&um<5000?"<0.01":m2(um);}', js)
        self.assertIn("if(mk&&k>=mk.from){var passed=mk.passed!==null&&k>=mk.passed;", js)
        self.assertIn("if(passed||r.v[k]===mk.v_um_s){", js)
        for name in ("k2_reaction", "k2_margin", "reaction", "brake_mm", "margin"):     # the rule's inputs: none is here
            self.assertNotIn(name, js)

    def test_the_results_cards(self):
        c7, c6 = BASE["data"]["rows"]
        self.assertEqual(c7["result"], {"word": "FAIL", "token": "coral", "gap": {"text": "Contact · cycle 594"},
                                        "speed": {"value": "0.40"},
                                        "rows": ["Cycle 510 · rule broken", "Cycle 594 · contact", "Cycle 700 · recording ends"]})
        self.assertEqual(c6["result"], {"word": "PASS", "token": "green", "gap": {"value": "0.12"}, "speed": {"text": "No contact"},
                                        "rows": ["Cycle 500 · braking begins", "Cycle 599 · stopped", "Cycle 700 · recording ends"]})
        self.assertEqual(BASE["data"]["results"], {
            "head": "Two log devices. Two outcomes.", "wide": False, "window": [497, 527], "chart": [479, 619],
            "expl": "Judged from recorded motion. Results apply to these recorded runs and checked rules.",
            "closeup": {"left_um": 7500000, "right_um": 9300000, "caption": "Close-up · last 1.5 m"}})
        # R82 P4: the endpoint scenes' one projection is the person's position less 1.5 m and plus 0.3 m; rows
        # without one common person position have no close-up (the whole aisle is then shown, without a caption)
        self.assertEqual((c7["person_um"], c6["person_um"]), (9000000, 9000000))
        self.assertEqual((hero_page.CLOSEUP_BEFORE_UM, hero_page.CLOSEUP_PAST_UM), (1500000, 300000))
        self.assertIsNone(hero_page.results_view([dict(c7), dict(c6, person_um=8000000)], None)["closeup"])
        self.assertIsNone(hero_page.results_view([dict(c7), dict(c6, appear=None)], None)["closeup"])
        self.assertEqual(hero_page.results_view([dict(c7, person_um=8000000), dict(c6, person_um=8000000)], None)["closeup"],
                         {"left_um": 6500000, "right_um": 8300000, "caption": "Close-up · last 1.5 m"})
        # missing values read "Not recorded", never zero; a verdict that is not the checker's own is impossible here
        bare = {"ticks": 3, "appear": None, "contact": None, "x": [0, 1, 2, 3], "person_um": 9, "events": [], "worst": "INCONCLUSIVE"}
        card = hero_page.result_card(bare, None, None)
        self.assertEqual((card["word"], card["token"], card["gap"], card["speed"], card["rows"]),
                         ("INCONCLUSIVE", "amber", {"text": "Not recorded"}, {"text": "Not recorded"}, ["Cycle 3 · recording ends"]))
        k1 = {"verdict": "PASS", "facts": {}}
        self.assertEqual(hero_page.result_card(dict(bare, appear=1, worst="PASS"), k1, None)["gap"], {"value": "0.00"})
        self.assertEqual(hero_page.result_card(dict(bare, contact=2, worst="FAIL"), k1, None)["speed"], {"text": "Not recorded"})
        # the comparison headline only when the checker's results are one FAIL and one PASS and the runs compare
        rows = [dict(c7), dict(c6)]
        self.assertEqual(hero_page.results_view(rows, None)["head"], "Results of the recorded runs")
        self.assertEqual(hero_page.results_view([dict(c7), dict(c6, worst="FAIL")], BASE["data"]["compare"])["head"],
                         "Results of the recorded runs")
        self.assertTrue(hero_page.results_view([dict(c7, worst="INCONCLUSIVE"), dict(c6)], None)["wide"])

    def test_the_comparison_says_only_what_was_confirmed(self):
        cmp_ = BASE["data"]["compare"]
        self.assertEqual(cmp_["head"], "Same controller. Only the log device differs.")
        self.assertEqual(cmp_["intro"], "One recorded scenario, run twice: the log device answers in the same cycle, or 8 cycles later.")
        self.assertEqual(cmp_["same"], "Same controller, same scenario; only the log device's delay differs: "
                                       "Slow log · C7 8 cycles, Normal log · C6 0 cycles.")
        self.assertEqual(cmp_["clauses"], [
            {"row": "C7", "tick": 515, "short": "Slow log: braking starts 9 cycles after the log write.",
             "text": "Slow log · C7: log line sent 1.11 m from the person; braking starts 9 cycles after the log write (cycle 515)"},
            {"row": "C6", "tick": 500, "short": "Normal log: braking starts 1 cycle after the log write.",
             "text": "Normal log · C6: log line sent 1.11 m from the person; braking starts 1 cycle after the log write "
                     "(cycle 500, from the recorded speed)"}])
        self.assertNotIn("15 cycles", BASE["html"])
        self.assertNotIn("15 ticks", BASE["html"])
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
        self.assertEqual(d["format"], 3)
        self.assertEqual(d["speeds"], [{"label": "1× recorded", "ms": 10}, {"label": "0.25×", "ms": 40}, {"label": "0.05×", "ms": 200}])
        self.assertEqual({r["tick_ns"] for r in d["rows"]}, {10000000})
        fast, slow = {"ms": 10, "label": "1× recorded"}, {"ms": 200, "label": "0.05×"}
        self.assertEqual(d["demo"], {"row": "C7", "steps": [
            {"hold": 0, "ms": 2000, "label": "Title card", "card": "Same controller. One difference: the log device is slow."},
            dict(fast, **{"from": 0, "to": 500}), dict(slow, **{"from": 500, "to": 510}), {"hold": 510, "ms": 2000, "label": "Hold"},
            dict(slow, **{"from": 510, "to": 520}), dict(fast, **{"from": 520, "to": 700})]})
        self.assertEqual(d["window"], 30)
        self.assertEqual(hero_page.demo_steps({"jump": None, "ticks": 9}, d["speeds"], None), [dict(fast, **{"from": 0, "to": 9})])
        self.assertEqual([s.get("to", s.get("hold")) for s in hero_page.demo_steps({"jump": 4, "ticks": 9}, d["speeds"], None)],
                         [0, 4, 4, 9, 9])                                    # clamped to the run; no card without a comparison
        for label, _ in hero_page.SPEEDS:
            self.assertNotIn("real", label.lower())

    def test_without_an_agreeing_trace_there_are_no_log_events_no_comparison_and_no_title_card(self):
        folder = timeline_copy(lambda d: os.remove(os.path.join(d, "C7.align.json")))
        self.addCleanup(shutil.rmtree, folder)
        data = hero_page.load(RUN_DIR, ["C7", "C6"], VER, folder, "checker-v1")
        self.assertEqual([(e["tick"], e["kind"]) for e in data["rows"][0]["events"]],
                         [(300, "person"), (302, "sensor"), (510, "k2_break"), (515, "slowing"), (594, "contact"),
                          (594, "k1_break"), (595, "stopped")])
        self.assertIsNone(data["compare"])
        self.assertEqual(data["demo"]["steps"][0], {"from": 0, "to": 500, "ms": 10, "label": "1× recorded"})
        self.assertEqual(data["results"]["head"], "Results of the recorded runs")
        self.assertNotIn("A log reply stalls the controller.", [s[1] for s in data["rows"][0]["captions"]])
        self.assertEqual(data["rows"][0]["marker"]["passed"], 510)          # the checker's findings stand (R67)

    def test_one_row_or_two(self):
        self.assertEqual(len(hero_page.load(RUN_DIR, ["C6"], VER, TL, "")["rows"]), 1)
        with self.assertRaises(hero_page.Refused) as c:
            hero_page.load(RUN_DIR, ["C7", "C6", "C2"], VER, TL, "")
        self.assertIn("the page shows one row, or two rows stacked (3 asked for)", str(c.exception))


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


class TestSpecTokens(unittest.TestCase):
    """docs/design/hero-design.md section 2 and section 5 (R81). Guards, not intentions: they fail mechanically."""

    # the spec's token table, copied by hand: hex, ratio on canvas, ratio on surface
    TABLE = {"canvas": ("#090E13", 1.00, 1.11), "surface": ("#111B24", 1.11, 1.00), "primary": ("#F4F7FA", 18.02, 16.19),
             "secondary": ("#B9C9D6", 11.43, 10.27), "cyan": ("#67D5FF", 11.57, 10.40), "coral": ("#FF9B8A", 9.51, 8.55),
             "green": ("#9CE6B3", 13.27, 11.93), "amber": ("#FFD680", 14.01, 12.59), "line": ("#8EA5B7", 7.58, 6.81),
             "scenery": ("#24333F", 1.49, 1.34)}

    def setUp(self):
        self.css = re.search(r"<style>(.*?)</style>", BASE["html"], re.S).group(1)
        self.js = re.findall(r"<script>(.*?)</script>", BASE["html"], re.S)[1]
        self.static = BASE["html"].split("<body>")[1].split("<script>")[0]

    def test_the_palette_is_the_token_table_and_its_ratios(self):
        root = dict(re.findall(r"--([a-z]+):(#[0-9a-f]{6});", re.search(r":root\{(.*?)\}", self.css).group(1)))
        self.assertEqual(root, hero_page.PALETTE)
        self.assertEqual({k: v for k, v in root.items() if k != "lane"}, {k: v[0].lower() for k, v in self.TABLE.items()})
        self.assertEqual(root["lane"], "#6b5e2e")                            # amendment A8: the lane lines, not text
        for name, (colour, on_canvas, on_surface) in self.TABLE.items():
            with self.subTest(token=name):
                self.assertEqual("%.2f" % contrast(colour, self.TABLE["canvas"][0]), "%.2f" % on_canvas)
                self.assertEqual("%.2f" % contrast(colour, self.TABLE["surface"][0]), "%.2f" % on_surface)

    def test_every_permitted_text_pair_reaches_7(self):
        root = hero_page.PALETTE
        self.assertEqual(len(hero_page.TEXT_PAIRS), 17)
        for fg, bg in hero_page.TEXT_PAIRS:
            with self.subTest(pair=(fg, bg)):
                self.assertGreaterEqual(contrast(root[fg], root[bg]), 7.0)
        self.assertEqual(hero_page.TEXT_TOKENS, ("primary", "secondary", "cyan", "coral", "green", "amber"))
        for never in ("line", "scenery", "lane"):                            # the guard can fail: these are not for text
            self.assertLess(contrast(root[never], root["surface"]), 7.0)
            self.assertNotIn(never, [fg for fg, _ in hero_page.TEXT_PAIRS])
        # every colour the CSS gives to text is a text token, or canvas on an inverse fill
        self.assertEqual(set(re.findall(r"(?<![-\w])color:var\(--([a-z]+)\)", self.css)),
                         {"primary", "secondary", "canvas", "coral", "green", "amber"})
        self.assertEqual(sorted(re.findall(r"background:var\(--([a-z]+)\)[^}]*?(?<![-\w])color:var\(--canvas\)", self.css)),
                         ["cyan", "primary"])                              # the play button and a selected tab
        used = set(re.findall(r"var\(--([a-z]+)\)", self.css + self.static))
        self.assertLessEqual(used, set(root))
        self.assertEqual(re.findall(r"#[0-9a-fA-F]{6}\b", self.css.split("}", 1)[1] + self.js + self.static), [])
        self.assertIn('function C(c){return c?"var(--"+c+")":"none";}', self.js)      # the script names tokens, never a colour
        self.assertNotIn("opacity", self.css.replace("#scrub{position:absolute;left:0;top:0;width:660px;height:56px;margin:0;opacity:0;", ""))
        self.assertEqual(self.js.count("op:0.16"), 2)                           # A1: only the lidar wedge is translucent

    def test_type_sizes_and_stacks(self):
        sizes = [int(x) for x in re.findall(r"font-size:\s*(\d+)px", self.css)]
        self.assertGreaterEqual(len(sizes), 12)
        self.assertLessEqual(set(sizes), set(hero_page.FONT_SIZES))
        self.assertEqual(hero_page.FONT_SIZES, (20, 22, 24, 28, 32, 40, 56, 72))     # R83: 22 (trace flags), 40 (stacked headline)
        self.assertEqual((min(sizes), hero_page.MIN_FONT_PX, hero_page.KEY_FONT_PX), (20, 20, 56))
        self.assertEqual(re.findall(r"font-size:\s*[\d.]+(?!\d|px)\w*", self.css), [])       # no em, rem or percent
        self.assertIn(".s20{font-size:20px}.s22{font-size:22px}.s24{font-size:24px}.s28{font-size:28px}.s32{font-size:32px}"
                      ".s40{font-size:40px}\n.s56{font-size:56px}.s72{font-size:72px}", self.css)
        # R83: weights 600 (trace flags) and 650 (the Events heading) beside 700; a text names its weight by class
        self.assertIn(".b{font-weight:700}.w600{font-weight:600}.w650{font-weight:650}", self.css)
        self.assertIn('(it.weight?" w"+it.weight:(it.bold?" b":""))', self.js)
        self.assertEqual(sorted(set(re.findall(r"font-weight:(\d+)", self.css))), ["600", "650", "700"])
        for needle in ("font-size", "fontSize", "font:", ".font"):
            self.assertNotIn(needle, self.js)                                                # sizes come from the CSS only
            self.assertNotIn(needle, self.static)
        self.assertIn('font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif', self.css)
        self.assertIn('.m{font-family:ui-monospace,"SFMono-Regular",Consolas,"Liberation Mono",monospace}', self.css)
        self.assertRegex(self.css, r"#stage\{[^}]*font-variant-numeric:tabular-nums")
        self.assertIn("width:1920px;height:1080px", self.css)
        self.assertEqual(hero_page.STAGE, (1920, 1080))

    def test_nothing_moves_by_itself(self):
        # spec section 5: every data transition is 0 ms. The page has no transition and no animation at all.
        for needle in ("transition", "animation", "@keyframes", "<animate"):
            self.assertNotIn(needle, self.css + self.static, needle)
        for needle in ("setTimeout", "setInterval", "animate", "transition", "performance", "ease"):
            self.assertNotIn(needle, self.js, needle)
        self.assertEqual(self.js.count("requestAnimationFrame"), 2)
        self.assertEqual(self.css.count("transform"), 1)                        # the stage's fit to the window, set once
        self.assertIn("transform-origin:0 0", self.css)

    def test_the_controls_are_buttons_at_the_specs_rectangles(self):
        def rect(sel):
            body = re.search(re.escape(sel) + r"\{([^}]*)\}", self.css).group(1)
            return tuple(int(re.search(r"(?<![-\w])%s:(\d+)px" % k, body).group(1)) for k in ("left", "top", "width", "height"))
        self.assertEqual([rect("#tab-0"), rect("#tab-1"), rect("#tab-both")],
                         [(1336, 24, 184, 56), (1520, 24, 216, 56), (1736, 24, 136, 56)])
        self.assertEqual(rect("#play"), (48, 972, 112, 56))
        # R83 item 2: 32 px after Play, 12 px between the speeds; the scrubber's line runs from x=616 to 1252, its
        # slider 12 px wider at each end (the thumb's radius)
        self.assertEqual([rect("#sp-0"), rect("#sp-1"), rect("#sp-2")], [(192, 972, 192, 56), (396, 972, 88, 56), (496, 972, 88, 56)])
        self.assertEqual(rect("#scrubwrap"), (604, 972, 660, 56))
        self.assertRegex(self.css, r"#scrub\{[^}]*width:660px")
        self.assertIn("xs=function(t){return 616+636*t/END;}", self.js)
        self.assertEqual(rect("#ev"), (48, 104, 1824, 552))
        self.assertRegex(self.css, r"#close,#results\{[^}]*height:56px")
        # two controls the spec itself makes lower than its 56 px minimum: "All events" (its 32 px row; 40 here) and
        # the footer's "Evidence · E" (its 28 px line)
        self.assertRegex(self.css, r"#allev\{height:40px;")
        self.assertRegex(self.css, r"#evbtn\{left:1712px;top:1040px;width:160px;height:28px;")
        self.assertIn("button:focus-visible,#scrubwrap:focus-within{outline:4px solid var(--cyan);outline-offset:4px}", self.css)
        self.assertNotIn("outline:none", self.css)
        self.assertNotIn("outline:0", self.css)

    def test_r83_the_run_selector_is_one_group(self):
        def body(sel):
            return re.search(re.escape(sel) + r"\{([^}]*)\}", self.css).group(1)
        # one outline of 2 px in the instrument-line colour, 8 px radius at the outer corners only, and 1 px
        # dividers at x=1520 and x=1736 (the left edges of the second and third button); square inner corners
        self.assertRegex(self.css, r"(?m)^button\{[^}]*border:2px solid var\(--line\);border-radius:8px")
        self.assertTrue(body("#tab-0").endswith("left:1336px;top:24px;width:184px;height:56px;border-radius:8px 0 0 8px;border-right:0"))
        self.assertTrue(body("#tab-1").endswith("left:1520px;top:24px;width:216px;height:56px;border-radius:0;"
                                                "border-left:1px solid var(--line);border-right:0"))
        self.assertTrue(body("#tab-both").endswith("left:1736px;top:24px;width:136px;height:56px;border-radius:0 8px 8px 0;"
                                                   "border-left:1px solid var(--line)"))
        self.assertEqual((1336 + 184, 1520 + 216, 1736 + 136), (1520, 1736, 1872))           # the three meet edge to edge
        self.assertIn("#tab-0.on,#tab-1.on,#tab-both.on{border-color:var(--line)}", self.css)   # the outline stays one colour
        self.assertIn("button:focus-visible{z-index:1}", self.css)                           # the focus outline is not covered
        # a selector of one button (one row) keeps its whole outline
        solo = "#tab-0{border-radius:8px;border-right:2px solid var(--line)}"
        self.assertNotIn(solo, self.css)
        one = hero_page.build_html(hero_page.load(RUN_DIR, ["C7"], VER, TL, "checker-v1"))
        self.assertEqual((one.count(solo), one.count('id="tab-1"'), one.count('id="tab-both"')), (1, 0, 0))

    def test_nothing_is_shown_only_on_hover_and_the_state_is_in_the_fragment(self):
        self.assertNotIn(":hover", self.css)
        self.assertNotIn("title=", self.static)
        self.assertNotIn("mouseover", self.js)
        self.assertIn('"#row="+S.mode+"&cycle="+S.tick', self.js)
        for key in ('" "', '"ArrowRight"', '"ArrowLeft"', '"Home"', '"End"', '"f"', '"b"', '"d"', '"D"', '"e"', '"E"'):
            self.assertIn("e.key===" + key, self.js)
        self.assertIn("var step=e.shiftKey?10:1;", self.js)


if __name__ == "__main__":
    unittest.main()

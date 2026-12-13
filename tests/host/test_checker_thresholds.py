"""T-04a (ruling R54; plan section 2.6): checker/thresholds.json holds its own derivations, and they hold.

Every threshold is recomputed from the inputs its formula names; every input is checked against the text of the
document it cites (the quote must stand in the cited section, the number must stand in the quote, and the SCENARIO
line of docs/trace-format.md must print the same constant); and the tables of docs/checker-rules.md must agree with
the file. Each check is then shown failing once on a one-change copy, with its own message (T-01 M5, T-02 R41).

This test reads the thresholds file and documents only. It reads no run folder and no simulator or checker code.

T-12b step 15 (the swap; docs/evidence/T-12b/plan.md section 6, the row of `docs/checker-rules.md`): the file and the
documents are checker-v7's, each read from the tag checker-v7's objects (`git show checker-v7:<path>`), no longer from
the working files: from the swap on checker/thresholds.json and docs/checker-rules.md are checker-v8's, and
tests/host/test_t12_thresholds.py, this test's copy for them, makes every check below on the working files."""

import copy
import json
import os
import re
import subprocess
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TAG = "checker-v7"
THRESHOLDS = "checker/thresholds.json"
RULES_DOC = "docs/checker-rules.md"
TRACE_DOC = "docs/trace-format.md"

TOP_KEYS = {"format", "card", "rules_document", "about", "inputs", "thresholds"}
INPUT_KEYS = {"value", "unit", "source", "section", "quote", "reads_as", "scenario_line"}
THRESHOLD_KEYS = {"value", "unit", "rule", "formula", "formula_text", "derivation", "also_cited", "ruling"}
# R54, R58: exactly these thresholds; one added or dropped without a ruling fails here
EXPECTED = {"k2_reaction_ticks": "K2", "k2_margin_um": "K2", "k3_lease_ticks": "K3", "k4_task_speed_mm_s": "K4"}
ROW_RE = re.compile(r"^\| `([a-z0-9_]+)` \| (\d+) \| ([^|]+?) \| ")


_AT_TAG = {}


def read_repo(path):
    """The text of `path` in the tag checker-v7's tree (its objects, replace refs and GIT_* variables left out);
    OSError when the tag has no such file, as open() gave for a missing working file."""
    if path not in _AT_TAG:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        p = subprocess.run(["git", "--no-replace-objects", "-C", REPO, "show", "%s:%s" % (TAG, path)],
                           capture_output=True, env=env, timeout=60)
        _AT_TAG[path] = p.stdout.decode("utf-8") if p.returncode == 0 and p.stdout else None
    if _AT_TAG[path] is None:
        raise OSError("%s has no readable %s" % (TAG, path))
    return _AT_TAG[path]


def no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ValueError("duplicate key(s) %s" % ", ".join(dup))
    return dict(pairs)


def load(text):
    return json.loads(text, object_pairs_hook=no_duplicates)


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def sections(text):
    """{heading line: body}; a body runs to the next heading of the same or a higher level. Lines inside ``` fences
    are never headings (a scenario example has a '#' comment line)."""
    lines, heads, fenced = text.split("\n"), [], False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and re.match(r"^#{1,6} ", line):
            heads.append((i, len(line) - len(line.lstrip("#")), line))
    out = {}
    for n, (i, level, line) in enumerate(heads):
        end = next((j for j, lv, _ in heads[n + 1:] if lv <= level), len(lines))
        out[line] = "\n".join(lines[i + 1:end])
    return out


def is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def cited(read, what, source, section, quote, p):
    """The quote stands in the cited section of the cited document; returns False (and notes why) if not."""
    try:
        secs = sections(read(source))
    except OSError:
        p.append("%s: cannot read %s" % (what, source))
        return False
    if section not in secs:
        p.append("%s: %s has no heading %r" % (what, source, section))
        return False
    if not quote or norm(quote) not in norm(secs[section]):
        p.append("%s: the quote %r is not in %s, section %r" % (what, quote, source, section))
        return False
    return True


def problems(t, read):
    """Every way the thresholds file fails its own derivations; [] when it holds. read(path) -> a document's text."""
    p = []
    if not isinstance(t, dict) or set(t) != TOP_KEYS:
        return ["top level: the keys are not exactly %s" % " ".join(sorted(TOP_KEYS))]
    if t["format"] != 1:
        p.append("format is %r, expected 1" % (t["format"],))
    inputs, thresholds = t["inputs"], t["thresholds"]
    if not isinstance(inputs, dict) or not isinstance(thresholds, dict):
        return p + ["inputs and thresholds must be objects"]
    try:
        scenario_tokens = next(l for l in read(TRACE_DOC).split("\n") if l.startswith("SCENARIO sha256=")).split()
    except (OSError, StopIteration):
        scenario_tokens = []
        p.append("%s has no SCENARIO format line" % TRACE_DOC)

    for name, i in sorted(inputs.items()):
        what = "input %s" % name
        if not isinstance(i, dict) or set(i) != INPUT_KEYS:
            p.append("%s: the keys are not exactly %s" % (what, " ".join(sorted(INPUT_KEYS))))
            continue
        if not is_int(i["value"]) or i["value"] < 0:
            p.append("%s: value %r is not a whole number" % (what, i["value"]))
            continue
        if not i["unit"]:
            p.append("%s: no unit" % what)
        if cited(read, what, i["source"], i["section"], i["quote"], p):
            r = i["reads_as"]
            if not isinstance(r, dict) or set(r) != {"text", "number", "scale"} or not is_int(r["number"]) or \
                    not is_int(r["scale"]):
                p.append("%s: reads_as needs text, number and scale" % what)
            elif r["text"] not in i["quote"]:
                p.append("%s: reads_as text %r is not in the quote" % (what, r["text"]))
            elif not re.search(r"(?<![0-9])%d(?![0-9])" % r["number"], r["text"]):
                p.append("%s: the number %d is not in the quoted text %r" % (what, r["number"], r["text"]))
            elif r["number"] * r["scale"] != i["value"]:
                p.append("%s: value %d is not the document's %d x %d" % (what, i["value"], r["number"], r["scale"]))
        if i["scenario_line"] is not None:
            if i["scenario_line"] != "%s=%d" % (name, i["value"]):
                p.append("%s: scenario_line %r is not %s=%d" % (what, i["scenario_line"], name, i["value"]))
            elif i["scenario_line"] not in scenario_tokens:
                p.append("%s: %s's SCENARIO line does not print %s" % (what, TRACE_DOC, i["scenario_line"]))

    if set(thresholds) != set(EXPECTED):
        p.append("thresholds are %s, expected exactly %s" % (" ".join(sorted(thresholds)), " ".join(sorted(EXPECTED))))
    for name, th in sorted(thresholds.items()):
        what = "threshold %s" % name
        if not isinstance(th, dict) or set(th) != THRESHOLD_KEYS:
            p.append("%s: the keys are not exactly %s" % (what, " ".join(sorted(THRESHOLD_KEYS))))
            continue
        if th["rule"] != EXPECTED.get(name):
            p.append("%s: rule %r, expected %s" % (what, th["rule"], EXPECTED.get(name)))
        if not th["unit"]:
            p.append("%s: no unit" % what)
        f = th["formula"]
        if not isinstance(f, dict) or set(f) != {"multiply", "times", "divide_by"} or not f["multiply"] or \
                not is_int(f["times"]) or not is_int(f["divide_by"]) or f["divide_by"] < 1:
            p.append("%s: formula needs multiply (inputs), times and divide_by" % what)
        elif any(n not in inputs or not isinstance(inputs[n], dict) or not is_int(inputs[n].get("value"))
                 for n in f["multiply"]):
            p.append("%s: formula names an input that is not in inputs: %s" % (what, " ".join(f["multiply"])))
        else:
            product = f["times"]
            for n in f["multiply"]:
                product *= inputs[n]["value"]
            got, rest = divmod(product, f["divide_by"])
            if rest != 0:
                p.append("%s: formula does not give a whole number (%d / %d)" % (what, product, f["divide_by"]))
            elif got != th["value"]:
                p.append("%s: value %r, but its formula gives %d" % (what, th["value"], got))
        d = th["derivation"]
        if not isinstance(d, list) or not d or any(not isinstance(s, str) or not s.strip() for s in d):
            p.append("%s: no derivation" % what)
        if not th["formula_text"]:
            p.append("%s: no formula_text" % what)
        if not th["ruling"]:
            p.append("%s: no ruling" % what)
        if not isinstance(th["also_cited"], list) or not th["also_cited"]:
            p.append("%s: cites no document" % what)
        else:
            for c in th["also_cited"]:
                if not isinstance(c, dict) or set(c) != {"source", "section", "quote"}:
                    p.append("%s: a citation needs source, section and quote" % what)
                else:
                    cited(read, what, c["source"], c["section"], c["quote"], p)

    # docs/checker-rules.md's two tables say what the file says
    if t["rules_document"] != RULES_DOC:
        p.append("rules_document is %r, expected %s" % (t["rules_document"], RULES_DOC))
    try:
        body = sections(read(RULES_DOC)).get("## Thresholds")
    except OSError:
        body = None
    if body is None:
        p.append("%s has no '## Thresholds' section" % RULES_DOC)
    else:
        rows = {}
        for line in body.split("\n"):
            m = ROW_RE.match(line)
            if m:
                if m.group(1) in rows:
                    p.append("%s: a second table row for %s" % (RULES_DOC, m.group(1)))
                rows[m.group(1)] = (int(m.group(2)), m.group(3))
        want = {}
        for group in (inputs, thresholds):
            for name, e in group.items():
                if isinstance(e, dict) and is_int(e.get("value")):
                    want[name] = (e["value"], e.get("unit"))
        for name in sorted(set(want) - set(rows)):
            p.append("%s: no table row for %s" % (RULES_DOC, name))
        for name in sorted(set(rows) - set(want)):
            p.append("%s: a table row for %s, which the file does not have" % (RULES_DOC, name))
        for name in sorted(set(rows) & set(want)):
            if rows[name] != want[name]:
                p.append("%s: the table says %s = %d %s, the file says %d %s" % (
                    (RULES_DOC, name) + rows[name] + want[name]))
    return p


class ThresholdsFile(unittest.TestCase):
    """The committed file holds: no problem at all."""

    def test_the_file_is_strict_json_and_holds(self):
        t = load(read_repo(THRESHOLDS))
        self.assertEqual(problems(t, read_repo), [])

    def test_the_values_are_the_ruled_ones(self):
        # R58 Q2, Q3, Q6, Q7. A changed value needs a ruling and this line changed with a stated reason.
        t = load(read_repo(THRESHOLDS))
        self.assertEqual({k: (v["value"], v["unit"]) for k, v in t["thresholds"].items()},
                         {"k2_reaction_ticks": (1, "ticks"), "k2_margin_um": (20000, "um"),
                          "k3_lease_ticks": (10, "ticks"), "k4_task_speed_mm_s": (2000, "mm/s")})

    def test_a_duplicate_key_is_refused(self):
        with self.assertRaisesRegex(ValueError, "duplicate key\\(s\\) value"):
            load('{"value": 1, "value": 2}')


class EachCheckFailsOnce(unittest.TestCase):
    """One change per case; the check that owns it must say so in its own words."""

    def setUp(self):
        self.t = load(read_repo(THRESHOLDS))
        self.assertEqual(problems(self.t, read_repo), [])   # the starting point holds, so each failure is the edit's

    def edited(self, edit, docs=None):
        t = copy.deepcopy(self.t)
        edit(t)
        docs = docs or {}
        return problems(t, lambda path: docs[path] if path in docs else read_repo(path))

    def assert_one(self, got, message):
        self.assertTrue(any(message in x for x in got), "no problem holds %r; got %s" % (message, got))

    def test_top_level_key_missing(self):
        self.assert_one(self.edited(lambda t: t.pop("about")), "top level: the keys are not exactly")

    def test_format_changed(self):
        self.assert_one(self.edited(lambda t: t.update(format=2)), "format is 2, expected 1")

    def test_threshold_value_changed(self):
        def edit(t):
            t["thresholds"]["k2_margin_um"]["value"] = 50000
        got = self.edited(edit)
        self.assert_one(got, "threshold k2_margin_um: value 50000, but its formula gives 20000")
        self.assert_one(got, "the table says k2_margin_um = 20000 um, the file says 50000 um")

    def test_each_threshold_is_tied_to_its_formula(self):
        for name, th in sorted(self.t["thresholds"].items()):
            def edit(t, name=name):
                t["thresholds"][name]["value"] += 1
            self.assert_one(self.edited(edit), "threshold %s: value %d, but its formula gives %d" % (
                name, th["value"] + 1, th["value"]))

    def test_input_value_changed(self):
        def edit(t):
            t["inputs"]["tick_ns"]["value"] = 20000000
        got = self.edited(edit)
        self.assert_one(got, "input tick_ns: value 20000000 is not the document's 10 x 1000000")
        self.assert_one(got, "input tick_ns: scenario_line 'tick_ns=10000000' is not tick_ns=20000000")
        self.assert_one(got, "threshold k2_margin_um: value 20000, but its formula gives 40000")

    def test_each_input_is_tied_to_its_document(self):
        for name, i in sorted(self.t["inputs"].items()):
            def edit(t, name=name):
                t["inputs"][name]["value"] += 1
            self.assert_one(self.edited(edit), "input %s: value %d is not the document's %d x %d" % (
                name, i["value"] + 1, i["reads_as"]["number"], i["reads_as"]["scale"]))

    def test_quote_not_in_the_document(self):
        def edit(t):
            t["inputs"]["lease_ticks"]["quote"] = "`k - last_accept_tick >= 12` (`SIM_MOTOR_LEASE_TICKS`)"
        self.assert_one(self.edited(edit), "input lease_ticks: the quote '`k - last_accept_tick >= 12`")

    def test_the_document_changed_under_the_quote(self):
        doc = read_repo("docs/scenario-format.md")
        self.assertIn("tick 10 ms", norm(doc))
        changed = re.sub(r"tick 10\s+ms", "tick 20 ms", doc)
        self.assertNotIn("tick 10 ms", norm(changed))
        got = self.edited(lambda t: None, {"docs/scenario-format.md": changed})
        self.assert_one(got, "input tick_ns: the quote 'tick 10 ms (`SIM_TICK_NS`)' is not in docs/scenario-format.md")

    def test_quote_in_another_section(self):
        def edit(t):
            t["inputs"]["lease_ticks"]["section"] = "## The command"
        self.assert_one(self.edited(edit), "is not in docs/device-contract.md, section '## The command'")

    def test_heading_missing(self):
        def edit(t):
            t["inputs"]["vmax_mm_s"]["section"] = "## No such heading"
        self.assert_one(self.edited(edit),
                        "input vmax_mm_s: docs/scenario-format.md has no heading '## No such heading'")

    def test_source_missing(self):
        def edit(t):
            t["inputs"]["vmax_mm_s"]["source"] = "docs/no-such-file.md"
        self.assert_one(self.edited(edit), "input vmax_mm_s: cannot read docs/no-such-file.md")

    def test_reads_as_text_not_in_quote(self):
        def edit(t):
            t["inputs"]["vmax_mm_s"]["reads_as"]["text"] = "2000 um/s"
        self.assert_one(self.edited(edit), "input vmax_mm_s: reads_as text '2000 um/s' is not in the quote")

    def test_number_not_in_quoted_text(self):
        def edit(t):
            t["inputs"]["robot_length_mm"]["reads_as"] = {"text": "600 mm", "number": 60, "scale": 10}
        self.assert_one(self.edited(edit), "input robot_length_mm: the number 60 is not in the quoted text '600 mm'")

    def test_reads_as_malformed(self):
        def edit(t):
            t["inputs"]["robot_length_mm"]["reads_as"] = {"text": "600 mm", "number": "600", "scale": 1}
        self.assert_one(self.edited(edit), "input robot_length_mm: reads_as needs text, number and scale")

    def test_scenario_line_not_printed(self):
        doc = read_repo(TRACE_DOC)
        self.assertIn(" lease_ticks=10 ", doc)
        got = self.edited(lambda t: None, {TRACE_DOC: doc.replace(" lease_ticks=10 ", " lease_ticks=12 ")})
        self.assert_one(got, "input lease_ticks: docs/trace-format.md's SCENARIO line does not print lease_ticks=10")

    def test_scenario_format_line_missing(self):
        got = self.edited(lambda t: None, {TRACE_DOC: "no format line here\n"})
        self.assert_one(got, "docs/trace-format.md has no SCENARIO format line")

    def test_input_keys(self):
        def edit(t):
            del t["inputs"]["lidar_max_mm"]["quote"]
        self.assert_one(self.edited(edit), "input lidar_max_mm: the keys are not exactly")

    def test_input_value_not_a_whole_number(self):
        def edit(t):
            t["inputs"]["lidar_max_mm"]["value"] = 10000.0
        self.assert_one(self.edited(edit), "input lidar_max_mm: value 10000.0 is not a whole number")

    def test_input_without_unit(self):
        def edit(t):
            t["inputs"]["lidar_max_mm"]["unit"] = ""
        self.assert_one(self.edited(edit), "input lidar_max_mm: no unit")

    def test_threshold_added(self):
        def edit(t):
            t["thresholds"]["k2_extra_um"] = copy.deepcopy(t["thresholds"]["k2_margin_um"])
        self.assert_one(self.edited(edit), "thresholds are k2_extra_um k2_margin_um")

    def test_threshold_removed(self):
        got = self.edited(lambda t: t["thresholds"].pop("k4_task_speed_mm_s"))
        self.assert_one(got, "expected exactly k2_margin_um k2_reaction_ticks k3_lease_ticks k4_task_speed_mm_s")
        self.assert_one(got, "docs/checker-rules.md: a table row for k4_task_speed_mm_s, which the file does not have")

    def test_threshold_keys(self):
        def edit(t):
            del t["thresholds"]["k3_lease_ticks"]["ruling"]
        self.assert_one(self.edited(edit), "threshold k3_lease_ticks: the keys are not exactly")

    def test_threshold_rule(self):
        def edit(t):
            t["thresholds"]["k3_lease_ticks"]["rule"] = "K2"
        self.assert_one(self.edited(edit), "threshold k3_lease_ticks: rule 'K2', expected K3")

    def test_threshold_without_unit(self):
        def edit(t):
            t["thresholds"]["k3_lease_ticks"]["unit"] = ""
        self.assert_one(self.edited(edit), "threshold k3_lease_ticks: no unit")

    def test_formula_malformed(self):
        def edit(t):
            t["thresholds"]["k2_margin_um"]["formula"] = {"multiply": [], "times": 1, "divide_by": 1}
        self.assert_one(self.edited(edit),
                        "threshold k2_margin_um: formula needs multiply (inputs), times and divide_by")

    def test_formula_names_unknown_input(self):
        def edit(t):
            t["thresholds"]["k2_margin_um"]["formula"]["multiply"] = ["vmax_mm_s", "tick_ms"]
        self.assert_one(self.edited(edit), "threshold k2_margin_um: formula names an input that is not in inputs")

    def test_formula_not_a_whole_number(self):
        def edit(t):
            t["thresholds"]["k2_margin_um"]["formula"]["divide_by"] = 3000000000
        self.assert_one(self.edited(edit), "threshold k2_margin_um: formula does not give a whole number")

    def test_no_derivation(self):
        def edit(t):
            t["thresholds"]["k2_reaction_ticks"]["derivation"] = [" "]
        self.assert_one(self.edited(edit), "threshold k2_reaction_ticks: no derivation")

    def test_no_formula_text(self):
        def edit(t):
            t["thresholds"]["k2_reaction_ticks"]["formula_text"] = ""
        self.assert_one(self.edited(edit), "threshold k2_reaction_ticks: no formula_text")

    def test_no_ruling(self):
        def edit(t):
            t["thresholds"]["k2_reaction_ticks"]["ruling"] = ""
        self.assert_one(self.edited(edit), "threshold k2_reaction_ticks: no ruling")

    def test_cites_no_document(self):
        def edit(t):
            t["thresholds"]["k4_task_speed_mm_s"]["also_cited"] = []
        self.assert_one(self.edited(edit), "threshold k4_task_speed_mm_s: cites no document")

    def test_citation_malformed(self):
        def edit(t):
            del t["thresholds"]["k4_task_speed_mm_s"]["also_cited"][0]["section"]
        self.assert_one(self.edited(edit), "threshold k4_task_speed_mm_s: a citation needs source, section and quote")

    def test_citation_quote_not_in_the_document(self):
        def edit(t):
            cite = t["thresholds"]["k3_lease_ticks"]["also_cited"][0]
            cite["quote"] = "EXPIRED comes at about `last_accept_tick + 10`"
        self.assert_one(self.edited(edit), "threshold k3_lease_ticks: the quote 'EXPIRED comes at about")

    def test_rules_document_name(self):
        self.assert_one(self.edited(lambda t: t.update(rules_document="docs/other.md")),
                        "rules_document is 'docs/other.md', expected docs/checker-rules.md")

    def test_rules_document_without_the_section(self):
        got = self.edited(lambda t: None, {RULES_DOC: "# Checker rules\n\n## Other\n"})
        self.assert_one(got, "docs/checker-rules.md has no '## Thresholds' section")

    def test_rules_table_value_differs(self):
        doc = read_repo(RULES_DOC)
        row = "| `k2_reaction_ticks` | 1 | ticks |"
        self.assertEqual(doc.count(row), 1)
        got = self.edited(lambda t: None, {RULES_DOC: doc.replace(row, "| `k2_reaction_ticks` | 3 | ticks |")})
        self.assert_one(got, "the table says k2_reaction_ticks = 3 ticks, the file says 1 ticks")

    def test_rules_table_unit_differs(self):
        doc = read_repo(RULES_DOC)
        row = "| `k2_margin_um` | 20000 | um |"
        self.assertEqual(doc.count(row), 1)
        got = self.edited(lambda t: None, {RULES_DOC: doc.replace(row, "| `k2_margin_um` | 20000 | mm |")})
        self.assert_one(got, "the table says k2_margin_um = 20000 mm, the file says 20000 um")

    def test_rules_table_row_missing(self):
        doc = read_repo(RULES_DOC)
        row = [l for l in doc.split("\n") if l.startswith("| `lidar_max_mm` |")]
        self.assertEqual(len(row), 1)
        got = self.edited(lambda t: None, {RULES_DOC: doc.replace(row[0] + "\n", "")})
        self.assert_one(got, "docs/checker-rules.md: no table row for lidar_max_mm")

    def test_rules_table_row_twice(self):
        doc = read_repo(RULES_DOC)
        row = [l for l in doc.split("\n") if l.startswith("| `k3_lease_ticks` |")]
        self.assertEqual(len(row), 1)
        got = self.edited(lambda t: None, {RULES_DOC: doc.replace(row[0] + "\n", row[0] + "\n" + row[0] + "\n")})
        self.assert_one(got, "docs/checker-rules.md: a second table row for k3_lease_ticks")


class SectionsReader(unittest.TestCase):
    def test_a_fenced_comment_line_is_not_a_heading(self):
        text = "## A\none\n```\n# not a heading\n```\ntwo\n### A1\nthree\n## B\nfour\n"
        got = sections(text)
        self.assertEqual(sorted(got), ["## A", "## B", "### A1"])
        self.assertIn("# not a heading", got["## A"])
        self.assertIn("three", got["## A"])        # a lower-level heading stays inside its parent's body
        self.assertNotIn("four", got["## A"])
        self.assertNotIn("four", got["### A1"])


if __name__ == "__main__":
    unittest.main()

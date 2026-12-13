"""T-12b plan step 5 (NEXT 117 item 2; plan sections 2.5 and 8 step 5): checker/gates.py, checker-v8-pre's timing
gate (docs/checker-rules.md, "The timing gate"; docs/spec-v1.md D4.1, D4.2, D4.3, D4.4, D4.7 and D4.8, each ruled (a)
by R255; D2.1's step 4). The cases:
  - D4.7's four committed rows: each row's late cycle by measure 2 with the deadline rebuilt from TRACE (an inference),
    the only late cycle, its figure as D4.7's table prints it, and the verdicts the gate alone gives (the doubts that
    D4.7 also names are plan step 6);
  - sections the T-12 harness (tests/host/test_t12_rules.py, loaded as a module) prints from its fixtures, in made-up
    one-row runs, with CYCLE lines changed here so that chosen cycles are late: the measure, cycle 0, the overrun, the
    limit, and each rule's span;
  - made-up results for what no fixture gives yet: K8's span, K5 and K6 with late cycles, spans the facts do not give.
Every test fails on checker8 as it was before this step, which has no gates.py (docs/evidence/T-12b/step5/red.txt);
the mutants of plan section 2.5 are each caught by the test they name (docs/evidence/T-12b/step5/mutants.txt)."""
import importlib.util
import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TESTS = os.path.join(REPO, "tests", "host")
GATES = os.path.join(REPO, "checker", "gates.py")
SPEC = os.path.join(REPO, "docs", "spec-v1.md")
T = None
G = None
ROWS = {}
MS6 = 6000000
# D4.7's table (docs/spec-v1.md, ruled by R255): run folder, row, the late cycle, its measure-2 figure in ms, and the
# verdicts the timing gate alone gives (K1-K8 from T-12b plan step 9, when K6 and K8 joined RULES: neither applies on
# these four committed rows, a committed form and no F8; None: the rule does not apply)
D47 = (("T-04b/runs/matrix-ai-patch-1-20261117T224649Z", "M1", 317, "6.845",
        {"K1": None, "K2": None, "K3": None, "K4": "INCONCLUSIVE", "K5": None, "K6": None, "K7": None, "K8": None}),
       ("T-05/runs/lab-20261114T041215Z", "C5", 136, "6.706",
        {"K1": "INCONCLUSIVE", "K2": "INCONCLUSIVE", "K3": "INCONCLUSIVE", "K4": "INCONCLUSIVE", "K5": None,
         "K6": None, "K7": None, "K8": None}),
       ("T-03b/runs/lab-20261116T155030Z", "C6", 598, "17.424",
        {"K1": "INCONCLUSIVE", "K2": "INCONCLUSIVE", "K3": None, "K4": "PASS", "K5": None, "K6": None, "K7": None,
         "K8": None}),
       ("T-04d/runs/lab-20261119T173829Z", "C9", 327, "14.365",
        {"K1": None, "K2": None, "K3": None, "K4": "INCONCLUSIVE", "K5": "PASS", "K6": None, "K7": None,
         "K8": None}))


def setUpModule():
    global T, G
    spec = importlib.util.spec_from_file_location("t12b_timing_t12", os.path.join(TESTS, "test_t12_rules.py"))
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    T.setUpModule()
    if os.path.exists(GATES):
        spec = importlib.util.spec_from_file_location("t12b_timing_gates", GATES)
        G = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(G)


def tearDownModule():
    T.tearDownModule()


def late(lines, changes):
    """The section's lines with CYCLE k's wall_ns and done_ns set to its deadline plus (lateness, overrun), for each
    k of changes. T-12c (R415 item 3): tick k's TRACE line gets the same wall_ns (its last field), as simd writes one
    time to both; before R415 this changed the CYCLE line alone, which the row gate now refuses as a contradiction."""
    out, done, trace_at = [], set(), {}
    for line in lines:
        f = line.split(" ")
        if f[0] == "TRACE":
            trace_at[int(f[1])] = len(out)
        if f[0] == "CYCLE" and int(f[1]) in changes:
            k, deadline = int(f[1]), int(f[2][len("deadline_ns="):])
            lateness, overrun = changes[k]
            line = "CYCLE %d deadline_ns=%d wall_ns=%d done_ns=%d %s" % (k, deadline, deadline + lateness,
                                                                         deadline + overrun, f[5])
            t = out[trace_at[k]].split(" ")
            out[trace_at[k]] = " ".join(t[:-1] + ["%d" % (deadline + lateness)])
            done.add(k)
        out.append(line)
    assert done == set(changes), sorted(set(changes) - done)
    return out


def row(name, changes=None):
    """checker8's row of fixture `name` with the CYCLE changes, and its rules' results in RULES's order."""
    key = (name, tuple(sorted((changes or {}).items())))
    if key not in ROWS:
        scn, fault, lines = T.fixture(name)
        r = T.row_of(scn, late(lines, changes or {}), fault)
        res = T.results(r)
        ROWS[key] = (r, [res[n] for n, _ in T.M["r8"].RULES])
    return ROWS[key]


def committed(run, label):
    v8 = T.M["v8"]
    log, man, _, _ = v8.read_run(os.path.join(REPO, "docs", "evidence", run))
    r = v8.read_row(log, man, label, T.M["th"])
    return r, [fn(r, T.M["th"]["values"]) for _, fn in T.M["r8"].RULES]


def made_up(rule, verdict, **facts):
    return {"rule": rule, "applies": True, "verdict": verdict, "reason": "", "facts": facts, "chain": None,
            "margin": None, "margin_note": None}


def by_rule(results):
    return {r["rule"]: r for r in results}


class Base(unittest.TestCase):
    longMessage = False

    def gate(self, tag, r, results, values=None):
        if G is None:
            self.fail("%s: checker/gates.py is missing" % tag)
        return G.timing_gate(r, results, values or T.M["th"]["values"])

    def sentence(self, cycle, x):
        return G.SENTENCE % (cycle, x, "5")

    def withheld_at(self, tag, out, rule, cycle, x):
        got = by_rule(out)[rule]
        self.assertEqual((got["verdict"], got["reason"]), ("INCONCLUSIVE", self.sentence(cycle, x)),
                         "%s: %s should be withheld by cycle %d, got %s" % (tag, rule, cycle, got))

    def kept(self, tag, before, out, rules):
        b, o = by_rule(before), by_rule(out)
        for rule in rules:
            self.assertIs(o[rule], b[rule], "%s: %s should stay %s, got %s" % (tag, rule, b[rule]["verdict"], o[rule]))


class Measure(Base):
    def test_steady_offset_is_late_by_measure_2(self):
        tag = "T12B-TG-m2"
        r, before = row("k2-aisle", {k: (MS6, MS6) for k in range(0, 701)})
        out, t = self.gate(tag, r, before)
        self.assertEqual((t["measure"], len(t["late"]), t["largest_lateness"], t["within"]),
                         (G.MEASURE_CYCLE, 700, (MS6, 1), False),
                         "%s: every cycle 6 ms after its deadline is late by measure 2, got %s" % (
                             tag, {k: t[k] for k in ("measure", "largest_lateness", "within")}))
        for rule in ("K1", "K2", "K4"):
            self.withheld_at(tag, out, rule, 1, "6")

    def test_cycle_0_is_not_judged(self):
        tag = "T12B-TG-tick0"
        r, before = row("k2-aisle", {0: (9000000, 9000000)})
        out, t = self.gate(tag, r, before)
        self.assertEqual((t["judged"], t["late"], t["within"], t["largest_lateness"]), (700, [], True, (0, 1)),
                         "%s: cycle 0 is the arm time, got %s" % (tag, t))
        self.kept(tag, before, out, ("K1", "K2", "K3", "K4", "K5", "K7"))

    def test_an_overrun_alone_is_late(self):
        tag = "T12B-TG-overrun"
        r, before = row("k2-aisle", {300: (1000000, MS6)})
        out, t = self.gate(tag, r, before)
        self.assertEqual((t["late"], t["largest_lateness"], t["largest_overrun"]),
                         ([(300, 1000000, MS6)], (1000000, 300), (MS6, 300)),
                         "%s: the overrun is judged beside the lateness, got %s" % (tag, t))
        for rule in ("K1", "K2", "K4"):
            self.withheld_at(tag, out, rule, 300, "6")

    def test_the_limit_is_strict_and_comes_from_the_values(self):
        tag = "T12B-TG-limit"
        r, before = row("k2-aisle", {300: (5000000, 5000000)})
        out, t = self.gate(tag, r, before)
        self.assertEqual((t["late"], t["limit_ns"], t["within"]), ([], 5000000, True),
                         "%s: a cycle exactly at the limit is not late, got %s" % (tag, t))
        r, before = row("k2-aisle", {300: (5000001, 5000001)})
        out, t = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K2", 300, "5.000001")
        out, t = self.gate(tag, r, before, dict(T.M["th"]["values"], timing_limit_ns=6000000))
        self.assertEqual((t["late"], t["limit_ns"]), ([], 6000000),
                         "%s: the limit is the values' timing_limit_ns, got %s" % (tag, t))
        self.kept(tag, before, out, ("K1", "K2", "K4"))

    def test_d47_rows(self):
        tag = "T12B-TG-d47"
        for run, label, cycle, x, verdicts in D47:
            with self.subTest(row=label):
                r, before = committed(run, label)
                out, t = self.gate(tag, r, before)
                got = (t["measure"], [c[0] for c in t["late"]], G.ms(t["late"][0][1]) if t["late"] else None,
                       t["largest_lateness"][1], t["largest_overrun"], t["within"])
                self.assertEqual(got, (G.MEASURE_TRACE, [cycle], x, cycle, None, False),
                                 "%s: %s's late cycle is D4.7's, got %s" % (tag, label, got))
                self.assertEqual({o["rule"]: o["verdict"] for o in out}, verdicts,
                                 "%s: %s's verdicts after the gate are D4.7's, got %s" % (
                                     tag, label, {o["rule"]: o["verdict"] for o in out}))
                for rule, verdict in verdicts.items():
                    if verdict == "INCONCLUSIVE":
                        self.withheld_at(tag, out, rule, cycle, x)
                self.kept(tag, before, out, [k for k, v in verdicts.items() if v != "INCONCLUSIVE"])


class Spans(Base):
    def test_a_pass_span_is_the_run(self):
        tag = "T12B-TG-span-pass"
        r, before = row("k2-aisle", {700: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        for rule in ("K1", "K2"):
            self.withheld_at(tag, out, rule, 700, "6")
        self.kept(tag, before, out, ("K4",))       # case 2, its span ends at the job point, 453
        self.assertEqual(by_rule(before)["K4"]["facts"]["job_tick"], 453, "%s: k2-aisle's job point moved" % tag)
        r, before = row("k7-diag")
        total = r["sc"]["ticks_total"]
        r, before = row("k7-diag", {total: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K7", total, "6")

    def test_a_fail_span_ends_at_the_first_breaking_tick(self):
        tag = "T12B-TG-span-fail"
        r, before = row("k2-late", {520: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.kept(tag, before, out, ("K2", "K4"))   # K2 breaks first at 494; K4 case 2, job point 443
        self.withheld_at(tag, out, "K1", 520, "6")  # K1 reaches the person at 570
        r, before = row("k2-late", {494: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K2", 494, "6")
        r, before = row("k7-vertex", {302: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.kept(tag, before, out, ("K7",))        # first contact at 301
        r, before = row("k7-vertex", {301: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K7", 301, "6")

    def test_k3_span_ends_at_n(self):
        tag = "T12B-TG-span-k3"
        r, before = row("k4-fault", {901: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.assertEqual(by_rule(before)["K3"]["facts"]["fault_tick"], 900, "%s: k4-fault's N moved" % tag)
        self.kept(tag, before, out, ("K3", "K4"))   # K3: 1 .. N; K4 case 3: 1 .. the excuse, 900
        for rule in ("K1", "K2"):
            self.withheld_at(tag, out, rule, 901, "6")
        r, before = row("k4-fault", {900: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        for rule in ("K3", "K4"):
            self.withheld_at(tag, out, rule, 900, "6")
        r, before = row("k3-spin-edit")
        n = by_rule(before)["K3"]["facts"]["fault_tick"]
        self.assertEqual(by_rule(before)["K3"]["verdict"], "FAIL", "%s: k3-spin-edit's K3 moved" % tag)
        r, before = row("k3-spin-edit", {n + 1: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.kept(tag, before, out, ("K3",))
        r, before = row("k3-spin-edit", {n: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K3", n, "6")

    def test_k4_spans(self):
        tag = "T12B-TG-span-k4"
        r, before = row("k4-notheld", {302: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.kept(tag, before, out, ("K4",))        # task speed not held: the first tick below it, 301
        r, before = row("k4-notheld", {301: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K4", 301, "6")
        r, before = row("k4-slow")
        last = by_rule(before)["K4"]["facts"]["judged_span_last_tick"]
        self.assertLess(last, r["sc"]["ticks_total"], "%s: k4-slow's judged span reaches the end" % tag)
        r, before = row("k4-slow", {last + 1: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.kept(tag, before, out, ("K4",))        # never at task speed: the judged span's last tick
        r, before = row("k4-slow", {last: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K4", last, "6")
        r, before = row("k4-goal", {602: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.kept(tag, before, out, ("K4",))        # case 2: the job point, 601
        r, before = row("k4-goal", {601: (MS6, MS6)})
        out, _ = self.gate(tag, r, before)
        self.withheld_at(tag, out, "K4", 601, "6")

    def test_k8_span_ends_at_r_regain(self):
        tag = "T12B-TG-span-k8"
        for verdict in ("PASS", "FAIL"):
            k8 = made_up("K8", verdict, r_regain_tick=200)
            r, before = row("k2-aisle", {201: (MS6, MS6)})
            out, _ = self.gate(tag, r, before + [k8])
            self.assertIs(out[-1], k8, "%s: K8 %s should stay, its span ends at 200" % (tag, verdict))
            r, before = row("k2-aisle", {200: (MS6, MS6)})
            out, _ = self.gate(tag, r, before + [k8])
            self.withheld_at(tag, out, "K8", 200, "6")

    def test_k5_and_k6_are_never_gated(self):
        tag = "T12B-TG-not-gated"
        r, before = row("k2-aisle", {k: (MS6, MS6) for k in range(0, 701)})
        extra = [made_up("K5", "PASS"), made_up("K6", "FAIL")]
        out, _ = self.gate(tag, r, before + extra)
        self.assertIs(out[-2], extra[0], "%s: K5 is never gated (D4.4)" % tag)
        self.assertIs(out[-1], extra[1], "%s: K6 is never gated (D4.4)" % tag)

    def test_no_verdict_or_inconclusive_stays(self):
        tag = "T12B-TG-kept"
        r, before = row("k2-aisle", {k: (MS6, MS6) for k in range(0, 701)})
        out, _ = self.gate(tag, r, before)
        self.kept(tag, before, out, ("K3", "K5", "K7"))   # none of them applies
        r, before = row("k3-short")
        total = r["sc"]["ticks_total"]
        r, before = row("k3-short", {k: (MS6, MS6) for k in range(1, total + 1)})
        out, _ = self.gate(tag, r, before)
        self.assertEqual(by_rule(before)["K3"]["verdict"], "INCONCLUSIVE", "%s: k3-short's K3 moved" % tag)
        self.kept(tag, before, out, ("K3",))

    def test_a_span_the_facts_do_not_give_is_inconclusive(self):
        tag = "T12B-TG-nospan"
        r, before = row("k2-aisle")
        total = r["sc"]["ticks_total"]
        cases = [made_up("K2", "FAIL"), made_up("K4", "PASS", case=9), made_up("K8", "PASS"),
                 made_up("K1", "FAIL", contact_tick=total + 1), made_up("K3", "PASS", fault_tick=True),
                 made_up("K4", "FAIL", heading="something else", judged_span_last_tick=5)]
        out, t = self.gate(tag, r, cases)
        self.assertTrue(t["within"], "%s: no cycle is late here" % tag)
        for c, o in zip(cases, out):
            self.assertEqual((o["verdict"], o["reason"]),
                             ("INCONCLUSIVE", "the timing gate cannot read this rule's timing span from its facts"),
                             "%s: %s %s with facts %s should be INCONCLUSIVE, got %s" % (
                                 tag, c["rule"], c["verdict"], c["facts"], o))

    def test_cycles_that_cannot_be_read_withhold_every_gated_rule(self):
        tag = "T12B-TG-cycles"
        r, before = row("k2-aisle")
        short = dict(r, cycles=r["cycles"][:-1])
        given = before + [made_up("K5", "PASS")]
        out, t = self.gate(tag, short, given)
        self.assertIsNone(t, "%s: no figures from cycles that cannot be read" % tag)
        for g, o in zip(given, out):
            if g["rule"] in ("K1", "K2", "K4"):     # k2-aisle's PASSes
                self.assertTrue(o["verdict"] == "INCONCLUSIVE" and
                                o["reason"].startswith("the timing gate cannot read this row's cycles"),
                                "%s: %s should be withheld, got %s" % (tag, g["rule"], o))
            else:
                self.assertIs(o, g, "%s: %s should stay %s, got %s" % (tag, g["rule"], g["verdict"], o))


class Record(Base):
    def test_a_withheld_result_has_the_rules_shape_and_the_gates_record(self):
        tag = "T12B-TG-shape"
        r, before = row("k2-aisle", {300: (1000000, MS6)})
        out, _ = self.gate(tag, r, before)
        got = by_rule(out)["K2"]
        self.assertEqual(set(got), set(T.M["r8"].inconclusive("K2", "x")) | {"gate"},
                         "%s: the keys of a withheld result, got %s" % (tag, sorted(got)))
        self.assertEqual(got["gate"], {"withheld_by": "timing", "verdict": "PASS", "span": [1, 700], "cycle": 300,
                                       "lateness_ns": 1000000, "overrun_ns": MS6},
                         "%s: the gate's record, got %s" % (tag, got["gate"]))
        r8 = T.M["r8"]
        self.assertEqual((G.TICK, G.WALL, G.PASS, G.FAIL, G.INCONCLUSIVE),
                         (r8.TICK, r8.WALL, r8.PASS, r8.FAIL, r8.INCONCLUSIVE),
                         "%s: gates.py's TRACE fields and verdicts are rules.py's" % tag)

    def test_the_sentence_is_d48s(self):
        tag = "T12B-TG-sentence"
        with open(SPEC, encoding="utf-8") as f:
            spec = f.read()
        part = spec[spec.index("### D4.8 "):]
        part = re.sub(r"\s+", " ", part[:part.index("\n### ")])
        m = re.search(r'"INCONCLUSIVE: (the plant ran late: cycle `<k>` was `<x>` ms after its deadline '
                      r'\(limit 5 ms\), in emulation, under the assumptions below\.)"', part)
        self.assertIsNotNone(m, "%s: D4.8's sentence is not in the spec as this test reads it" % tag)
        r, before = row("k2-aisle", {300: (1000000, MS6)})
        out, _ = self.gate(tag, r, before)
        self.assertEqual(by_rule(out)["K1"]["reason"], m.group(1).replace("`<k>`", "300").replace("`<x>`", "6"),
                         "%s: the reason is D4.8's sentence, got %r" % (tag, by_rule(out)["K1"]["reason"]))

    def test_the_limit_is_in_the_thresholds_file(self):
        tag = "T12B-TG-threshold"
        self.assertEqual(T.M["th"]["values"].get("timing_limit_ns"), 5000000,
                         "%s: checker/thresholds.json's timing_limit_ns is D4.2's 5 ms" % tag)
        self.assertIsNotNone(G, "%s: checker/gates.py is missing" % tag)


if __name__ == "__main__":
    unittest.main()

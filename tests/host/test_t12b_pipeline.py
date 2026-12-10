"""T-12b plan step 9 (NEXT 119 item 2; plan sections 2.7 and 8 step 9): checker8/check.py runs D2.1 (a)'s steps in
their order (docs/spec-v1.md D2.1, ruled by R255) and checker8/report.py prints T-12b's sentences. The cases:
  - D2.1's S-02 test, one fixture per step, each withholding a PASS that the next step would give, on made-up one-row
    runs (tests/host/test_t12b_k8.py's and test_t12b_k6.py's sections) whose manifest and run gate answer rule out
    every doubt unless a case opens one: step 1, the run gate's integrity refusal (Q-V2 (a), R180), a copy of
    matrix-reference-20261117T223046Z with one hex digit of lab_test's dump line changed in serial.log (the calibration
    list's h-byte-edit): exit 3 and every rule INCONCLUSIVE, where the rules alone give PASSes on the same rows; step 2,
    the row gate's allowance schedule check (Q-C1 (a)); step 3, an open doubt; step 4, a late cycle; step 5, a rule's
    own input (K6's reject_total); a PASS that steps 3 and 4 would both withhold names the doubt; step 8, the run scope;
  - R399 item 1: K8's timing span runs to the later of R_regain and the end of the span K4 judged from c is judged
    over: a late cycle at 550, after R_regain (500) and before that end (600), withholds K8's PASS; without K4 from c
    (no command by R_regain) the span is 1 .. R_regain;
  - the report: K6's and K8's sentences as the document's third table gives them, every verdict cell's seven doubts and
    the three stated limits (D5.3 (a)), the timing gate's line (D4.8 (a)), K5's description (R231), the contract line
    (D6.1 (a), Q-K6b (a)), the witness's line, the assumptions read from the run's records (Requirement 4.A), and the
    run gate's integrity forms as the gate printed them in planted copies.
checker8's files are loaded by path with sys.modules holding checker8's own modules under the names they import: make
host-test runs every test file in one process, where checker/rules.py and checker/report.py are already `rules` and
`report` (T-12b step 8's suite run 1)."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TESTS = os.path.join(REPO, "tests", "host")
CHECKER8 = os.path.join(REPO, "checker8")
DOC = os.path.join(REPO, "docs", "checker-rules-v8.md")
CALIBRATION = os.path.join(REPO, "docs", "evidence", "T-12b", "calibration.txt")
REF = os.path.join(REPO, "docs", "evidence", "T-04b", "runs", "matrix-reference-20261117T223046Z")
REF_ROWS = ("M1", "M2", "M3", "M4", "M5")
RULES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")
COMMIT = "c" * 40
ENFORCING = "sec" "ure"   # mkqnximage's enforcing --secpol mode, spelled in parts as checker8/doubts.py spells it
ANSWERS = {"run": "R", "commit": COMMIT, "descends_from_d5aceed": "yes", "made_before_e61bfbd": "no"}
EXIT_PLAIN = ("EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
              "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
              "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0")
LATE = (6000000, 0)   # a cycle 6 ms after its deadline, its work done on time: over the 5 ms limit
# the run gate's lines for three planted one-byte changes of a copy of matrix-reference-20261117T223046Z (plan step 9:
# a hex digit of lab_test's dump line in serial.log; a byte of deploy-manifest.txt, which gives two lines)
GATE_LINES = (
    "  - serial.log dump line for lab_test says sha256 "
    "0f2aa72667458cb6236851bd3f709894cf097d4f4294c3cd84e7b7977c772812, matches manifest: yes; manifest says "
    "2f2aa72667458cb6236851bd3f709894cf097d4f4294c3cd84e7b7977c772812",
    "  - deploy-manifest.sha256 says 3cd0e8eaed4edbec0a9c9f5866253af42d9434b4753a6ea30adae5a0f5657922, "
    "deploy-manifest.txt hashes to 1235c37a7d1c3ee1d9f37fd4cab3c836c2ef23c7f58514fb25f0b1d21e1ecebd",
    "  - env.txt manifest_sha256=3cd0e8eaed4edbec0a9c9f5866253af42d9434b4753a6ea30adae5a0f5657922, "
    "deploy-manifest.txt hashes to 1235c37a7d1c3ee1d9f37fd4cab3c836c2ef23c7f58514fb25f0b1d21e1ecebd")
K8T = K6T = TT = None
M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_as(name, path, names):
    """Load a checker8 file with sys.modules holding `names` (checker8's own modules) while it runs, and sys.path as it
    was after it (check.py puts its folder first)."""
    saved, path_before = {k: sys.modules.get(k) for k in names}, list(sys.path)
    sys.modules.update(names)
    try:
        return load(name, path)
    finally:
        sys.path[:] = path_before
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def setUpModule():
    global K8T, K6T, TT
    K8T = load("t12b_pipe_k8", os.path.join(TESTS, "test_t12b_k8.py"))
    K8T.setUpModule()
    K6T = K8T.K6H
    TT = load("t12b_pipe_timing", os.path.join(TESTS, "test_t12b_timing.py"))   # its late() only
    M["ev"], M["th"] = K6T.M["v8"], K6T.M["th"]
    M["geo"] = load("t12b_pipe_geometry", os.path.join(CHECKER8, "geometry.py"))
    M["r8"] = load_as("t12b_pipe_rules", os.path.join(CHECKER8, "rules.py"), {"geometry": M["geo"]})
    for key, name in (("gates", "gates"), ("doubts", "doubts"), ("cmp", "compliance"), ("plant", "plant"),
                      ("rep", "report")):
        M[key] = load("t12b_pipe_" + name, os.path.join(CHECKER8, name + ".py"))
    M["w"] = load_as("t12b_pipe_witness", os.path.join(CHECKER8, "witness.py"),
                     {"geometry": M["geo"], "plant": M["plant"], "rules": M["r8"]})
    M["check"] = load_as("t12b_pipe_check", os.path.join(CHECKER8, "check.py"),
                         {"compliance": M["cmp"], "doubts": M["doubts"], "evidence_in": M["ev"], "gates": M["gates"],
                          "report": M["rep"], "rules": M["r8"], "witness": M["w"]})


def tearDownModule():
    K8T.tearDownModule()


def values():
    return M["th"]["values"]


def gate(result):
    """A result's gate record, {} when it has none (an assertion, not a KeyError, then names the test's tag)."""
    return result.get("gate") or {}


def manifest_lines():
    """The manifest lines that rule out the doubts: the image's commit, the policy list's first blob (the list plan step
    6 froze) and the enforcing --secpol mode."""
    return ("git_commit=%s\nstage_blob %s target/secpol/lab-policy.txt stage/policy.txt ok\n"
            "mkqnximage_cmd=mkqnximage --secpol=%s\n" % (COMMIT, sorted(M["ev"].load_policies())[0], ENFORCING))


def made_run(scn, lines, exit_line=EXIT_PLAIN):
    """(the parsed serial log, the manifest) of a made-up one-row run, row R: the runner's section (SPAWN's controller
    pid 11, uid 1000, gid 1000) and simd's; the manifest names the image's commit, a listed policy and the enforcing
    --secpol mode, so that with ANSWERS every doubt is ruled out unless the section opens one."""
    s = K6T.sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=none "
           "at_tick=none args=0" % (os.path.basename(scn), s, K6T.CONTROLLER_SHA, K6T.SIMD_SHA))
    text = "\n".join([
        "=== CRASHLAB BEGIN runner.R", run,
        "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
        "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0", exit_line,
        "=== CRASHLAB END runner.R rc=0", "=== CRASHLAB BEGIN simd.R"] + list(lines) +
        ["=== CRASHLAB END simd.R rc=0", "=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n%s" % (
        s, os.path.basename(scn), K6T.CONTROLLER_SHA, K6T.SIMD_SHA, manifest_lines())
    return K6T.M["e8"].parse(text, test_owner="lab_test"), man


def read(scn, lines, exit_line=EXIT_PLAIN):
    """The row gate's row without the allowance schedule's check (evidence_in.read_row, as before plan step 9)."""
    log, man = made_run(scn, lines, exit_line)
    return M["ev"].read_row(log, man, "R", M["th"], os.path.dirname(scn))


def gated(scn, lines, exit_line=EXIT_PLAIN):
    """D2.1's step 2 as check.py runs it (check.gate_row)."""
    log, man = made_run(scn, lines, exit_line)
    return M["check"].gate_row(log, man, "R", M["th"], os.path.dirname(scn))


def f8_lines(after, late=(), edit=None):
    """An F8 row's section (tests/host/test_t12b_k8.py's scenario k8-1d: the crash at 400, R_regain 500, 600 ticks)
    with each cycle of `late` 6 ms after its deadline."""
    return TT.late(K8T.lines_of("f8", after, edit), {k: LATE for k in late})


def f8_row(after, late=(), edit=None):
    return read(K8T.M["scn"]["f8"], f8_lines(after, late, edit), K8T.EXIT + K8T.RESTARTED % "21")


def plain_row(late=(), edit=None):
    """A cruising 1D row with no fault and no person (scenario k8-1d-nof8): K6 PASS and K4 FAIL; K1, K2, K3, K8 do
    not apply."""
    lines = TT.late(K8T.lines_of("nof8", K8T.accepts(400, 600), fault=None), {k: LATE for k in late})
    return read(K8T.M["scn"]["nof8"], K8T.T.apply_edit(lines, edit) if edit else lines)


def judge(row, answers=ANSWERS):
    """check.judge_row: (the results by rule, the extras, the checker errors)."""
    results, extras, errors = M["check"].judge_row(row, values(), answers, M["ev"].load_policies(),
                                                   M["ev"].load_controllers())
    return {r["rule"]: r for r in results}, extras, errors


def verdicts(res):
    return {k: r["verdict"] for k, r in res.items()}


def doc_table3():
    """{case: sentence} of the document's "The sentences T-12b adds" table, backquotes removed."""
    with open(DOC, encoding="utf-8") as f:
        part = f.read().split("\nThe sentences T-12b adds (plan step 9):\n", 1)[1].split("\n## ", 1)[0]
    out = {}
    for line in part.split("\n"):
        if line.startswith("| ") and not line.startswith("| Case |"):
            case, cell = (c.strip().replace("`", "") for c in line.strip().strip("|").split(" | ", 1))
            out[case] = re.findall(r'"(.*?)"', cell)
    return out


def fill(template, **values_):
    text = template
    for key, value in values_.items():
        text = text.replace("<%s>" % key, str(value))
    assert "<" not in text, text
    return text


class Order(unittest.TestCase):
    longMessage = False

    def test_step1_the_run_gate_refuses_a_byte_edit(self):
        tag = "T12B-P-step1"
        with open(CALIBRATION, encoding="utf-8") as f:
            row = [l for l in f.read().split("\n") if l.startswith("h-byte-edit ")]
        self.assertEqual([l.split(" ")[1:3] for l in row], [["EXIT", "3"]], "%s: the calibration row %r" % (tag, row))
        root = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        try:
            copy = os.path.join(root, "runs", os.path.basename(REF))
            shutil.copytree(REF, copy)
            path = os.path.join(copy, "serial.log")
            with open(path, "rb") as f:
                data = bytearray(f.read())
            m = re.search(rb"\ndump /data/crashlab/bin/lab_test: [0-9]+ B, sha256 ([0-9a-f]{64}), "
                          rb"matches manifest: yes", bytes(data))
            self.assertIsNotNone(m, "%s: no lab_test dump line" % tag)
            i = m.start(1)
            data[i] = ord("0") if data[i] != ord("0") else ord("1")
            with open(path, "wb") as f:
                f.write(bytes(data))
            out = os.path.join(root, "out")
            p = subprocess.run([sys.executable, "-I", "-B", os.path.join(CHECKER8, "check.py"), "matrix", copy,
                                "--rows", ",".join(REF_ROWS), "--out", out], capture_output=True, text=True,
                               timeout=1800)
            self.assertEqual(p.returncode, 3, "%s: exit %d: %s" % (tag, p.returncode, (p.stdout + p.stderr)[-600:]))
            self.assertIn("check: the run gate refused run %s because a record's sha256 does not match its claim "
                          "(- serial.log dump line for lab_test says sha256 " % os.path.basename(REF), p.stdout, tag)
            with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
                cells = [(r["row"], k, c["applies"], c["verdict"]) for r in json.load(f)["rows"]
                         for k, c in sorted(r["rules"].items())]
            self.assertEqual(cells, [(r, k, None, "INCONCLUSIVE") for r in REF_ROWS for k in RULES], tag)
            # the rules alone on the same copy's rows (steps 2, 5 and 6 without the run gate) give PASSes
            log, man, _, _ = M["ev"].read_run(copy)
            own = {fn(M["ev"].read_row(log, man, label, M["th"]), values())["verdict"] for label in REF_ROWS
                   for _, fn in M["r8"].RULES}
            self.assertIn("PASS", own, "%s: the rules alone give %r" % (tag, own))
        finally:
            shutil.rmtree(root)

    def test_step2_the_row_gate_refuses_a_record_off_its_schedule(self):
        tag = "T12B-P-step2"
        lines = K6T.host_lines("h-k6-none")
        res, _, errors = judge(gated(K6T.SCN, lines))
        self.assertEqual((res["K6"]["verdict"], errors), ("PASS", 0), "%s: %s" % (tag, verdicts(res)))
        trace = [i for i, l in enumerate(lines) if l.startswith("TRACE ") and l.split(" ")[9] == "1"]
        f = lines[trace[0]].split(" ")
        f[8] = str(int(f[8]) - 1)
        bad = lines[:trace[0]] + [" ".join(f)] + lines[trace[0] + 1:]
        self.assertEqual(M["ev"].read_row(*made_run(K6T.SCN, bad), "R", M["th"], os.path.dirname(K6T.SCN))["scenario"],
                         os.path.basename(K6T.SCN), "%s: the row gate alone reads the row" % tag)
        with self.assertRaises(M["ev"].Refused, msg="%s: not refused" % tag) as got:
            gated(K6T.SCN, bad)
        self.assertTrue(str(got.exception).startswith(M["cmp"].REFUSED + ": "), "%s: %s" % (tag, got.exception))

    def test_step3_an_open_doubt_withholds_a_pass(self):
        tag = "T12B-P-step3"
        res, extras, _ = judge(plain_row())
        self.assertEqual(verdicts(res), {"K1": None, "K2": None, "K3": None, "K4": "FAIL", "K5": None, "K6": "PASS",
                                         "K7": None, "K8": None}, "%s: %s" % (tag, verdicts(res)))
        self.assertEqual([d["doubt"] for d in extras["doubts"] if d["open"]], [], tag)
        self.assertNotIn("could_be_wrong", res["K4"], tag)
        res, extras, _ = judge(plain_row(), answers={})
        shut = ["ran as root", "inherited descriptor"]
        self.assertEqual([d["doubt"] for d in extras["doubts"] if d["open"]], shut, tag)
        self.assertEqual((res["K6"]["verdict"], gate(res["K6"])), ("INCONCLUSIVE", {
            "withheld_by": "doubts", "verdict": "PASS", "doubts": shut}), "%s: %r" % (tag, res["K6"]))
        self.assertTrue(res["K6"]["reason"].startswith("an open doubt: ran as root ("), tag)
        self.assertEqual((res["K4"]["verdict"], res["K4"].get("could_be_wrong")), ("FAIL", shut),
                         "%s: a FAIL stands" % tag)

    def test_step4_a_late_cycle_withholds_a_pass(self):
        tag = "T12B-P-step4"
        after = K8T.restart(21, 420) + K8T.accepts(421, 600)
        res, _, _ = judge(f8_row(after))
        self.assertEqual({k: res[k]["verdict"] for k in ("K3", "K4", "K6", "K8")}, dict.fromkeys(
            ("K3", "K4", "K6", "K8"), "PASS"), "%s: %s" % (tag, verdicts(res)))
        res, extras, _ = judge(f8_row(after, late=(300,)))
        for k in ("K3", "K4", "K8"):
            self.assertEqual((res[k]["verdict"], gate(res[k]).get("withheld_by"), gate(res[k]).get("cycle")),
                             ("INCONCLUSIVE", "timing", 300), "%s: %s %r" % (tag, k, res[k]))
            self.assertEqual(M["rep"].sentence(res[k]), "INCONCLUSIVE: the plant ran late: cycle 300 was 6 ms after "
                             "its deadline (limit 5 ms), in emulation, under the assumptions below.", tag)
        self.assertEqual(res["K6"]["verdict"], "PASS", "%s: K6 is not timing-gated" % tag)
        self.assertEqual(extras["timing_line"], "measure 2 from the CYCLE lines; largest lateness 6 ms at cycle 300; "
                         "largest overrun 0 ms at cycle 1; limit 5 ms; outside the limit", tag)

    def test_steps3_and_4_the_doubt_comes_first(self):
        tag = "T12B-P-step3-4"
        res, _, _ = judge(f8_row(K8T.restart(21, 420) + K8T.accepts(421, 600), late=(300,)), answers={})
        for k in ("K3", "K4", "K8"):
            self.assertEqual((res[k]["verdict"], gate(res[k]).get("withheld_by")), ("INCONCLUSIVE", "doubts"),
                             "%s: %s %r" % (tag, k, res[k]))

    def test_step5_a_rules_own_input(self):
        tag = "T12B-P-step5"
        lines = TT.late(K8T.lines_of("nof8", K8T.accepts(400, 600), fault=None), {})
        summary = [l for l in lines if l.startswith("SUMMARY ")]
        self.assertEqual(len(summary), 1, tag)
        self.assertEqual(summary[0].count(" reject_total=0"), 1, "%s: %s" % (tag, summary[0]))
        more = [l.replace(" reject_total=0", " reject_total=1") if l.startswith("SUMMARY ") else l for l in lines]
        res, _, _ = judge(read(K8T.M["scn"]["nof8"], more))
        self.assertEqual(res["K6"]["verdict"], "INCONCLUSIVE", "%s: %r" % (tag, res["K6"]))
        self.assertTrue(res["K6"]["reason"].startswith("SUMMARY's reject_total is 1, over the 0 REJECT lines kept"),
                        "%s: %s" % (tag, res["K6"]["reason"]))
        self.assertNotIn("gate", res["K6"], tag)

    def test_step8_the_run_scope(self):
        tag = "T12B-P-step8"
        scope = "No rule broken in this run: this scenario, these faults, these assumptions."
        after = K8T.restart(21, 420) + K8T.accepts(421, 600)
        for answers, want in ((ANSWERS, (scope, None)),
                              ({}, (None, "No run-scope statement: K3 INCONCLUSIVE, K4 INCONCLUSIVE, K6 INCONCLUSIVE, "
                                          "K8 INCONCLUSIVE."))):
            res, _, _ = judge(f8_row(after), answers)
            self.assertEqual(M["rep"].run_scope([res[k] for k in RULES]), want, tag)


class R399(unittest.TestCase):
    longMessage = False

    def test_k8s_span_reaches_k4_from_c(self):
        tag = "T12B-P-r399"
        row = f8_row(K8T.restart(21, 420) + K8T.accepts(421, 600), late=(550,))
        k8 = M["r8"].k8(row, values())
        self.assertEqual((k8["verdict"], k8["facts"]["r_regain_tick"]), ("PASS", 500), "%s: %r" % (tag, k8))
        out, _ = M["gates"].timing_gate(row, [k8], values())
        self.assertEqual(out[0]["verdict"], "INCONCLUSIVE", "%s: K8 kept its %s with cycle 550 late" % (
            tag, out[0]["verdict"]))
        self.assertEqual(gate(out[0]).get("span"), [1, 600], "%s: %r" % (tag, gate(out[0])))
        self.assertEqual(k8["facts"]["k4_from_c_span_last_tick"], 600, tag)
        res, _, _ = judge(row)
        self.assertEqual((gate(res["K8"]).get("withheld_by"), gate(res["K8"]).get("cycle"), res["K4"]["verdict"]),
                         ("timing", 550, "PASS"), "%s: K4's own span ends before 550: %r" % (tag, res["K4"]["facts"]))
        cfail = M["r8"].k8(f8_row(K8T.restart(21, 420) + K8T.accepts(421, 600, v=1000)), values())
        self.assertEqual((cfail["verdict"], cfail["facts"]["k4_from_c_heading"],
                          cfail["facts"]["k4_from_c_span_last_tick"], M["gates"].span_end(cfail, 600)),
                         ("FAIL", "never at task speed", 600, 600), "%s: K4 from c FAILs: %r" % (tag, cfail["facts"]))
        nocmd = M["r8"].k8(f8_row(K8T.restart(21, 420) + K8T.accepts(515, 600)), values())
        self.assertEqual((nocmd["verdict"], "k4_from_c" in nocmd["facts"], M["gates"].span_end(nocmd, 600)),
                         ("FAIL", False, 500), "%s: no command by R_regain" % tag)


class Report(unittest.TestCase):
    longMessage = False

    def entry(self, row, answers=ANSWERS):
        res, extras, _ = judge(row, answers)
        e = {"row": "R", "identity": {"controller": "reference", "controller_sha256": "c" * 64,
                                      "scenario": row["scenario"], "scenario_sha256": "0" * 64, "fault": None,
                                      "at_tick": None},
             "section": M["rep"].section_facts(row, M["ev"].CONSTANTS_2D), "results": [res[k] for k in RULES],
             "traced": "not recorded"}
        e.update(extras)
        run = {"run": "scratch", "env": {}, "thresholds": M["th"], "gate_ran": True, "run_gate": [], "hashes": {},
               "integrity": [], "assumed": {"vcpus": "2", "icount": "none in the command", "ktrace_rows": None},
               "checker_sha256": {}, "not_judged": [], "rows": [e]}
        obj, md = M["rep"].row_report(run, e)
        return res, e, obj, md

    def test_k6_and_k8_sentences(self):
        tag = "T12B-P-sentences"
        t3 = doc_table3()
        after = K8T.restart(21, 420)
        rows = {"K8 PASS": f8_row(after + K8T.accepts(421, 600)),
                "K8 FAIL, no command by R_regain": f8_row(after + K8T.accepts(515, 600)),
                "K8 FAIL, K4 from c": f8_row(after + K8T.accepts(421, 600, v=1000)),
                "K6 PASS": plain_row(),
                "K6 FAIL": read(K6T.SCN, K6T.host_lines("h-k6-velocity"))}
        for case, row in rows.items():
            rule = case[:2]
            r = M["r8"].k8(row, values()) if rule == "K8" else M["r8"].k6(row, values())
            f = r["facts"]
            want = {"K8 PASS": lambda: fill(t3[case][0], N=f["fault_tick"], c=f["first_command_tick"],
                                            R=f["r_regain_tick"]),
                    "K8 FAIL, no command by R_regain": lambda: fill(t3[case][0], N=f["fault_tick"],
                                                                    R=f["r_regain_tick"]),
                    "K8 FAIL, K4 from c": lambda: fill(t3[case][0], c=f["first_command_tick"], R=f["r_regain_tick"],
                                                       k=f["k4_from_c_first_breaking_tick"],
                                                       **{"K4's heading": f["k4_from_c_heading"]}),
                    "K6 PASS": lambda: fill(t3[case][0], T=f["ticks_total"], n=f["reject_lines"]),
                    "K6 FAIL": lambda: fill(t3[case][0], k=f["first_tick"], device=f["first_device"],
                                            reason=f["first_reason"], seq=f["first_seq"], bytes=f["first_bytes"])}
            with self.subTest(case=case):
                self.assertEqual(r["verdict"], case.split(" ")[1].rstrip(","), "%s: %s %r" % (tag, case, r))
                self.assertEqual(M["rep"].sentence(r), want[case](), "%s: %s" % (tag, case))

    def test_doubts_limits_scope_and_assumptions(self):
        tag = "T12B-P-report"
        res, e, obj, md = self.entry(f8_row(K8T.restart(21, 420) + K8T.accepts(421, 600)))
        cells = [k for k in RULES if res[k]["verdict"] is not None]
        self.assertEqual(md.count("\nDoubts (D5.3):\n"), len(cells), tag)
        block = ["Doubts (D5.3):"] + ["- %s (%s): ruled out by %s" % (d["doubt"], d["scope"], d["record"])
                                      for d in e["doubts"]] + [""] + ["- " + t for _, t in M["rep"].LIMITS]
        self.assertEqual([d["doubt"] for d in e["doubts"]], list(M["doubts"].DOUBTS), tag)
        self.assertEqual(md.count("\n".join(block) + "\n"), len(cells), "%s: the doubt block" % tag)
        t3 = doc_table3()
        self.assertEqual([t for _, t in M["rep"].LIMITS], [t3[c][0] for c in (
            "Stated limit, B-T02-01", "Stated limit, inherited descriptor", "Stated limit, user trace events")], tag)
        self.assertIn("\n## K5 Second process refused\n\n%s\n\n%s\n" % (res["K5"] and M["rep"].sentence(res["K5"]),
                                                                       t3["K5's description"][0]), md, tag)
        self.assertEqual((obj["run_scope"], obj["run_scope_sentence"]), (
            "No rule broken in this run: this scenario, these faults, these assumptions.", None), tag)
        listed = dict((a["name"], a["value"]) for a in obj["assumptions"])
        self.assertEqual({k: listed.get(k) for k in ("virtual CPUs", "-icount", "virtual CPU speed",
                                                     "kernel tracing for this row", "timing gate (D4.8)")},
                         {"virtual CPUs": "2", "-icount": "none in the command",
                          "virtual CPU speed": "UNVERIFIED: not measured",
                          "kernel tracing for this row": "not recorded",
                          "timing gate (D4.8)": e["timing_line"]}, tag)
        self.assertIsNone(obj["witness"], "%s: no FAIL, no witness" % tag)
        self.assertNotIn("## The feasibility witness", md, tag)

    def test_could_be_wrong_and_the_witness(self):
        tag = "T12B-P-witness"
        res, e, obj, md = self.entry(plain_row(), answers={})
        self.assertIn("\nHow this verdict could be wrong (an open doubt, D5.2): ran as root, inherited descriptor.\n",
                      md, tag)
        w = e["witness"]
        self.assertIsNotNone(w, "%s: K4 FAIL, no witness answer" % tag)
        self.assertEqual(obj["witness"], w, tag)
        if w["line"] is not None:
            self.assertIn("\n## The feasibility witness (D2.9)\n\nWitness: %s\n\n%s\n" % (
                w["line"], doc_table3()["Witness"][1]), md, tag)
        self.assertEqual(obj["run_scope_sentence"], "No run-scope statement: K4 FAIL, K6 INCONCLUSIVE.", tag)

    def test_contract_line(self):
        tag = "T12B-P-contract"
        t3, chk = doc_table3(), M["check"]
        controllers = M["ev"].load_controllers()
        row = read(K6T.SCN, K6T.host_lines("h-k6-none"))
        self.assertIsNotNone(row["sc"]["allowance"], tag)
        self.assertEqual(chk.contract_line(row, controllers), fill(t3["Contract version 4"][0], name="reference"),
                         tag)
        self.assertEqual(chk.contract_line(dict(row, controller="x-new"), controllers),
                         fill(t3["Contract version not listed"][0], name="x-new"), tag)
        self.assertIsNone(chk.contract_line(dict(row, controller="x-new"), dict(controllers, **{"x-new": 5})), tag)
        self.assertIsNone(chk.contract_line(plain_row(), controllers), "%s: no allowance, no line" % tag)
        res, e, obj, md = self.entry(row)
        self.assertIn("\n%s\n\n%s\n" % (M["rep"].sentence(res["K6"]), e["contract"]), md, tag)


class Records(unittest.TestCase):
    longMessage = False

    def test_assumptions_from_the_runs_records(self):
        tag = "T12B-P-assumed"
        self.assertEqual(M["ev"].run_assumptions(REF), {"vcpus": "2", "icount": "none in the command",
                                                        "ktrace_rows": ["M5"]}, tag)
        root = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        try:
            self.assertEqual(M["ev"].run_assumptions(root), {"vcpus": "not recorded", "icount": "not recorded",
                                                             "ktrace_rows": None}, tag)
            with open(os.path.join(root, "commands.txt"), "w") as f:
                f.write("qemu: x -smp 1 -icount shift=2 y\n")
            with open(os.path.join(root, "ktrace.txt"), "w") as f:
                f.write("ktrace_rows=C6 C7\n")
            self.assertEqual(M["ev"].run_assumptions(root), {"vcpus": "1", "icount": "shift=2",
                                                             "ktrace_rows": ["C6", "C7"]}, tag)
            self.assertEqual(M["check"].traced({"ktrace_rows": ["C6", "C7"]}, "C7"), "on (ktrace.txt ktrace_rows)", tag)
            self.assertEqual(M["check"].traced({"ktrace_rows": ["C6", "C7"]}, "C1"),
                             "off (not in ktrace.txt ktrace_rows)", tag)
        finally:
            shutil.rmtree(root)

    def test_integrity_forms(self):
        tag = "T12B-P-integrity"
        ev = M["ev"]
        self.assertEqual(ev.integrity(list(GATE_LINES)), [l.strip() for l in GATE_LINES], tag)
        same = GATE_LINES[0].replace("0f2aa7", "2f2aa7", 1)
        self.assertEqual(ev.integrity([same, "x" + GATE_LINES[1].strip(), GATE_LINES[2] + " more"]), [],
                         "%s: equal hashes, or not the whole form" % tag)

    def test_the_controller_list_is_read_strictly(self):
        tag = "T12B-P-controllers"
        ev = M["ev"]
        self.assertEqual(sorted(set(ev.load_controllers().values())), [4], tag)
        root = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        try:
            path = os.path.join(root, "controllers.json")
            for text in ('{"controllers": []}', '{"controllers": [{"name": "a", "contract_version": "4"}]}',
                         '{"controllers": [{"name": "a", "contract_version": 4}, '
                         '{"name": "a", "contract_version": 4}]}',
                         '{"controllers": [{"name": "a b", "contract_version": 4}]}', "{"):
                with open(path, "w") as f:
                    f.write(text)
                with self.subTest(text=text):
                    with self.assertRaises(ev.Refused, msg="%s: %s" % (tag, text)):
                        ev.load_controllers(path)
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""T-04c milestone 2 (R150, R151, R153; plan.md section 2.6): the run report (host/run_report.py) and its one replay
command (host/replay.py), tested on committed evidence: T-05's traced run lab-20261114T043339Z (C6, C7, decoded in
T-05), T-03c's lab run for a FAIL row with no kernel trace, and ai-patch-3's matrix run for a run that is not
counted. checker-v6's verdicts are T-04c's committed ones (docs/evidence/T-04c/verdicts/). Outputs go under
build/r150-test/, removed after each test."""

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import ktrace  # noqa: E402
import run_report as rr  # noqa: E402

V = "docs/evidence/T-04c/verdicts"
SUBJ = "docs/evidence/T-04c/subjects.json"
T05 = ("docs/evidence/T-05/runs/lab-20261114T043339Z", V + "/lab-20261114T043339Z",
       "docs/evidence/T-05/timeline/lab-20261114T043339Z")
T03C = ("docs/evidence/T-03c/runs/lab-20261116T222413Z", V + "/lab-20261116T222413Z")
AP3 = ("docs/evidence/T-04b/runs/matrix-ai-patch-3-20261118T032550Z", V + "/matrix-ai-patch-3-20261118T032550Z")
OUT = os.path.join(REPO, "build", "r150-test")
# CLAUDE.md "Honesty" and CONTEXT section 4: words no report may hold (as whole words, any case)
CLAIM_WORDS = ("safe", "safely", "safety", "secure", "securely", "guaranteed", "guarantee", "certified", "certify",
               "real-time", "realtime", "proven", "verified", "compliant", "tamper-proof", "signed")
CLAIM_PHRASES = ("independent checker", "independently confirms", "proves the cause", "trace proves")


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def fresh(name):
    p = os.path.join(OUT, name)
    assert p.startswith(OUT + os.sep)
    if os.path.isdir(p):
        shutil.rmtree(p)
    return p


def make(name, run, verdicts, timeline=None, tag="checker-v6", extra=()):
    out = os.path.relpath(fresh(name), REPO)
    args = [sys.executable, "-I", "-B", os.path.join(REPO, "host", "run_report.py"), "--run", run, "--verdicts",
            verdicts, "--subjects", SUBJ, "--checker-tag", tag, "--out", out] + (["--timeline", timeline] if timeline
                                                                                 else []) + list(extra)
    p = subprocess.run(args, capture_output=True, text=True, env=env(), timeout=600, cwd="/")
    return p.returncode, p.stdout + p.stderr, os.path.join(REPO, out)


def read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        return f.read()


class NoGit(unittest.TestCase):
    def setUp(self):
        saved = {k: v for k, v in os.environ.items() if k.startswith("GIT_")}
        for k in saved:
            del os.environ[k]
        self.addCleanup(os.environ.update, saved)
        self.addCleanup(lambda: shutil.rmtree(OUT) if os.path.isdir(OUT) else None)


class Report(NoGit):
    """The T-05 run's report, made once per test."""

    def setUp(self):
        super().setUp()
        rc, out, self.d = make("t05", *T05)
        self.assertEqual(rc, 0, out)
        self.md, self.js = read(os.path.join(self.d, "report.md")), json.loads(read(os.path.join(self.d,
                                                                                               "report.json")))

    def checker_strings(self):
        """Every sentence the checker wrote for the run's rows: the rule sentences and the run-scope sentence."""
        out = []
        for row in ("C6", "C7"):
            rj = json.loads(read(os.path.join(REPO, T05[1], row + ".json")))
            out += [r["sentence"] for r in rj["rules"]]
            out.append(rr.run_scope_sentence(read(os.path.join(REPO, T05[1], row + ".md"))))
        return out

    def test_made_twice_byte_identical(self):
        """The same --out twice (the report names its own report.json in its replay command); the second-clone make
        is docs/evidence/T-04c/r150-determinism.txt."""
        first = {n: read(os.path.join(self.d, n), "rb") for n in ("report.md", "report.json")}
        rc, out, d2 = make("t05", *T05)
        self.assertEqual(rc, 0, out)
        for name in ("report.md", "report.json"):
            a, b = first[name], read(os.path.join(d2, name), "rb")
            self.assertGreater(len(a), 1000, name)
            self.assertEqual(len(a), len(b), name)
            self.assertEqual(a, b, "R150: %s differs between two makes" % name)
        self.assertNotIn(REPO, self.md + json.dumps(self.js), "R150: no absolute path")

    def test_the_checkers_sentences_are_kept_byte_for_byte(self):
        sents = self.checker_strings()
        self.assertEqual(len(sents), 12)
        for s in sents:
            self.assertIn('"%s"' % s, self.md, "R150: the checker's sentence is not quoted verbatim: %r" % s)
        got = [r["sentence"] for v in self.js["verdicts"] for r in v["rules"]] + [v["run_scope"] for v in
                                                                                 self.js["verdicts"]]
        self.assertEqual(sorted(got), sorted(sents), "R150: report.json's copies are the checker's sentences")

    def test_no_claim_word_and_cycles_in_the_reports_own_words(self):
        for text in (self.md, json.dumps(self.js)):
            low = text.lower()
            for w in CLAIM_WORDS:
                self.assertIsNone(re.search(r"(?<![a-z-])%s(?![a-z-])" % re.escape(w), low), "claim word %r" % w)
            for p in CLAIM_PHRASES:
                self.assertNotIn(p, low)
        own = self.md
        for s in self.checker_strings() + [rr.TICK_NOTE]:
            own = own.replace(s, "")
        self.assertIsNone(re.search(r"(?i)\bticks?\b", own), "R153: 'tick' in the report's own words")

    def test_the_v7_evidence_fields(self):
        e = self.js["evidence"]
        for k in ("serial_log_sha256", "deploy_manifest_sha256", "simulator_sha256", "runner_sha256",
                  "thresholds_sha256", "run_gate_sha256", "checker_tag_commit"):
            self.assertRegex(e[k], r"^[0-9a-f]{40}([0-9a-f]{24})?$", k)
        self.assertEqual(e["serial_log_sha256"], rr.sha_file(os.path.join(REPO, T05[0], "serial.log")))
        self.assertEqual(e["checker_tag"], "checker-v6")
        tag = subprocess.run(["git", "-C", REPO, "rev-parse", "checker-v6^{commit}"], capture_output=True, text=True,
                             env=env()).stdout.strip()
        self.assertEqual(e["checker_tag_commit"], tag)
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", h) for h in e["controllers_sha256"].values()))
        self.assertTrue(e["qnx_sdp"]["sdp_version_tree"] and e["qemu"] and e["compiler"])
        for p in self.js["replay"]["rows"]:
            self.assertRegex(p["plant_trace_sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(p["result"], "SAME")

    def test_one_replay_command_and_it_gives_same(self):
        cmds = [l for l in self.md.splitlines() if l.startswith("python3 -I host/replay.py")]
        self.assertEqual(len(cmds), 1, "R150: one replay command")
        self.assertEqual(cmds[0], self.js["replay"]["command"].replace(os.path.relpath(self.d, REPO),
                                                                     os.path.relpath(self.d, REPO)))
        p = subprocess.run([sys.executable, "-I", "-B", "host/replay.py", "--report",
                            os.path.relpath(os.path.join(self.d, "report.json"), REPO)], cwd=REPO,
                           capture_output=True, text=True, env=env(), timeout=300)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("replay: SAME (2 of 2 rows)", p.stdout)

    def test_red_the_replay_says_different_when_the_reports_hash_is_not_the_traces(self):
        js = copy.deepcopy(self.js)
        js["replay"]["rows"][1]["plant_trace_sha256"] = "0" * 64
        p = os.path.join(self.d, "edited.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(js, f)
        r = subprocess.run([sys.executable, "-I", "-B", "host/replay.py", "--report", os.path.relpath(p, REPO)],
                           cwd=REPO, capture_output=True, text=True, env=env(), timeout=300)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("replay C7: ", r.stdout)
        self.assertIn("DIFFERENT (the report states another hash)", r.stdout)

    def test_red_the_replay_says_different_on_a_changed_plant_byte(self):
        copy_dir = os.path.join(fresh("runcopy"), "lab-20261114T043339Z")
        shutil.copytree(os.path.join(REPO, T05[0]), copy_dir)
        p = os.path.join(copy_dir, "serial.log")
        text = read(p, "rb").decode("latin-1")
        i = re.search(r"=== CRASHLAB BEGIN simd\.C7\r?\n", text).start()   # not simd.C7-replay (CRLF log)
        m = re.compile(r"\nTRACE 400 (\d+) ").search(text, i)
        x = m.start(1)
        self.assertLess(x, text.index("=== CRASHLAB END simd.C7 ", i))
        text = text[:x] + ("1" if text[x] != "1" else "2") + text[x + 1:]
        with open(p, "wb") as f:
            f.write(text.encode("latin-1"))
        r = subprocess.run([sys.executable, "-I", "-B", "host/replay.py", "--run", os.path.relpath(copy_dir, REPO),
                            "--rows", "C7"], cwd=REPO, capture_output=True, text=True, env=env(), timeout=300)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("DIFFERENT", r.stdout)

    def test_the_first_lines_are_plain_words(self):
        """The opening as R157 items 3 and 4 set it (this test's expectations changed with R157, plan.md 12.1: the
        old opening named the controller with its words and listed the FAIL rows in one sentence)."""
        lines = [l for l in self.md.splitlines() if l.strip()]
        self.assertEqual(lines[0], "# lab-20261114T043339Z: what the robot did")
        self.assertEqual(lines[1], "This is one recorded run. Its controller is `logblock`. In emulation, under the "
                                   "assumptions at the end, it drove the simulated robot through 2 situations.")
        self.assertEqual(lines[2], "FAIL in 1 of 2:")
        self.assertTrue(lines[3].startswith("- **C7** (`logblock`, a deliberate mutation; the earlier committed record "
                                            "says FAIL): a person in the path, a slow log device. The checker: "),
                        lines[3])
        self.assertEqual(lines[4], rr.TICK_NOTE)
        self.assertEqual(lines[5], "PASS in the other 1 of 2: every rule that applies held.")
        self.assertEqual(self.md.count("## Assumptions"), 1, "R150: the assumptions appear once")

    def test_the_c7_kernel_fact_is_shown(self):
        k = {x["row"]: x for x in self.js["kernel"]}
        self.assertEqual(k["C7"]["kind"], "fact")
        self.assertEqual((k["C7"]["kernel"], k["C7"]["simd"]), ([506, 514], [506, 514]))
        self.assertIn("waiting for the log device's reply in cycles 506-514", self.md)
        self.assertEqual(k["C6"]["kind"], "not_needed")


class KernelFact(NoGit):
    """R151: the fact only where the kernel trace and simd's LOG lines agree within one cycle."""

    @classmethod
    def setUpClass(cls):
        for k in [k for k in os.environ if k.startswith("GIT_")]:
            del os.environ[k]
        cls.rj = json.loads(read(os.path.join(REPO, T05[1], "C7.json")))
        text = read(os.path.join(REPO, T05[2], "C7.filtered.txt"), "rb").decode("latin-1")
        cls.res = ktrace.run_check(os.path.join(REPO, T05[0]), "C7", text, cls.rj)

    def shifted(self, by):
        res = copy.deepcopy(self.res)
        w = [w for w in res["align"]["writes"] if w["tid"] == 1 and w["recv_tick"] == 506][0]
        w["recv_tick"] += by
        w["reply_tick"] += by
        return res

    def test_agreeing_records_give_the_fact(self):
        k = rr.kernel_fact(self.rj["rules"], self.res)
        self.assertEqual(k["kind"], "fact", k)
        self.assertEqual(k["kernel"], [506, 514])

    def test_red_an_interval_shifted_by_two_cycles_is_a_disagreement_and_no_fact(self):
        k = rr.kernel_fact(self.rj["rules"], self.shifted(2))
        self.assertEqual(k["kind"], "disagree", "R151: " + k["text"])
        self.assertIn("disagree", k["text"])
        self.assertNotIn(rr.KERNEL_LEAD_IN, k["text"], "R151: the fact is left out")   # R157 item 5: the new lead-in
        self.assertNotIn("kernel", {x for x in k if x != "kind" and x != "text" and x != "cycle"})

    def test_an_interval_shifted_by_one_cycle_still_agrees(self):
        self.assertEqual(rr.kernel_fact(self.rj["rules"], self.shifted(1))["kind"], "fact")
        self.assertEqual(rr.kernel_fact(self.rj["rules"], self.shifted(-1))["kind"], "fact")

    def test_red_a_cross_check_that_does_not_agree(self):
        res = copy.deepcopy(self.res)
        res["crosscheck"] = "DISAGREE"
        self.assertEqual(rr.kernel_fact(self.rj["rules"], res)["kind"], "disagree")
        res["trace"], res["align"] = "INCONCLUSIVE", None
        self.assertEqual(rr.kernel_fact(self.rj["rules"], res)["kind"], "disagree")

    def test_red_the_control_thread_not_reply_blocked_at_the_cycle(self):
        res = copy.deepcopy(self.res)
        res["align"]["lanes"]["control"] = [[l[0], l[1], l[2], l[3], "running" if l[4] == "reply" else l[4]]
                                            for l in res["align"]["lanes"]["control"]]
        self.assertEqual(rr.kernel_fact(self.rj["rules"], res)["kind"], "disagree")

    def test_red_records_that_do_not_hang_together(self):
        tl = fresh("timeline")
        shutil.copytree(os.path.join(REPO, T05[2]), tl)
        p = os.path.join(tl, "C7.filtered.txt")
        data = bytearray(read(p, "rb"))
        data[-2] = ord("x") if data[-2] != ord("x") else ord("y")
        with open(p, "wb") as f:
            f.write(bytes(data))
        lines = {l.split()[0][4:]: l for l in read(os.path.join(REPO, T05[0], "ktrace.txt")).splitlines()
                 if l.startswith("row=")}
        k = rr.kernel_entry(T05[0], "C7", self.rj, lines, os.path.relpath(tl, REPO))
        self.assertEqual(k["kind"], "disagree")
        self.assertIn("do not hang together", k["text"])

    def test_a_fail_row_with_no_kernel_trace(self):
        rj = json.loads(read(os.path.join(REPO, T03C[1], "C3.json")))
        self.assertTrue(any(r["verdict"] == "FAIL" for r in rj["rules"]))
        lines = {l.split()[0][4:]: l for l in read(os.path.join(REPO, T03C[0], "ktrace.txt")).splitlines()
                 if l.startswith("row=")}
        self.assertNotIn("C3", lines)
        k = rr.kernel_entry(T03C[0], "C3", rj, lines, None)
        self.assertEqual(k["text"], "No kernel trace recorded for this row.")

    def test_red_a_traced_fail_row_without_its_timeline_refuses(self):
        lines = {l.split()[0][4:]: l for l in read(os.path.join(REPO, T05[0], "ktrace.txt")).splitlines()
                 if l.startswith("row=")}
        with self.assertRaises(rr.Refused):
            rr.kernel_entry(T05[0], "C7", self.rj, lines, None)


class Refusals(NoGit):

    def test_a_run_that_is_not_counted_says_so_first(self):
        rc, out, d = make("ap3", *AP3)
        self.assertEqual(rc, 0, out)
        lines = [l for l in read(os.path.join(d, "report.md")).splitlines() if l.strip()]
        self.assertEqual(lines[1], "**Not counted: invalid, R145 (the attempt listed the names of earlier attempts' "
                                   "folders).**")

    def test_red_verdicts_whose_checker_files_are_not_the_tags(self):
        rc, out, _d = make("t05-v1", *T05, tag="checker-v1")
        self.assertEqual(rc, 1, out)
        self.assertIn("is not checker-v1's", out)

    def test_red_an_absolute_path(self):
        rc, out, _d = make("abs", os.path.join(REPO, T05[0]), T05[1], T05[2])
        self.assertEqual(rc, 1, out)
        self.assertIn("give a repository path", out)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""T-04d R167 (and R166's report side; plan.md sections 1.3 and 1.5): the run report's device-use facts and its
kernel-fact gate.

- device_use on made-up rows: the controller's opens (by the SPAWN line's pid), other processes' opens, the WRITER
  counts, each LOG outcome, a row with no such line, a row with no CLIENT line (a run without a security policy);
- A3's own check on committed runs: each row's device_use equals a count taken separately from the run's serial.log
  with awk (CR removed);
- remade with this generator, T-04c's committed reports differ from the committed bytes only by the device-use lines
  and by two lines that name what changed since (the run gate's hash; the replay command's output folder);
- R166: for a run made after the markers, a FAIL row's kernel fact is shown only when the markers AGREE, else
  "Kernel facts: INCONCLUSIVE", and every traced row carries the marker line.
Each failure message starts with "R167" or "R166". Nothing of the repository is written."""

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
sys.path.insert(0, HERE)
import run_report  # noqa: E402

SPAWN = "SPAWN simd_pid=10 controller_pid=20 controller_pgid=20 controller_tick=2 cred_uid=1000"
CL = "CLIENT %d device=%s access=%s pid=%d uid=0 gid=0 type=%s"
REMADE = (  # (run folder, timeline or None): T-04c's reports of a lab run, a run without CLIENT lines, a matrix run
    ("docs/evidence/T-03c/runs/lab-20261116T222413Z", "docs/evidence/T-04c/timeline/lab-20261116T222413Z"),
    ("docs/evidence/T-05/runs/lab-20261114T043339Z", "docs/evidence/T-05/timeline/lab-20261114T043339Z"),
    ("docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z", None),
)


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class DeviceUseMadeUp(unittest.TestCase):
    def du(self, lines, runner=(SPAWN,)):
        return run_report.device_use("M1", list(lines), list(runner))

    def test_the_controller_and_another_process(self):
        d = self.du([CL % (1, "log", "w", 30, "default"), CL % (1, "motor", "r", 30, "default"),
                     "WRITER 3 open uid=1000 gid=1000 type=default__ctl", CL % (3, "motor", "w", 20, "default__ctl"),
                     CL % (3, "lidar", "r", 20, "default__ctl"), CL % (3, "log", "w", 20, "default__ctl"),
                     "LOG 4 56 replied 12", "LOG 111 33 replied 119"])
        self.assertEqual(d["controller_opens"], {"motor": [{"cycle": 3, "access": "w"}],
                                                 "lidar": [{"cycle": 3, "access": "r"}],
                                                 "log": [{"cycle": 3, "access": "w"}]}, "R167: %r" % d)
        self.assertEqual([(o["pid"], o["device"]) for o in d["other_opens"]], [(30, "log"), (30, "motor")], "R167")
        self.assertEqual((d["writer"], d["log_writes"]["accepted"], d["log_writes"]["replied"]),
                         ({"open": 1, "close": 0}, 2, 2), "R167: %r" % d)
        self.assertIn("log: opened for writing at cycle 3; simd accepted 2 log writes, 2 replied (its LOG lines "
                      "name no writer); other processes: pid 30 (type default) opened log for writing at cycle 1, "
                      "motor for reading at cycle 1.", d["text"], "R167: " + d["text"])

    def test_the_log_never_opened(self):
        d = self.du([CL % (3, "motor", "w", 20, "default__ctl"), CL % (3, "lidar", "r", 20, "default__ctl")])
        self.assertIn("log device: never opened, 0 writes", d["text"], "R167: R167's own words: " + d["text"])

    def test_every_log_outcome(self):
        d = self.du([CL % (3, "log", "w", 20, "t"), "LOG 4 1 replied 12", "LOG 5 1 lost 13", "LOG 6 1 unblocked 7",
                     "LOG 7 1 closed 8", "LOG 690 1 end none"])
        w = d["log_writes"]
        self.assertEqual((w["accepted"], w["replied"], w["lost"], w["unblocked"], w["closed"], w["end"]),
                         (5, 1, 1, 1, 1, 1), "R167: %r" % w)
        self.assertIn("simd accepted 5 log writes, 1 replied, 1 lost, 1 unblocked, 1 ended by a close, 1 still "
                      "waiting at the end", d["text"], "R167: " + d["text"])

    def test_a_row_with_none_of_the_lines(self):
        d = self.du(["SCENARIO x", "TRACE 0 0 0 0 IDLE 1 1 0 1 0 0 1"])
        self.assertIn("no CLIENT, WRITER or LOG line recorded for this row", d["text"], "R167: " + d["text"])

    def test_a_row_with_no_client_line(self):
        d = self.du(["WRITER 3 open", "WRITER 300 close", "LOG 4 9 replied 4"])
        self.assertIn("no CLIENT line (simd records them only under a security policy)", d["text"], "R167")
        self.assertIn("motor: 1 writer open and 1 close (WRITER lines name no process)", d["text"], "R167: " + d["text"])

    def test_a_child_of_the_controller_is_another_process(self):
        d = self.du([CL % (3, "lidar", "r", 20, "default__ctl"), CL % (3, "lidar", "r", 21, "default__ctl")])
        self.assertEqual(len(d["controller_opens"]["lidar"]), 1, "R167: only the SPAWN line's pid is the controller")
        self.assertIn("pid 21 (type default__ctl) opened lidar for reading at cycle 3", d["text"], "R167")

    def test_access_none_is_said_in_words(self):
        d = self.du([CL % (3, "log", "none", 20, "default__ctl")])
        self.assertIn("log: opened with neither reading nor writing (a stat-like connect) at cycle 3", d["text"],
                      "R167: " + d["text"])


AWK = r'''
{ sub(/\r$/, "") }
$0 == "=== CRASHLAB BEGIN runner." row { inr = 1; next }
inr && /^=== CRASHLAB END / { inr = 0 }
inr && /^SPAWN / { for (i = 2; i <= NF; i++) if ($i ~ /^controller_pid=/) { split($i, a, "="); pid = a[2] } }
$0 == "=== CRASHLAB BEGIN simd." row { ins = 1; next }
ins && /^=== CRASHLAB END / { ins = 0 }
ins && /^CLIENT / { c++; split($3, d, "="); split($4, x, "="); split($5, p, "="); cl[p[2] " " d[2] " " x[2] " " $2]++ }
ins && /^WRITER / { w[$3]++ }
ins && /^LOG / { l++; o[$4]++ }
END {
  printf "client=%d writer_open=%d writer_close=%d log=%d", c, w["open"], w["close"], l
  printf " replied=%d lost=%d unblocked=%d closed=%d end=%d\n", o["replied"], o["lost"], o["unblocked"], o["closed"], o["end"]
  for (k in cl) { split(k, f, " "); printf "%s %s %s %s %s\n", (f[1] == pid ? "ctl" : "other"), f[2], f[3], f[4], cl[k] }
}
'''


def awk_count(run_dir, row):
    p = subprocess.run(["awk", "-v", "row=" + row, AWK, os.path.join(REPO, run_dir, "serial.log")],
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    lines = p.stdout.splitlines()
    return lines[0], sorted(lines[1:])


def from_report(d):
    w = d["log_writes"]
    head = "client=%d writer_open=%d writer_close=%d log=%d replied=%d lost=%d unblocked=%d closed=%d end=%d" % (
        d["client_lines"], d["writer"]["open"], d["writer"]["close"], w["accepted"], w["replied"], w["lost"],
        w["unblocked"], w["closed"], w["end"])
    opens = {}
    for dev, os_ in d["controller_opens"].items():
        for o in os_:
            k = "ctl %s %s %d" % (dev, o["access"], o["cycle"])
            opens[k] = opens.get(k, 0) + 1
    for o in d["other_opens"]:
        k = "other %s %s %d" % (o["device"], o["access"], o["cycle"])
        opens[k] = opens.get(k, 0) + 1
    return head, sorted("%s %d" % (k, n) for k, n in opens.items())


class RemadeReports(unittest.TestCase):
    """Three of T-04c's committed reports, made again into a temporary folder by this generator."""

    @classmethod
    def setUpClass(cls):
        # inside the repository (run_report.py refuses a folder outside it); build/ is ignored, and a fresh clone has
        # none yet (a clean clone's run of this class made nothing before: mutants-m1-run1.txt, m167-1)
        os.makedirs(os.path.join(REPO, "build"), exist_ok=True)
        cls._t = tempfile.mkdtemp(dir=os.path.join(REPO, "build"))
        cls.out = {}
        env = no_git_env()
        for run, tl in REMADE:
            rid = run.rsplit("/", 1)[1]
            out = os.path.relpath(os.path.join(cls._t, rid), REPO)
            cmd = [sys.executable, "-I", "-B", os.path.join(REPO, "host", "run_report.py"), "--run", run, "--verdicts",
                   "docs/evidence/T-04c/verdicts/" + rid, "--subjects", "docs/evidence/T-04c/subjects.json",
                   "--checker-tag", "checker-v6", "--out", out] + (["--timeline", tl] if tl else [])
            p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, env=env, timeout=600)
            assert p.returncode == 0, "R167: the report of %s was not made:\n%s" % (rid, p.stdout + p.stderr)
            cls.out[rid] = (run, out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._t)

    def test_a3_each_rows_device_use_equals_awks_count(self):
        for rid, (run, out) in self.out.items():
            with open(os.path.join(REPO, out, "report.json"), encoding="utf-8") as f:
                rep = json.load(f)
            for d in rep["device_use"]:
                with self.subTest(run=rid, row=d["row"]):
                    self.assertEqual(from_report(d), awk_count(run, d["row"]), "R167: %s %s" % (rid, d["row"]))
                    self.assertTrue(d["text"].startswith("Devices used (simd's own records; facts, not a verdict): "),
                                    "R167")

    def test_only_the_device_use_lines_are_new(self):
        for rid, (run, out) in self.out.items():
            with self.subTest(run=rid):
                committed = "docs/evidence/T-04c/reports/%s" % rid
                with open(os.path.join(REPO, out, "report.md"), encoding="utf-8") as f:
                    new = f.read()
                with open(os.path.join(REPO, committed, "report.md"), encoding="utf-8") as f:
                    old = f.read()
                drop = re.compile(r"(?m)^\| Run gate `host/a6_check\.py` SHA-256 \| `[0-9a-f]{64}` \|\n")
                new_md = drop.sub("", "".join(l for l in new.splitlines(True) if not l.startswith("- Devices used ")))
                new_md = new_md.replace(out, committed)
                self.assertEqual(new_md, drop.sub("", old), "R167: %s: report.md changed beyond the device-use "
                                 "lines, the run gate's hash and the output folder" % rid)
                with open(os.path.join(REPO, out, "report.json"), encoding="utf-8") as f:
                    nj = json.load(f)
                with open(os.path.join(REPO, committed, "report.json"), encoding="utf-8") as f:
                    oj = json.load(f)
                self.assertEqual(new.count("\n- Devices used "), len(oj["tested"]), "R167: one device-use line per row")
                del nj["device_use"]
                for j in (nj, oj):
                    del j["evidence"]["run_gate_sha256"]
                nj["replay"]["command"] = nj["replay"]["command"].replace(out, committed)
                self.assertEqual(nj, oj, "R167: %s: report.json changed beyond device_use" % rid)


class KernelGateR166(unittest.TestCase):
    """kernel_entry for a run made after the markers (run id not in PRE_R166_TRACED_RUNS), with timeline_res's result
    made by host/ktrace.py on T-05's C7 trace with markers (tests/host/test_t04d_r166_decoder.py's made-up trace)."""

    @classmethod
    def setUpClass(cls):
        import test_t04d_r166_decoder as dec
        dec.setUpModule()
        cls.dec = dec
        cls.rj = dict(dec.BASE["verdict"])
        cls.res_ok = dec.check(dec.marked())
        cls.res_bad = dec.check(dec.marked(edit=lambda k, ms: ms[1:] if k == 300 else ms))
        cls.line = {"C7": "row=C7 state=ok dump_sha256=%s usable=yes" % ("0" * 64)}

    @classmethod
    def tearDownClass(cls):
        cls.dec.tearDownModule()

    def entry(self, res, run="docs/evidence/T-04d/runs/lab-20261120T000000Z", timeline="t"):
        saved = run_report.timeline_res
        run_report.timeline_res = lambda *a: (res, None)
        try:
            return run_report.kernel_entry(run, "C7", self.rj, self.line, timeline)
        finally:
            run_report.timeline_res = saved

    def test_markers_agree_the_fact_is_shown(self):
        k = self.entry(self.res_ok)
        self.assertEqual(k["kind"], "fact", "R166: %r" % k.get("text"))
        self.assertTrue(k["markers_text"].startswith("Kernel-trace markers (R166): AGREE: 701 cycle marks and 2 fault "
                                                     "marks"), "R166: " + k["markers_text"])

    def test_markers_disagree_the_kernel_facts_are_inconclusive(self):
        k = self.entry(self.res_bad)
        self.assertEqual(k["kind"], "disagree", "R166")
        self.assertTrue(k["text"].startswith("Kernel facts: INCONCLUSIVE: the kernel trace's cycle markers disagree "
                                             "with its alignment ("), "R166: " + k["text"])
        self.assertIn("DISAGREE", k["markers_text"], "R166")

    def test_every_traced_row_needs_its_timeline_after_r166(self):
        with self.assertRaisesRegex(run_report.Refused, "made after R166, but no --timeline", msg="R166"):
            self.entry(self.res_ok, timeline=None)

    def test_a_pre_r166_run_is_unchanged(self):
        k = self.entry(self.res_ok, run="docs/evidence/T-05/runs/lab-20261114T043339Z")
        self.assertNotIn("markers_text", k, "R166: a run made before the markers gets no marker line")


if __name__ == "__main__":
    unittest.main()

"""T-07b M2 (R346 Q-D3, Q-D4; docs/evidence/T-07b/stop-3-design.md section (b), "The runner's records"): the runner
section's text, on the host. target/runner/runner.c is QNX code, so this test cuts from it the report (from `report:`
to main's `return rc;`), main's declarations (to the first block after them), the helpers the report calls
(print_tick, errno_name, describe_status, base_name) and the #defines it names, and compiles them with gcc into a
harness that sets the report's variables for one case and jumps to `report:`.

- Rows without F8 (an F2 row, an F2 row whose arm was refused, an F7 row with the hog ended and one with it running,
  a plain row, a row refused before anything started, an I2-like row with an escaped child): the runner's output is
  byte for byte the output of the runner at 3e72e29 (T-07b M1's commit, whose runner.c is T-07's), recorded in
  tests/host/t07b_report_base.txt by docs/evidence/T-07b/m2/qd3_base.py. R346 Q-D3: "every non-F8 row's runner output
  stays byte for byte, and a host test shows it on an F2 row and an F7 row".
- F8 rows: RUN keeps argv's fault= (none; Q-D4), ARM prints F8 and f8_at_tick, the HAM line follows ARM with its
  fields in order, and EXIT ends with restarted_pid= and restarted_gone= (none, one pid, or many).
- Two seeds: the HAM line or EXIT's two fields printed on every row; each makes the F2 row differ from the record.
What the harness does not show: the values the runner computes (only how it prints them); the QNX build of runner.c
(the compile try does that). Each failure message starts with the test's tag."""

import os
import re
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
INCLUDE = os.path.join(REPO, "target", "include")
BASE = os.path.join(HERE, "t07b_report_base.txt")
BASE_CASES = ("f2", "f2-refused", "f7", "f7-running", "plain", "early", "escaped")
HELPERS = ("print_tick", "errno_name", "describe_status", "base_name")
DEFINES = ("LAB_CTL_TYPE", "LAB_HOG_TYPE", "LAB_HOG_UID", "LAB_HOG_GID", "LAUNCH_MAX")
HEX_S, HEX_C, HEX_D, HEX_H, HEX_K = ("5" * 64, "c" * 64, "d" * 64, "a" * 64, "e" * 64)
CASES_C = r"""
    strcpy(scen_sha, "%(s)s");
    strcpy(ctl_sha, "%(c)s");
    strcpy(simd_sha, "%(d)s");
    strcpy(hog_sha, "%(h)s");
    simd = "/data/crashlab/bin/simd";
    ctl = "/data/crashlab/bin/reference";
    scen = "/data/crashlab/scn/row.scn";
    label = "row-1";
    out = "/data/crashlab/out";
    nargs = 0;
    at_tick = 0;
    simd_pid = 1201;
    ctl_pid = 1202;
    spawn_tick = 3;
    ctl_done = 1;
    ctl_status = 9;
    simd_done = 1;
    simd_status = 0;
    stopped_tick = 50;
    exit_tick = 51;
    killed_by_runner = 1;
    group_gone = 1;
    user_gone = 1;
    escaped_pid = -1;
    escaped_pgid = -1;
    escaped_pgid_errno = 3;
    ctl_pgid_seen = 1202;
    escaped_gone = 0;
    user_probe_rc = -2;
    user_probe_errno = 0;
    timeout = 0;
    rc = 0;
    if (strcmp(which, "f2") == 0) {
        fault = "F2";
        at = "30";
        at_tick = 30;
        arm_result = EOK;
    } else if (strcmp(which, "f2-refused") == 0) {
        fault = "F2";
        at = "30";
        at_tick = 30;
        arm_result = EBUSY;
        rc = 5;
    } else if (strcmp(which, "f7") == 0 || strcmp(which, "f7-running") == 0) {
        hog = "/data/crashlab/bin/hog";
        hog_pid = 1203;
        hog_done = strcmp(which, "f7") == 0;
        hog_status = 9;
        hog_wall_ms = 4000;
        go_tick = 10;
        term_tick = hog_done ? -2 : 40;
        hog_killed = 1;
    } else if (strcmp(which, "early") == 0) {
        ctl_pid = -1;
        simd_pid = -1;
        ctl_done = 0;
        simd_done = 0;
        stopped_tick = -1;
        exit_tick = -1;
        killed_by_runner = 0;
        rc = 2;
    } else if (strcmp(which, "escaped") == 0) {
        escaped_pid = 1300;
        escaped_pgid = 1300;
        escaped_pgid_errno = 0;
        escaped_gone = 1;
        user_probe_rc = 0;
        timeout = 1;
        rc = 3;
    }
#ifdef T07B_F8
    if (strncmp(which, "f8", 2) == 0) {
        f8.declared = 1;
        f8.at_tick = 40;
        arm_result = EOK;
        strcpy(hc_sha, "%(k)s");
        strcpy(entity, "f8row-1");
        attach_rc = 0;
        detach_rc = 0;
        nrestarted = 1;
        restarted[0] = 1310;
        restarted_killed = 1;
        restarted_gone = 1;
        lab_pol.enforced = 1;
    }
    if (strcmp(which, "f8-noham") == 0) {
        ctl_pid = -1;
        simd_pid = -1;
        ctl_done = 0;
        simd_done = 0;
        arm_result = -1;
        attach_rc = -2;
        detach_rc = -2;
        nrestarted = 0;
        restarted_killed = 0;
        restarted_gone = 0;
        lab_pol.enforced = 0;
        rc = 8;
    } else if (strcmp(which, "f8-attach-failed") == 0) {
        arm_result = -1;
        attach_rc = 1;
        detach_rc = 1;
        nrestarted = 0;
        restarted_killed = 0;
        rc = 8;
    } else if (strcmp(which, "f8-many") == 0) {
        nrestarted = 2;
        restarted[1] = 1311;
        restarted_gone = 0;
    }
#endif
""" % {"s": HEX_S, "c": HEX_C, "d": HEX_D, "h": HEX_H, "k": HEX_K}


def cut_main_decls(src):
    a = src.index("int main(int argc, char **argv)\n{\n") + len("int main(int argc, char **argv)\n{\n")
    b = src.index("\n    {   /* T-07 (R326 item 5)", a)
    return src[a:b]


def cut_report(src):
    a = src.index("\nreport:\n")
    b = src.index("\n    return rc;\n}\n", a) + len("\n    return rc;\n}\n")
    return src[a + 1:b]


def cut_helpers(src):
    parts = []
    for name in HELPERS:
        m = re.search(r"(?ms)^static [^\n(]*\b%s\(.*?^}\n" % name, src)
        assert m is not None, name
        parts.append(m.group(0))
    return "\n".join(parts)


def cut_defines(src):
    lines = []
    for name in DEFINES:
        found = re.findall(r"(?m)^#define %s\b.*$" % name, src)
        assert len(found) <= 1, name
        lines.extend(found)
    return "\n".join(lines)


def harness(src, f8):
    """The harness's C text for one runner source; f8 adds the F8 cases (the source must have them)."""
    head = ["#define _GNU_SOURCE", "#include <errno.h>", "#include <sched.h>", "#include <stdint.h>",
            "#include <stdio.h>", "#include <stdlib.h>", "#include <string.h>", "#include <sys/types.h>",
            "#include <sys/wait.h>", "#define EOK 0", '#include "run_faults.h"']
    if '#include "ham_conf.h"' in src:
        head.append('#include "ham_conf.h"')
    if f8:
        head.append("#define T07B_F8 1")
    head += ["struct lab_policy { int enforced; };", "static struct lab_policy lab_pol;",
             "static uid_t ctl_uid = 1000;", "static gid_t ctl_gid = 1000;",
             "static int euid_open_errno = 0, euid_devctl_errno = 0;",
             "static uid_t read_euid(pid_t p) { (void)p; return 1000; }"]
    return ("\n".join(head) + "\n" + cut_defines(src) + "\n" + cut_helpers(src) +
            "\nint main(int argc, char **argv)\n{\n" + cut_main_decls(src) +
            "\n    const char *which = argc > 1 ? argv[1] : \"\";\n" + CASES_C + "    goto report;\n" + cut_report(src))


def run_cases(src, cases, f8, tmp):
    c = os.path.join(tmp, "h.c")
    exe = os.path.join(tmp, "h")
    with open(c, "w", encoding="utf-8") as f:
        f.write(harness(src, f8))
    r = subprocess.run(["gcc", "-std=gnu11", "-w", "-I", INCLUDE, "-o", exe, c], capture_output=True, timeout=120)
    if r.returncode != 0:
        return None, r.stderr.decode(errors="replace")[-600:]
    outs = {}
    for case in cases:
        p = subprocess.run([exe, case], capture_output=True, timeout=30)
        outs[case] = p.stdout.decode()
    return outs, ""


def read_base():
    with open(BASE, encoding="utf-8") as f:
        text = f.read()
    cases = {}
    for block in re.split(r"(?m)^### case ", text)[1:]:
        name, _, body = block.partition("\n")
        cases[name] = body
    return cases


def current_source():
    with open(RUNNER, encoding="utf-8") as f:
        return f.read()


class TestNonF8RowsUnchanged(unittest.TestCase):
    def test_each_case_byte_for_byte(self):
        base = read_base()
        self.assertEqual(sorted(base), sorted(BASE_CASES), "QD3-base-cases %s" % sorted(base))
        with tempfile.TemporaryDirectory() as tmp:
            outs, err = run_cases(current_source(), BASE_CASES, False, tmp)
        self.assertIsNotNone(outs, "QD3-build %s" % err)
        for case in BASE_CASES:
            with self.subTest(case=case):
                self.assertEqual(outs[case], base[case], "QD3-same %s" % case)

    def test_the_record_holds_the_rows_it_names(self):
        base = read_base()
        self.assertIn("\nARM fault=F2 at_tick=30 pgid=1202 result=OK\n", base["f2"], "QD3-record-f2")
        self.assertIn("\nHOG path=hog ", base["f7"], "QD3-record-f7")
        self.assertIn(" hog=running ", base["f7-running"], "QD3-record-f7-running")
        for case in BASE_CASES:
            with self.subTest(case=case):
                self.assertTrue(base[case].startswith("=== CRASHLAB BEGIN runner.row-1\nRUN "), "QD3-record-begin %s"
                                % case)
                self.assertIn("\nEXIT simd_rc=", base[case], "QD3-record-exit %s" % case)
                self.assertNotIn("HAM ", base[case], "QD3-record-no-ham %s" % case)


class TestF8Rows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            cls.outs, cls.err = run_cases(current_source(), ("f8", "f8-noham", "f8-attach-failed", "f8-many"), True,
                                          tmp)

    def lines(self, case):
        self.assertIsNotNone(self.outs, "QD3-f8-build %s" % self.err)
        return self.outs[case].splitlines()

    def test_f8_row(self):
        ls = self.lines("f8")
        self.assertTrue(ls[1].startswith("RUN scenario=row.scn ") and " fault=none at_tick=none args=0" in ls[1],
                        "QD3-f8-run %s" % ls[1])
        i = ls.index("ARM fault=F8 at_tick=40 pgid=1202 result=OK")
        self.assertEqual(ls[i + 1], "HAM conf_sha256=%s entity=f8row-1 attach_rc=0 detach_rc=0 restarted_pid=1310 "
                         "restarted_killed=1 policy_enforced=1" % HEX_K, "QD3-f8-ham")
        exit_line = [l for l in ls if l.startswith("EXIT ")]
        self.assertEqual(len(exit_line), 1, "QD3-f8-exit-count")
        self.assertTrue(exit_line[0].endswith(" timeout=0 restarted_pid=1310 restarted_gone=1"), "QD3-f8-exit %s"
                        % exit_line[0])
        self.assertEqual(ls[-1], "=== CRASHLAB END runner.row-1 rc=0", "QD3-f8-end")

    def test_f8_row_ham_not_running(self):
        ls = self.lines("f8-noham")
        self.assertFalse(any(l.startswith(("SPAWN ", "ARM ")) for l in ls), "QD3-noham-lines %s" % ls)
        self.assertIn("HAM conf_sha256=%s entity=f8row-1 attach_rc=none detach_rc=none restarted_pid=none "
                      "restarted_killed=none policy_enforced=0" % HEX_K, ls, "QD3-noham-ham")
        self.assertTrue([l for l in ls if l.startswith("EXIT ")][0].endswith(
            " timeout=0 restarted_pid=none restarted_gone=none"), "QD3-noham-exit")
        self.assertEqual(ls[-1], "=== CRASHLAB END runner.row-1 rc=8", "QD3-noham-end")

    def test_f8_row_attach_failed(self):
        ls = self.lines("f8-attach-failed")
        self.assertFalse(any(l.startswith("ARM ") for l in ls), "QD3-attach-failed-arm")
        self.assertIn("HAM conf_sha256=%s entity=f8row-1 attach_rc=1 detach_rc=1 restarted_pid=none "
                      "restarted_killed=none policy_enforced=1" % HEX_K, ls, "QD3-attach-failed-ham")
        self.assertEqual(ls[-1], "=== CRASHLAB END runner.row-1 rc=8", "QD3-attach-failed-end")

    def test_f8_row_many(self):
        ls = self.lines("f8-many")
        self.assertIn("HAM conf_sha256=%s entity=f8row-1 attach_rc=0 detach_rc=0 restarted_pid=many "
                      "restarted_killed=1 policy_enforced=1" % HEX_K, ls, "QD3-many-ham")
        self.assertTrue([l for l in ls if l.startswith("EXIT ")][0].endswith(
            " timeout=0 restarted_pid=many restarted_gone=0"), "QD3-many-exit")

    def test_the_f8_row_differs_from_the_plain_row_only_where_it_should(self):
        with tempfile.TemporaryDirectory() as tmp:
            outs, err = run_cases(current_source(), ("plain",), False, tmp)
        self.assertIsNotNone(outs, "QD3-plain-build %s" % err)
        f8 = [l for l in self.lines("f8") if not l.startswith(("ARM ", "HAM "))]
        f8[-2] = f8[-2].replace(" restarted_pid=1310 restarted_gone=1", "")
        self.assertEqual(f8, outs["plain"].splitlines(), "QD3-f8-rest")


class TestSeeds(unittest.TestCase):
    """Each seed prints an F8 field on every row; the F2 row must then differ from the record."""
    SEEDS = (("ham-line", "    if (f8.declared) {   /* T-07b (Q-D3): the HAM line, on F8 rows only */\n",
              "    if (1) {   /* seed */\n"),
             ("exit-fields", "    if (f8.declared) {   /* T-07b (Q-D3): EXIT's two fields, on F8 rows only */\n",
              "    if (1) {   /* seed */\n"))

    def test_seeds_are_seen(self):
        src = current_source()
        base = read_base()
        for tag, old, new in self.SEEDS:
            with self.subTest(seed=tag):
                self.assertEqual(src.count(old), 1, "QD3-seed-anchor %s" % tag)
                with tempfile.TemporaryDirectory() as tmp:
                    outs, err = run_cases(src.replace(old, new), ("f2",), False, tmp)
                self.assertIsNotNone(outs, "QD3-seed-build %s %s" % (tag, err))
                self.assertNotEqual(outs["f2"], base["f2"], "QD3-seed-not-seen %s" % tag)


if __name__ == "__main__":
    unittest.main()

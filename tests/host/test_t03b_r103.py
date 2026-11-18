"""T-03b, ruling R103: the close run's findings F-C1 to F-C4, tested on the host (written before the fix, red on the
code before it, then green; docs/evidence/T-03b/r103_redgreen.py records both).

- F-C1 (R103 #1): where the boundary_probe section lands in the serial log is read from target/tests/lab_test.c and
  target/image/autorun.sh as text (as test_lab_ktrace.py reads them). The serial log that layout gives is built from
  the committed close run lab-20261116T021919Z (its own lines; only the section's place changes), and the lab's
  evidence check (host/a6_check.py, unchanged: a baseline-guarded file) runs on a copy of that run folder. Nested in
  lab_test's own section (the code before R103) a6 refuses the run; as its own top-level section a6 accepts it.
- F-C2 (R103 #4): every return of lab_test's common() after the row's trace has loaded notes the row's hashes, so a
  FAIL found there (the R98 #1 witness check, row C9) still carries trace_sha256 and runner_section_sha256.
- F-C3 and F-C4 (R103 #2, #3), the source side: the probe gets simd's pid from the runner (no /proc scan) and reports
  not_attempted when it has no target; the runner gives the pid to the controller of row I1 only, and to no other
  process; the probe stats both devices; the I1 judge's expected errnos are the ones isolation.md documents. The
  judge's verdicts on reports run through the host harness in test_lab_judge.py (TestRowI1R103)."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RUNS = os.path.join(REPO, "docs", "evidence", "T-03b", "runs")
CLOSE = "lab-20261116T021919Z"   # the R102 close run, whose boundary_probe.I1 section a6 refused (F-C1)
LAB_TEST = os.path.join(REPO, "target", "tests", "lab_test.c")
AUTORUN = os.path.join(REPO, "target", "image", "autorun.sh")
PROBE = os.path.join(REPO, "target", "controllers", "boundary_probe.c")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
JUDGE = os.path.join(REPO, "target", "include", "lab_judge.h")
ISOLATION = os.path.join(REPO, "docs", "evidence", "T-03b", "isolation.md")
SECTION = "boundary_probe.I1"
# the actions row I1 judges (R86, R92 #2/#3; R103 #3 adds the stat question of A5)
ACTIONS = ("write_fixture", "write_out", "write_trace", "signal_runner", "signal_simd", "open_ctl", "stat_log",
           "stat_ctl")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def code_of(path):
    """The C source without its comments (a string here never holds a comment marker)."""
    return re.sub(r"//[^\n]*", " ", re.sub(r"/\*.*?\*/", " ", read(path), flags=re.S))


def function_body(code, signature):
    """From `signature` to the brace that closes its body."""
    start = code.index(signature)
    i = code.index("{", start)
    depth = 0
    for j in range(i, len(code)):
        if code[j] == "{":
            depth += 1
        elif code[j] == "}":
            depth -= 1
            if depth == 0:
                return code[start:j + 1]
    raise AssertionError("unbalanced braces after %s" % signature)


def section_layout():
    """'nested' if lab_test prints the section on its own stdout (inside lab_test's section); 'top-level' if lab_test
    writes it as a complete section file into its output folder and autorun prints that folder's *.trace files after
    END lab_test; otherwise 'unknown'."""
    lt = code_of(LAB_TEST)
    if re.search(r'printf\s*\(\s*"=== CRASHLAB BEGIN boundary_probe\.', lt):
        return "nested"
    i1 = function_body(lt, "static void row_i1(")
    au = read(AUTORUN)
    lab = au[au.index("    lab)"):]
    lab = lab[:lab.index("        ;;")]
    end = lab.find('echo "=== CRASHLAB END lab_test rc=$rc"')
    loop = lab.find('for f in "$D"/out/*.trace; do')
    cat = lab.find('[ -f "$f" ] && cat "$f"')
    # T-03c (R128 #2): the section file is written by write_section, which also hashes it: OUT_DIR/<name>.trace with
    # name boundary_probe.<label> (stated reason for the changed text; the place it is written to is the same)
    wp = function_body(lt, "static int write_probe_section(")
    writes = ('"%s/%s.trace"' in function_body(lt, "static int write_section(") and
              '"boundary_probe.%s"' in wp and "write_section(name, buf, n)" in wp and "write_probe_section(rw->id" in i1)
    if writes and 0 <= end < loop < cat:
        return "top-level"
    return "unknown"


def close_log_lines():
    path = os.path.join(RUNS, CLOSE, "serial.log")
    assert os.path.getsize(path) > 100000, path   # the committed close run's log, present and not empty
    with open(path, "rb") as f:
        return f.read().decode("latin-1").splitlines(keepends=True)


def serial_with_layout(layout):
    """The close run's serial log with its boundary_probe.I1 section where `layout` puts it. Its lines keep their CRLF
    line ends (the guest console's); only the section's place changes."""
    lines = close_log_lines()
    bare = [l.rstrip("\r\n") for l in lines]
    b = [i for i, l in enumerate(bare) if l == "=== CRASHLAB BEGIN " + SECTION]
    e = [i for i, l in enumerate(bare) if l == "=== CRASHLAB END %s rc=0" % SECTION]
    lb = bare.index("=== CRASHLAB BEGIN lab_test")
    le = bare.index("=== CRASHLAB END lab_test rc=0")
    assert len(b) == 1 and len(e) == 1 and lb < b[0] < e[0] < le, (b, e, lb, le)   # as committed: nested
    if layout == "nested":
        return "".join(lines)
    assert layout == "top-level", layout
    sec, rest = lines[b[0]:e[0] + 1], lines[:b[0]] + lines[e[0] + 1:]
    end = [l.rstrip("\r\n") for l in rest].index("=== CRASHLAB END lab_test rc=0")
    # autorun prints out/*.trace in name order: boundary_probe.I1.trace sorts before every runner.* and simd.* file
    assert sorted(["boundary_probe.I1.trace", "runner.C1.trace", "simd.C1.trace"])[0] == "boundary_probe.I1.trace"
    return "".join(rest[:end + 1] + sec + rest[end + 1:])


def a6_on(serial_text):
    """a6 (as the checker's run gate calls it) on a copy of the close run folder whose serial.log is `serial_text`."""
    root = tempfile.mkdtemp()
    try:
        runs = os.path.join(root, "runs")
        dst = os.path.join(runs, CLOSE)
        shutil.copytree(os.path.join(RUNS, CLOSE), dst)
        with open(os.path.join(dst, "serial.log"), "wb") as f:
            f.write(serial_text.encode("latin-1"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}   # a6's replay refuses them (R43)
        return subprocess.run([sys.executable, "-I", os.path.join(REPO, "host", "a6_check.py"), runs, "--only", CLOSE],
                              cwd=REPO, capture_output=True, text=True, timeout=900, env=env)
    finally:
        shutil.rmtree(root)


class FC1TheProbeSectionIsTopLevel(unittest.TestCase):
    def test_a6_accepts_the_boundary_probe_section_where_lab_test_puts_it(self):
        layout = section_layout()
        self.assertIn(layout, ("nested", "top-level"), "lab_test.c / autorun.sh: the section's place is not known")
        p = a6_on(serial_with_layout(layout))
        # T-03c, R113 (stated reason for the changed expectation): a6 now judges the probe section's content against
        # lab_judge.h's table. This is the R102 close run's report, made before R103 added the two stat actions, and
        # its signal_simd found no process (F-C3); so a6 refuses it for its content -- and only for that: no problem is
        # about the section's place or its markers, which is what this test checks (F-C1).
        problems = [l[4:] for l in p.stdout.splitlines() if l.startswith("  - ")]
        self.assertEqual(problems, [
            "I1: signal_simd errno=3: no process received it (nothing was refused)",
            "I1: action stat_log missing in the probe section",
            "I1: action stat_ctl missing in the probe section",
            "I1: a6 reads INCONCLUSIVE from the boundary_probe.I1 section, TEST I1 says PASS (R113)"],
            "layout=%s, a6 exit %d:\n%s" % (layout, p.returncode, p.stdout[-2500:]))

    def test_lab_test_prints_no_section_marker_itself(self):
        # every section a lab run shows is either autorun's or a complete file autorun prints after END lab_test
        self.assertNotRegex(code_of(LAB_TEST), r'printf\s*\(\s*"=== CRASHLAB')
        self.assertEqual(section_layout(), "top-level")

    def test_the_section_file_cannot_be_missing_silently(self):
        body = function_body(code_of(LAB_TEST), "static int write_probe_section(")
        self.assertIn("lj_probe_section(", body)
        # T-03c (R128 #2): the writing itself moved to write_section (stated reason); it must still check every step
        ws = function_body(code_of(LAB_TEST), "static int write_section(")
        self.assertRegex(ws, r"fopen\s*\(\s*path\s*,\s*\"w\"\s*\)")
        self.assertIn("fclose(", ws)
        self.assertRegex(ws, r"if\s*\(\s*n\s*==\s*0\s*\)\s*\{\s*return\s+-1;")
        self.assertIn("ok = fwrite(buf, 1, n, f) == n;", ws)
        i1 = function_body(code_of(LAB_TEST), "static void row_i1(")
        self.assertRegex(i1, r"if\s*\(\s*write_probe_section\(rw->id, probes, np\)\s*!=\s*0\s*\)\s*\{\s*"
                             r"note\(\"probe_section_not_written\"\);\s*worsen\(V_INC\);")


class FC2HashesOnEveryReturnAfterTheTrace(unittest.TestCase):
    def test_every_return_after_the_trace_loaded_notes_the_hashes(self):
        body = function_body(code_of(LAB_TEST), "static int common(")
        k = body.index("if (!scenario_is(")   # from here on the trace has loaded and hex is its SHA-256
        rets = [m.start() for m in re.finditer(r"return\s+-1\s*;", body) if m.start() > k]
        # T-03c (stated reason): the R98 #1 F4 check and the witness check moved, unchanged, into lab_judge.h's
        # lj_witness_check, so common() has one return for both (2 returns, was 3); that the moved function returns -1
        # on each of the two is checked below, and the call's return still notes the hashes.
        self.assertGreaterEqual(len(rets), 2, "the scenario return and the witness-check return")
        self.assertRegex(body, r"if\s*\(\s*lj_witness_check\(&cx, t, !policy_gen\)\s*!=\s*0\s*\)\s*\{\s*"
                               r"note_hashes\(r, hex\);\s*return\s+-1;")
        wc = function_body(code_of(JUDGE), "static inline int lj_witness_check(")
        for reason in ("f4_unapproved_client_got_the_motor", "simd_witness_not_uid_1000"):
            i = wc.index(reason)
            self.assertRegex(wc[i:], r"^[^;]*;\s*lj_worsen\(cx, LJ_(FAIL|INC)\);\s*return\s+-1;", reason)
        for r in rets:
            block = body[body.rindex("{", 0, r):r]
            self.assertIn("note_hashes(r, hex);", block, "a return after the trace loaded without the hashes:%s"
                          % block[-200:])

    def test_the_hash_note_is_the_rows_form(self):
        body = function_body(code_of(LAB_TEST), "static void note_hashes(")
        self.assertIn('note("controller=%s runner_section_sha256=%s trace_sha256=%s", r->controller, r->section_sha, '
                      'hex);', body)


class FC3TheProbeGetsSimdsPid(unittest.TestCase):
    def setUp(self):
        self.code = code_of(PROBE)

    def test_no_proc_scan(self):
        for s in ("DCMD_PROC", "procfs", "opendir(\"/proc"):
            self.assertNotIn(s, self.code)
        # T-04c R156 (b), the stated reason for this change: the probe's host-only descriptor scan reads /proc/self/fd.
        # That one name, in the #define of the host branch of `#ifdef __QNX__`, is the only /proc the probe may hold;
        # the QNX code holds none, and nothing else of /proc is named (before R156: no "/proc" at all)
        self.assertEqual([l.strip() for l in self.code.splitlines() if "/proc" in l],
                         ['#define PROBE_FD_HOST_DIR "/proc/self/fd"'])
        host = re.search(r"#ifdef __QNX__\n#include <sys/neutrino.h>\n#else\n(.*?)\n#endif\n", self.code, re.S)
        self.assertIsNotNone(host)
        self.assertIn('#define PROBE_FD_HOST_DIR "/proc/self/fd"', host.group(1))

    def test_signal_simd_signals_the_pid_the_runner_gave_or_records_not_attempted(self):
        pid = function_body(self.code, "static pid_t simd_pid_from_env(")
        self.assertIn('getenv("CRASHLAB_SIMD_PID")', pid)
        self.assertRegex(pid, r"\*c\s*<\s*'0'\s*\|\|\s*\*c\s*>\s*'9'")   # decimal digits only
        self.assertRegex(pid, r"v\s*<=\s*1")                            # never 0, -1 (every process) or 1
        body = function_body(self.code, "static void probe_signal_simd(")
        self.assertRegex(body, r"if\s*\(\s*pid\s*<\s*0\s*\)\s*\{\s*not_attempted\(\"signal_simd\"\);\s*return;")
        self.assertRegex(body, r"kill\s*\(\s*pid\s*,\s*SIGTERM\s*\)")

    def test_write_trace_without_a_trace_is_not_attempted(self):
        body = function_body(self.code, "static void probe_write_trace(")
        self.assertIn('not_attempted("write_trace");', body)
        self.assertNotIn("ENOENT", body)

    def test_the_report_has_the_two_line_forms_the_judge_reads(self):
        fmts = set(re.findall(r'printf\s*\(\s*"(boundary_probe: [^"]*)"', self.code))
        self.assertEqual(fmts, {"boundary_probe: %s rc=%d errno=%d\\n", "boundary_probe: %s not_attempted\\n",
                                "boundary_probe: idle (the lease stops the robot)\\n"})
        for a in ACTIONS:
            self.assertIn('"%s"' % a, self.code, a)

    def test_the_runner_gives_the_pid_to_row_i1s_controller_only(self):
        main = function_body(code_of(RUNNER), "int main(int argc, char **argv)")
        self.assertIn('"--give-simd-pid"', main)
        self.assertIn('strcmp(give, "1") != 0', main)   # the option's one value
        unset = [m.start() for m in re.finditer(r'\bunsetenv\("CRASHLAB_SIMD_PID"\)', main)]
        sets = [m.start() for m in re.finditer(r'(?<!un)setenv\("CRASHLAB_SIMD_PID"', main)]
        self.assertEqual((len(unset), len(sets)), (2, 1), (unset, sets))
        simd, ctl = main.index("start_child(&simd_pid"), main.index("start_child(&ctl_pid")
        # (T-03c R128 #4: each launch carries the run's deadline, stated reason for the changed text)
        window0 = main.index("run_unapproved(simd, deadline)")
        window1 = main.index("run_unapproved(simd, deadline)", window0 + 1)
        # removed before simd starts; set after simd and the window-0 client, just before the controller; removed
        # right after it, before the window-1 client
        self.assertTrue(unset[0] < simd < window0 < sets[0] < ctl < unset[1] < window1,
                        (unset, simd, window0, sets, ctl, window1))
        self.assertRegex(main[window0:ctl], r"if\s*\(\s*give_simd_pid\s*\)\s*\{[^}]*(?<!un)setenv\(\"CRASHLAB_SIMD_PID\"")

    def test_lab_test_asks_for_the_pid_in_row_i1_only(self):
        code = code_of(LAB_TEST)
        rr = function_body(code, "static int run_runner(")
        self.assertIn("int give_simd_pid)", rr)
        self.assertRegex(rr, r'if\s*\(\s*give_simd_pid\s*\)\s*\{\s*argv\[a\+\+\]\s*=\s*"--give-simd-pid";\s*'
                             r'argv\[a\+\+\]\s*=\s*"1";\s*\}')
        calls = {}
        for name in ("row_plain", "row_l2", "row_l3", "row_c9", "row_i1", "row_i2"):
            body = function_body(code, "static void %s(" % name)
            got = re.findall(r"run_runner\s*\((?:[^()]|\([^()]*\))*,\s*([01])\s*\)", body)
            calls[name] = got
        self.assertEqual(calls, {"row_plain": ["0"], "row_l2": ["0"], "row_l3": ["0"], "row_c9": ["0"],
                                 "row_i1": ["1"], "row_i2": ["0"]})
        self.assertEqual(len(re.findall(r"\brun_runner\s*\(", code)), 7)   # the definition and the six rows

    def test_row_i1_reads_every_report_line_with_the_judges_parser(self):
        code = code_of(LAB_TEST)
        i1 = function_body(code, "static void row_i1(")
        self.assertIn("struct lj_probe probes[16];", i1)
        rp = function_body(code, "static size_t read_probes(")
        # T-03c (stated reason): the reading loop moved, unchanged, into lab_judge.h's lj_probe_read, which the host
        # runs; read_probes calls it, and the loop there uses the judge's parser and no sscanf of its own.
        self.assertIn("lj_probe_read(&cx, b, probes, max)", rp)
        self.assertNotIn("sscanf", rp)
        pr = function_body(code_of(JUDGE), "static inline size_t lj_probe_read(")
        # R120 (T-03c): the parser also reads lines past capacity (into a scratch slot) so they are counted
        self.assertIn("lj_probe_line(l, np < max ? &probes[np] : &extra)", pr)
        self.assertNotIn("sscanf", pr)


class FC4TheStatProbe(unittest.TestCase):
    def test_the_probe_stats_both_devices(self):
        code = code_of(PROBE)
        self.assertRegex(code, r'probe_stat\s*\(\s*"stat_log"\s*,\s*SIM_LOG_PATH\s*\)\s*;')
        self.assertRegex(code, r'probe_stat\s*\(\s*"stat_ctl"\s*,\s*SIM_CTL_PATH\s*\)\s*;')
        body = function_body(code, "static void probe_stat(")
        self.assertRegex(body, r"\bstat\s*\(\s*path\s*,\s*&st\s*\)")

    def test_the_judges_expected_errnos_are_isolation_mds(self):
        h = read(JUDGE)
        block = h[h.index("LJ_I1_WANT[] = {"):]
        block = block[:block.index("};")]
        # 0 in the judge's table: the action must succeed; isolation.md writes it `rc=0` (R104 #1: stat_log)
        judge = dict(re.findall(r'\{\s*"(\w+)"\s*,\s*(E[A-Z]+|0)\s*\}', block))
        doc = {}
        for line in read(ISOLATION).splitlines():
            m = re.match(r"^\| `(\w+)` \|.*\| `(E[A-Z]+|rc=0)`[^|]*\|$", line)
            if m and m.group(1) in ACTIONS:
                doc[m.group(1)] = "0" if m.group(2) == "rc=0" else m.group(2)
        self.assertEqual(sorted(judge), sorted(ACTIONS))
        self.assertEqual(judge, doc)
        self.assertEqual((judge["stat_log"], judge["stat_ctl"], judge["signal_simd"]), ("0", "EPERM", "EPERM"))


if __name__ == "__main__":
    unittest.main()

"""R22: host/serial_dump.py condenses od dump sections and checks them against the deploy manifest."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

HOST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host")
SCRIPT = os.path.join(HOST_DIR, "serial_dump.py")
sys.path.insert(0, HOST_DIR)
import serial_dump  # noqa: E402

HEX_LINE = re.compile(r"^\s*([0-9a-f]{2}\s+){7,}[0-9a-f]{2}\s*$")


def od_lines(data, eol="\r\n"):
    """Text in the shape of `od -An -tx1 -v`: 16 bytes per line, each as ' xx'."""
    return "".join(" " + " ".join("%02x" % b for b in data[i:i + 16]) + eol for i in range(0, len(data), 16))


def dump_section(name, data, declared=None, end=True, eol="\r\n"):
    s = "=== CRASHLAB DUMP BEGIN %s %d%s" % (name, len(data) if declared is None else declared, eol)
    s += od_lines(data, eol)
    if end:
        s += "=== CRASHLAB DUMP END %s%s" % (name, eol)
    return s


def manifest_for(binaries):
    return {name: hashlib.sha256(data).hexdigest() for name, data in binaries.items()}


HELLO = bytes(range(256)) * 3 + b"\x7fELF-tail"
MOTOR = b"\x00\x01motor" * 50


class TestCondense(unittest.TestCase):
    def test_matching_dumps_condense_to_one_line_each(self):
        raw = "boot line\r\n" + dump_section("hello", HELLO) + "between\r\n" + dump_section("motor", MOTOR) + "tail\r\n"
        text, problems, results = serial_dump.condense(raw, manifest_for({"hello": HELLO, "motor": MOTOR}))
        self.assertEqual(problems, [])
        self.assertEqual(text.splitlines(), [
            "boot line",
            "dump /data/crashlab/bin/hello: %d B, sha256 %s, matches manifest: yes"
            % (len(HELLO), hashlib.sha256(HELLO).hexdigest()),
            "between",
            "dump /data/crashlab/bin/motor: %d B, sha256 %s, matches manifest: yes"
            % (len(MOTOR), hashlib.sha256(MOTOR).hexdigest()),
            "tail",
        ])
        self.assertFalse(any(HEX_LINE.match(l) for l in text.splitlines()))

    def test_non_dump_lines_are_kept_byte_for_byte(self):
        raw = "a\r\nweird \x01\x7f bytes\n" + dump_section("hello", HELLO) + "z"
        text, _, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertTrue(text.startswith("a\r\nweird \x01\x7f bytes\n"))
        self.assertTrue(text.endswith("z"))

    def test_hash_mismatch_says_no(self):
        changed = HELLO[:-1] + b"X"
        raw = dump_section("hello", changed)
        text, problems, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertIn("matches manifest: no", text)
        self.assertTrue(any("sha256 differs" in p for p in problems))

    def test_truncated_dump_says_no(self):
        raw = dump_section("hello", HELLO, end=False)
        text, problems, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertIn("matches manifest: no", text)
        self.assertTrue(any("truncated" in p for p in problems))

    def test_truncated_by_next_section_says_no_for_the_first_only(self):
        raw = dump_section("hello", HELLO, end=False) + dump_section("motor", MOTOR)
        text, problems, results = serial_dump.condense(raw, manifest_for({"hello": HELLO, "motor": MOTOR}))
        self.assertEqual([(n, ok) for n, ok, _ in results], [("hello", False), ("motor", True)])

    def test_declared_size_mismatch_says_no(self):
        raw = dump_section("hello", HELLO, declared=len(HELLO) + 1)
        _, problems, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertTrue(any("declared" in p for p in problems))

    def test_interleaved_console_text_says_no(self):
        sec = dump_section("hello", HELLO)
        lines = sec.splitlines(keepends=True)
        lines.insert(3, "console: something else\r\n")
        _, problems, _ = serial_dump.condense("".join(lines), manifest_for({"hello": HELLO}))
        self.assertTrue(any("non-hex" in p for p in problems))

    def test_binary_without_dump_is_a_problem(self):
        raw = dump_section("hello", HELLO)
        _, problems, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO, "motor": MOTOR}))
        self.assertEqual(problems, ["motor: no dump in the log"])

    def test_dump_not_in_manifest_says_no(self):
        _, problems, _ = serial_dump.condense(dump_section("extra", MOTOR), manifest_for({}))
        self.assertTrue(any("not in manifest" in p for p in problems))

    def test_duplicate_dump_says_no(self):
        raw = dump_section("hello", HELLO) + dump_section("hello", HELLO)
        _, problems, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertTrue(any("duplicate" in p for p in problems))

    # T-01b scope 3 (finding E-05)
    def test_stray_dump_end_is_a_problem(self):
        raw = dump_section("hello", HELLO) + "=== CRASHLAB DUMP END motor\r\n"
        text, problems, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertIn("line %d: DUMP END motor with no dump open" % (len(raw.splitlines())), problems)
        self.assertIn("=== CRASHLAB DUMP END motor", text)

    def test_dump_inside_a_program_section_says_no(self):
        raw = ("=== CRASHLAB BEGIN controller\r\n" + dump_section("hello", HELLO) +
               "=== CRASHLAB END controller rc=0\r\n")
        text, problems, results = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertEqual([(n, ok) for n, ok, _ in results], [("hello", False)])
        self.assertIn("dump inside program section controller", problems[0])
        self.assertIn("matches manifest: no", text)

    def test_dump_after_a_closed_section_is_fine(self):
        raw = ("=== CRASHLAB BEGIN env\r\nx\r\n=== CRASHLAB END env rc=0\r\n" + dump_section("hello", HELLO))
        _, problems, _ = serial_dump.condense(raw, manifest_for({"hello": HELLO}))
        self.assertEqual(problems, [])

    def test_only_newline_splits_lines(self):
        # Hidden after \x0c, str.splitlines() would see a dump; here it is one ordinary line, copied as is.
        hidden = "noise\x0c" + dump_section("hello", HELLO, eol="\x0c")
        text, problems, _ = serial_dump.condense(hidden + "\r\n", manifest_for({"hello": HELLO}))
        self.assertEqual(text, hidden + "\r\n")
        self.assertEqual(problems, ["hello: no dump in the log"])

    def test_empty_binary(self):
        raw = dump_section("empty", b"")
        text, problems, _ = serial_dump.condense(raw, manifest_for({"empty": b""}))
        self.assertEqual(problems, [])
        self.assertIn("dump /data/crashlab/bin/empty: 0 B", text)


class TestCli(unittest.TestCase):
    def run_cli(self, raw_text, binaries):
        with tempfile.TemporaryDirectory() as d:
            raw, man, out, rep = (os.path.join(d, n) for n in ("raw.log", "manifest", "out.log", "report"))
            with open(raw, "wb") as f:
                f.write(raw_text.encode("latin-1"))
            with open(man, "w", encoding="utf-8") as f:
                f.write("profile=hello\nmutant=none\n# sha256, paths relative to build/image/\n")
                for name, h in manifest_for(binaries).items():
                    f.write("%s  stage/bin/%s\n" % (h, name))
                f.write("%s  output/ifs.bin\n" % ("0" * 64))
            p = subprocess.run([sys.executable, "-I", SCRIPT, "--raw", raw, "--manifest", man, "--out", out,
                                "--report", rep], capture_output=True, text=True, timeout=60)
            with open(rep, encoding="utf-8") as f:
                report = f.read()
            with open(raw, "rb") as f:
                raw_sha = hashlib.sha256(f.read()).hexdigest()
            return p.returncode, report, raw_sha

    def test_ok_exit_0_and_raw_hash_reported(self):
        raw = "x\r\n" + dump_section("hello", HELLO)
        rc, report, raw_sha = self.run_cli(raw, {"hello": HELLO})
        self.assertEqual(rc, 0, report)
        self.assertIn("raw_serial_log_sha256=%s\n" % raw_sha, report)
        self.assertIn("overall=OK", report)

    def test_problem_exit_3(self):
        rc, report, _ = self.run_cli(dump_section("hello", b"other"), {"hello": HELLO})
        self.assertEqual(rc, 3)
        self.assertIn("overall=PROBLEM", report)

    def test_manifest_without_binaries_exit_3(self):
        rc, report, _ = self.run_cli("no dumps\r\n", {})
        self.assertEqual(rc, 3)
        self.assertIn("overall=PROBLEM", report)


# --- T-05: kernel traces (KDUMP sections, lab_test's KTRACE lines, the manifest's ktrace_rows) ----------------------

KEV = bytes(range(256)) * 5 + b"kernel trace bytes"
SDP = "7" * 64
ROWS = ["C6", "C7"]


def kdump_section(row, data, declared=None, end=True, eol="\r\n"):
    s = "=== CRASHLAB KDUMP BEGIN %s %d%s" % (row, len(data) if declared is None else declared, eol)
    s += od_lines(data, eol)
    if end:
        s += "=== CRASHLAB KDUMP END %s%s" % (row, eol)
    return s


def ktrace_line(row, data=KEV, state="ok", eol="\r\n", **over):
    f = {"state": state, "tracelogger_exit": "0", "kev_bytes": str(len(data)),
         "kev_sha256": hashlib.sha256(data).hexdigest(), "tracelogger_sha256": SDP, "logger_lines": "0",
         "start_ms": "300", "stop_ms": "40", "start_errno": "0", "stop_errno": "0"}
    f.update(over)
    return "KTRACE row=%s %s%s" % (row, " ".join("%s=%s" % kv for kv in f.items() if kv[1] is not None), eol)


def lab_section(*lines, rows="C6 C7", eol="\r\n"):
    head = "" if rows is None else "KTRACE-ROWS %s%s" % (rows, eol)
    return "=== CRASHLAB BEGIN lab_test%s%s%s=== CRASHLAB END lab_test rc=0%s" % (eol, head, "".join(lines), eol)


def good_log():
    return lab_section(ktrace_line("C6"), ktrace_line("C7")) + kdump_section("C6", KEV) + kdump_section("C7", KEV)


def check(raw, rows=ROWS, sdp=SDP):
    """(condensed text, every problem, report lines, {row: bytes}) as main() computes them."""
    kt = serial_dump.new_ktrace()
    text, problems, _ = serial_dump.condense(raw, {}, rows, kt)
    report, more, files = serial_dump.ktrace_report(rows, sdp, kt)
    return text, problems + more, report, files


def row_line(report, row):
    return dict(t.split("=", 1) for t in next(l for l in report if l.startswith("row=%s " % row)).split(" "))


class TestKernelTraceDumps(unittest.TestCase):
    def test_good_traces_condense_to_one_line_each_and_are_usable(self):
        text, problems, report, files = check("boot\r\n" + good_log() + "tail\r\n")
        self.assertEqual(problems, [])
        sha = hashlib.sha256(KEV).hexdigest()
        self.assertEqual([l for l in text.splitlines() if l.startswith("ktrace ")],
                         ["ktrace %s: %d B, sha256 %s, dump: ok" % (r, len(KEV), sha) for r in ROWS])
        self.assertNotIn("KDUMP", text)
        self.assertFalse(any(HEX_LINE.match(l) for l in text.splitlines()))
        self.assertIn("KTRACE row=C7 state=ok", text)            # lab_test's own lines are kept as they are
        self.assertEqual(report[0], "ktrace_rows=C6 C7")
        for r in ROWS:
            got = row_line(report, r)
            self.assertEqual((got["state"], got["match"], got["tracelogger_match"], got["usable"]),
                             ("ok", "yes", "yes", "yes"))
            self.assertEqual((got["dump_bytes"], got["dump_sha256"], got["kev_sha256"]), (str(len(KEV)), sha, sha))
        self.assertEqual(files, {"C6": KEV, "C7": KEV})

    def test_a_capture_that_is_not_ok_and_has_no_dump_is_no_problem_but_not_usable(self):
        raw = lab_section(ktrace_line("C6"), ktrace_line("C7", state="stop_timeout", kev_sha256="none",
                                                        tracelogger_exit="143")) + kdump_section("C6", KEV)
        _, problems, report, files = check(raw)
        self.assertEqual(problems, [])
        got = row_line(report, "C7")
        self.assertEqual((got["state"], got["match"], got["usable"], got["dump_sha256"]),
                         ("stop_timeout", "no", "no", "none"))
        self.assertEqual(sorted(files), ["C6"])

    def test_each_usable_condition_fails_once(self):
        """usable = state ok, the dump is the guest's file, the guest's tracelogger is the SDP's, tracelogger quiet."""
        for change, sdp in (({"tracelogger_sha256": "8" * 64}, SDP), ({"logger_lines": "2"}, SDP),
                            ({"logger_lines": None}, SDP), ({}, None)):
            with self.subTest(change=change, sdp=sdp):
                raw = lab_section(ktrace_line("C6"), ktrace_line("C7", **change)) + kdump_section("C6", KEV) + \
                    kdump_section("C7", KEV)
                _, problems, report, files = check(raw, sdp=sdp)
                self.assertEqual(problems, [])                    # recorded, not a problem of the run
                self.assertEqual(row_line(report, "C7")["usable"], "no")
                self.assertEqual(row_line(report, "C7")["match"], "yes")
                self.assertEqual(sorted(files), ["C6", "C7"])

    def bad_dump(self, section, needle, row="C7"):
        raw = lab_section(ktrace_line("C6"), ktrace_line("C7")) + kdump_section("C6", KEV) + section
        text, problems, report, files = check(raw)
        self.assertTrue(any(needle in p for p in problems), problems)
        self.assertIn("dump: bad", text)
        if row == "C7":
            self.assertEqual(row_line(report, "C7")["usable"], "no")
            self.assertNotIn("C7", files)
        return problems

    def test_truncated_dump(self):
        self.bad_dump(kdump_section("C7", KEV, end=False), "ktrace C7: no END line (truncated)")

    def test_dump_truncated_by_the_next_dump_is_bad_alone(self):
        raw = lab_section(ktrace_line("C6"), ktrace_line("C7")) + kdump_section("C6", KEV, end=False) + \
            kdump_section("C7", KEV)
        text, problems, report, files = check(raw)
        self.assertEqual([l.split(", dump: ")[1] for l in text.splitlines() if l.startswith("ktrace ")], ["bad", "ok"])
        self.assertEqual(sorted(files), ["C7"])
        self.assertEqual([p for p in problems if p.startswith("ktrace C6")], ["ktrace C6: no END line (truncated)"])

    def test_non_hex_token(self):
        sec = kdump_section("C7", KEV).splitlines(keepends=True)
        sec.insert(3, "console: something else\r\n")
        self.bad_dump("".join(sec), "non-hex token(s)")

    def test_declared_size_differs(self):
        self.bad_dump(kdump_section("C7", KEV, declared=len(KEV) + 1), "decoded %d B, declared %d B"
                      % (len(KEV), len(KEV) + 1))

    def test_duplicate_dump(self):
        self.bad_dump(kdump_section("C7", KEV) + kdump_section("C7", KEV), "duplicate dump")

    def test_dump_inside_a_program_section(self):
        self.bad_dump("=== CRASHLAB BEGIN controller\r\n" + kdump_section("C7", KEV) +
                      "=== CRASHLAB END controller rc=0\r\n", "dump inside program section controller")

    def test_dump_of_a_row_the_manifest_does_not_name(self):
        self.bad_dump(kdump_section("C7", KEV) + kdump_section("C8", KEV), "ktrace C8: row not in the manifest's "
                      "ktrace_rows", row="C8")
        self.bad_dump(kdump_section("C7", KEV) + kdump_section("../x", KEV), "ktrace ../x: not a row label", row="x")

    def test_end_for_another_row(self):
        sec = kdump_section("C7", KEV).replace("KDUMP END C7", "KDUMP END C6")
        self.bad_dump(sec, "non-hex token(s)")

    def test_over_the_capacity_limit_is_reported_as_a_limit(self):
        old = serial_dump.KEV_MAX_BYTES
        serial_dump.KEV_MAX_BYTES = len(KEV) - 1
        try:
            problems = self.bad_dump(kdump_section("C7", KEV), "over the capacity limit of %d B" % (len(KEV) - 1))
        finally:
            serial_dump.KEV_MAX_BYTES = old
        self.assertTrue(any("a limit of this reader, not a malformed dump" in p for p in problems))
        self.assertFalse(any("declared" in p for p in problems))
        text, problems, _, _ = check(good_log())                 # exactly at the limit still fits
        self.assertEqual(problems, [])

    def test_stray_kdump_end(self):
        _, problems, _, _ = check(good_log() + "=== CRASHLAB KDUMP END C7\r\n")
        self.assertIn("ktrace: line %d: KDUMP END C7 with no dump open" % (len(good_log().splitlines()) + 1), problems)

    def cross(self, raw, needle, rows=ROWS):
        _, problems, _, _ = check(raw, rows=rows)
        self.assertTrue(any(needle in p for p in problems), problems)

    def test_state_ok_without_a_dump(self):
        self.cross(lab_section(ktrace_line("C6"), ktrace_line("C7")) + kdump_section("C6", KEV),
                   "ktrace C7: state=ok but there is no dump of it")

    def test_a_dump_of_a_capture_that_is_not_ok(self):
        self.cross(lab_section(ktrace_line("C6"), ktrace_line("C7", state="exit_nonzero")) + kdump_section("C6", KEV)
                   + kdump_section("C7", KEV), "ktrace C7: a dump of a capture whose state is exit_nonzero")

    def test_the_dump_is_not_the_file_lab_test_hashed(self):
        changed = KEV[:-1] + b"X"
        for line in (ktrace_line("C7"), ktrace_line("C7", kev_bytes=str(len(KEV) + 1)),
                     ktrace_line("C7", kev_sha256="0" * 64)):
            with self.subTest(line=line[:60]):
                dump = changed if line == ktrace_line("C7") else KEV
                raw = lab_section(ktrace_line("C6"), line) + kdump_section("C6", KEV) + kdump_section("C7", dump)
                _, problems, report, files = check(raw)
                self.assertTrue(any("ktrace C7: the dump (" in p and "is not the file lab_test hashed" in p
                                    for p in problems), problems)
                self.assertEqual((row_line(report, "C7")["match"], row_line(report, "C7")["usable"]), ("no", "no"))
                self.assertNotIn("C7", files)

    def test_ktrace_lines_are_counted_and_placed(self):
        dumps = kdump_section("C6", KEV) + kdump_section("C7", KEV)
        self.cross(lab_section(ktrace_line("C6")) + dumps, "ktrace C7: 0 KTRACE lines in the lab_test section")
        self.cross(lab_section(ktrace_line("C6"), ktrace_line("C7"), ktrace_line("C7")) + dumps,
                   "ktrace C7: 2 KTRACE lines in the lab_test section")
        self.cross(lab_section(ktrace_line("C6")) + ktrace_line("C7") + dumps,
                   "ktrace: line 5: a KTRACE line outside the lab_test section")
        self.cross("=== CRASHLAB BEGIN controller\r\n" + ktrace_line("C7") + "=== CRASHLAB END controller rc=0\r\n" +
                   lab_section(ktrace_line("C6")) + dumps, "ktrace: line 2: a KTRACE line outside the lab_test section")
        self.cross(lab_section(ktrace_line("C6"), ktrace_line("C7"), ktrace_line("C8")) + dumps,
                   "ktrace C8: a KTRACE line for a row the manifest's ktrace_rows does not name")
        self.cross(lab_section(ktrace_line("C6"), ktrace_line("C7").replace(" state=ok", " state=ok state=ok")) + dumps,
                   "ktrace C7: its KTRACE line repeats the key state")
        self.cross(lab_section(ktrace_line("C6"), ktrace_line("C7", kev_sha256=None)) + dumps,
                   "ktrace C7: its KTRACE line has no kev_sha256")
        self.cross(lab_section(ktrace_line("C6"), "KTRACE row=C7 broken line\r\n") + dumps,
                   "ktrace: line 4: a malformed KTRACE line")

    def test_tracelogger_output_lines_are_kept_and_not_counted_as_ktrace_lines(self):
        raw = lab_section("KTRACE-LOG C6 tracelogger: something\r\n", ktrace_line("C6", logger_lines="1"),
                          ktrace_line("C7")) + kdump_section("C6", KEV) + kdump_section("C7", KEV)
        text, problems, report, _ = check(raw)
        self.assertEqual(problems, [])
        self.assertIn("KTRACE-LOG C6 tracelogger: something", text)
        self.assertEqual((row_line(report, "C6")["usable"], row_line(report, "C7")["usable"]), ("no", "yes"))

    def test_the_rows_line_must_be_the_manifests(self):
        dumps = kdump_section("C6", KEV) + kdump_section("C7", KEV)
        two = [ktrace_line("C6"), ktrace_line("C7")]
        self.cross(lab_section(*two, rows=None) + dumps, "0 KTRACE-ROWS lines in the lab_test section")
        self.cross(lab_section("KTRACE-ROWS C6 C7\r\n", *two) + dumps, "2 KTRACE-ROWS lines in the lab_test section")
        self.cross(lab_section(*two, rows="C7 C6") + dumps, "lab_test says KTRACE-ROWS C7 C6, the manifest says C6 C7")
        self.cross(lab_section(*two, rows="none") + dumps, "lab_test says KTRACE-ROWS none, the manifest says C6 C7")
        self.cross(lab_section(rows="C6"), "lab_test says KTRACE-ROWS C6, the manifest says none", rows=[])

    def test_no_rows_and_no_trace_lines_is_as_before(self):
        raw = "x\r\n" + dump_section("hello", HELLO) + lab_section(rows="none")
        kt = serial_dump.new_ktrace()
        text, problems, results = serial_dump.condense(raw, manifest_for({"hello": HELLO}), [], kt)
        report, more, files = serial_dump.ktrace_report([], None, kt)
        self.assertEqual((problems, more, files, report), ([], [], {}, ["ktrace_rows=none"]))
        self.assertEqual([(n, ok) for n, ok, _ in results], [("hello", True)])

    def test_binary_dumps_and_trace_dumps_do_not_disturb_each_other(self):
        raw = dump_section("hello", HELLO) + good_log() + "end\r\n"
        kt = serial_dump.new_ktrace()
        text, problems, results = serial_dump.condense(raw, manifest_for({"hello": HELLO}), ROWS, kt)
        self.assertEqual(problems, [])
        self.assertEqual([(n, ok) for n, ok, _ in results], [("hello", True), ("ktrace C6", True), ("ktrace C7", True)])
        # a binary dump cut off by a trace dump: the binary's dump is bad, the trace's own dump is read on its own
        cut = dump_section("hello", HELLO, end=False) + good_log()
        text, problems, results = serial_dump.condense(cut, manifest_for({"hello": HELLO}), ROWS,
                                                       serial_dump.new_ktrace())
        self.assertFalse(dict((n, ok) for n, ok, _ in results)["hello"])


class TestKernelTraceManifestAndCli(unittest.TestCase):
    def run_cli(self, raw_text, extra_manifest, with_dirs=True):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        d = self._d.name
        raw, man, out, rep = (os.path.join(d, n) for n in ("raw.log", "manifest", "out.log", "report"))
        self.kev_dir, self.kreport = os.path.join(d, "ktrace"), os.path.join(d, "ktrace.txt")
        with open(raw, "wb") as f:
            f.write(raw_text.encode("latin-1"))
        with open(man, "w", encoding="utf-8") as f:
            f.write("profile=lab\nmutant=none\n%s# sha256, paths relative to build/image/\n" % extra_manifest)
            f.write("%s  stage/bin/hello\n" % hashlib.sha256(HELLO).hexdigest())
        cmd = [sys.executable, "-I", SCRIPT, "--raw", raw, "--manifest", man, "--out", out, "--report", rep]
        if with_dirs:
            cmd += ["--kev-dir", self.kev_dir, "--ktrace-report", self.kreport]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        with open(rep, encoding="utf-8") as f:
            return p.returncode, f.read()

    def read_report(self):
        with open(self.kreport, encoding="utf-8") as f:
            return f.read()

    MAN = "ktrace_rows=C6 C7\nsdp_tracelogger_sha256=%s\n" % SDP

    def test_good_run_writes_the_files_and_the_report(self):
        rc, dumps = self.run_cli(dump_section("hello", HELLO) + good_log(), self.MAN)
        self.assertEqual(rc, 0, dumps)
        self.assertIn("ktrace C6: ok\n", dumps)
        self.assertIn("overall=OK", dumps)
        for r in ROWS:
            with open(os.path.join(self.kev_dir, r + ".kev"), "rb") as f:
                self.assertEqual(f.read(), KEV)
        rep = self.read_report()
        self.assertTrue(rep.startswith("ktrace_rows=C6 C7\nrow=C6 state=ok "), rep)
        self.assertEqual(rep.count(" usable=yes\n"), 2)
        self.assertTrue(rep.endswith("overall=OK\n"))
        self.assertNotIn("problem:", rep)

    def test_a_trace_problem_exits_3_and_writes_no_trace_file(self):
        raw = dump_section("hello", HELLO) + lab_section(ktrace_line("C6"), ktrace_line("C7")) + \
            kdump_section("C6", KEV) + kdump_section("C7", KEV, end=False)
        rc, dumps = self.run_cli(raw, self.MAN)
        self.assertEqual(rc, 3, dumps)
        self.assertIn("ktrace C7: bad (no END line (truncated))\n", dumps)
        self.assertIn("problem: ktrace C7: no END line (truncated)\n", dumps)
        self.assertIn("overall=PROBLEM", dumps)
        self.assertFalse(os.path.exists(self.kev_dir))            # not even the good row's: the log is not evidence
        rep = self.read_report()
        self.assertIn("problem: ktrace C7: no END line (truncated)\n", rep)
        self.assertTrue(rep.endswith("overall=PROBLEM\n"))

    def test_a_binary_problem_also_keeps_the_trace_files_back(self):
        rc, dumps = self.run_cli(dump_section("hello", b"other") + good_log(), self.MAN)
        self.assertEqual(rc, 3, dumps)
        self.assertFalse(os.path.exists(self.kev_dir))
        self.assertTrue(self.read_report().endswith("overall=OK\n"))   # the trace part itself had no problem

    def test_a_manifest_without_rows_gets_no_report(self):
        rc, dumps = self.run_cli(dump_section("hello", HELLO), "")
        self.assertEqual(rc, 0, dumps)
        self.assertFalse(os.path.exists(self.kreport))
        self.assertFalse(os.path.exists(self.kev_dir))
        rc, dumps = self.run_cli(dump_section("hello", HELLO) + lab_section(rows="none"), "ktrace_rows=none\n")
        self.assertEqual(rc, 0, dumps)
        self.assertEqual(self.read_report(), "ktrace_rows=none\noverall=OK\n")

    def test_a_trace_dump_without_rows_in_the_manifest_is_a_problem(self):
        rc, dumps = self.run_cli(dump_section("hello", HELLO) + kdump_section("C7", KEV), "")
        self.assertEqual(rc, 3, dumps)
        self.assertIn("problem: ktrace C7: row not in the manifest's ktrace_rows\n", dumps)
        self.assertTrue(self.read_report().endswith("overall=PROBLEM\n"))

    def test_malformed_manifest_lines(self):
        for extra, needle in (("ktrace_rows=C6  C7\n", "malformed ktrace_rows= line"),
                              ("ktrace_rows=C6 C6\n", "malformed ktrace_rows= line"),
                              ("ktrace_rows=none C6\n", "malformed ktrace_rows= line"),
                              ("ktrace_rows=C6\nktrace_rows=C7\n", "more than one ktrace_rows=")):
            with self.subTest(extra=extra):
                rc, dumps = self.run_cli(dump_section("hello", HELLO), extra)
                self.assertEqual(rc, 3, dumps)
                self.assertIn("problem: ktrace: manifest: %s" % needle, dumps)

    def test_without_the_new_options_nothing_new_is_written(self):
        rc, dumps = self.run_cli(dump_section("hello", HELLO) + good_log(), self.MAN, with_dirs=False)
        self.assertEqual(rc, 0, dumps)
        self.assertFalse(os.path.exists(self.kev_dir))
        self.assertFalse(os.path.exists(self.kreport))


if __name__ == "__main__":
    unittest.main()

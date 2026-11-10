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


if __name__ == "__main__":
    unittest.main()

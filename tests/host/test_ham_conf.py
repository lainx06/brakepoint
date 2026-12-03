"""T-07b M2 (R328 item 4, R346; docs/evidence/T-07b/stop-3-design.md section (b)): the reader of the lab's HAM
configuration file, target/include/ham_conf.h, driven on the host by tests/host/ham_conf_host.c. The committed file,
target/image/ham.conf, is accepted with its values; then each key missing, repeated or unknown, a value over its
field (refused, the message naming the key, never cut), a relative path, each one-value key's other values, a carriage
return, a NUL, a byte that is not printable ASCII, a line over 120 bytes, and a key that only starts like one. The
header keeps to standard includes. Each failure message starts with the test's tag."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HEADER = os.path.join(INCLUDE, "ham_conf.h")
HOST_C = os.path.join(REPO, "tests", "host", "ham_conf_host.c")
CONF = os.path.join(REPO, "target", "image", "ham.conf")
TMP = None
EXE = None
KEYS = ("ham_log", "ham_verbosity", "ham_launcher", "entity_prefix", "condition", "restart_line", "rearm",
        "launch_records")
WANT = ("CONF ham_log=/data/crashlab/out/ham.log ham_verbosity=4 ham_launcher=/data/crashlab/bin/ham_launch "
        "entity_prefix=f8 restart_line=/data/crashlab/bin/reference launch_records=/data/crashlab/out")


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "ham_conf_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, HOST_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def parse(data):
    _n[0] += 1
    path = os.path.join(TMP.name, "c%d.conf" % _n[0])
    with open(path, "wb") as f:
        f.write(data)
    return subprocess.run([EXE, path], capture_output=True, timeout=30)


def committed():
    with open(CONF, "rb") as f:
        return f.read()


def sub(data, key, line):
    """data with key's line replaced by line (bytes, its newline included; b"" removes it)."""
    out = re.sub(rb"(?m)^%s=.*\n" % re.escape(key.encode()), lambda m: line, data, count=1)
    assert out != data or line == re.search(rb"(?m)^%s=.*\n" % re.escape(key.encode()), data).group(0), key
    return out


class TestCommittedFile(unittest.TestCase):
    def test_accepted(self):
        r = parse(committed())
        self.assertEqual((r.returncode, r.stdout.decode().strip()), (0, WANT), "HC-committed %r" % r.stdout)

    def test_every_key_once(self):
        lines = [l for l in committed().decode("ascii").splitlines() if l and not l.startswith("#")]
        self.assertEqual(sorted(l.split("=", 1)[0] for l in lines), sorted(KEYS), "HC-committed-keys")


class TestRefused(unittest.TestCase):
    def refused(self, tag, data, needle):
        r = parse(data)
        out = r.stdout.decode(errors="replace")
        self.assertEqual(r.returncode, 2, "HC-refuse %s: exit %d %s" % (tag, r.returncode, out))
        self.assertTrue(out.startswith("REFUSED "), "HC-refuse %s: %s" % (tag, out))
        self.assertIn(needle, out, "HC-reason %s: %s" % (tag, out))

    def test_each_key_missing_repeated(self):
        base = committed()
        for k in KEYS:
            line = re.search(rb"(?m)^%s=.*\n" % k.encode(), base).group(0)
            with self.subTest(key=k, case="missing"):
                self.refused("missing-" + k, sub(base, k, b""), "key '%s' is missing" % k)
            with self.subTest(key=k, case="twice"):
                self.refused("twice-" + k, base + line, "key '%s' given twice" % k)

    def test_unknown_keys(self):
        base = committed()
        for tag, line, word in (("unknown", b"rearm_count=1\n", "unknown key 'rearm_count'"),
                                ("prefix-of-a-key", b"ham=1\n", "unknown key 'ham'"),
                                ("longer-key", b"ham_log2=/x/y\n", "unknown key 'ham_log2'"),
                                ("upper", b"HAM_LOG=/x/y\n", "unknown key 'HAM_LOG'"),
                                ("space", b"ham_log =/x/y\n", "unknown key 'ham_log '"),
                                ("no-equals", b"ham_log\n", "is not key=value")):
            with self.subTest(case=tag):
                self.refused(tag, base + line, word)

    def test_values(self):
        base = committed()
        long_path = "/" + "a" * 63   # 64 bytes: one over the field
        fits = "/" + "a" * 62        # 63 bytes: the longest accepted
        cases = [  # (tag, key, value, accepted)
            ("log-relative", "ham_log", "out/ham.log", False),
            ("log-root-only", "ham_log", "/", False),
            ("log-space", "ham_log", "/data/crash lab", False),
            ("log-64", "ham_log", long_path, False),
            ("log-63", "ham_log", fits, True),
            ("launcher-relative", "ham_launcher", "bin/ham_launch", False),
            ("launcher-64", "ham_launcher", long_path, False),
            ("restart-args", "restart_line", "/data/crashlab/bin/reference --x", False),
            ("restart-64", "restart_line", long_path, False),
            ("records-relative", "launch_records", "out", False),
            ("records-64", "launch_records", long_path, False),
            ("records-63", "launch_records", fits, True),
            ("verbosity-0", "ham_verbosity", "0", True),
            ("verbosity-9", "ham_verbosity", "9", True),
            ("verbosity-10", "ham_verbosity", "10", False),
            ("verbosity-x", "ham_verbosity", "x", False),
            ("verbosity-empty", "ham_verbosity", "", False),
            ("prefix-8", "entity_prefix", "abcd1234", True),
            ("prefix-9", "entity_prefix", "abcd12345", False),
            ("prefix-empty", "entity_prefix", "", False),
            ("prefix-dash", "entity_prefix", "f-8", False),
            ("condition-other", "condition", "deaths", False),
            ("condition-upper", "condition", "DEATH", False),
            ("condition-empty", "condition", "", False),
            ("rearm-yes", "rearm", "yes", False),
            ("rearm-NO", "rearm", "NO", False),
            ("rearm-empty", "rearm", "", False),
        ]
        for tag, key, value, ok in cases:
            with self.subTest(case=tag):
                data = sub(base, key, ("%s=%s\n" % (key, value)).encode())
                if ok:
                    r = parse(data)
                    self.assertEqual(r.returncode, 0, "HC-accept %s: %s" % (tag, r.stdout))
                    self.assertIn(" %s=%s" % (key, value), r.stdout.decode(), "HC-accept-value %s" % tag)
                else:
                    self.refused(tag, data, "%s's value is not of its form (refused, not cut)" % key)

    def test_bytes(self):
        base = committed()
        for tag, data, word in (
                ("cr", base.replace(b"rearm=no\n", b"rearm=no\r\n"), "holds a carriage return"),
                ("nul", base + b"#\x00\n", "the file holds a NUL byte"),
                ("nul-in-value", base.replace(b"rearm=no", b"rearm=n\x00o"), "the file holds a NUL byte"),
                ("tab", base.replace(b"rearm=no", b"rearm=\tno"), "not printable ASCII"),
                ("high-byte", base + b"# \xc3\xa9\n", "not printable ASCII"),
                ("del", base + b"#\x7f\n", "not printable ASCII"),
                ("line-121", base + b"#" + b"x" * 120 + b"\n", "is longer than 120 bytes")):
            with self.subTest(case=tag):
                self.refused(tag, data, word)
        r = parse(base + b"#" + b"x" * 119 + b"\n")
        self.assertEqual(r.returncode, 0, "HC-line-120 %s" % r.stdout)
        r = parse(base.rstrip(b"\n"))
        self.assertEqual((r.returncode, r.stdout.decode().strip()), (0, WANT), "HC-no-final-newline %s" % r.stdout)


class TestHeader(unittest.TestCase):
    def test_standard_includes_only(self):
        with open(HEADER, encoding="utf-8") as f:
            inc = set(re.findall(r'(?m)^#include [<"]([^>"]+)[>"]', f.read()))
        self.assertEqual(inc, {"stddef.h", "stdio.h", "string.h"}, "HC-header %s" % sorted(inc))

    def test_conf_path(self):
        with open(HEADER, encoding="utf-8") as f:
            self.assertIn('#define LAB_HAM_CONF "/data/crashlab/ham.conf"', f.read(), "HC-path")


if __name__ == "__main__":
    unittest.main()

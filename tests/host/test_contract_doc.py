"""A4 support: docs/device-contract.md agrees with target/include/sim_motor.h (layout, constants, enum values)."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HEADER = os.path.join(REPO, "target", "include", "sim_motor.h")
DOC = os.path.join(REPO, "docs", "device-contract.md")
LAYOUT_C = os.path.join(REPO, "tests", "host", "contract_layout.c")


def layout():
    """Compile and run contract_layout.c with the host gcc; return {name: (offset, size)} and sizes."""
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "layout")
        subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", os.path.dirname(HEADER), "-o", exe,
                        LAYOUT_C], check=True, capture_output=True, timeout=60)
        out = subprocess.run([exe], check=True, capture_output=True, text=True, timeout=30).stdout
    fields, sizes = {}, {}
    for line in out.splitlines():
        parts = line.split()
        if parts[0] == "sizeof":
            sizes[parts[1]] = int(parts[2])
        else:
            fields[parts[0]] = (int(parts[1]), int(parts[2]))
    return fields, sizes


def header():
    return open(HEADER, encoding="utf-8").read()


def define(name):
    m = re.search(r"#define %s\s+(\S+)" % name, header())
    return m.group(1).rstrip("uUlL")


def enum_values(prefix):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"\b%s(\w+)\s*=\s*(\d+)" % prefix, header())}


def doc():
    return open(DOC, encoding="utf-8").read()


def table_rows(section_title):
    """Rows (lists of cells) of the first Markdown table after the given '## ' heading."""
    text = doc()
    start = text.index(section_title)
    rows, in_table = [], False
    for line in text[start:].splitlines()[1:]:
        if line.startswith("|"):
            in_table = True
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not set(cells[0]) <= set("-"):
                rows.append(cells)
        elif in_table:
            break
    return rows[1:]   # drop the header row


class TestLayoutMatchesDoc(unittest.TestCase):
    def setUp(self):
        self.fields, self.sizes = layout()

    def test_struct_sizes_in_doc(self):
        self.assertEqual(self.sizes, {"cmd": 12, "status": 72, "event": 24, "events": 1552})
        d = doc()
        self.assertIn("exactly **12 bytes**", d)
        self.assertIn("Reply: **72 bytes**", d)
        self.assertIn("**1552 bytes** = 16-byte header + 64 events of **24 bytes**", d)

    def test_command_table_offsets_and_sizes(self):
        rows = table_rows("## The command")
        self.assertEqual(len(rows), 4)
        for off, size, _type, field, _rule in rows:
            name = "cmd." + field.strip("`")
            self.assertEqual(self.fields[name], (int(off), int(size)), name)

    def test_status_table_offsets(self):
        rows = table_rows("## Status devctl")
        self.assertEqual(len(rows), 12)
        for off, _type, field in rows:
            name = "status." + field.split()[0].strip("`")
            self.assertEqual(self.fields[name][0], int(off), name)

    def test_events_header_table_offsets(self):
        rows = table_rows("## Events devctl (R4)")
        names = ["total", "count", "reserved", "ev"]
        self.assertEqual([int(r[0]) for r in rows], [self.fields["events." + n][0] for n in names])


class TestConstantsMatchDoc(unittest.TestCase):
    def test_constants(self):
        d = doc()
        self.assertEqual(define("SIM_MOTOR_PATH"), '"/dev/sim/motor"')
        self.assertEqual(define("SIM_MOTOR_MAGIC"), "0x4D53")
        self.assertIn("must be `0x4D53`", d)
        self.assertEqual(define("SIM_MOTOR_VERSION"), "1")
        self.assertEqual(define("SIM_MOTOR_VMAX_MM_S"), "2000")
        self.assertIn("-2000 .. 2000 inclusive", d)
        self.assertEqual(define("SIM_MOTOR_LEASE_NS"), "100000000ULL".rstrip("uUlL"))
        self.assertEqual(define("SIM_MOTOR_EXPIRY_CHECK_NS"), "5000000ULL".rstrip("uUlL"))
        self.assertIn("**5 ms**", d)
        self.assertIn("**[100, 120] ms**", d)
        self.assertEqual(define("SIM_MOTOR_EVENT_RING"), "64")

    def test_state_values(self):
        states = enum_values("SIM_MOTOR_")
        rows = table_rows("## States")
        self.assertEqual({r[0].strip("`"): int(r[1]) for r in rows},
                         {k: states[k] for k in ("IDLE", "OK", "EXPIRED", "DISCONNECTED")})

    def test_reason_values_and_errnos(self):
        reasons = enum_values("SIM_MOTOR_REASON_")
        rows = table_rows("## Validation order and error codes")
        got = {}
        for _n, _cond, err, reason in rows:
            num, name = reason.split()
            got[name.strip("`")] = (int(num), err.strip("`"))
        self.assertEqual({k: v[0] for k, v in got.items()}, {k: reasons[k] for k in got})
        self.assertEqual({k: v[1] for k, v in got.items()},
                         {"EXPIRED": "ETIMEDOUT", "SIZE": "EMSGSIZE", "MAGIC": "EPROTO", "VERSION": "EPROTO",
                          "VELOCITY": "EINVAL", "SEQ": "EINVAL"})
        self.assertEqual([r[0] for r in rows], ["1", "2", "3", "4", "5", "6"])

    def test_event_type_values(self):
        types = enum_values("SIM_MOTOR_EV_")
        self.assertEqual(types, {"WRITER_OPEN": 1, "ACCEPT": 2, "REJECT": 3, "EXPIRED": 4, "DISCONNECTED": 5})
        self.assertIn("(1 WRITER_OPEN, 2 ACCEPT, 3 REJECT, 4 EXPIRED,\n5 DISCONNECTED)", doc())

    def test_doc_names_every_contract_ruling(self):
        d = doc()
        for r in ("R3", "R4", "R5", "R6", "R10", "R15"):
            self.assertIn(r, d)

    def test_doc_links_are_qnx_8_docs_only(self):
        for url in re.findall(r"\((https?://[^)]+)\)", doc()):
            self.assertTrue(url.startswith("https://www.qnx.com/developers/docs/8.0/"), url)


if __name__ == "__main__":
    unittest.main()

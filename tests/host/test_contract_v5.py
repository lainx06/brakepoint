"""T-11 step 1, A3 on the host (spec D6.4 (a), D6.5 (a), D6.8 (d); R365 item 2, R366; docs/evidence/T-11/plan.md,
Q-P1 and Q-P2): contract version 5's new layouts in target/include/sim_motor.h and target/include/sim_scan.h agree
with docs/device-contract.md's sections "new in v5". tests/host/contract_layout5.c prints each new struct's offsets,
sizes and constants; each table of the document is compared with it, the 7-row validation table with
enum sim_motor_reason, and the constants with the document. The version-3 status and event keep the version-2 fields
at their offsets (compared with tests/host/contract_layout.c's output). Version 4's checks
(tests/host/test_contract_doc.py) are unchanged. Each failure message starts with its tag."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
MOTOR_H = os.path.join(INCLUDE, "sim_motor.h")
SCAN_H = os.path.join(INCLUDE, "sim_scan.h")
CORE_H = os.path.join(INCLUDE, "sim_core.h")
DOC = os.path.join(REPO, "docs", "device-contract.md")
LAYOUT5_C = os.path.join(REPO, "tests", "host", "contract_layout5.c")
LAYOUT4_C = os.path.join(REPO, "tests", "host", "contract_layout.c")
TYPE_SIZE = {"uint16_t": 2, "int32_t": 4, "uint32_t": 4, "int64_t": 8, "uint64_t": 8}
V2_STATUS = ("struct_version", "commanded_velocity_mm_s", "last_accepted_seq", "state", "writer_connected",
             "last_reject_reason", "accepted", "rejected", "expired", "disconnected", "last_accept_ns",
             "last_state_change_ns", "tick", "last_accept_tick", "last_state_change_tick", "last_write_prio", "mode")
V2_EVENT = ("t_ns", "tick", "type", "seq", "velocity_mm_s", "reason")
LAYOUT = {}


def run_layout(src):
    """Compile and run one layout program with the host gcc, from the repository root with relative paths (so an
    error names no absolute path); ({name: (offset, size)}, {sizeof/const: value}) or (None, the compiler's text)."""
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "layout")
        c = subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", os.path.relpath(INCLUDE, REPO),
                            "-o", exe, os.path.relpath(src, REPO)], cwd=REPO, capture_output=True, text=True, timeout=60)
        if c.returncode != 0:
            return None, (c.stdout + c.stderr)[-400:]
        out = subprocess.run([exe], check=True, capture_output=True, text=True, timeout=30).stdout
    fields, other = {}, {}
    for line in out.splitlines():
        p = line.split()
        if p[0] in ("sizeof", "const"):
            other["%s %s" % (p[0], p[1])] = int(p[2])
        else:
            fields[p[0]] = (int(p[1]), int(p[2]))
    return fields, other


def setUpModule():
    LAYOUT["v5"] = run_layout(LAYOUT5_C)
    LAYOUT["v4"] = run_layout(LAYOUT4_C)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def section(heading):
    """The text under the one '## ' line that starts with `heading`, up to the next '## ' line; None when there is no
    such line, "TWICE" when there are two."""
    lines = read(DOC).split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith(heading)]
    if len(starts) != 1:
        return None if not starts else "TWICE"
    out = []
    for l in lines[starts[0]:]:
        if out and l.startswith("## "):
            break
        out.append(l)
    return "\n".join(out)


def tables(text):
    """Every Markdown table of `text`, each a list of rows (lists of cells) without its header and separator rows."""
    out, cur = [], None
    for line in text.split("\n"):
        if line.startswith("|"):
            if cur is None:
                cur = []
                out.append(cur)
            cur.append([c.strip() for c in line.strip().strip("|").split("|")])
        else:
            cur = None
    return [[r for r in t[1:] if not set(r[0]) <= set("-")] for t in out]


def flat(text):
    """`text` with every run of white space made one space (a wrapped clause reads as one line)."""
    return " ".join(text.split())


def tick(cell):
    """The first `...` of a cell."""
    m = re.search(r"`([^`]+)`", cell)
    return m.group(1) if m else cell


def enum_values(prefix, path=MOTOR_H):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"\b%s(\w+)\s*=\s*(\d+)" % prefix, read(path))}


class V5Base(unittest.TestCase):
    longMessage = False

    def setUp(self):
        fields, other = LAYOUT["v5"]
        self.assertIsNotNone(fields, "L1: tests/host/contract_layout5.c does not compile: %s" % (other,))
        self.f, self.o = fields, other
        self.f4, self.o4 = LAYOUT["v4"]
        self.assertIsNotNone(self.f4, "L1: tests/host/contract_layout.c does not compile: %s" % (self.o4,))

    def sec(self, tag, heading):
        s = section(heading)
        self.assertIsInstance(s, str, "%s: docs/device-contract.md has no single heading %r" % (tag, heading))
        self.assertNotEqual(s, "TWICE", "%s: docs/device-contract.md has %r twice" % (tag, heading))
        self.assertIn("new in v5", s.split("\n")[0], "%s: %r's heading is not labelled new in v5" % (tag, heading))
        return s

    def layout_rows(self, tag, rows, prefix, with_size):
        got = {}
        for r in rows:
            off, typ = int(r[0]), tick(r[2] if with_size else r[1])
            name = tick(r[3] if with_size else r[2])
            size = int(r[1]) if with_size else TYPE_SIZE.get(typ)
            self.assertNotIn(name, got, "%s: field %s twice in the table" % (tag, name))
            got[name] = (off, size)
            if with_size and typ in TYPE_SIZE:
                self.assertEqual(size, TYPE_SIZE[typ], "%s: %s's size %d is not its type %s's" % (tag, name, size, typ))
        want = {k.split(".", 1)[1]: v for k, v in self.f.items() if k.startswith(prefix + ".")}
        return got, want


class TestCmd2(V5Base):
    def test_cmd2_table_matches_header(self):
        s = self.sec("C1", "## Motor command version 2")
        t = tables(s)
        self.assertGreaterEqual(len(t), 2, "C1: the section has not two tables (layout, validation)")
        got, want = self.layout_rows("C1", t[0], "cmd2", True)
        self.assertEqual(got, want, "C1: the command version 2 table %r differs from the header's %r" % (got, want))
        self.assertEqual(self.o["sizeof cmd2"], 16, "C1: struct sim_motor_cmd2 is %d bytes" % self.o["sizeof cmd2"])
        self.assertIn("**16 bytes**", flat(s), "C1: the section does not say 16 bytes")
        self.assertEqual({k: v for k, v in want.items() if k != "yaw_rate_mrad_s"},
                         {k.split(".", 1)[1]: v for k, v in self.f4.items() if k.startswith("cmd.")},
                         "C1: version 2's first four fields are not version 1's")

    def test_validation_table_matches_enum(self):
        s = self.sec("C2", "## Motor command version 2")
        rows = tables(s)[1]
        reasons = enum_values("SIM_MOTOR_REASON_")
        self.assertEqual([r[0] for r in rows], ["1", "2", "3", "4", "5", "6", "7"], "C2: the rows are not 1 .. 7")
        got = []
        for r in rows:
            num, name = r[3].split()
            got.append((name.strip("`"), int(num), r[2].strip("`")))
        self.assertEqual([g[0] for g in got], ["EXPIRED", "SIZE", "MAGIC", "VERSION", "VELOCITY", "YAW", "SEQ"],
                         "C2: the order is not D6.4 (a)'s (YAW right after VELOCITY): %r" % (got,))
        self.assertEqual({g[0]: g[1] for g in got}, {g[0]: reasons.get(g[0]) for g in got},
                         "C2: a reason's number differs from enum sim_motor_reason: %r %r" % (got, reasons))
        self.assertEqual({g[0]: g[2] for g in got},
                         {"EXPIRED": "ETIMEDOUT", "SIZE": "EMSGSIZE", "MAGIC": "EPROTO", "VERSION": "EPROTO",
                          "VELOCITY": "EINVAL", "YAW": "EINVAL", "SEQ": "EINVAL"}, "C2: an errno differs: %r" % (got,))
        self.assertEqual(reasons.get("YAW"), 7, "C2: SIM_MOTOR_REASON_YAW is not 7 in enum sim_motor_reason")
        self.assertEqual(self.o["const SIM_MOTOR_REASON_YAW"], 7, "C2: SIM_MOTOR_REASON_YAW compiles to another value")


class TestStatus3(V5Base):
    def test_status3_table_matches_header(self):
        s = self.sec("S1", "## Status version 3")
        got, want = self.layout_rows("S1", tables(s)[0], "status3", False)
        new = {k: v for k, v in want.items() if k not in V2_STATUS}
        self.assertEqual(got, new, "S1: the status version 3 table %r differs from the header's %r" % (got, new))
        self.assertEqual(self.o["sizeof status3"], 152, "S1: struct sim_motor_status3 is %d bytes" %
                         self.o["sizeof status3"])
        self.assertIn("**152 bytes**", flat(s), "S1: the section does not say 152 bytes")
        self.assertIn("`struct_version` 3", flat(s), "S1: the section does not give struct_version 3")
        self.assertIn("__DIOF(_DCMD_MISC, 0x03, struct sim_motor_status3)", flat(s), "S1: the section has no 0x03 DCMD")

    def test_status3_keeps_the_v2_fields(self):
        v2 = {k.split(".", 1)[1]: v for k, v in self.f4.items() if k.startswith("status.")}
        v3 = {k.split(".", 1)[1]: v for k, v in self.f.items() if k.startswith("status3.")}
        self.assertEqual(sorted(v2), sorted(V2_STATUS), "S2: version 2's status fields are not the 17 listed")
        self.assertEqual({k: v3.get(k) for k in V2_STATUS}, v2, "S2: a version-2 field moved in version 3")
        first = min(v for k, v in v3.items() if k not in V2_STATUS)
        self.assertEqual(first[0], self.o4["sizeof status"], "S2: version 3's own fields do not start at 104")
        self.assertIn("Bytes 0-103 are the version-2 status's fields at their offsets",
                      flat(self.sec("S2", "## Status version 3")), "S2: the section does not say bytes 0-103")


class TestEvents3(V5Base):
    def test_event3_and_events3_layout(self):
        s = self.sec("E1", "## Events version 3")
        ev4 = {k.split(".", 1)[1]: v for k, v in self.f4.items() if k.startswith("event.")}
        ev5 = {k.split(".", 1)[1]: v for k, v in self.f.items() if k.startswith("event3.")}
        self.assertEqual({k: ev5.get(k) for k in V2_EVENT}, ev4, "E1: a version-2 event field moved in version 3")
        self.assertEqual((ev5.get("yaw_rate_mrad_s"), ev5.get("reserved")), ((32, 4), (36, 4)),
                         "E1: yaw_rate_mrad_s and reserved are not at 32 and 36: %r" % (ev5,))
        self.assertEqual(sorted(ev5), sorted(V2_EVENT + ("yaw_rate_mrad_s", "reserved")), "E1: event3's fields")
        self.assertEqual((self.o["sizeof event3"], self.o["sizeof events3"]), (40, 16 + 64 * 40),
                         "E1: event3 or events3 has another size")
        hdr4 = {k.split(".", 1)[1]: v[0] for k, v in self.f4.items() if k.startswith("events.")}
        hdr5 = {k.split(".", 1)[1]: v[0] for k, v in self.f.items() if k.startswith("events3.")}
        self.assertEqual(hdr5, hdr4, "E1: the events reply's header moved: %r %r" % (hdr5, hdr4))
        for want in ("**2576 bytes**", "**40 bytes**", "`int32_t yaw_rate_mrad_s` at 32", "`uint32_t reserved` at 36",
                     "`struct_version` 3", "__DIOF(_DCMD_MISC, 0x04, struct sim_motor_events3)"):
            self.assertIn(want, flat(s), "E1: the section does not say %r" % want)


class TestScan(V5Base):
    def test_scan_table_matches_header(self):
        s = self.sec("N1", "## Scan: `/dev/sim/scan`")
        got, want = self.layout_rows("N1", tables(s)[0], "scan", True)
        self.assertEqual(got, want, "N1: the scan table %r differs from the header's %r" % (got, want))
        self.assertEqual(self.o["sizeof scan"], 160, "N1: struct sim_scan_reading is %d bytes" % self.o["sizeof scan"])
        self.assertIn("**160 bytes**", flat(s), "N1: the section does not say 160 bytes")

    def test_scan_constants_in_doc(self):
        s = self.sec("N2", "## Scan: `/dev/sim/scan`")
        o = self.o
        want = {"const SIM_SCAN_MAGIC": 0x5353, "const SIM_SCAN_VERSION": 1, "const SIM_SCAN_BEAMS": 33,
                "const SIM_SCAN_BEARING0": -16 * (1 << 25), "const SIM_SCAN_STEP": 1 << 25}
        self.assertEqual({k: o.get(k) for k in want}, want, "N2: a scan constant compiles to another value")
        for text in ("`0x5353` (`SIM_SCAN_MAGIC`)", "`1` (`SIM_SCAN_VERSION`)", "33 (`SIM_SCAN_BEAMS`)",
                     "-536870912", "33554432", "`uint32_t[33]`"):
            self.assertIn(text, flat(s), "N2: the section does not say %r" % text)
        self.assertRegex(read(SCAN_H), r'#define SIM_SCAN_PATH "/dev/sim/scan"', "N2: sim_scan.h has no SIM_SCAN_PATH")
        magics = {m.group(1) for m in re.finditer(r"#define SIM_\w+_MAGIC (0x[0-9A-Fa-f]+)u",
                                                  "".join(read(os.path.join(INCLUDE, n)) for n in
                                                          ("sim_motor.h", "sim_lidar.h", "sim_ctl.h", "sim_scan.h")))}
        self.assertEqual(len(magics), 4, "N2: the four magics are not distinct: %r" % (magics,))

    def test_scan_header_form(self):
        h = read(SCAN_H)
        self.assertIn('#error "the sim_scan contract is little-endian"', h, "N3: sim_scan.h has no byte-order check")
        self.assertNotIn("__QNXNTO__", h, "N3: sim_scan.h uses the deprecated __QNXNTO__")
        self.assertIn("_Static_assert(sizeof(struct sim_scan_reading) == 160", h, "N3: no size _Static_assert")
        self.assertIn("#ifndef SIM_SCAN_H\n#define SIM_SCAN_H\n", h, "N3: sim_scan.h has no include guard")


class TestConstants(V5Base):
    def test_motor_constants_and_dcmds(self):
        h = read(MOTOR_H)
        o = self.o
        self.assertEqual((o.get("const SIM_MOTOR_VERSION2"), o.get("const SIM_MOTOR_STRUCT_VERSION3"),
                          o.get("const SIM_MOTOR_WMAX")), (2, 3, 2000), "K1: VERSION2, STRUCT_VERSION3, WMAX")
        for d in ("#define DCMD_SIM_MOTOR_STATUS3 __DIOF(_DCMD_MISC, 0x03, struct sim_motor_status3)",
                  "#define DCMD_SIM_MOTOR_EVENTS3 __DIOF(_DCMD_MISC, 0x04, struct sim_motor_events3)",
                  "#define DCMD_SIM_MOTOR_STATUS __DIOF(_DCMD_MISC, 0x01, struct sim_motor_status)",
                  "#define DCMD_SIM_MOTOR_EVENTS __DIOF(_DCMD_MISC, 0x02, struct sim_motor_events)"):
            self.assertIn(d, h, "K1: sim_motor.h lacks %r" % d)
        qnx = h[h.index("#if defined(__QNX__)"):]
        self.assertIn("DCMD_SIM_MOTOR_STATUS3", qnx, "K1: the new DCMDs are not under #if defined(__QNX__)")
        d = flat(read(DOC))
        for text in ("must be `2` (`SIM_MOTOR_VERSION2`)", "`SIM_MOTOR_WMAX`, 2000 mrad/s",
                     "`SIM_MOTOR_REASON_YAW` (7) and `SIM_MOTOR_WMAX` (2000) are in `target/include/sim_motor.h`"):
            self.assertIn(text, d, "K1: docs/device-contract.md does not say %r" % text)

    def test_constants_moved_from_the_core(self):
        core = read(CORE_H)
        motor = read(MOTOR_H)
        self.assertNotRegex(core, r"#define SIM_MOTOR_WMAX\b", "K2: sim_core.h still defines SIM_MOTOR_WMAX")
        self.assertNotRegex(core, r"#define SIM_MOTOR_REASON_YAW\b", "K2: sim_core.h still defines the YAW reason")
        self.assertRegex(motor, r"#define SIM_MOTOR_WMAX 2000 ", "K2: sim_motor.h does not define SIM_MOTOR_WMAX")
        enum = motor[motor.index("enum sim_motor_reason {"):]
        enum = enum[:enum.index("};")]
        self.assertRegex(enum, r"SIM_MOTOR_REASON_YAW = 7\b", "K2: YAW is not in enum sim_motor_reason")
        self.assertIn("_Static_assert(SIM_MOTOR_WMAX == SIM_SCENARIO_WMAX_MRAD_S", core,
                      "K2: sim_core.h lost T-17's SCENARIO assert")
        for a in ("_Static_assert(SIM_BEAMS == SIM_SCAN_BEAMS", "_Static_assert(SIM_BEAM_STEP == SIM_SCAN_STEP"):
            self.assertIn(a, core, "K2: sim_core.h does not tie its beams to the scan's: %r" % a)


if __name__ == "__main__":
    unittest.main()

"""A4 support: docs/device-contract.md agrees with target/include/sim_motor.h, sim_lidar.h, sim_log.h and sim_ctl.h
(layout, constants, enum values). Contract version 2 (T-02): the version 1 values this file checked at T-01 changed
with the card (the lease counts ticks, the status reply is 104 bytes, events are 32 bytes, the lidar is new).
Contract version 3 (T-03a) adds /dev/sim/log and /dev/sim/ctl and changes nothing in version 2's devices.
Contract version 4 (T-03b) adds the motor's F4 security-policy rule and changes nothing else."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HEADER = os.path.join(INCLUDE, "sim_motor.h")
LIDAR_HEADER = os.path.join(INCLUDE, "sim_lidar.h")
LOG_HEADER = os.path.join(INCLUDE, "sim_log.h")
CTL_HEADER = os.path.join(INCLUDE, "sim_ctl.h")
DOC = os.path.join(REPO, "docs", "device-contract.md")
LAYOUT_C = os.path.join(REPO, "tests", "host", "contract_layout.c")


def layout():
    """Compile and run contract_layout.c with the host gcc; return {name: (offset, size)} and sizes."""
    with tempfile.TemporaryDirectory() as d:
        exe = os.path.join(d, "layout")
        subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", exe, LAYOUT_C],
                       check=True, capture_output=True, timeout=60)
        out = subprocess.run([exe], check=True, capture_output=True, text=True, timeout=30).stdout
    fields, sizes = {}, {}
    for line in out.splitlines():
        parts = line.split()
        if parts[0] == "const":
            sizes["const " + parts[1]] = int(parts[2])
        elif parts[0] == "sizeof":
            sizes[parts[1]] = int(parts[2])
        else:
            fields[parts[0]] = (int(parts[1]), int(parts[2]))
    return fields, sizes


def header(path=HEADER):
    return open(path, encoding="utf-8").read()


def define(name, path=HEADER):
    m = re.search(r"#define %s\s+(\S+)" % name, header(path))
    return m.group(1).rstrip("uUlL")


def enum_values(prefix, path=HEADER):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"\b%s(\w+)\s*=\s*(\d+)" % prefix, header(path))}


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
        self.assertEqual({k: v for k, v in self.sizes.items() if not k.startswith("const ")},
                         {"cmd": 12, "status": 104, "event": 32, "events": 2064, "lidar": 24, "arm": 24})
        d = doc()
        self.assertIn("exactly **12 bytes**", d)
        self.assertIn("Reply: **104 bytes**", d)
        self.assertIn("**2064 bytes** = 16-byte header + 64 events of **32 bytes**", d)
        self.assertIn("`struct sim_lidar_reading`, **24 bytes**", d)
        self.assertIn("`struct sim_ctl_arm`, **24 bytes**", d)

    def test_arm_table_offsets_and_sizes(self):
        rows = table_rows("## Control: `/dev/sim/ctl`")
        self.assertEqual(len(rows), 6)
        for off, size, _type, field, _rule in rows:
            name = "arm." + field.strip("`")
            self.assertEqual(self.fields[name], (int(off), int(size)), name)

    def test_log_constants_in_header_and_doc(self):
        self.assertEqual(self.sizes["const log_max_bytes"], 256)
        self.assertEqual(self.sizes["const log_pending_max"], 32)
        self.assertEqual(self.sizes["const log_latency_max"], 100)
        d = doc()
        self.assertIn("**`write()` of 1 .. 256 bytes** (`SIM_LOG_MAX_BYTES`)", d)
        self.assertIn("**At most 32 writes wait for their reply at once** (`SIM_LOG_PENDING_MAX`)", d)
        self.assertIn("100, `SIM_LOG_LATENCY_MAX`", d)

    def test_command_table_offsets_and_sizes(self):
        rows = table_rows("## The command")
        self.assertEqual(len(rows), 4)
        for off, size, _type, field, _rule in rows:
            name = "cmd." + field.strip("`")
            self.assertEqual(self.fields[name], (int(off), int(size)), name)

    def test_status_table_offsets(self):
        rows = table_rows("## Status devctl")
        self.assertEqual(len(rows), 17)
        for off, _type, field in rows:
            name = "status." + field.split()[0].strip("`")
            self.assertEqual(self.fields[name][0], int(off), name)

    def test_status_v1_prefix_unchanged(self):
        """The first 72 bytes keep their version 1 offsets (the doc says so; checked here)."""
        v1 = {"struct_version": 0, "commanded_velocity_mm_s": 4, "last_accepted_seq": 8, "state": 12,
              "writer_connected": 16, "last_reject_reason": 20, "accepted": 24, "rejected": 32, "expired": 40,
              "disconnected": 48, "last_accept_ns": 56, "last_state_change_ns": 64}
        self.assertEqual({k: self.fields["status." + k][0] for k in v1}, v1)
        self.assertIn("The first 72 bytes keep their version 1 offsets", doc())

    def test_events_header_table_offsets(self):
        rows = table_rows("## Events devctl (R4)")
        names = ["total", "count", "struct_version", "ev"]
        self.assertEqual([int(r[0]) for r in rows], [self.fields["events." + n][0] for n in names])

    def test_event_fields_in_doc_order(self):
        names = ["t_ns", "tick", "type", "seq", "velocity_mm_s", "reason"]
        offs = [self.fields["event." + n][0] for n in names]
        self.assertEqual(offs, [0, 8, 16, 20, 24, 28])
        self.assertIn("Each event: `uint64_t t_ns` (`CLOCK_MONOTONIC`), `uint64_t tick`, `uint32_t type`", doc())

    def test_lidar_table_offsets_and_sizes(self):
        rows = table_rows("## Lidar: `/dev/sim/lidar`")
        self.assertEqual(len(rows), 6)
        for off, size, _type, field, _rule in rows:
            name = "lidar." + field.strip("`")
            self.assertEqual(self.fields[name], (int(off), int(size)), name)


class TestConstantsMatchDoc(unittest.TestCase):
    def test_motor_constants(self):
        d = doc()
        self.assertEqual(define("SIM_MOTOR_PATH"), '"/dev/sim/motor"')
        self.assertEqual(define("SIM_MOTOR_MAGIC"), "0x4D53")
        self.assertIn("must be `0x4D53`", d)
        self.assertEqual(define("SIM_MOTOR_VERSION"), "1")
        self.assertIn("must be `1` (`SIM_MOTOR_VERSION`)", d)
        self.assertEqual(define("SIM_MOTOR_STRUCT_VERSION"), "2")
        self.assertIn("`struct_version` (2)", d)
        self.assertEqual(define("SIM_MOTOR_VMAX_MM_S"), "2000")
        self.assertIn("-2000 .. 2000 inclusive", d)
        self.assertEqual(define("SIM_TICK_NS"), "10000000")
        self.assertIn("nominally 10 ms (`SIM_TICK_NS`)", d)
        self.assertEqual(define("SIM_MOTOR_LEASE_TICKS"), "10")
        self.assertIn("`k - last_accept_tick >= 10` (`SIM_MOTOR_LEASE_TICKS`)", d)
        self.assertEqual(define("SIM_MOTOR_EVENT_RING"), "64")

    def test_v1_timing_constants_are_gone(self):
        """Contract version 2 has no wall-clock lease and no 5 ms expiry timer (R31a)."""
        h = header()
        self.assertNotIn("SIM_MOTOR_LEASE_NS", h)
        self.assertNotIn("SIM_MOTOR_EXPIRY_CHECK_NS", h)
        self.assertIn("R10 (the 5 ms expiry check) no longer applies", doc())

    def test_lidar_constants(self):
        d = doc()
        self.assertEqual(define("SIM_LIDAR_PATH", LIDAR_HEADER), '"/dev/sim/lidar"')
        self.assertEqual(define("SIM_LIDAR_MAGIC", LIDAR_HEADER), "0x4C53")
        self.assertIn("`0x4C53` (`SIM_LIDAR_MAGIC`)", d)
        self.assertEqual(define("SIM_LIDAR_VERSION", LIDAR_HEADER), "1")
        self.assertIn("`1` (`SIM_LIDAR_VERSION`)", d)
        self.assertEqual(define("SIM_LIDAR_MAX_MM", LIDAR_HEADER), "10000")
        self.assertIn("0 .. 10000 (`SIM_LIDAR_MAX_MM`)", d)

    def test_lidar_errors_in_doc(self):
        d = doc()
        self.assertIn("an open with write access (`O_WRONLY` or `O_RDWR`) → `EPERM`", d)
        self.assertIn("`write()` on a read-only fd →\n  `EBADF`", d)
        self.assertIn("`read()` with fewer than 24 bytes → `EMSGSIZE`", d)

    def test_log_and_ctl_paths_and_magic(self):
        d = doc()
        self.assertEqual(define("SIM_LOG_PATH", LOG_HEADER), '"/dev/sim/log"')
        self.assertEqual(define("SIM_CTL_PATH", CTL_HEADER), '"/dev/sim/ctl"')
        self.assertEqual(define("SIM_CTL_MAGIC", CTL_HEADER), "0x4353")
        self.assertIn("`0x4353` (`SIM_CTL_MAGIC`)", d)
        self.assertEqual(define("SIM_CTL_VERSION", CTL_HEADER), "1")
        self.assertIn("`1` (`SIM_CTL_VERSION`)", d)
        self.assertIn("## Log: `/dev/sim/log`", d)
        # T-11 (spec D6.1 (a), R366 item 1; plan Q-P1): line 41's version sentence is one of the two version-4 lines
        # that change, labelled "new in v5"; version 4's own sentence is kept in its text by hash (1dd684d)
        self.assertIn("This document is contract version 5 (new in v5: \"Contract version 5\", below).", d)
        v4 = subprocess.run(["git", "-C", REPO, "--no-replace-objects", "show", "1dd684d:docs/device-contract.md"],
                            check=True, capture_output=True, text=True, timeout=60).stdout
        self.assertIn("\n  `version` `1`. This document is contract version 4.\n", v4)

    def test_log_outcome_values(self):
        outcomes = enum_values("SIM_LOG_", LOG_HEADER)
        rows = table_rows("## Log: `/dev/sim/log`")
        self.assertEqual({r[1].strip("`").upper(): int(r[0]) for r in rows},
                         {k: outcomes[k] for k in ("REPLIED", "LOST", "UNBLOCKED", "CLOSED", "END")})
        self.assertEqual(outcomes["PENDING"], 0)

    def test_fault_values(self):
        faults = enum_values("SIM_FAULT_", CTL_HEADER)
        # T-07b M1 (R328 item 3, R346 Q-D8): the arm gains F8's value 8, so the expected set gains "F8": 8; the
        # Control table's row (2 or 3) is the version-4 text and stays, F8 is documented in "Faults new in v5" (M3)
        self.assertEqual(faults, {"F2": 2, "F3": 3, "F8": 8})
        self.assertIn("2 (F2, SIGKILL) or 3 (F3, SIGSTOP) (`enum sim_fault`)", doc())

    def test_log_and_ctl_errors_in_doc(self):
        d = doc()
        # R51: a 0-byte write message gets EINVAL; libc's write(fd, buf, 0) may never send one (both stated).
        for s in ("an open with read access (`O_RDONLY` or `O_RDWR`) → `EPERM`", "a write message of 0 bytes → `EINVAL`",
                  "**A 0-byte `write()`** (ruling R51)", "`EINVAL` from simd (libc sent the message)",
                  "0 with no message reaching simd (libc did not send it)", "either way no LOG line is recorded",
                  "a write of more than 256 bytes → `EMSGSIZE`", "more than 32 waiting\n  writes → `EAGAIN`",
                  "a second arm → `EBUSY`", "a write that is not exactly 24 bytes → `EMSGSIZE`",
                  "The first open with write access wins for the life of simd"):
            self.assertIn(s, d)

    def test_new_headers_use_no_deprecated_qnx_macro(self):
        """Scope 8 (R50, Manifests page): __QNXNTO__ is deprecated; new contract headers don't use it."""
        for path in (LOG_HEADER, CTL_HEADER):
            self.assertNotIn("__QNXNTO__", header(path), path)

    def test_state_values(self):
        states = enum_values("SIM_MOTOR_")
        rows = table_rows("## States")
        self.assertEqual({r[0].strip("`"): int(r[1]) for r in rows},
                         {k: states[k] for k in ("IDLE", "OK", "EXPIRED", "DISCONNECTED")})

    def test_mode_values(self):
        modes = enum_values("SIM_MODE_")
        self.assertEqual(modes, {"LIVE": 0, "REPLAY": 1})
        self.assertIn("`mode` (0 live, 1 replay)", doc())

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
        self.assertIn("(1 WRITER_OPEN, 2 ACCEPT, 3 REJECT,\n4 EXPIRED, 5 DISCONNECTED)", doc())

    def test_f5_and_l3_rules_in_doc(self):
        d = doc()
        self.assertIn("**0 when the command is rejected before its payload is read**", d)
        self.assertIn("`last_accept_ns` and `last_accept_tick` to 0 and the state to IDLE", d)

    def test_doc_names_every_contract_ruling(self):
        d = doc()
        for r in ("R3", "R4", "R5", "R6", "R15", "R31a", "R31c", "R32", "R47", "R48", "R50"):
            self.assertIn(r, d)

    def test_doc_links_are_qnx_8_docs_only(self):
        urls = re.findall(r"\((https?://[^)]+)\)", doc())
        self.assertTrue(urls)
        for url in urls:
            self.assertTrue(url.startswith("https://www.qnx.com/developers/docs/8.0/"), url)


if __name__ == "__main__":
    unittest.main()

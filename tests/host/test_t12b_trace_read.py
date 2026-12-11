"""T-12b plan step 12, the lab-side reader (plan section 5, Q-P4; R394 item 3 = Q-L1 (a); R385 item 17; R384 item
5): target/include/sim_trace_read.h, lab_test's and sim_test's reader, through its host harness
tests/host/trace_read_host.c.
It reads the T-07 form in 1D (docs/trace-format.md, "The T-07 form", "Faults new in v5 in the T-07 form", "F8, HAM and
the runner", "REJECT and the allowance records"): LAUNCH plant=1d (contract 4 or 5), a CYCLE line right after each
TRACE line, SUMMARY with and without reject_total, REJECT (kept, live runs only), FAULT F6, F7 and F8 (F8 into the
accept log), a SCENARIO line of any length; and it refuses by name a 2D section (<label>_trace_form_2d_not_read) and
an allowance section (<label>_trace_form_allowance_not_read), since no lab_test or sim_test row uses those fixtures.

Host-made sections: tests/host/sim_section_t12b_host.c (a live run through the core in target/include/sim_core.h,
printed as simd prints it) and tests/host/sim_host.c's replay-new (a replay). Real sections: every simd section of the
committed excerpts of T-07's, T-07b's, T-11's and T-11b's target runs (EXCERPTS below). A planted refusal is checked
at its line: the reader names the first line it cannot take (<label>_trace_malformed_line_<n>), or the section's
counts (<label>_trace_incomplete_or_inconsistent). The committed forms stay as tests/host/test_fixtures.py and
tests/host/test_lab_judge.py test them.
"""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOSTDIR = os.path.join(REPO, "tests", "host")
FIX = os.path.join(REPO, "target", "tests", "fixtures")
T07 = os.path.join(REPO, "docs", "evidence", "T-07", "scn")
T07B = os.path.join(REPO, "docs", "evidence", "T-07b", "stop3", "scn")
SCN_V4 = os.path.join(FIX, "f1.scn")                       # contract 4, 1D, F1 at tick 300
SCN_F6A = os.path.join(T07, "f6a-100.scn")                 # F6 variant a at 200 for 100 ticks
SCN_F6B = os.path.join(T07, "f6b-none.scn")                # F6 variant b at 200 to the end
SCN_F7 = os.path.join(T07, "f7-p33t2.scn")                 # F7 at 200, priority 33, 2 threads, 150 ticks
SCN_F8 = os.path.join(T07B, "f8-120.scn")                  # F8 at 120
SCN_2D = os.path.join(REPO, "target", "tests", "fixtures2d", "d-aisle.scn")
SCN_ALLOW = os.path.join(REPO, "target", "tests", "fixtures-t11b", "b-1d.scn")   # an allowance file, 1D
EXCERPTS = tuple(os.path.join(REPO, "docs", "evidence", p) for p in (
    "T-07/readout/records/t07n-20261202T000504Z/serial-excerpt.txt",
    "T-07/readout/records/t07t1-20261202T000711Z/serial-excerpt.txt",
    "T-07/readout/records/t07t2-20261202T001724Z/serial-excerpt.txt",
    "T-07b/e3/run/excerpt.txt",
    "T-07b/e3a/run2/excerpt.txt",
    "T-07b/stop3/run/excerpt-t07bn.txt",
    "T-07b/stop3/run/excerpt-t07bt.txt",
    "T-11/runs/m-ai-patch-1-20261205T213444Z/serial-excerpt.txt",
    "T-11/runs/m-ai-patch-2-20261205T213817Z/serial-excerpt.txt",
    "T-11/runs/m-contract-only-1-20261205T213101Z/serial-excerpt.txt",
    "T-11/runs/m-logblock-20261205T212713Z/serial-excerpt.txt",
    "T-11/runs/m-reference-20261205T212324Z/serial-excerpt.txt",
    "T-11/runs/t11-2d-20261205T193121Z/serial-excerpt.txt",
    "T-11b/runs/t11b-20261207T205333Z/serial-excerpt.txt",
))
PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")   # the line numbers of the committed excerpts
BASE = ("1 open", "2 accept 1 300 0")             # a motor open and one command, as the controller gives them
REJECTS = ("3 reject motor 11 EXPIRED 0 12", "4 reject log 11 SIZE 0 300", "5 reject lidar 11 SHORT 0 4")
TMP = None
EXE = {}
SEEN = {}


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name in ("trace_read_host", "sim_section_t12b_host", "sim_host"):
        EXE[name] = os.path.join(TMP.name, name)
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE[name],
                        os.path.join(HOSTDIR, name + ".c")], check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def write(text, name="t.txt"):
    path = os.path.join(TMP.name, name)
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return path


def make(scn, entries=BASE, label="R"):
    key = (scn, tuple(entries), label)
    if key not in SEEN:
        ent = write("".join(e + "\n" for e in entries), "entries.txt")
        p = subprocess.run([EXE["sim_section_t12b_host"], "section", scn, ent, label], capture_output=True,
                           text=True, timeout=300)
        assert p.returncode == 0 and p.stdout.startswith("=== CRASHLAB BEGIN simd." + label + "\n"), p.stderr[:200]
        SEEN[key] = p.stdout
    return SEEN[key]


def read(text, label="R"):
    p = subprocess.run([EXE["trace_read_host"], "trace", write(text), label], capture_output=True, text=True,
                       timeout=120)
    return p.returncode, p.stdout


def lines_of(text):
    return text.split("\n")[:-1]


def joined(lines):
    return "".join(line + "\n" for line in lines)


def line_no(lines, start, nth=1):
    """The 1-based number of the nth line that starts with start."""
    seen = 0
    for i, line in enumerate(lines, 1):
        if line.startswith(start):
            seen += 1
            if seen == nth:
                return i
    raise AssertionError("no line %r" % start)


def committed_form(text):
    """The same section in the committed form: no LAUNCH and no CYCLE line, SUMMARY without reject_total."""
    keep = [line for line in lines_of(text) if not line.startswith(("LAUNCH ", "CYCLE "))]
    return joined(re.sub(r" reject_total=[0-9]+", "", line) if line.startswith("SUMMARY ") else line
                  for line in keep)


def new_parts_only(out):
    return "".join(line + "\n" for line in lines_of(out) if not line.startswith(("t07 ", "reject ")))


def t07_line(out):
    return next(line for line in lines_of(out) if line.startswith("t07 "))


def fault_lines(out):
    return [line for line in lines_of(out) if line.startswith("fault ")]


def alog(out):
    parts = out.split("--\n")
    return parts[1]


def real_sections():
    """(file, label, section text) of every simd section in EXCERPTS, in file order."""
    found = []
    for path in EXCERPTS:
        with open(path, encoding="latin-1") as f:
            lines = [line[m.end():].rstrip("\r") for line in f.read().split("\n") for m in [PREFIX.match(line)] if m]
        sec = None
        for line in lines:
            m = re.match(r"^=== CRASHLAB BEGIN simd\.(\S+)$", line)
            if m:
                sec, label = [line], m.group(1)
            elif sec is not None:
                sec.append(line)
                if line.startswith("=== CRASHLAB END simd."):
                    found.append((path, label, joined(sec)))
                    sec = None
    return found


class TestReadsTheT07Form(unittest.TestCase):
    longMessage = False

    def test_v4_section_gives_the_committed_forms_facts(self):
        sec = make(SCN_V4)
        rc, out = read(sec)
        self.assertEqual(rc, 0, "T12B-TR-v4: refused: " + out[:200])
        rc0, out0 = read(committed_form(sec))
        self.assertEqual(rc0, 0, "T12B-TR-v4: its committed-form copy refused: " + out0[:200])
        self.assertEqual(new_parts_only(out), out0, "T12B-TR-v4: not the committed form's facts")
        self.assertEqual(t07_line(out), "t07 contract=4 replay=0 cycles=701 max_late2=0 max_over2=0 rejects=0 "
                         "reject_total=0", "T12B-TR-v4: " + t07_line(out))

    def test_cycle_lateness_is_read(self):
        lines = lines_of(make(SCN_V4))
        at = line_no(lines, "CYCLE 7 ")
        lines[at - 1] = re.sub(r"deadline_ns=([0-9]+)", lambda m: "deadline_ns=%d" % (int(m.group(1)) - 2500000),
                               re.sub(r"done_ns=([0-9]+)", lambda m: "done_ns=%d" % (int(m.group(1)) + 4000000),
                                      lines[at - 1]))
        rc, out = read(joined(lines))
        self.assertEqual(rc, 0, "T12B-TR-late: refused: " + out[:200])
        self.assertIn(" max_late2=2500000 max_over2=6500000 ", t07_line(out), "T12B-TR-late: " + t07_line(out))

    def test_f6_lines(self):
        for scn, want in ((SCN_F6A, ["fault 200 F6 100 -1 onset a", "fault 300 F6 100 -1 end a"]),
                          (SCN_F6B, ["fault 200 F6 -1 -1 onset b"])):
            with self.subTest(scn=os.path.basename(scn)):
                rc, out = read(make(scn))
                self.assertEqual(rc, 0, "T12B-TR-f6: refused: " + out[:200])
                self.assertEqual(fault_lines(out), want, "T12B-TR-f6: %r" % fault_lines(out))
                self.assertTrue(t07_line(out).startswith("t07 contract=5 "), "T12B-TR-f6: " + t07_line(out))

    def test_f7_line(self):
        rc, out = read(make(SCN_F7))
        self.assertEqual(rc, 0, "T12B-TR-f7: refused: " + out[:200])
        self.assertEqual(fault_lines(out), ["fault 200 F7 33 -1 threads=2 ticks=150"],
                         "T12B-TR-f7: %r" % fault_lines(out))

    def test_f8_line_is_accept_log_input(self):
        rc, out = read(make(SCN_F8, BASE + ("120 fault F8 11 1",)))
        self.assertEqual(rc, 0, "T12B-TR-f8: refused: " + out[:200])
        self.assertEqual(fault_lines(out), ["fault 120 F8 11 1"], "T12B-TR-f8: %r" % fault_lines(out))
        self.assertIn("FAULT 120 F8 signal=SIGKILL pgid=11 sent=1\n", alog(out), "T12B-TR-f8: not in the accept log")

    def test_replay_section(self):
        rc, out = read(make(SCN_F8, BASE + ("120 fault F8 11 1",)))
        self.assertEqual(rc, 0, "T12B-TR-replay: the live section refused: " + out[:200])
        log = write(alog(out), "alog.txt")
        p = subprocess.run([EXE["sim_host"], "replay-new", SCN_F8, log, "P"], capture_output=True, text=True,
                           timeout=300)
        self.assertEqual(p.returncode, 0, "T12B-TR-replay: replay-new: " + p.stderr[:200])
        self.assertEqual(lines_of(p.stdout)[2][:7], "REPLAY ", "T12B-TR-replay: no REPLAY line")
        rc, rout = read(p.stdout, "P")
        self.assertEqual(rc, 0, "T12B-TR-replay: refused: " + rout[:200])
        self.assertIn(" replay=1 ", t07_line(rout), "T12B-TR-replay: " + t07_line(rout))
        self.assertEqual(alog(rout), alog(out), "T12B-TR-replay: the accept logs differ")

    def test_reject_lines(self):
        rc, out = read(make(SCN_V4, BASE + REJECTS))
        self.assertEqual(rc, 0, "T12B-TR-reject: refused: " + out[:200])
        self.assertEqual([line for line in lines_of(out) if line.startswith("reject ")],
                         ["reject 3 11 motor EXPIRED 0 12", "reject 4 11 log SIZE 0 300",
                          "reject 5 11 lidar SHORT 0 4"],
                         "T12B-TR-reject: " + out[-200:])
        self.assertIn(" rejects=3 reject_total=3", t07_line(out), "T12B-TR-reject: " + t07_line(out))

    def test_reject_buffer_keeps_4096(self):
        sec = make(SCN_V4, BASE + ("3 reject motor 11 EXPIRED 0 12",) * 4100)
        self.assertEqual(sec.count("\nREJECT "), 4096, "T12B-TR-buffer: the driver's buffer")
        rc, out = read(sec)
        self.assertEqual(rc, 0, "T12B-TR-buffer: refused: " + out[:200])
        self.assertIn(" rejects=4096 reject_total=4100", t07_line(out), "T12B-TR-buffer: " + t07_line(out))
        lines = lines_of(sec)
        at = line_no(lines, "REJECT ")
        rc, out = read(joined(lines[:at] + [lines[at - 1]] + lines[at:]))
        self.assertEqual((rc, out), (2, "ERR R_trace_malformed_line_%d\n" % (at + 4096)),
                         "T12B-TR-buffer: a 4097th line: " + out[:200])

    def test_summary_without_reject_total(self):
        rc, out = read(make(SCN_V4).replace(" reject_total=0 ", " "))
        self.assertEqual(rc, 0, "T12B-TR-summary: refused: " + out[:200])
        self.assertIn(" rejects=0 reject_total=-1", t07_line(out), "T12B-TR-summary: " + t07_line(out))
        rc, out = read(make(SCN_V4, BASE + REJECTS).replace(" reject_total=3 ", " "))
        self.assertEqual((rc, out), (2, "ERR R_trace_incomplete_or_inconsistent rc=0 complete=1 lost=0 rows=701\n"),
                         "T12B-TR-summary: REJECT lines with no reject_total: " + out[:200])

    def test_long_scenario_line(self):
        lines = lines_of(make(SCN_V4))
        lines[1] = lines[1] + "".join(" pad%d=%s" % (i, "x" * 40) for i in range(120)) + " last=1"
        self.assertGreater(len(lines[1]), 5000, "T12B-TR-scenario: the planted line")
        rc, out = read(joined(lines))
        self.assertEqual(rc, 0, "T12B-TR-scenario: refused: " + out[:200])


class TestRefusesByName(unittest.TestCase):
    longMessage = False

    def test_2d_section(self):
        rc, out = read(make(SCN_2D))
        self.assertEqual((rc, out), (2, "ERR R_trace_form_2d_not_read\n"), "T12B-TR-2d: " + out[:200])

    def test_allowance_section(self):
        sec = make(SCN_ALLOW)
        rc, out = read(sec)
        self.assertEqual((rc, out), (2, "ERR R_trace_form_allowance_not_read\n"), "T12B-TR-allow: " + out[:200])
        lines = lines_of(sec)
        at = line_no(lines, "FAULT 0 F5 delay_max=")
        rc, out = read(joined(lines[:at - 1] + ["FAULT 0 F5 delay_max=0"] + lines[at:]))
        self.assertEqual((rc, out), (2, "ERR R_trace_form_allowance_not_read\n"),
                         "T12B-TR-allow: by its SCENARIO line: " + out[:200])
        lines[1] = re.sub(r" lidar_age_min=[0-9]+", "", lines[1])
        rc, out = read(joined(lines))
        self.assertEqual((rc, out), (2, "ERR R_trace_form_allowance_not_read\n"),
                         "T12B-TR-allow: by its F5 line: " + out[:200])
        lines[at - 1] = "FAULT 0 F5 delay_max=0"
        rc, out = read(joined(lines))
        self.assertEqual((rc, out), (2, "ERR R_trace_malformed_line_%d\n" % at),
                         "T12B-TR-allow: a malformed F5 line: " + out[:200])


class TestRealSections(unittest.TestCase):
    longMessage = False

    def test_every_committed_new_form_section(self):
        counts, faults = {}, []
        for path, label, sec in real_sections():
            launch = next((line for line in lines_of(sec) if line.startswith("LAUNCH ")), "")
            allow = "\nFAULT 0 F5 delay_max=" in sec
            kind = ("2d" if "plant=2d" in launch else "1d") + ("-allow" if allow else "")
            rc, out = read(sec, label)
            want = {"1d": "OK", "1d-allow": "ERR %s_trace_form_allowance_not_read\n" % label,
                    "2d": "ERR %s_trace_form_2d_not_read\n" % label,
                    "2d-allow": "ERR %s_trace_form_allowance_not_read\n" % label}[kind]
            got = "OK" if rc == 0 else out
            self.assertEqual(got, want, "T12B-TR-real: %s %s: %s" % (os.path.relpath(path, REPO), label, out[:200]))
            counts[kind] = counts.get(kind, 0) + 1
            if rc == 0:
                faults += [line.split(" ")[2] + (" " + line.split(" ")[5] if " F6 " in line else "")
                           for line in fault_lines(out) if line.split(" ")[2] in ("F6", "F7", "F8")]
                if not re.search(r"\n(REJECT |FAULT [0-9]+ F[678] )", sec):
                    rc0, out0 = read(committed_form(sec), label)
                    self.assertEqual((rc0, new_parts_only(out)), (0, out0),
                                     "T12B-TR-real: %s %s: not the committed form's facts" % (path, label))
        self.assertEqual(counts, {"1d": 61, "1d-allow": 2, "2d": 9, "2d-allow": 2}, "T12B-TR-real: %r" % counts)
        self.assertEqual(sorted(faults), ["F6 end"] * 3 + ["F6 onset"] * 5 + ["F7"] * 10 + ["F8"] * 4,
                         "T12B-TR-real: %r" % sorted(faults))


class TestRefusesTheBrokenForm(unittest.TestCase):
    longMessage = False

    def refused_at(self, tag, lines, at, label="R"):
        rc, out = read(joined(lines), label)
        self.assertEqual((rc, out), (2, "ERR %s_trace_malformed_line_%d\n" % (label, at)), tag + ": " + out[:200])

    def inconsistent(self, tag, lines, rows):
        rc, out = read(joined(lines))
        self.assertEqual((rc, out), (2, "ERR R_trace_incomplete_or_inconsistent rc=0 complete=1 lost=0 rows=%d\n"
                                     % rows), tag + ": " + out[:200])

    def test_cycle(self):
        lines = lines_of(make(SCN_V4))
        at = line_no(lines, "CYCLE 5 ")
        self.refused_at("T12B-TR-cycle-missing", lines[:at - 1] + lines[at:], at)
        for old, new, tag in (("wall_ns=", "wall_ns=1", "T12B-TR-cycle-wall"), ("CYCLE 5 ", "CYCLE 6 ",
                                                                                  "T12B-TR-cycle-tick")):
            planted = list(lines)
            planted[at - 1] = planted[at - 1].replace(old, new, 1)
            self.refused_at(tag, planted, at)
        planted = list(lines)
        zero = line_no(lines, "CYCLE 0 ")
        planted[zero - 1] = planted[zero - 1].replace("deadline_ns=1", "deadline_ns=", 1)
        self.refused_at("T12B-TR-cycle-tick0", planted, zero)

    def test_launch(self):
        lines = lines_of(make(SCN_V4))
        self.assertEqual(lines[2][:7], "LAUNCH ", "T12B-TR-launch: the made section")
        self.assertNotIn(" contract_version=", lines[1], "T12B-TR-launch: f1's SCENARIO line")
        late = [line.replace(" stall=0 ", " stall=1 ") for line in lines[:2] + ["STALL 0 31.000"] + lines[2:]]
        self.refused_at("T12B-TR-launch-late", late, 4)   # a line a committed section may have before TRACE 0
        self.refused_at("T12B-TR-launch-twice", lines[:3] + [lines[2]] + lines[3:], 4)
        for old, new, tag in ((" contract=4 ", " contract=6 ", "T12B-TR-launch-contract"),
                              (" plant=1d", " plant=3d", "T12B-TR-launch-plant"),
                              ("prefix=/dev/sim", "prefix=dev/sim", "T12B-TR-launch-prefix")):
            planted = list(lines)
            planted[2] = planted[2].replace(old, new, 1)
            self.refused_at(tag, planted, 3)
        lines = lines_of(make(SCN_F6A))
        for old, new, tag in ((" contract=5 ", " contract=4 ", "T12B-TR-launch-scenario"),):
            planted = list(lines)
            planted[2] = planted[2].replace(old, new, 1)
            self.refused_at(tag, planted, 3)
        self.refused_at("T12B-TR-replay-late", lines[:3] + ["REPLAY sha256=%s file=a.log entries=0" % ("0" * 64)] +
                        lines[3:], 4)

    def test_committed_form_takes_no_new_line(self):
        lines = lines_of(committed_form(make(SCN_V4, BASE + REJECTS)).replace(" lost=0 ", " reject_total=3 lost=0 "))
        self.refused_at("T12B-TR-old-reject", lines, line_no(lines, "REJECT "))
        lines = [line for line in lines if not line.startswith("REJECT ")]
        self.refused_at("T12B-TR-old-summary", lines, line_no(lines, "SUMMARY "))
        lines = lines_of(committed_form(make(SCN_F6A)))
        self.refused_at("T12B-TR-old-f6", lines, line_no(lines, "FAULT 200 F6 "))
        lines = lines_of(committed_form(make(SCN_F7)))
        self.refused_at("T12B-TR-old-f7", lines, line_no(lines, "FAULT 200 F7 "))

    def test_reject(self):
        lines = lines_of(make(SCN_V4, BASE + REJECTS))
        at = line_no(lines, "REJECT 3 ")
        for old, new, tag in (("device=motor", "device=scan", "T12B-TR-reject-scan"),
                              ("seq=0", "seq=1", "T12B-TR-reject-seq"),
                              ("bytes=12", "bytes=4294967296", "T12B-TR-reject-bytes"),
                              ("reason=EXPIRED", "reason=STALE", "T12B-TR-reject-reason"),
                              ("REJECT 3 ", "REJECT 2 ", "T12B-TR-reject-tick")):
            planted = list(lines)
            planted[at - 1] = planted[at - 1].replace(old, new, 1)
            self.refused_at(tag, planted, at)
        planted = list(lines)
        planted[at - 1] = "REJECT 3 pid=11 device=motor reason=VELOCITY seq=4294967295 bytes=4294967295"
        rc, out = read(joined(planted))
        self.assertEqual(rc, 0, "T12B-TR-reject-u32: refused: " + out[:200])
        self.inconsistent("T12B-TR-reject-total", [line.replace(" reject_total=3 ", " reject_total=4 ")
                                                   for line in lines], 701)
        planted = [line.replace(" reject_total=3 ", " reject_total=-1 ") for line in lines if not
                   line.startswith("REJECT ")]
        self.refused_at("T12B-TR-summary-negative", planted, line_no(planted, "SUMMARY "))

    def test_reject_in_a_replay(self):
        rc, out = read(make(SCN_F8, BASE + ("120 fault F8 11 1",)))
        self.assertEqual(rc, 0, "T12B-TR-reject-replay: the live section refused: " + out[:200])
        p = subprocess.run([EXE["sim_host"], "replay-new", SCN_F8, write(alog(out), "alog.txt"), "R"],
                           capture_output=True, text=True, timeout=300)
        lines = lines_of(p.stdout)
        at = line_no(lines, "CYCLE 3 ") + 1
        lines = lines[:at - 1] + ["REJECT 3 pid=11 device=motor reason=EXPIRED seq=0 bytes=12"] + lines[at - 1:]
        self.refused_at("T12B-TR-reject-replay", [line.replace(" reject_total=0 ", " reject_total=1 ")
                                                  for line in lines], at)

    def test_f6(self):
        lines = lines_of(make(SCN_F6A))
        at = line_no(lines, "FAULT 200 F6 ")
        planted = list(lines)
        planted[at - 1] = planted[at - 1].replace("variant=a", "variant=b")
        self.refused_at("T12B-TR-f6-variant", planted, at)
        planted = [line.replace("f6_ticks=100", "f6_ticks=99").replace("ticks=100", "ticks=99") for line in lines]
        self.refused_at("T12B-TR-f6-end-tick", planted, line_no(lines, "FAULT 300 F6 "))
        end = line_no(lines, "FAULT 300 F6 ")
        self.inconsistent("T12B-TR-f6-no-end", [line.replace(" fault=2 ", " fault=1 ")
                                                for line in lines[:end - 1] + lines[end:]], 601)
        three = [line.replace(" fault=2 ", " fault=3 ") for line in lines]
        self.refused_at("T12B-TR-f6-twice", three[:at] + [lines[at - 1]] + three[at:], at + 1)
        self.refused_at("T12B-TR-f6-end-twice", three[:end] + [lines[end - 1]] + three[end:], end + 1)

    def test_f7(self):
        lines = lines_of(make(SCN_F7))
        at = line_no(lines, "FAULT 200 F7 ")
        planted = list(lines)
        planted[at - 1] = planted[at - 1].replace("priority=33", "priority=34")
        self.refused_at("T12B-TR-f7-priority", planted, at)
        self.inconsistent("T12B-TR-f7-missing", [line.replace(" fault=1 ", " fault=0 ")
                                                 for line in lines[:at - 1] + lines[at:]], 601)
        two = [line.replace(" fault=1 ", " fault=2 ") for line in lines]
        self.refused_at("T12B-TR-f7-twice", two[:at] + [lines[at - 1]] + two[at:], at + 1)

    def test_f8(self):
        lines = lines_of(make(SCN_F8, BASE + ("120 fault F8 11 1",)))
        at = line_no(lines, "FAULT 120 F8 ")
        f2 = "FAULT 120 F2 signal=SIGKILL pgid=11 sent=1"
        self.refused_at("T12B-TR-f8-with-f2", lines[:at] + [f2] + lines[at:], at + 1)
        self.refused_at("T12B-TR-f8-tick", [lines[0], lines[1].replace("f8_at_tick=120", "f8_at_tick=121")] +
                        lines[2:], at)
        self.refused_at("T12B-TR-f8-contract4", [lines[0], lines[1].replace(" contract_version=5", ""),
                                                 lines[2].replace("contract=5", "contract=4")] + lines[3:], at)
        two = [line.replace(" fault=1 ", " fault=2 ") for line in lines]
        self.refused_at("T12B-TR-f8-twice", two[:at] + [lines[at - 1]] + two[at:], at + 1)
        planted = list(lines)
        planted[at - 1] = planted[at - 1].replace("pgid=11", "pgid=1")
        self.refused_at("T12B-TR-f8-pgid", planted, at)

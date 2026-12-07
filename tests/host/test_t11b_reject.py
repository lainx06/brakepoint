"""T-11b A5 (R373 item 3, R374 items 2 and 5; docs/evidence/T-11b/plan.md section 6, "A5"; docs/trace-format.md,
"REJECT and the allowance records"): the REJECT records of simd's core, through tests/host/t11b_host.c's live mode,
which drives the core as simd's handlers and their T-11b wrappers do (each refusal through the core's own rule calls,
then the wrapper's note). The expectations are the document's, written here line by line.
A5-motor4: a contract-4 run's write path: SIZE (a 10-byte and a 16-byte write), MAGIC, VERSION, VELOCITY, SEQ and
EXPIRED, each with its seq (the command's; 0 for SIZE and EXPIRED) and the write's size (version 1 has no yaw rate, so
its path has no YAW). A5-motor5: a contract-5 run's write path (12 and 16 bytes): all seven reasons, YAW from a 1D
file's limit 0. A5-log: SIZE (257 bytes) and EMPTY (0 bytes); the 256-byte write accepted. A5-reads: lidar and scan
SHORT with the size asked for, full-size reads not refused, and YAW above a 2D file's limit. A5-none: EBADF on the
motor and the log, EIO on the motor, EAGAIN on the log and full-size reads give no line and no count. A5-order: one
tick's CLIENT, WRITER, ACCEPT, LOG and DENIED lines with REJECT lines among them in the order they happened. A5-flood:
5000 refusals in one tick, 4096 kept, reject_total=5000, lost=0, complete=1. A5-end: a refusal at tick
ticks_total - 1 kept; one at ticks_total (the run ends after that tick's rules, as sim_rec_new) and one after
the run's end neither kept nor counted. A5-summary: the new form's SUMMARY with reject_total between
max_lateness_ns and lost, with and without a buffer and with contact; a replay in the new form (sim_host replay-new)
has no REJECT line and reject_total=0; the committed form (sim_host replay) has no reject_total. Each failure message
starts with its tag."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOST = os.path.join(REPO, "tests", "host")
TWO_D = os.path.join(REPO, "target", "tests", "fixtures2d", "d-contact.scn")   # 2D, contract 5, 50 ticks
MAGIC = 19795   # SIM_MOTOR_MAGIC, 0x4D53 ("SM" read as a little-endian uint16; docs/device-contract.md)
TMP = None
EXE = {}
V4 = {"name": "a5-v4", "ticks_total": 60, "robot_start_mm": 0, "person_x_mm": 50000, "person_appear_tick": None,
      "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000, "log_latency_ticks": 5}
V5 = dict(V4, name="a5-v5", contract_version=5)


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name in ("t11b_host", "sim_host"):
        EXE[name] = build(name, os.path.join(HOST, name + ".c"))


def build(name, src):
    """The driver's path, or "BUILD FAILED: <name>: <its first error line>"."""
    out = os.path.join(TMP.name, name)
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", out, src],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
        return "BUILD FAILED: %s: %s" % (name, errs[0].replace(REPO + os.sep, ""))
    return out


def tearDownModule():
    TMP.cleanup()


def write(name, text):
    path = os.path.join(TMP.name, name)
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return path


def exe(tag, name):
    if EXE[name].startswith("BUILD FAILED"):
        raise AssertionError("%s-build: %s" % (tag, EXE[name]))
    return EXE[name]


def live(tag, scn, script, cap=4096):
    """t11b_host live: (rc, the section's lines)."""
    r = subprocess.run([exe(tag, "t11b_host"), "live", scn, write(tag + ".script", "".join(l + "\n" for l in script)),
                        str(cap)], capture_output=True, text=True, timeout=120)
    if r.returncode not in (0, 1, 3, 4):
        raise AssertionError("%s: t11b_host live exit %d: %s" % (tag, r.returncode, r.stderr.strip()[:300]))
    return r.returncode, r.stdout.splitlines()


def scn(sc):
    return write(sc["name"] + ".scn", M.scenario_text(sc))


def rejects(lines):
    return [l for l in lines if l.startswith("REJECT ")]


def summary(lines):
    s = [l for l in lines if l.startswith("SUMMARY ")]
    return dict(t.split("=", 1) for t in s[0].split(" ")[1:]) if len(s) == 1 else {}


def cmd(pid, n, seq, v=100, w=0, magic=MAGIC, version=None):
    """A motor write: n bytes; version 1 for 12 bytes, 2 for 16 unless given."""
    return "motor %d %d %d %d %d %d %d" % (pid, n, magic, version if version is not None else (2 if n == 16 else 1),
                                           seq, v, w)


def rej(k, pid, device, reason, seq, nbytes):
    return "REJECT %d pid=%d device=%s reason=%s seq=%d bytes=%d" % (k, pid, device, reason, seq, nbytes)


class TestReject(unittest.TestCase):
    longMessage = False

    def check(self, tag, lines, want, total):
        got = rejects(lines)
        self.assertEqual(got, want, "%s: REJECT lines %r, expected %r" % (tag, got, want))
        s = summary(lines)
        self.assertEqual((s.get("reject_total"), s.get("lost"), s.get("complete")), (str(total), "0", "1"),
                         "%s: SUMMARY %r" % (tag, s))

    def test_motor_v4(self):
        script = ["0 open", "0 " + cmd(11, 10, 1), "0 " + cmd(11, 16, 1, version=1), "0 " + cmd(11, 12, 1, magic=9),
                  "0 " + cmd(11, 12, 1, version=2), "0 " + cmd(11, 12, 1, v=2001), "0 " + cmd(11, 12, 5),
                  "0 " + cmd(11, 12, 5), "0 motoreio 11 12", "15 " + cmd(11, 12, 6)]
        rc, lines = live("A5-motor4", scn(V4), script)
        want = [rej(0, 11, "motor", "SIZE", 0, 10), rej(0, 11, "motor", "SIZE", 0, 16),
                rej(0, 11, "motor", "MAGIC", 1, 12), rej(0, 11, "motor", "VERSION", 1, 12),
                rej(0, 11, "motor", "VELOCITY", 1, 12), rej(0, 11, "motor", "SEQ", 5, 12),
                rej(15, 11, "motor", "EXPIRED", 0, 12)]
        self.check("A5-motor4", lines, want, 7)
        self.assertIn("ACCEPT 0 5 100", lines, "A5-motor4: the one valid command's ACCEPT line is missing")

    def test_motor_v5(self):
        script = ["0 open", "0 " + cmd(21, 14, 1), "0 " + cmd(21, 16, 1, magic=9), "0 " + cmd(21, 16, 1, version=1),
                  "0 " + cmd(21, 12, 1, version=2), "0 " + cmd(21, 16, 1, v=-2001), "0 " + cmd(21, 16, 1, w=5),
                  "0 " + cmd(21, 16, 4), "0 " + cmd(21, 12, 4), "15 " + cmd(21, 16, 5)]
        rc, lines = live("A5-motor5", scn(V5), script)
        want = [rej(0, 21, "motor", "SIZE", 0, 14), rej(0, 21, "motor", "MAGIC", 1, 16),
                rej(0, 21, "motor", "VERSION", 1, 16), rej(0, 21, "motor", "VERSION", 1, 12),
                rej(0, 21, "motor", "VELOCITY", 1, 16), rej(0, 21, "motor", "YAW", 1, 16),
                rej(0, 21, "motor", "SEQ", 4, 12), rej(15, 21, "motor", "EXPIRED", 0, 16)]
        self.check("A5-motor5", lines, want, 8)
        self.assertIn("LAUNCH prefix=/dev/sim contract=5 plant=1d", lines, "A5-motor5: not a contract-5 run")

    def test_log(self):
        script = ["1 log 31 0", "1 log 31 257", "1 log 31 256", "2 log 31 1"]
        rc, lines = live("A5-log", scn(V4), script)
        self.check("A5-log", lines, [rej(1, 31, "log", "EMPTY", 0, 0), rej(1, 31, "log", "SIZE", 0, 257)], 2)
        self.assertEqual([l for l in lines if l.startswith("LOG ")], ["LOG 1 256 replied 6", "LOG 2 1 replied 7"],
                         "A5-log: the accepted writes' LOG lines")

    def test_reads(self):
        script = ["0 lidar 41 1", "0 lidar 41 65536", "0 scan 41 3", "0 scan 41 65536", "0 open",
                  "0 " + cmd(41, 16, 1, w=2001), "0 " + cmd(41, 16, 2, w=2000)]
        rc, lines = live("A5-reads", TWO_D, script)
        want = [rej(0, 41, "lidar", "SHORT", 0, 1), rej(0, 41, "scan", "SHORT", 0, 3),
                rej(0, 41, "motor", "YAW", 1, 16)]
        self.check("A5-reads", lines, want, 3)

    def test_none(self):
        script = ["0 " + cmd(51, 12, 1), "0 logbadf 51 0", "0 logbadf 51 300", "0 open", "0 motoreio 51 12",
                  "1 lidar 51 65536"] + ["2 log 51 1"] * 33
        rc, lines = live("A5-none", scn(V4), script)
        self.check("A5-none", lines, [], 0)
        self.assertEqual(sum(1 for l in lines if l.startswith("LOG ")), 32, "A5-none: 32 writes waiting, the 33rd "
                         "refused EAGAIN")

    def test_order(self):
        script = ["3 client 61", "3 lidar 61 1", "3 open", "3 " + cmd(61, 12, 1, magic=9), "3 " + cmd(61, 12, 1),
                  "3 log 61 0", "3 log 61 5", "3 denied 62", "3 lidar 61 2"]
        rc, lines = live("A5-order", scn(V4), script)
        got = [l for l in lines if re.match(r"(CLIENT|REJECT|WRITER|ACCEPT|LOG|DENIED) 3 ", l)]
        want = ["CLIENT 3 device=lidar access=r pid=61 uid=0 gid=0 type=t11b_t", rej(3, 61, "lidar", "SHORT", 0, 1),
                "WRITER 3 open", rej(3, 61, "motor", "MAGIC", 1, 12), "ACCEPT 3 1 100",
                rej(3, 61, "log", "EMPTY", 0, 0),
                "LOG 3 5 replied 8", "DENIED 3 device=motor pid=62 type=t11b_t result=EPERM writer_held=1",
                rej(3, 61, "lidar", "SHORT", 0, 2)]
        self.assertEqual(got, want, "A5-order: tick 3's lines %r, expected %r" % (got, want))

    def test_flood(self):
        rc, lines = live("A5-flood", scn(V4), ["5 flood 71 5000 1"], cap="simd")
        self.check("A5-flood", lines, [rej(5, 71, "lidar", "SHORT", 0, 1)] * 4096, 5000)

    def test_end(self):
        rc, lines = live("A5-end", scn(V4), ["59 lidar 81 1", "60 lidar 81 3", "end lidar 81 2", "end log 81 0"])
        self.check("A5-end", lines, [rej(59, 81, "lidar", "SHORT", 0, 1)], 1)

    def test_summary(self):
        rc, lines = live("A5-summary", scn(V4), ["0 lidar 91 1"], cap=0)
        self.check("A5-summary no buffer", lines, [], 1)
        s = [l for l in lines if l.startswith("SUMMARY ")]
        want = ("SUMMARY ticks=60 trace=61 accept=0 writer=0 stall=0 log=0 fault=1 contact=none max_lateness_ns=0 "
                "reject_total=1 lost=0 complete=1")
        self.assertEqual(s, [want], "A5-summary: %r, expected %r" % (s, want))
        near = dict(V4, name="a5-contact", person_x_mm=1500, person_appear_tick=0, ticks_total=200)
        script = ["0 open"] + ["%d %s" % (k, cmd(92, 12, k + 1, v=2000)) for k in range(0, 200, 5)]
        rc, lines = live("A5-summary contact", scn(near), script)
        c = [l for l in lines if l.startswith("CONTACT ")]
        s = [l for l in lines if l.startswith("SUMMARY ")]
        self.assertTrue(len(c) == 1 and len(s) == 1 and re.fullmatch(
            r"SUMMARY ticks=\d+ trace=\d+ accept=\d+ writer=1 stall=0 log=0 fault=1 contact=%s max_lateness_ns=0 "
            r"reject_total=0 lost=0 complete=1" % c[0].split(" ")[1], s[0]),
            "A5-summary contact: %r %r" % (c, s))

    def test_replays(self):
        f = scn(V4)
        log = write("a5-empty.log", "")
        for mode, has in (("replay-new", True), ("replay", False)):
            r = subprocess.run([exe("A5-replay", "sim_host"), mode, f, log], capture_output=True, text=True, timeout=60)
            lines = r.stdout.splitlines()
            s = [l for l in lines if l.startswith("SUMMARY ")]
            self.assertTrue(r.returncode == 0 and not rejects(lines) and len(s) == 1
                            and (" max_lateness_ns=0 reject_total=0 lost=0 " in s[0]) == has
                            and ("reject_total" in s[0]) == has,
                            "A5-replay: sim_host %s rc %d, %r" % (mode, r.returncode, s))


if __name__ == "__main__":
    unittest.main()

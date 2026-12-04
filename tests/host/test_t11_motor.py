"""T-11 step 2, A4 on the host (spec D6.4 (a), D6.5 (a), D6.6 (a), D7.4 (a); R366 items 2, 3, 5, 6, 9;
docs/evidence/T-11/plan.md, Q-P3 and Q-P4; docs/device-contract.md, the sections "new in v5").

The core's contract-5 write path, status 3, events 3, the scan's reading, the scan's attach rule, the prefix rule,
the CLIENT line for the scan, LAUNCH's prefix and the scenario's size rules, through tests/host/t11_motor_host.c (the
core only, driven as simd's handlers drive it; no QNX code). A contract-4 run's replies and trace are compared byte for
byte with the core at ebb52d2 (the owner's commit of R366, before T-11's code) through the same driver built with
-DT11_V4_ONLY against both. Each failure message starts with its tag; a driver that does not build fails every test
that needs it, with that test's tag.
"""

import os
import re
import struct
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
DRIVER = os.path.join(REPO, "tests", "host", "t11_motor_host.c")
FIX2D = os.path.join(REPO, "target", "tests", "fixtures2d")
OLD = "ebb52d2"   # the owner's commit of R366: the core before T-11's code
BASE = ("name=t11\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\nlidar_latency_ticks=2\n"
        "accel_mm_s2=1000\nbrake_mm_s2=2000\n")
V4 = BASE
V5_1D = BASE + "contract_version=5\n"
V5_2D = V5_1D + "goal=50000,50000,60000,60000\n"   # the smallest 2D file: a goal far away
MAGIC, BAD = 0x4D53, 0x1234
TMP = None
EXE = {}
BUILD_ERR = {}


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    old_inc = os.path.join(TMP.name, "old_include")
    os.makedirs(old_inc)
    names = subprocess.run(["git", "-C", REPO, "--no-replace-objects", "ls-tree", "--full-tree", "--name-only", OLD,
                            "target/include/"], check=True, capture_output=True, text=True, timeout=60).stdout.split()
    for n in names:
        blob = subprocess.run(["git", "-C", REPO, "--no-replace-objects", "show", "%s:%s" % (OLD, n)], check=True,
                              capture_output=True, timeout=60).stdout
        with open(os.path.join(old_inc, os.path.basename(n)), "wb") as f:
            f.write(blob)
    for name, inc, extra in (("new", INCLUDE, []), ("v4new", INCLUDE, ["-DT11_V4_ONLY"]),
                             ("v4old", old_inc, ["-DT11_V4_ONLY"])):
        out = os.path.join(TMP.name, "t11_" + name)
        r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"] + extra + ["-I", inc, "-o", out,
                           DRIVER], capture_output=True, text=True, timeout=120)
        EXE[name] = out if r.returncode == 0 else None
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
        BUILD_ERR[name] = errs[0].replace(REPO + os.sep, "")


def tearDownModule():
    TMP.cleanup()


def cmd1(seq, v, magic=MAGIC, version=1):
    return struct.pack("<HHIi", magic, version, seq, v).hex()


def cmd2(seq, v, w, magic=MAGIC, version=2):
    return struct.pack("<HHIii", magic, version, seq, v, w).hex()


def writes(out):
    return [l.split(" ", 3)[3] for l in out.splitlines() if l.startswith("E ") and l.split()[2] == "write"]


def lines(out, tag):
    return [l.split() for l in out.splitlines() if l.split()[:1] == [tag]]


def fixture(name):
    with open(os.path.join(FIX2D, name), encoding="ascii") as f:
        scen = f.read()
    return scen, int(re.search(r"^ticks_total=(\d+)$", scen, re.M).group(1))


class T11(unittest.TestCase):
    longMessage = False

    def exe(self, tag, name):
        if EXE[name] is None:
            self.fail("%s: the driver (%s) did not build: %s" % (tag, name, BUILD_ERR[name]))
        return EXE[name]

    def go(self, tag, scenario, entries, exe="new", prefix=None):
        prog = self.exe(tag, exe)
        d = tempfile.mkdtemp(dir=TMP.name)
        sp, ep = os.path.join(d, "s.scn"), os.path.join(d, "e.txt")
        with open(sp, "w", encoding="ascii") as f:
            f.write(scenario)
        with open(ep, "w", encoding="ascii") as f:
            f.write("".join("%s\n" % e for e in entries))
        r = subprocess.run([prog, "run", sp, ep] + ([prefix] if prefix is not None else []), capture_output=True,
                           text=True, timeout=300)
        self.assertEqual(r.returncode, 0, "%s: the driver failed: %s" % (tag, r.stderr.strip()))
        self.assertTrue(r.stdout.endswith("X done\n"), "%s: the driver's output has no last line" % tag)
        return r.stdout

    def mode(self, tag, m, text):
        prog = self.exe(tag, "new")
        d = tempfile.mkdtemp(dir=TMP.name)
        p = os.path.join(d, "in.txt")
        with open(p, "w", encoding="ascii", newline="") as f:
            f.write(text)
        r = subprocess.run([prog, m, p], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, "%s: the driver failed: %s" % (tag, r.stderr.strip()))
        return r.stdout


class TestWriteOrder(T11):
    def cases(self, two_d):
        lim = 2000 if two_d else 0
        return [   # (name, bytes, expected "ERRNO REASON"); each case breaks its rule and every later one
            ("size11", "53" * 11, "EMSGSIZE SIZE"), ("size13", "00" * 13, "EMSGSIZE SIZE"),
            ("size15", "ff" * 15, "EMSGSIZE SIZE"), ("size17", cmd2(0, 9999, 9999, BAD, 9) + "00", "EMSGSIZE SIZE"),
            ("size0", "", "EMSGSIZE SIZE"), ("size24", cmd2(1, 0, 0) + "00" * 8, "EMSGSIZE SIZE"),
            ("magic12", cmd1(0, 9999, BAD, 9), "EPROTO MAGIC"),
            ("magic16", cmd2(0, 9999, 9999, BAD, 9), "EPROTO MAGIC"),
            ("version12-2", cmd1(0, 9999, MAGIC, 2), "EPROTO VERSION"),
            ("version12-0", cmd1(0, 9999, MAGIC, 0), "EPROTO VERSION"),
            ("version16-1", cmd2(0, 9999, 9999, MAGIC, 1), "EPROTO VERSION"),
            ("version16-3", cmd2(0, 9999, 9999, MAGIC, 3), "EPROTO VERSION"),
            ("velocity12", cmd1(0, 2001), "EINVAL VELOCITY"), ("velocity12n", cmd1(0, -2001), "EINVAL VELOCITY"),
            ("velocity16", cmd2(0, 2001, 9999), "EINVAL VELOCITY"),
            ("velocity16n", cmd2(0, -2001, -9999), "EINVAL VELOCITY"),
            ("yaw+", cmd2(0, 2000, lim + 1), "EINVAL YAW"), ("yaw-", cmd2(0, -2000, -lim - 1), "EINVAL YAW"),
            ("seq12", cmd1(0, 2000), "EINVAL SEQ"), ("seq16", cmd2(0, -2000, lim), "EINVAL SEQ"),
        ]

    def check(self, tag, scenario, two_d):
        for name, b, want in self.cases(two_d):
            with self.subTest(case=name):
                out = self.go(tag, scenario, ["1 open", "1 write %s" % b, "1 events"])
                self.assertEqual(writes(out), [want], "%s: %s: %r, expected %r" % (tag, name, writes(out), want))
                ev = lines(out, "v3")[-1]
                self.assertEqual((ev[3], ev[4]), ("3", "0"), "%s: %s: the last event is not a REJECT of seq 0: %r"
                                 % (tag, name, ev))

    def test_w1_1d(self):
        self.check("W1", V5_1D, False)

    def test_w2_2d(self):
        self.check("W2", V5_2D, True)

    def test_w3_expired_first(self):
        for scen in (V5_1D, V5_2D):
            out = self.go("W3", scen, ["1 open", "1 write %s" % cmd2(1, 100, 0), "20 write %s" % ("53" * 11),
                                       "20 events"])
            self.assertEqual(writes(out), ["OK", "ETIMEDOUT EXPIRED"], "W3: %r" % writes(out))
            self.assertEqual(lines(out, "v3")[-1][3:5], ["3", "0"], "W3: not a REJECT of seq 0")

    def test_w4_reject_seq_is_the_commands(self):
        out = self.go("W4", V5_2D, ["1 open", "1 write %s" % cmd2(7, 0, 2001), "1 write %s" % cmd1(8, 2001),
                                    "1 write %s" % cmd2(9, 0, 0, MAGIC, 1), "1 events"])
        self.assertEqual([e[3:5] for e in lines(out, "v3")[-3:]], [["3", "7"], ["3", "8"], ["3", "9"]],
                         "W4: %r" % lines(out, "v3"))

    def test_w5_accepts(self):
        out = self.go("W5", V5_2D, ["1 open", "1 write %s" % cmd2(1, 500, 2000), "1 status",
                                    "2 write %s" % cmd2(2, -500, -2000), "2 status", "3 write %s" % cmd1(3, 700),
                                    "3 status", "4 write %s" % cmd2(4, 0, 0), "4 status", "5 write %s" % cmd2(4, 0, 0)])
        self.assertEqual(writes(out), ["OK"] * 4 + ["EINVAL SEQ"], "W5: %r" % writes(out))
        self.assertEqual([int(s[19]) for s in lines(out, "S3")], [2000, -2000, 0, 0],
                         "W5: cmd_w after the accepts (a version-1 command's yaw rate is 0)")
        self.assertEqual([int(s[3]) for s in lines(out, "S3")], [500, -500, 700, 0], "W5: the commanded velocity")
        out = self.go("W5", V5_1D, ["1 open", "1 write %s" % cmd2(1, 500, 0), "1 write %s" % cmd1(2, 600)])
        self.assertEqual(writes(out), ["OK", "OK"], "W5: a 1D run takes yaw 0 in both versions: %r" % writes(out))

    def test_w6_cmd_w_to_zero(self):
        out = self.go("W6", V5_2D, ["1 open", "1 write %s" % cmd2(1, 500, 1500), "2 status", "20 status",
                                    "21 close", "21 open", "21 write %s" % cmd2(1, 0, 900), "21 status", "22 close",
                                    "22 status", "23 open", "23 status"])
        self.assertEqual([int(s[19]) for s in lines(out, "S3")], [1500, 0, 900, 0, 0],
                         "W6: cmd_w after accept, expiry, accept, close and open: %r"
                         % [s[19] for s in lines(out, "S3")])


class TestStatus3(T11):
    def test_s1_fields(self):
        for name, scen, plant, wmax, yawacc in (("1d", V5_1D, 0, 0, 0), ("2d", V5_2D, 1, 2000, 4000)):
            out = self.go("S1", scen, ["1 open", "1 write %s" % cmd2(1, 1000, 2000 * plant), "5 status"])
            s2, s3 = lines(out, "S2")[0], lines(out, "S3")[0]
            self.assertEqual((len(s2), len(s3)), (19, 30), "S1: %s: the status lines have %d and %d fields"
                             % (name, len(s2), len(s3)))
            self.assertEqual(s3[2], "3", "S1: %s: struct_version is %s" % (name, s3[2]))
            self.assertEqual(s3[3:19], s2[3:19], "S1: %s: the version-2 fields differ: %r %r" % (name, s3, s2))
            self.assertEqual([int(x) for x in (s3[19], s3[22], s3[24], s3[25], s3[26], s3[27], s3[28], s3[29])],
                             [2000 * plant, plant, wmax, 1000, 2000, 2, yawacc, 0],
                             "S1: %s: cmd_w plant wmax accel brake age_max yaw_accel reserved: %r" % (name, s3[19:]))
            if plant:
                t = {int(x[1]): x for x in lines(out, "T")}[5]
                self.assertEqual((s3[20], s3[21], s3[23]), (t[4], t[3], t[2]),
                                 "S1: the 2D fields are not tick 5's record: %r %r" % (s3, t))
                self.assertNotEqual(s3[20], "0", "S1: w did not move under cmd_w = 2000")
                self.assertNotEqual(s3[21], "0", "S1: the heading did not move under cmd_w = 2000")
            else:
                self.assertEqual((s3[20], s3[21], s3[23]), ("0", "0", "0"), "S1: 1D plant fields not 0: %r" % s3)


class TestEvents3(T11):
    def test_e1_yaw_after_each_event_over_a_wrapped_ring(self):
        ents, want_w = ["1 open"], [0]
        for i in range(1, 50):   # an accept and a YAW reject each, then an expiry, a close, an open, a v1 accept
            w = (i * 37) % 2001 - 1000
            ents += ["1 write %s" % cmd2(i, 100, w), "1 write %s" % cmd2(i, 100, 3000)]
            want_w += [w, w]
        ents += ["20 status", "21 close", "21 open", "21 write %s" % cmd1(1, 5), "21 events"]
        want_w += [0, 0, 0, 0]
        out = self.go("E1", V5_2D, ents)
        v2, v3, hdr = lines(out, "v2"), lines(out, "v3"), lines(out, "V3")[0]
        self.assertEqual((hdr[2], hdr[3], hdr[4]), (str(len(want_w)), "64", "3"), "E1: total count version %r" % hdr)
        self.assertEqual([e[1:7] for e in v3], [e[1:7] for e in v2], "E1: the version-2 fields differ")
        self.assertEqual([int(e[7]) for e in v3], want_w[-64:], "E1: the yaw rates after the events")
        self.assertEqual({e[8] for e in v3}, {"0"}, "E1: reserved is not 0")

    def test_e2_fewer_than_64(self):
        out = self.go("E2", V5_2D, ["1 open", "1 write %s" % cmd2(1, 100, -700), "2 write %s" % cmd2(2, 100, 2001),
                                    "3 events"])
        self.assertEqual([(e[3], e[7]) for e in lines(out, "v3")], [("1", "0"), ("2", "-700"), ("3", "-700")],
                         "E2: type and yaw rate per event: %r" % lines(out, "v3"))


class TestContract4(T11):
    def test_c1_sixteen_bytes_is_size(self):
        out = self.go("C1", V4, ["1 open", "1 write %s" % cmd2(1, 100, 0), "1 events"])
        self.assertEqual(writes(out), ["EMSGSIZE SIZE"], "C1: %r" % writes(out))
        self.assertEqual(lines(out, "v2")[-1][3:7], ["3", "0", "0", "1"], "C1: not a SIZE REJECT of seq 0")

    def test_c2_contract4_bytes_equal_the_old_core(self):
        ents = ["1 open", "1 write %s" % cmd1(1, 500), "1 status", "2 write %s" % cmd2(2, 100, 0),
                "2 write %s" % cmd1(2, 2001), "2 write %s" % cmd1(2, 100, BAD), "2 write %s" % cmd1(3, 100, MAGIC, 2),
                "3 write %s" % cmd1(1, 0), "3 events", "3 status", "15 write %s" % cmd1(9, 0), "15 status",
                "16 close", "16 open", "16 write %s" % cmd1(1, -2000), "17 events", "17 status", "17 lidar",
                "18 client lidar", "18 client log"]
        for scen in (V4, V5_1D):
            a = self.go("C2", scen, ents, "v4old")
            b = self.go("C2", scen, ents, "v4new")
            kinds = [l.split()[0] for l in a.splitlines()]
            self.assertEqual([kinds.count(k) for k in ("LAUNCH", "E", "S2", "V2", "v2", "L", "TRACE", "CLIENT")],
                             [1, 13, 4, 2, 19, 1, 601, 2], "C2: the old core's output is not the expected run")
            self.assertEqual(b, a, "C2: the version-4 replies and trace differ from %s's core" % OLD)


class TestScan(T11):
    def scan_run(self, tag, scenario, ticks):
        ents, seq = ["0 open"], 0
        for k in range(ticks + 1):   # the robot driven straight ahead, so the scan moves
            if k % 5 == 1 and k < ticks:
                seq += 1
                ents.append("%d write %s" % (k, cmd2(seq, 800, 0)))
            ents += ["%d scan" % k, "%d lidar" % k]
        out = self.go(tag, scenario, ents)
        n, l = lines(out, "N"), lines(out, "L")
        self.assertEqual((len(n), len(l)), (ticks + 1, ticks + 1), "%s: %d scan lines" % (tag, len(n)))
        return n, l, out

    def test_n1_header_beam16_and_latency(self):
        for name in ("d-aisle.scn", "d-contact.scn", "d-turn.scn"):
            scen, ticks = fixture(name)
            lat = int(re.search(r"^lidar_latency_ticks=(\d+)$", scen, re.M).group(1))
            n, l, _ = self.scan_run("N1", scen, ticks)
            for k in range(ticks + 1):
                nk, lk, r = n[k], l[k], [int(x) for x in n[k][10].split(",")]
                self.assertEqual((nk[2], nk[3], nk[6], nk[7], nk[8], nk[9], len(r)),
                                 ("21331", "1", "33", "0", "-536870912", "33554432", 33),
                                 "N1: %s tick %d: magic version beams reserved bearing0 step %r" % (name, k, nk[:10]))
                self.assertEqual((nk[4], nk[5], r[16]), (lk[4], lk[5], int(lk[6])),
                                 "N1: %s tick %d: valid, measured_tick, beam 16 differ from the lidar" % (name, k))
                if k < lat:
                    self.assertEqual((nk[4], nk[5], set(r)), ("0", "0", {10000}), "N1: %s tick %d" % (name, k))
                else:
                    self.assertEqual((nk[4], nk[5]), ("1", str(k - lat)), "N1: %s tick %d: valid" % (name, k))

    def test_n2_ranges_are_the_reported_scan(self):
        for name in ("d-aisle.scn", "d-turn.scn"):
            scen, ticks = fixture(name)
            n, _, out = self.scan_run("N2", scen, ticks)
            t = {int(x[1]): x[5] for x in lines(out, "T")}
            self.assertEqual(len(t), ticks + 1, "N2: %s: %d T lines" % (name, len(t)))
            self.assertGreater(len({n[k][10] for k in range(ticks + 1)}), 10, "N2: %s: the scan hardly moves" % name)
            for k in range(ticks + 1):
                self.assertEqual(n[k][10], t[k], "N2: %s tick %d: not the tick's reported scan" % (name, k))

    def test_n3_f6_repeats(self):
        scen = V5_2D + "f6_at_tick=100\nf6_variant=a\nf6_ticks=50\n"
        n, _, _ = self.scan_run("N3", scen, 200)
        for k in range(100, 150):
            self.assertEqual(n[k][4:6] + n[k][10:], n[99][4:6] + n[99][10:], "N3: tick %d is not tick 99's" % k)
        self.assertNotEqual(n[150][5], n[99][5], "N3: the scan did not move on after the fault")

    def test_n4_no_records_is_invalid(self):
        out = self.go("N4", V5_1D, ["5 scan"])
        n = lines(out, "N")[0]
        self.assertEqual((n[4], n[5], set(n[10].split(","))), ("0", "0", {"10000"}), "N4: %r" % n)


class TestRules(T11):
    def test_a1_attached_only_in_a_contract5_2d_run(self):
        for scen, want in ((V4, "attached 0\ncontract 4\n"), (V5_1D, "attached 0\ncontract 5\n"),
                           (V5_2D, "attached 1\ncontract 5\n")):
            got = self.mode("A1", "attached", scen)
            self.assertEqual(got, want, "A1: %r for %r" % (got, scen[-40:]))

    def test_p1_prefix_grammar(self):
        ok = ["/dev/sim", "/a", "/a/b/c/d", "/" + "a" * 16, "/x_1/y2", "/" + "/".join(["abcdefghijk"] * 4),
              "/" + "a" * 16 + "/" + "b" * 16 + "/" + "c" * 13]
        bad = ["-", "/", "dev/sim", "/dev/sim/", "//a", "/a//b", "/A", "/1a", "/_a", "/a-b", "/a.b", "/a b",
               "/" + "a" * 17, "/a/b/c/d/e", "/" + "a" * 16 + "/" + "b" * 16 + "/" + "c" * 14]
        self.assertEqual((len(ok[-1]), len(bad[-1])), (48, 49), "P1: the longest cases are not 48 and 49 characters")
        got = [l.rsplit(" ", 1) for l in self.mode("P1", "prefix", "".join(p + "\n" for p in ok + bad)).splitlines()]
        self.assertEqual([g[0] for g in got], ok + bad, "P1: the driver read other lines: %r" % got)
        self.assertEqual([g[1] for g in got], ["1"] * len(ok) + ["0"] * len(bad),
                         "P1: %r" % [g for g in got if (g[1] == "1") != (g[0] in ok)])

    def test_k1_client_line_for_the_scan(self):
        out = self.go("K1", V5_2D, ["3 client scan", "4 client lidar"])
        got = [" ".join(x) for x in lines(out, "CLIENT")]
        self.assertEqual(got, ["CLIENT 3 device=scan access=r pid=7 uid=0 gid=0 type=probe_t",
                               "CLIENT 4 device=lidar access=r pid=7 uid=0 gid=0 type=probe_t"], "K1: %r" % got)

    def test_k2_launch_prints_the_prefix(self):
        for prefix, want in ((None, "LAUNCH prefix=/dev/sim contract=5 plant=2d"),
                             ("/lab/x1", "LAUNCH prefix=/lab/x1 contract=5 plant=2d")):
            got = self.go("K2", V5_2D, [], prefix=prefix).splitlines()[0]
            self.assertEqual(got, want, "K2: %r" % got)

    def scen_of(self, base, size):
        body, pad = "", size - len(base)
        while pad > 0:   # comment lines of 2 to 100 bytes
            n = pad if pad <= 100 else (100 if pad - 100 >= 2 else 98)
            body += "#" + "x" * (n - 2) + "\n" if n >= 2 else "\n"
            pad -= n
        return base + body

    def test_d1_sizes(self):
        for base, size, want in ((V4, 4096, "OK"), (V4, 4097, "ERR the file is over 4096 bytes"),
                                 (V5_1D, 4096, "OK"), (V5_1D, 4097, "OK"), (V5_1D, 16384, "OK"),
                                 (V5_1D, 16385, "ERR the file is over 16384 bytes"),
                                 (V4, 16385, "ERR the file is over 16384 bytes"),
                                 (V4 + "#contract_version=5\n", 4097, "ERR the file is over 4096 bytes"),
                                 (V4 + "#\ncontract_version=5x\n", 4097, "ERR the file is over 4096 bytes")):
            text = self.scen_of(base, size)
            self.assertEqual(len(text), size, "D1: built %d bytes, not %d" % (len(text), size))
            got = self.mode("D1", "parse", text).strip()
            self.assertEqual(got, want, "D1: %d bytes, %r: %r" % (size, base[-24:], got))

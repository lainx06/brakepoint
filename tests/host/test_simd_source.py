"""Source guards for simd (T-02): rulings R31a-R31d checked mechanically on the code that runs on the target.

- R31c: the channel is created with _NTO_CHF_FIXED_PRIORITY (plus _NTO_CHF_UNBLOCK and _NTO_CHF_DISCONNECT, which the
  resource-manager layer needs) and is not private; dispatch_create() (default channel flags) is not used; simd runs
  at SCHED_FIFO 40 and its tick pulse carries priority 40.
- R31d: no floating point in simd or the headers it uses.
- R31a: the portable core never reads a clock (wall time only comes in as an argument, so no rule can use it).
- R31b: no handler does stdio or other I/O (the trace is printed after the last tick).
These read the source text; the target tests (sim_test) check the behaviour. Each guard is also shown failing on a
mutated copy of the real source (T-01 M5 lesson: show every checked condition failing once).
"""

import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
CORE = [os.path.join(REPO, "target", "include", n) for n in ("sim_core.h", "sim_scenario.h", "sim_sha256.h",
                                                              "sim_motor.h", "sim_lidar.h")]
HANDLERS = ("motor_open", "motor_write", "motor_read", "motor_devctl", "motor_close_ocb", "lidar_open", "lidar_read",
            "lidar_write", "lidar_devctl", "on_tick", "running_prio", "now_ns")
IO_CALL = re.compile(r"\b(f?printf|puts|fputs|fwrite|write|fflush|fopen|open|read|sim_print_\w+|MsgSend\w*|sleep|"
                     r"usleep|nanosleep|delay)\s*\(")


def strip(text):
    """The text without comments and string literals (so prose can't satisfy or break a check)."""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"//[^\n]*", " ", text)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', text)


def functions(code):
    """{name: body} for top-level function definitions (the body runs to the first '}' in column 0)."""
    out = {}
    for m in re.finditer(r"(?m)^(?:static\s+)?(?:inline\s+)?[\w\s\*]+?\b(\w+)\s*\([^;{]*\)\s*\{", code):
        end = code.find("\n}", m.end())
        out[m.group(1)] = code[m.end():end]
    return out


def channel_problems(raw):
    code, p = strip(raw), []
    m = re.search(r"#define\s+SIMD_CHANNEL_FLAGS\s+\(([^)]*)\)", code)
    flags = {f.strip() for f in m.group(1).split("|")} if m else set()
    if flags != {"_NTO_CHF_FIXED_PRIORITY", "_NTO_CHF_UNBLOCK", "_NTO_CHF_DISCONNECT"}:
        p.append("SIMD_CHANNEL_FLAGS is %s" % sorted(flags))
    if re.findall(r"\bChannelCreate\s*\(([^)]*)\)", code) != ["SIMD_CHANNEL_FLAGS"]:
        p.append("ChannelCreate is not called exactly once with SIMD_CHANNEL_FLAGS")
    if re.findall(r"\bdispatch_create_channel\s*\(\s*(\w+)", code) != ["chid"]:
        p.append("dispatch_create_channel(chid, ...) is not used exactly once")
    if re.search(r"\bdispatch_create\s*\(", code):
        p.append("dispatch_create() (default channel flags) is used")
    if "_NTO_CHF_PRIVATE" in code:
        p.append("the channel is private")
    if not re.search(r"#define\s+SIMD_PRIO\s+40\b", code):
        p.append("SIMD_PRIO is not 40")
    if not re.search(r"pthread_setschedparam\(pthread_self\(\),\s*SCHED_FIFO,\s*&sp\)", code) or \
            not re.search(r"\.sched_priority\s*=\s*SIMD_PRIO", code):
        p.append("the thread is not set to SCHED_FIFO SIMD_PRIO")
    if not re.search(r"SIGEV_PULSE_INIT\(&ev,\s*coid,\s*SIMD_PRIO,", code):
        p.append("the tick pulse does not carry SIMD_PRIO")
    return p


def float_problems(raw):
    code, p = strip(raw), []
    if re.search(r"\b(float|double)\b", code):
        p.append("a floating-point type")
    if re.search(r"(?<![\w.])\d+\.\d*(?:[eE][-+]?\d+)?[fFlL]?\b", code) or re.search(r"(?<![\w.])\d+[eE][-+]?\d+\b",
                                                                                     code):
        p.append("a floating-point literal")
    if any(re.search(r"%[-+ #0-9.*]*[fFeEgGaA]", s) for s in re.findall(r'"(?:\\.|[^"\\])*"', raw)):
        p.append("a floating-point printf format")
    return p


def core_clock_problems(raw):
    return ["a clock read"] if re.search(r"\b(clock_gettime|ClockTime|time|gettimeofday|clock)\s*\(", strip(raw)) \
        else []


def simd_clock_problems(raw):
    readers = sorted(n for n, b in functions(strip(raw)).items() if re.search(r"\bclock_gettime\s*\(", b))
    return [] if readers == ["now_ns"] else ["clock_gettime in %s" % readers]


def handler_problems(raw):
    fns, p = functions(strip(raw)), []
    p += ["no handler %s" % h for h in HANDLERS if h not in fns]
    p += ["I/O in %s" % h for h in HANDLERS if h in fns and IO_CALL.search(fns[h])]
    if "on_tick" in fns and re.findall(r"\b(\w+)\s*\(", fns["on_tick"]) != ["sim_tick", "now_ns"]:
        p.append("on_tick does more than sim_tick(now_ns())")
    return p


class TestRealSource(unittest.TestCase):
    def test_simd(self):
        raw = open(SIMD, encoding="utf-8").read()
        self.assertEqual(channel_problems(raw) + float_problems(raw) + simd_clock_problems(raw) +
                         handler_problems(raw), [])

    def test_core_headers(self):
        for path in CORE:
            raw = open(path, encoding="utf-8").read()
            with self.subTest(file=os.path.relpath(path, REPO)):
                self.assertEqual(float_problems(raw) + core_clock_problems(raw), [])


class TestGuardsFailOnMutatedSource(unittest.TestCase):
    """Each condition above, failing once on a copy of the real source with one change."""

    def setUp(self):
        self.simd = open(SIMD, encoding="utf-8").read()
        self.core = open(CORE[0], encoding="utf-8").read()

    def mutated(self, old, new, text=None):
        text = self.simd if text is None else text
        self.assertIn(old, text)
        return text.replace(old, new, 1)

    def test_channel_mutations(self):
        cases = [("(_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)",
                  "(_NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)", "SIMD_CHANNEL_FLAGS"),
                 ("ChannelCreate(SIMD_CHANNEL_FLAGS)", "ChannelCreate(0)", "ChannelCreate"),
                 ("dpp = dispatch_create_channel(chid, 0);", "dpp = dispatch_create();", "dispatch_create"),
                 ("#define SIMD_PRIO 40", "#define SIMD_PRIO 10", "SIMD_PRIO is not 40"),
                 ("SIGEV_PULSE_INIT(&ev, coid, SIMD_PRIO,", "SIGEV_PULSE_INIT(&ev, coid, 10,", "tick pulse"),
                 ("SCHED_FIFO, &sp)", "SCHED_RR, &sp)", "SCHED_FIFO")]
        for old, new, needle in cases:
            with self.subTest(change=new):
                self.assertTrue(any(needle in x for x in channel_problems(self.mutated(old, new))))
        priv = self.mutated("_NTO_CHF_DISCONNECT)", "_NTO_CHF_DISCONNECT | _NTO_CHF_PRIVATE)")
        self.assertIn("the channel is private", channel_problems(priv))

    def test_float_mutations(self):
        for old, new in (("uint64_t now;", "double now;"), ("return 2;\n}", "return 2.0;\n}"),
                         ("return 1;\n}", "return 1e0;\n}"), ('"simd: %s\\n"', '"simd: %f\\n"')):
            with self.subTest(change=new):
                self.assertTrue(float_problems(self.mutated(old, new)))

    def test_clock_mutations(self):
        core = self.mutated("s->tick++;", "s->tick++; (void)time(0);", self.core)
        self.assertEqual(core_clock_problems(core), ["a clock read"])
        simd = self.mutated("    sim_tick(&S, now_ns());",
                            "    struct timespec t;\n    clock_gettime(CLOCK_MONOTONIC, &t);\n    sim_tick(&S, now_ns());")
        self.assertTrue(simd_clock_problems(simd))

    def test_io_mutations(self):
        simd = self.mutated("    sim_writer_closed(&S, now_ns());", "    sim_writer_closed(&S, now_ns());\n"
                            "        printf(\"closed\\n\");")
        self.assertIn("I/O in motor_close_ocb", handler_problems(simd))
        simd = self.mutated("    sim_tick(&S, now_ns());", "    sim_tick(&S, now_ns());\n    fflush(stdout);")
        self.assertIn("on_tick does more than sim_tick(now_ns())", handler_problems(simd))
        self.assertIn("I/O in on_tick", handler_problems(simd))


if __name__ == "__main__":
    unittest.main()

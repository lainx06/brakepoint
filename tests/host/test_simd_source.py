"""Source guards for simd (T-02): rulings R31a-R31d checked mechanically on the code that runs on the target.

- R31c: the channel is created with _NTO_CHF_FIXED_PRIORITY (plus _NTO_CHF_UNBLOCK and _NTO_CHF_DISCONNECT, which the
  resource-manager layer needs) and is not private; dispatch_create() (default channel flags) is not used; simd runs
  at SCHED_FIFO 40 and its tick pulse carries priority 40.
- R31d: no floating point in simd or the headers it uses.
- R31a: the portable core never reads a clock (wall time only comes in as an argument, so no rule can use it).
- R31b: no handler does stdio or other I/O (the trace is printed after the last tick).
- R33b: the tick timer is one-shot and absolute (every timer_settime() call has TIMER_ABSTIME and the interval is never
  set), re-armed from the tick handler.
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
            "lidar_write", "lidar_devctl", "on_tick", "arm_next", "running_prio", "now_ns")
C_KEYWORDS = {"if", "while", "for", "switch", "return", "sizeof"}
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
    calls = [c for c in re.findall(r"\b(\w+)\s*\(", fns.get("on_tick", "")) if c not in C_KEYWORDS]
    if calls != ["now_ns", "sim_tick", "arm_next"]:
        p.append("on_tick calls %s, not just now_ns, sim_tick and arm_next" % calls)
    return p


def timer_problems(raw):
    code, p = strip(raw), []
    calls = re.findall(r"\btimer_settime\s*\(([^)]*)\)", code)
    if not calls or any(not re.match(r"\s*\w+\s*,\s*TIMER_ABSTIME\s*,", c) for c in calls):
        p.append("a timer_settime() call without TIMER_ABSTIME")
    if re.search(r"\bit_interval\b", code):
        p.append("it_interval is set (a periodic timer)")
    if not re.search(r"\btimer_create\s*\(\s*CLOCK_MONOTONIC\b", code):
        p.append("the timer is not on CLOCK_MONOTONIC")
    if "arm_next" not in functions(code).get("on_tick", ""):
        p.append("the tick handler does not re-arm the timer")
    return p


class TestRealSource(unittest.TestCase):
    def test_simd(self):
        raw = open(SIMD, encoding="utf-8").read()
        self.assertEqual(channel_problems(raw) + float_problems(raw) + simd_clock_problems(raw) +
                         handler_problems(raw) + timer_problems(raw), [])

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
        simd = self.mutated("    uint64_t now = now_ns();\n\n    (void)ctp;",
                            "    uint64_t now = now_ns();\n    struct timespec t;\n\n    clock_gettime(CLOCK_MONOTONIC, &t);"
                            "\n    (void)ctp;")
        self.assertTrue(simd_clock_problems(simd))

    def test_io_mutations(self):
        simd = self.mutated("    sim_writer_closed(&S, now_ns());", "    sim_writer_closed(&S, now_ns());\n"
                            "        printf(\"closed\\n\");")
        self.assertIn("I/O in motor_close_ocb", handler_problems(simd))
        simd = self.mutated("        arm_failed = 1;\n    }\n    return 0;", "        arm_failed = 1;\n    }\n    fflush(stdout);"
                            "\n    return 0;")
        self.assertTrue(any(x.startswith("on_tick calls") for x in handler_problems(simd)))
        self.assertIn("I/O in on_tick", handler_problems(simd))
        simd = self.mutated("    return timer_settime(tick_timer, TIMER_ABSTIME, &its, NULL);",
                            "    printf(\"armed\\n\");\n    return timer_settime(tick_timer, TIMER_ABSTIME, &its, NULL);")
        self.assertIn("I/O in arm_next", handler_problems(simd))

    def test_timer_mutations(self):
        cases = [("timer_settime(tick_timer, TIMER_ABSTIME, &its, NULL)", "timer_settime(tick_timer, 0, &its, NULL)",
                  "without TIMER_ABSTIME"),
                 ("    memset(&its, 0, sizeof its);", "    memset(&its, 0, sizeof its);\n    its.it_interval = its.it_value;",
                  "it_interval is set"),
                 ("timer_create(CLOCK_MONOTONIC,", "timer_create(CLOCK_PROCESS_CPUTIME_ID,", "CLOCK_MONOTONIC"),
                 ("if (sim_tick(&S, now) == 0 && arm_next(now) != 0) {", "if (sim_tick(&S, now) == 0 && 0) {",
                  "does not re-arm")]
        for old, new, needle in cases:
            with self.subTest(change=new):
                self.assertTrue(any(needle in x for x in timer_problems(self.mutated(old, new))))


if __name__ == "__main__":
    unittest.main()

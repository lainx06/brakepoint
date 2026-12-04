"""T-17 source guards (docs/evidence/T-17/plan.md sections 4 and 6.5 (6.5a); R361 item 4, R362 items 6 and 7), read
from the source, never run: tests/host/test_simd_source.py is not edited, and its helpers strip comments and string
literals first, so prose can neither satisfy nor break a check.
- simd's main gives the full scan's record memory to a 2D run only: rec2d is allocated only under sc.plant_2d, its
  failure joins the out-of-memory refusal (exit 1, before any device is attached), sim_full_scan is called for a 2D
  run between sim_new_form and sim_print_head (so tick 0 already fills it), and the accept log is parsed in the
  scenario's form (sim_replay_parse_form with sc.plant_2d; no 1D-only sim_replay_parse call is left in main).
- R362 item 7: an ACCEPT record's yaw rate is kept in its pgid field, read and written only through one named
  accessor, SIM_TREV_ACCEPT_W, defined once after a comment that says so; every other line of sim_core.h that names
  pgid is one the core at 44774f6 (the card's commit) had, so no other use of the field was added.
Each failure message starts with its tag."""

import collections
import os
import re
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from test_simd_source import C_KEYWORDS, functions, strip  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
CORE = os.path.join(REPO, "target", "include", "sim_core.h")
OLD_CORE_AT = "44774f62ca0c7e4c860e80127a752b953cdec10c"
ACCESSOR = "SIM_TREV_ACCEPT_W"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def wiring_problems(raw):
    """What simd's main does not do of the 2D wiring (an empty list when it does all of it)."""
    main = functions(strip(raw)).get("main", "")
    calls = [c for c in re.findall(r"\b(\w+)\s*\(", main) if c not in C_KEYWORDS]
    p = []
    alloc = re.findall(r"\brec2d\s*=(?!=)[^;]*;", main)
    if alloc != [] and not all(re.fullmatch(r"rec2d\s*=\s*sc\.plant_2d\s*\?\s*calloc\s*\(\s*\(size_t\)\s*sc\.ticks_total"
                                            r"\s*\+\s*1\s*,\s*sizeof\s*\*\s*rec2d\s*\)\s*:\s*NULL\s*;", a) for a in alloc):
        p.append("rec2d is allocated other than as sc.plant_2d ? calloc(ticks_total + 1, ..) : NULL: %r" % alloc)
    if len(alloc) != 1:
        p.append("main does not assign rec2d exactly once (%d)" % len(alloc))
    oom = re.search(r"if\s*\(([^{;]*\brec\s*==\s*NULL[^{;]*)\)\s*\{\s*fprintf\s*\(\s*stderr\s*,\s*\"\"\s*,\s*sc\.ticks_total"
                    r"\s*\)\s*;\s*return\s+1\s*;", main)
    if oom is None or not re.search(r"\(\s*sc\.plant_2d\s*&&\s*rec2d\s*==\s*NULL\s*\)", oom.group(1)):
        p.append("the out-of-memory refusal does not include (sc.plant_2d && rec2d == NULL)")
    if not re.search(r"\bif\s*\(\s*sc\.plant_2d\s*\)\s*\{\s*sim_full_scan\s*\(\s*&S\s*,\s*rec2d\s*\)\s*;\s*\}", main):
        p.append("main does not call sim_full_scan(&S, rec2d) under if (sc.plant_2d)")
    at = {n: (calls.index(n) if n in calls else -1) for n in ("sim_new_form", "sim_full_scan", "sim_print_head")}
    if not 0 <= at["sim_new_form"] < at["sim_full_scan"] < at["sim_print_head"] or calls.count("sim_full_scan") != 1:
        p.append("sim_full_scan is not called once between sim_new_form and sim_print_head: %r" % at)
    if len(re.findall(r"\bsim_replay_parse_form\s*\(\s*buf\s*,\s*len\s*,\s*sc\.ticks_total\s*,\s*\(int\)\s*sc\.plant_2d"
                      r"\s*,", main)) != 1 or "sim_replay_parse" in calls:
        p.append("main does not parse the accept log once with sim_replay_parse_form(.., (int)sc.plant_2d, ..), "
                 "or still calls sim_replay_parse")
    return p


def pgid_lines(text):
    """The lines of text (comments and string literals stripped) that name pgid, each with its spaces normalised."""
    return collections.Counter(" ".join(l.split()) for l in strip(text).split("\n") if re.search(r"\bpgid\b", l))


def old_core():
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    p = subprocess.run(["git", "-C", REPO, "show", "%s:target/include/sim_core.h" % OLD_CORE_AT], capture_output=True,
                       env=env, timeout=60, stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout.decode("utf-8")


def accessor_problems(raw, old):
    p = []
    define = "#define %s(e) ((e)->pgid)" % ACCESSOR
    if raw.count(define) != 1:
        p.append("the accessor is not defined once as %r" % define)
    else:
        before = raw[:raw.index(define)].rstrip("\n").split("\n")
        comment = []
        for l in reversed(before):
            comment.insert(0, l)
            if l.startswith("/*"):
                break
        text = " ".join(" ".join(comment).split())
        if not comment[-1].endswith("*/") or "R362 item 7" not in text or "only through this accessor" not in text:
            p.append("the accessor's definition does not follow a comment that names R362 item 7 and says the yaw "
                     "rate is read and written only through this accessor")
    uses = len(re.findall(r"\b%s\s*\(" % ACCESSOR, strip(raw)))
    if uses != 5:
        p.append("%s appears %d times, not 5 (its definition, the write in sim_rule_cmd_apply_yaw, the write in the "
                 "accept-log parser, the read in sim_rule_replay, the read in the ACCEPT printer)" % (ACCESSOR, uses))
    added = pgid_lines(raw) - pgid_lines(old)
    gone = pgid_lines(old) - pgid_lines(raw)
    if added != collections.Counter({" ".join(define.split()): 1}) or gone:
        p.append("pgid lines added %r, gone %r (only the accessor's definition may be new)" % (dict(added), dict(gone)))
    return p


class TestSimdWiring(unittest.TestCase):
    longMessage = False

    def test_main_wires_the_full_scan_for_2d_runs_only(self):
        p = wiring_problems(read(SIMD))
        self.assertEqual(p, [], "T17-wiring: %s" % "; ".join(p))

    def test_the_wiring_check_sees_each_fault(self):
        raw = read(SIMD)
        for tag, old, new in (
                ("every-run", "rec2d = sc.plant_2d ? calloc(", "rec2d = 1 ? calloc("),
                ("no-scan", "sim_full_scan(&S, rec2d);", ""),
                ("no-oom", " || (sc.plant_2d && rec2d == NULL)", ""),
                ("1d-parse", "sim_replay_parse_form(buf, len, sc.ticks_total, (int)sc.plant_2d, ",
                 "sim_replay_parse(buf, len, sc.ticks_total, ")):
            with self.subTest(fault=tag):
                self.assertEqual(raw.count(old), 1, "T17-wiring-planted %s: its text is not in simd.c once" % tag)
                self.assertNotEqual(wiring_problems(raw.replace(old, new)), [], "T17-wiring-planted %s: not seen" % tag)


class TestAcceptYawAccessor(unittest.TestCase):
    longMessage = False

    def test_the_yaw_rate_goes_through_the_accessor_only(self):
        rc, old = old_core()
        self.assertEqual(rc, 0, "T17-accessor: git show of the old core failed")
        p = accessor_problems(read(CORE), old)
        self.assertEqual(p, [], "T17-accessor: %s" % "; ".join(p))

    def test_the_accessor_check_sees_a_direct_use(self):
        rc, old = old_core()
        raw = read(CORE)
        for tag, old_text, new_text in (
                ("direct-write", "%s(&s->trev[n0]) = w;" % ACCESSOR, "s->trev[n0].pgid = w;"),
                ("no-comment", "only through this accessor", "through this accessor")):
            with self.subTest(fault=tag):
                self.assertEqual(raw.count(old_text), 1, "T17-accessor-planted %s: its text is not there once" % tag)
                self.assertNotEqual(accessor_problems(raw.replace(old_text, new_text), old), [],
                                    "T17-accessor-planted %s: not seen" % tag)


if __name__ == "__main__":
    unittest.main()

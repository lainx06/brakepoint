"""P-01 A9 (R218 items 7-8): time-guard.sh, compact-stop.sh, next.sh's daily cap and run-block.sh's 23:50 deadline
(R336, P-03; 23:40 before it), at fixed New York times given by the test-only clock (CRASHLAB_LOOP_TEST=1 with
CRASHLAB_LOOP_NOW). P-03 adds R336TimeGuard and R336RunBlock (A1): 23:39, 23:40, 23:49, 23:50, 05:59 and 06:00."""

import hashlib
import json
import os
import subprocess
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from loopkit import Scratch

NY = ZoneInfo("America/New_York")
# R336 (P-03): the hard stop is 23:50 New York time, the warning from 23:40 to 23:50
STOP_MSG = "Hard stop 23:50 ET (owner rule)"
WARN_MSG = "Hard stop at 23:50 ET (owner rule), less than 10 minutes away: finish the step, write the handoff"


def at(y, mo, d, h, mi, s=0):
    """Epoch seconds of a New York wall-clock time."""
    return str(int(datetime(y, mo, d, h, mi, s, tzinfo=NY).timestamp()))


def bash_call(cmd):
    return json.dumps({"session_id": "t", "hook_event_name": "PreToolUse", "tool_name": "Bash",
                       "tool_input": {"command": cmd, "description": "x"}})


READ_CALL = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "/x"}})


class TimeGuard(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("time-guard")
        self.s.make_repo()
        self.hook = os.path.join(self.s.repo, "tools", "loop", "hooks", "time-guard.sh")

    def guard(self, now, stdin=READ_CALL, test="1"):
        env = dict(self.s.env, CRASHLAB_LOOP_TEST=test, CRASHLAB_LOOP_NOW=now)
        return subprocess.run(["bash", self.hook], input=stdin, env=env, capture_output=True, text=True,
                              cwd=self.s.repo, timeout=30)

    def test_a9_daytime_is_silent(self):
        for t in (at(2026, 11, 21, 12, 0), at(2026, 11, 21, 6, 0), at(2026, 11, 21, 23, 29, 59)):
            r = self.guard(t)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""), "A9: at %s" % t)

    def test_a9_warning_from_2340(self):
        # R336 (P-03): the warning moved from 23:30-23:40 to 23:40-23:50, and its text names 23:50
        for t in (at(2026, 11, 21, 23, 40), at(2026, 11, 21, 23, 49, 59), at(2026, 7, 1, 23, 45)):
            r = self.guard(t)
            self.assertEqual(r.returncode, 0, "A9: the warning blocked a call")
            out = json.loads(r.stdout)
            msg = WARN_MSG
            self.assertEqual(out["systemMessage"], msg)
            self.assertEqual(out["hookSpecificOutput"],
                             {"hookEventName": "PreToolUse", "additionalContext": msg})

    def test_a9_blocks_from_2350_to_0600_with_exit_2(self):
        # R336 (P-03): the stop starts at 23:50, not 23:40
        for t in (at(2026, 11, 21, 23, 50), at(2026, 11, 22, 0, 30), at(2026, 11, 22, 5, 59, 59),
                  at(2026, 7, 1, 23, 55), at(2026, 3, 8, 3, 30)):   # summer time and the March change too
            r = self.guard(t)
            self.assertEqual(r.returncode, 2, "A9: not blocked at %s: %s" % (t, r.stdout))
            self.assertIn(STOP_MSG, r.stderr)
            r = self.guard(t, bash_call("make host-test"))
            self.assertEqual(r.returncode, 2)

    def test_a9_new_york_time_not_utc(self):
        # 23:45 UTC on Nov 21 is 18:45 in New York: allowed
        r = self.guard(str(int(datetime(2026, 11, 21, 23, 45, tzinfo=ZoneInfo("UTC")).timestamp())))
        self.assertEqual(r.returncode, 0, "A9: UTC was used instead of New York time")

    def test_a9_handoff_is_the_one_exception(self):
        t = at(2026, 11, 21, 23, 50)
        for ok in ("tools/loop/handoff.sh docs/evidence/P-01/report.md", "bash tools/loop/handoff.sh --card P-01 x.md",
                   "./tools/loop/handoff.sh --no-sync docs/evidence/P-01/stop.md"):
            self.assertEqual(self.guard(t, bash_call(ok)).returncode, 0, "A9: handoff blocked: %s" % ok)
        for bad in ("tools/loop/handoff.sh x.md; rm -rf y", "tools/loop/handoff.sh x.md && make", "tools/loop/handoff.sh $(id)",
                    "tools/loop/handoff.sh x.md | tee y", "tools/loop/handoff.sh x.md\nmake", "echo tools/loop/handoff.sh",
                    "tools/loop/handoff.sh `id`", "tools/loop/handoff.sh > f", "tools/loop/lead-sync.sh"):
            self.assertEqual(self.guard(t, bash_call(bad)).returncode, 2, "A9: let through: %r" % bad)
        self.assertEqual(self.guard(t, "not json").returncode, 2, "A9: unreadable input must fail closed")
        edit = json.dumps({"tool_name": "Edit", "tool_input": {"command": "tools/loop/handoff.sh x"}})
        self.assertEqual(self.guard(t, edit).returncode, 2, "A9: a non-Bash tool passed as a handoff")

    def test_a9_stop_marker_blocks_in_daytime(self):
        with open(os.path.join(self.s.home, ".crashlab-loop-stop"), "w") as f:
            f.write("stop\n")
        t = at(2026, 11, 21, 12, 0)
        r = self.guard(t)
        self.assertEqual(r.returncode, 2, "A9: the stop marker was ignored")
        self.assertIn("Stop marker", r.stderr)
        self.assertEqual(self.guard(t, bash_call("tools/loop/handoff.sh docs/evidence/P-01/report.md")).returncode, 0)

    def test_a9_clock_override_needs_the_test_switch(self):
        # without CRASHLAB_LOOP_TEST=1 the override is ignored: the result is the real clock's
        hm = int(datetime.now(NY).strftime("%H%M"))
        r = self.guard(at(2026, 11, 21, 23, 50), test="0")
        real_stop = hm >= 2350 or hm < 600   # R336 (P-03): 23:50, was 23:40
        self.assertEqual(r.returncode, 2 if real_stop else 0, "A9: the clock override worked without the switch")

    def test_a9_python_failure_fails_closed_in_the_window(self):
        # a PATH whose python3 exits 1: the bash fallback judges by the real clock (never "continue" in the window)
        fake = os.path.join(self.s.top, "fakebin")
        self.s.write(os.path.join(fake, "python3"), "#!/bin/bash\nexit 1\n", 0o755)
        env = dict(self.s.env, PATH=fake + ":/usr/bin:/bin")
        r = subprocess.run(["bash", self.hook], input=READ_CALL, env=env, capture_output=True, text=True, timeout=30)
        hm = int(datetime.now(NY).strftime("%H%M"))
        self.assertEqual(r.returncode, 2 if (hm >= 2350 or hm < 600) else 0, r.stderr)   # R336 (P-03): 23:50
        with open(os.path.join(self.s.home, ".crashlab-loop-stop"), "w") as f:
            f.write("stop\n")
        r = subprocess.run(["bash", self.hook], input=READ_CALL, env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 2, "A9: a failed check with the marker set let the call through")


class CompactStop(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("compact-stop")
        self.s.make_repo()
        self.hook = os.path.join(self.s.repo, "tools", "loop", "hooks", "compact-stop.sh")
        self.marker = os.path.join(self.s.home, ".crashlab-loop-stop")

    def run_hook(self, stdin):
        return subprocess.run(["bash", self.hook], input=stdin, env=self.s.env, capture_output=True, text=True,
                              timeout=30)

    def test_a9_auto_compaction_sets_the_marker(self):
        r = self.run_hook(json.dumps({"hook_event_name": "PreCompact", "trigger": "auto", "custom_instructions": None}))
        self.assertEqual(r.returncode, 0, "A9: compaction must not be blocked")
        self.assertTrue(os.path.isfile(self.marker), "A9: no stop marker")
        self.assertIn("write the handoff with tools/loop/handoff.sh and stop", r.stdout)
        guard = os.path.join(self.s.repo, "tools", "loop", "hooks", "time-guard.sh")
        g = subprocess.run(["bash", guard], input=READ_CALL, capture_output=True, text=True, timeout=30,
                           env=dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=at(2026, 11, 21, 12, 0)))
        self.assertEqual(g.returncode, 2, "A9: time-guard did not honour compact-stop's marker")

    def test_a9_manual_compaction_writes_nothing(self):
        r = self.run_hook(json.dumps({"hook_event_name": "PreCompact", "trigger": "manual"}))
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertFalse(os.path.exists(self.marker))

    def test_a9_unreadable_input_counts_as_auto(self):
        self.assertEqual(self.run_hook("garbage").returncode, 0)
        self.assertTrue(os.path.isfile(self.marker))

    def test_a9_unwritable_marker_still_exits_0(self):
        os.makedirs(self.marker)   # a folder where the file should be
        r = self.run_hook(json.dumps({"trigger": "auto"}))
        self.assertEqual(r.returncode, 0)
        self.assertIn("could not write the stop marker", r.stderr)


class NextDailyCap(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("next-cap")
        self.s.make_repo()
        os.makedirs(os.path.join(self.s.mirror, "_lead"))
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.conf(self.s.mirror)

    def next_at(self, n, now):
        self.s.write(os.path.join(self.s.mirror, "_lead", "NEXT.md"), "number: %d\ndate: 2026-11-21\ndo %d\n" % (n, n))
        return self.s.run("next.sh", env=dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=now))

    def test_a9_twelve_a_day_then_refused_then_a_new_day(self):
        for n in range(1, 13):
            r = self.next_at(n, at(2026, 11, 21, 8 + n // 2, 0))
            self.assertEqual(r.returncode, 0, "A9: print %d refused: %s" % (n, r.stderr))
            self.assertIn("print %d of 12 on 2026-11-21" % n, r.stdout)
        r = self.next_at(13, at(2026, 11, 21, 22, 0))
        self.assertEqual(r.returncode, 1, "A9: a 13th NEXT on one day was printed")
        self.assertIn("daily cap is 12", r.stderr)
        self.assertNotIn("do 13", r.stdout)
        # 00:30 New York on Nov 22 is a new New York day (and still Nov 22 05:30 UTC)
        r = self.next_at(13, at(2026, 11, 22, 0, 30))
        self.assertEqual(r.returncode, 0, "A9: the cap did not reset on a new New York day: " + r.stderr)
        with open(os.path.join(self.s.home, ".crashlab-loop-state")) as f:
            state = f.read()
        self.assertEqual(state.count("next_print=2026-11-21 "), 12)
        self.assertIn("next_print=2026-11-22 13 ", state)

    def test_a9_day_is_new_york_not_utc(self):
        for n in range(1, 13):
            self.assertEqual(self.next_at(n, at(2026, 11, 21, 10, n)).returncode, 0)
        # 20:00 New York on Nov 21 is already Nov 22 in UTC: still the same New York day, so refused
        self.assertEqual(self.next_at(13, at(2026, 11, 21, 20, 0)).returncode, 1, "A9: the cap used the UTC day")


class RunBlockDeadline(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("run-block-deadline")
        self.s.make_repo()
        os.makedirs(os.path.join(self.s.mirror, "_lead"))
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.conf(self.s.mirror)

    def block(self, timeout, name):
        path = os.path.join(self.s.top, name)
        self.s.write(path, "#!/bin/bash\n# timeout: %d\necho ran > \"$HOME/%s.ran\"\n" % (timeout, name))
        with open(path, "rb") as f:
            d = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(self.s.mirror, "_lead", "APPROVED.txt"), "a") as f:
            f.write("%s  %s\n" % (d, name))
        return path

    def run_at(self, path, now):
        return self.s.run("run-block.sh", path, env=dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=now))

    def ran(self, name):
        return os.path.exists(os.path.join(self.s.home, name + ".ran"))

    def test_a9_refuses_a_block_that_would_pass_2350(self):
        # R336 (P-03): 23:50, was 23:40; the refusal is looked for in the last line (stricter than anywhere in stdout,
        # and a failure then quotes that line, not the scratch path of the block)
        b = self.block(3600, "long")
        r = self.run_at(b, at(2026, 11, 21, 23, 0))
        self.assertEqual(r.returncode, 1, "A9: " + r.stdout)
        self.assertIn("would pass 23:50 ET", r.stdout.splitlines()[-1])
        self.assertFalse(self.ran("long"), "A9: the block ran")
        r = self.run_at(b, at(2026, 11, 21, 22, 38))      # 3600 + 60 s ends 23:39: allowed
        self.assertEqual(r.returncode, 0, "A9: " + r.stdout)
        self.assertIn("ends by 23:39 New York time", r.stdout)

    def test_a9_refuses_inside_the_stop_window(self):
        b = self.block(10, "short")
        # R336 (P-03): the stop starts at 23:50 (was 23:40, so 23:41 became 23:51); the last line, as above
        for t in (at(2026, 11, 21, 23, 51), at(2026, 11, 22, 4, 0), at(2026, 7, 2, 1, 0)):
            r = self.run_at(b, t)
            self.assertEqual(r.returncode, 1, "A9: ran at %s" % t)
            self.assertIn("hard stop 23:50 ET", r.stdout.splitlines()[-1])
        self.assertFalse(self.ran("short"))
        self.assertEqual(self.run_at(b, at(2026, 11, 22, 6, 0)).returncode, 0)
        self.assertTrue(self.ran("short"))


# P-03 A1 (R336). Each time is a subTest; each failure message starts with its tag and states what was seen and what
# was expected, from the scripts' own output (docs/evidence/P-03/red_check.py predicts the red lines from it).
def label(when):
    return "%04d-%02d-%02d %02d:%02d:%02d" % when


def outcome(rc, out, err):
    return "exit %d, stdout %r, stderr %r" % (rc, out, err)


WARN_JSON = json.dumps({"systemMessage": WARN_MSG,
                        "hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": WARN_MSG}}) + "\n"
FALLBACK_ERR = STOP_MSG + " (time-guard.sh: its check failed with exit 1, so the call is blocked)\n"


class R336TimeGuard(unittest.TestCase):
    """P-03 A1: time-guard.sh at 23:39, 23:40, 23:49, 23:50, 05:59 and 06:00 by the test clock, and its bash fallback
    (python3 failing) at the same minutes, read from a `date` the test puts first on PATH (T-04g)."""
    longMessage = False

    def setUp(self):
        self.s = Scratch("p03-time-guard")
        self.s.make_repo()
        self.hook = os.path.join(self.s.repo, "tools", "loop", "hooks", "time-guard.sh")
        self.marker = os.path.join(self.s.home, ".crashlab-loop-stop")

    def guard(self, when):
        env = dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=at(*when))
        r = subprocess.run(["bash", self.hook], input=READ_CALL, env=env, capture_output=True, text=True,
                           cwd=self.s.repo, timeout=30)
        return r.returncode, r.stdout, r.stderr

    def check(self, tag, when, want):
        got = self.guard(when)
        if got != want:
            self.fail("%s: at %s New York: %s; expected %s" % (tag, label(when), outcome(*got), outcome(*want)))

    def test_p3_g1_no_warning_at_2339(self):
        for when in ((2026, 11, 21, 23, 39, 0), (2026, 11, 21, 23, 39, 59)):
            with self.subTest(t=label(when)):
                self.check("P3-G1", when, (0, "", ""))

    def test_p3_g2_warning_from_2340_names_2350(self):
        for when in ((2026, 11, 21, 23, 40, 0), (2026, 11, 21, 23, 49, 0), (2026, 11, 21, 23, 49, 59),
                     (2026, 7, 1, 23, 45, 0)):
            with self.subTest(t=label(when)):
                self.check("P3-G2", when, (0, WARN_JSON, ""))

    def test_p3_g3_blocked_from_2350_to_0559(self):
        for when in ((2026, 11, 21, 23, 50, 0), (2026, 11, 22, 5, 59, 0), (2026, 7, 1, 23, 55, 0),
                     (2026, 11, 22, 0, 30, 0)):
            with self.subTest(t=label(when)):
                err = "%s (New York time %02d:%02d). Only tools/loop/handoff.sh may run now.\n" % (STOP_MSG, when[3],
                                                                                                 when[4])
                self.check("P3-G3", when, (2, "", err))

    def test_p3_g4_allowed_at_0600(self):
        # a control (R337 Q1): R336 leaves 06:00 as it was
        for when in ((2026, 11, 22, 6, 0, 0), (2026, 7, 2, 6, 0, 0)):
            with self.subTest(t=label(when)):
                self.check("P3-G4", when, (0, "", ""))

    def fallback(self, hm, marker):
        """The hook with a python3 that exits 1 and a `date` that prints hm (only for the fallback's own call)."""
        fake = os.path.join(self.s.top, "fakebin")
        self.s.write(os.path.join(fake, "python3"), "#!/bin/bash\nexit 1\n", 0o755)
        self.s.write(os.path.join(fake, "date"), '#!/bin/bash\n[ "${TZ:-}" = America/New_York ] && [ "$*" = "+%H%M" ] '
                     '|| exit 3\nprintf \'%s\\n\' "$P03_HM"\n', 0o755)
        if marker:
            self.s.write(self.marker, "stop\n")
        elif os.path.lexists(self.marker):
            os.remove(self.marker)
        env = dict(self.s.env, PATH=fake + ":/usr/bin:/bin", P03_HM=hm)
        r = subprocess.run(["bash", self.hook], input=READ_CALL, env=env, capture_output=True, text=True,
                           cwd=self.s.repo, timeout=30)
        return r.returncode, r.stdout, r.stderr

    def check_fallback(self, tag, hm, marker, want):
        got = self.fallback(hm, marker)
        if got != want:
            self.fail("%s: the fallback at %s%s: %s; expected %s" % (tag, hm, " with the stop marker" if marker else "",
                                                                    outcome(*got), outcome(*want)))

    def test_p3_g5_fallback_window(self):
        for hm, marker, want in (("2349", False, (0, "", "")), ("2350", False, (2, "", FALLBACK_ERR)),
                                 ("0559", False, (2, "", FALLBACK_ERR)), ("1200", True, (2, "", FALLBACK_ERR))):
            with self.subTest(hm=hm, marker=marker):
                self.check_fallback("P3-G5", hm, marker, want)

    def test_p3_g5c_fallback_controls(self):
        # controls: 23:39 and 06:00 are allowed by the fallback before and after R336
        for hm in ("2339", "0600"):
            with self.subTest(hm=hm):
                self.check_fallback("P3-G5c", hm, False, (0, "", ""))


class R336RunBlock(unittest.TestCase):
    """P-03 A1: run-block.sh at 23:39, 23:40, 23:49, 23:50, 05:59 and 06:00 by the test clock, and a block whose
    timeout plus the 60 s grace ends exactly at 23:50 or one second after it. Harmless blocks that write a file."""
    longMessage = False

    def setUp(self):
        self.s = Scratch("p03-run-block")
        self.s.make_repo()
        os.makedirs(os.path.join(self.s.mirror, "_lead"))
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.conf(self.s.mirror)
        self.blocks = {}

    def block(self, timeout):
        """The block of this timeout, written and listed in APPROVED.txt once."""
        name = "t%d" % timeout
        path = os.path.join(self.s.top, name)
        if name in self.blocks:
            return path
        self.blocks[name] = path
        self.s.write(path, "#!/bin/bash\n# timeout: %d\necho ran > \"$HOME/%s.ran\"\n" % (timeout, name))
        with open(path, "rb") as f:
            d = hashlib.sha256(f.read()).hexdigest()
        with open(os.path.join(self.s.mirror, "_lead", "APPROVED.txt"), "a") as f:
            f.write("%s  %s\n" % (d, name))
        return path

    def run_at(self, timeout, when):
        """(exit status, whether the block ran, run-block's last line, its whole stdout)."""
        path = self.block(timeout)
        ran = os.path.join(self.s.home, "t%d.ran" % timeout)
        if os.path.lexists(ran):
            os.remove(ran)
        r = self.s.run("run-block.sh", path, env=dict(self.s.env, CRASHLAB_LOOP_TEST="1",
                                                      CRASHLAB_LOOP_NOW=at(*when)))
        lines = r.stdout.splitlines()
        return r.returncode, os.path.exists(ran), lines[-1] if lines else "", r.stdout

    def runs(self, tag, timeout, when, ends):
        rc, ran, last, out = self.run_at(timeout, when)
        line = "run-block: running under timeout %d s (ends by %s New York time) from the repository root" % (timeout,
                                                                                                           ends)
        if not (rc == 0 and ran and line in out):
            self.fail("%s: at %s New York, timeout %d: exit %d, the block ran %s, last line %r; expected exit 0, the "
                      "block run, ends by %s" % (tag, label(when)[:16], timeout, rc, ran, last, ends))

    def refused(self, tag, timeout, when, want):
        rc, ran, last, out = self.run_at(timeout, when)
        if (rc, ran, last) != (1, False, want):
            self.fail("%s: at %s New York, timeout %d: exit %d, the block ran %s, last line %r; expected exit 1, the "
                      "block ran False, last line %r" % (tag, label(when)[:16], timeout, rc, ran, last, want))

    def test_p3_b1_runs_at_2339_and_2340(self):
        for when, ends in (((2026, 11, 21, 23, 39, 0), "23:40"), ((2026, 11, 21, 23, 40, 0), "23:41")):
            with self.subTest(t=label(when)):
                self.runs("P3-B1", 10, when, ends)

    def test_p3_b2_refused_at_2349_would_pass_2350(self):
        when = (2026, 11, 21, 23, 49, 0)
        self.refused("P3-B2", 10, when, "run-block: REFUSED, the block's timeout 10 s (+60 s grace) would pass 23:50 ET "
                                        "(0 s left): owner rule (R218, R336)")

    def test_p3_b3_refused_at_2350_and_0559(self):
        for when in ((2026, 11, 21, 23, 50, 0), (2026, 11, 22, 5, 59, 0)):
            with self.subTest(t=label(when)):
                self.refused("P3-B3", 10, when, "run-block: REFUSED, hard stop 23:50 ET (owner rule): no block starts "
                                                "before 06:00 New York time")

    def test_p3_b4_runs_at_0600(self):
        # a control (R337 Q1): R336 leaves 06:00 as it was
        self.runs("P3-B4", 10, (2026, 11, 22, 6, 0, 0), "06:01")

    def test_p3_b5_timeout_that_ends_at_2350(self):
        when = (2026, 11, 21, 23, 0, 0)   # 3000 s to 23:50: a timeout of 2940 s plus the 60 s grace ends at 23:50:00
        with self.subTest(timeout=2940):
            self.runs("P3-B5", 2940, when, "23:50")
        with self.subTest(timeout=2941):
            self.refused("P3-B5", 2941, when, "run-block: REFUSED, the block's timeout 2941 s (+60 s grace) would pass "
                                              "23:50 ET (2940 s left): owner rule (R218, R336)")


if __name__ == "__main__":
    unittest.main()

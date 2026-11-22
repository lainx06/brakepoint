"""P-01 A9 (R218 items 7-8): time-guard.sh, compact-stop.sh, next.sh's daily cap and run-block.sh's 23:40 deadline,
at fixed New York times given by the test-only clock (CRASHLAB_LOOP_TEST=1 with CRASHLAB_LOOP_NOW)."""

import hashlib
import json
import os
import subprocess
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from loopkit import Scratch

NY = ZoneInfo("America/New_York")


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

    def test_a9_warning_from_2330(self):
        for t in (at(2026, 11, 21, 23, 30), at(2026, 11, 21, 23, 39, 59), at(2026, 7, 1, 23, 35)):
            r = self.guard(t)
            self.assertEqual(r.returncode, 0, "A9: the warning blocked a call")
            out = json.loads(r.stdout)
            msg = "10 minutes to hard stop: finish the step, write the handoff"
            self.assertEqual(out["systemMessage"], msg)
            self.assertEqual(out["hookSpecificOutput"],
                             {"hookEventName": "PreToolUse", "additionalContext": msg})

    def test_a9_blocks_from_2340_to_0600_with_exit_2(self):
        for t in (at(2026, 11, 21, 23, 40), at(2026, 11, 22, 0, 30), at(2026, 11, 22, 5, 59, 59),
                  at(2026, 7, 1, 23, 45), at(2026, 3, 8, 3, 30)):   # summer time and the March change too
            r = self.guard(t)
            self.assertEqual(r.returncode, 2, "A9: not blocked at %s: %s" % (t, r.stdout))
            self.assertIn("Hard stop 23:40 ET (owner rule)", r.stderr)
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
        real_stop = hm >= 2340 or hm < 600
        self.assertEqual(r.returncode, 2 if real_stop else 0, "A9: the clock override worked without the switch")

    def test_a9_python_failure_fails_closed_in_the_window(self):
        # a PATH whose python3 exits 1: the bash fallback judges by the real clock (never "continue" in the window)
        fake = os.path.join(self.s.top, "fakebin")
        self.s.write(os.path.join(fake, "python3"), "#!/bin/bash\nexit 1\n", 0o755)
        env = dict(self.s.env, PATH=fake + ":/usr/bin:/bin")
        r = subprocess.run(["bash", self.hook], input=READ_CALL, env=env, capture_output=True, text=True, timeout=30)
        hm = int(datetime.now(NY).strftime("%H%M"))
        self.assertEqual(r.returncode, 2 if (hm >= 2340 or hm < 600) else 0, r.stderr)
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

    def test_a9_refuses_a_block_that_would_pass_2340(self):
        b = self.block(3600, "long")
        r = self.run_at(b, at(2026, 11, 21, 23, 0))
        self.assertEqual(r.returncode, 1, "A9: " + r.stdout)
        self.assertIn("would pass 23:40 ET", r.stdout)
        self.assertFalse(self.ran("long"), "A9: the block ran")
        r = self.run_at(b, at(2026, 11, 21, 22, 38))      # 3600 + 60 s ends 23:39: allowed
        self.assertEqual(r.returncode, 0, "A9: " + r.stdout)
        self.assertIn("ends by 23:39 New York time", r.stdout)

    def test_a9_refuses_inside_the_stop_window(self):
        b = self.block(10, "short")
        for t in (at(2026, 11, 21, 23, 41), at(2026, 11, 22, 4, 0), at(2026, 7, 2, 1, 0)):
            r = self.run_at(b, t)
            self.assertEqual(r.returncode, 1, "A9: ran at %s" % t)
            self.assertIn("hard stop 23:40 ET", r.stdout)
        self.assertFalse(self.ran("short"))
        self.assertEqual(self.run_at(b, at(2026, 11, 22, 6, 0)).returncode, 0)
        self.assertTrue(self.ran("short"))


if __name__ == "__main__":
    unittest.main()

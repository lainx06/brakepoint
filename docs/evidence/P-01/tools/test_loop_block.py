"""P-01 A5: tools/loop/run-block.sh and tools/loop/blockcheck.py, on scratch blocks (no QEMU is started)."""

import hashlib
import os
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from loopkit import Scratch

REF_REC = "shift=$shift_v,rr=record,rrfile=$D/replay.bin$rr_opts"
REF_REP = "shift=$shift_v,rr=replay,rrfile=$rec/replay.bin$rr_opts"

# A used script shaped like s01-rr-1c.sh's QEMU lines (476-488): icount assigned, then passed through.
USED = """#!/bin/bash
# a comment may mention sleep=off: comments are not QEMU lines
case $kind in
  record) icount="%s" ;;
  replay) icount="%s" ;;
esac
echo qemu-system-x86_64 -smp 1 -icount "$icount" -monitor none
echo "step=$1 sleep_option=none"
"""


class RunBlock(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("run-block")
        self.s.make_repo()
        os.makedirs(os.path.join(self.s.mirror, "_lead"))
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.conf(self.s.mirror)
        self.approved = os.path.join(self.s.mirror, "_lead", "APPROVED.txt")
        self.s.write(self.approved, "# the lead's list\n")
        self.used = os.path.join(self.s.home, "bin", "rr.sh")
        # a fixed noon New York clock: the R218 deadline (test_loop_guard) must not depend on when the suite runs
        noon = str(int(datetime(2026, 11, 21, 12, 0, tzinfo=ZoneInfo("America/New_York")).timestamp()))
        self.s.env.update(CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=noon)

    def block(self, body, name="b.sh", timeout="30", used=None, refs=(REF_REC, REF_REP), var="shift",
              approve=True):
        lines = ["#!/bin/bash", "# block: test", "# timeout: %s" % timeout]
        if used is not None:
            self.s.write(self.used, used)
            with open(self.used, "rb") as f:
                lines.append("# uses: ~/bin/rr.sh %s" % hashlib.sha256(f.read()).hexdigest())
        lines += ["# icount-ref: %s" % r for r in refs]
        if var:
            lines.append("# icount-var: %s" % var)
        path = os.path.join(self.s.top, "blocks", name)
        self.s.write(path, "\n".join(lines + [body, ""]))
        if approve:
            with open(path, "rb") as f:
                d = hashlib.sha256(f.read()).hexdigest()
            with open(self.approved, "a") as f:
                f.write("%s  %s\n" % (d, name))
        return path

    def run_block(self, *args):
        return self.s.run("run-block.sh", *args)

    def test_a5_refuses_an_unlisted_block(self):
        b = self.block("echo ran > \"$HOME/ran.txt\"", approve=False)
        r = self.run_block(b)
        self.assertEqual(r.returncode, 1, "A5: " + r.stdout)
        self.assertIn("is not listed in _lead/APPROVED.txt", r.stdout)
        self.assertIn("REFUSED, nothing was run", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.s.home, "ran.txt")), "A5: an unlisted block ran")

    def test_a5_refuses_a_changed_block(self):
        b = self.block("echo ran > \"$HOME/ran.txt\"")
        with open(b, "a") as f:
            f.write("echo added after approval\n")
        r = self.run_block(b)
        self.assertEqual(r.returncode, 1, "A5: an edited block kept its approval")

    def test_a5_refuses_a_sleep_option(self):
        for i, (body, used) in enumerate([
                ("qemu-system-x86_64 -icount shift=2,rr=record,rrfile=x,sleep=off", None),
                ("bash ~/bin/rr.sh Sn2q", USED % (REF_REC + ",sleep=off", REF_REP)),
                ("bash ~/bin/rr.sh Sn2q", USED % (REF_REC, REF_REP) + "opts=nosleep=on\n"),
                ("qemu-system-x86_64 -icount shift=2,sleep,rr=record", None)]):
            b = self.block(body, name="s%d.sh" % i, used=used)
            r = self.run_block(b)
            self.assertEqual(r.returncode, 1, "A5 case %d: a sleep option was accepted:\n%s" % (i, r.stdout))
            self.assertIn("sleep", r.stdout.split("REFUSED: ", 1)[1], "A5 case %d" % i)

    def test_a5_refuses_icount_changed_outside_the_variable(self):
        cases = [REF_REC + ",align=on",                                  # an added item
                 "shift=$shift_v,rr=replay,rrfile=$D/replay.bin$rr_opts",  # rr changed
                 "rr=record,shift=$shift_v,rrfile=$D/replay.bin$rr_opts"]  # reordered
        for i, line in enumerate(cases):
            b = self.block("bash ~/bin/rr.sh Sn2q", name="i%d.sh" % i, used=USED % (line, REF_REP))
            r = self.run_block(b)
            self.assertEqual(r.returncode, 1, "A5 case %d accepted:\n%s" % (i, r.stdout))
            self.assertIn("differs from every icount-ref outside shift", r.stdout)
        # in the block itself, a literal value against a literal reference
        b = self.block("qemu-system-x86_64 -icount shift=2,rr=record,rrfile=a.bin,align=on", name="lit.sh",
                       refs=("shift=auto,rr=record,rrfile=a.bin",))
        self.assertEqual(self.run_block(b).returncode, 1, "A5: a literal icount with an added item")

    def test_a5_accepts_a_change_of_the_variable_only(self):
        b = self.block("qemu-system-x86_64 -icount shift=2,rr=record,rrfile=a.bin -monitor none >/dev/null || true",
                       refs=("shift=auto,rr=record,rrfile=a.bin",))
        r = self.run_block("--check-only", b)
        self.assertEqual(r.returncode, 0, "A5: " + r.stdout)
        self.assertIn("icount shift=2,rr=record,rrfile=a.bin matches a reference (only shift may differ)", r.stdout)

    def test_a5_pass_through_needs_a_checked_assignment(self):
        b = self.block("bash ~/bin/rr.sh x", used="#!/bin/bash\nqemu -icount \"$icount\"\n")
        r = self.run_block(b)
        self.assertEqual(r.returncode, 1, "A5: an unchecked $icount pass-through was accepted")
        self.assertIn("assigns no icount=", r.stdout)

    def test_a5_icount_without_a_reference_and_bad_headers(self):
        b = self.block("qemu -icount shift=2", refs=(), var=None)
        self.assertEqual(self.run_block(b).returncode, 1, "A5: icount with no reference")
        for i, t in enumerate(["0", "x", "90000"]):
            b = self.block("true", name="t%d.sh" % i, timeout=t)
            self.assertEqual(self.run_block(b).returncode, 1, "A5: timeout %r accepted" % t)
        b = self.block("true", name="v.sh", var=None)
        self.assertEqual(self.run_block(b).returncode, 1, "A5: refs without icount-var")
        b = self.block("bash ~/bin/rr.sh", name="u.sh", used=USED % (REF_REC, REF_REP))
        with open(self.used, "a") as f:
            f.write("# changed after the block was written\n")
        r = self.run_block(b)
        self.assertEqual(r.returncode, 1, "A5: a used file with another hash")
        self.assertIn("the block declares", r.stdout)

    def test_a5_runs_a_listed_harmless_block(self):
        b = self.block('echo "harmless $(pwd)" > "$HOME/ran.txt"; echo "self=$0"; bash ~/bin/rr.sh Sn2q; '
                       'read -r x && echo "stdin gave $x" || echo "no stdin"', used=USED % (REF_REC, REF_REP))
        # data on run-block's own stdin must not reach the block (it runs with stdin from /dev/null)
        r = self.s.run("run-block.sh", b, input="secret line\n")
        self.assertEqual(r.returncode, 0, "A5: " + r.stdout + r.stderr)
        with open(os.path.join(self.s.home, "ran.txt")) as f:
            self.assertEqual(f.read(), "harmless %s\n" % self.s.repo, "A5: not run from the repository root")
        self.assertIn("blockcheck: PASS", r.stdout)
        self.assertIn("-icount passes $icount through", r.stdout)
        self.assertIn("icount values checked: 2", r.stdout)
        self.assertIn("no stdin", r.stdout, "A5: the block read run-block's stdin")
        self.assertNotIn("stdin gave", r.stdout)
        self.assertRegex(r.stdout, r"self=\S*/build/run-block/[0-9a-f]{64}\.sh\n", "A5: the checked copy was not the one run")
        self.assertIn("run-block: block exit=0", r.stdout)
        logs = [n for n in os.listdir(os.path.join(self.s.repo, "build", "run-block")) if n.endswith(".log")]
        self.assertEqual(len(logs), 1)

    def test_a5_a_failing_block_and_the_timeout(self):
        b = self.block("exit 7", name="f.sh")
        r = self.run_block(b)
        self.assertEqual(r.returncode, 1)
        self.assertIn("block exit=7", r.stdout)
        b = self.block("sleep 5", name="slow.sh", timeout="1")
        r = self.run_block(b)
        self.assertIn("block exit=124", r.stdout, "A5: the block's timeout was not applied")

    def test_a5_check_only_runs_nothing(self):
        b = self.block('echo ran > "$HOME/ran.txt"')
        r = self.run_block("--check-only", b)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.s.home, "ran.txt")))


if __name__ == "__main__":
    unittest.main()

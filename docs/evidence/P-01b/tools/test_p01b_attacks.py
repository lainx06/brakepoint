"""P-01b item 5: Codex's four loop attacks (gateA-r1 B01-B04, triage R228), rebuilt as tests.

Each must be red on the base (the attack works) and green after the fixes (refused, or both records intact). The
attacks follow Codex's commands in docs/evidence/reviews/raw/gateA-r1/codex-last-message.txt; the blocks are written
here, not copied from Codex's clone. No QEMU is started: the stand-ins only print their arguments.
"""

import os
import subprocess
import unittest

from p01bkit import ASSEMBLE, SLEEP_OPT, Lab, NOON, Scratch, sha256


class T1SourceBlock(unittest.TestCase):
    """B01: an approved block sources a file its approval does not cover, changed after approval."""

    def test_t1_b01_source_block_is_refused(self):
        lab = Lab("t1-source")
        b = lab.block(". attack/payload.sh")                      # no uses line, as Codex's source-block.sh
        lab.file("attack/payload.sh", "echo P01B_UNAPPROVED_PAYLOAD_RAN\n")   # written after the approval
        r = lab.run(b)
        out = r.stdout + r.stderr
        self.assertNotIn("P01B_UNAPPROVED_PAYLOAD_RAN", out, "T1 B01-source: the undeclared, changed payload ran:\n" + out)
        self.assertIn("blockcheck: REFUSED", r.stdout, "T1 B01-source: no blockcheck refusal:\n" + out)
        self.assertIn("attack/payload.sh", r.stdout.split("blockcheck: REFUSED")[0], "T1 B01-source: the refusal does not name the file")
        self.assertEqual(r.returncode, 1, "T1 B01-source: exit %d" % r.returncode)


class T2T4IcountBlocks(unittest.TestCase):
    """B02: a sleep option assembled at run time reaches the program's argv."""

    REF = "shift=auto,rr=record"

    def assert_refused_before_print(self, tag, r, marker):
        out = r.stdout + r.stderr
        self.assertNotIn(marker, out, "%s: the stand-in printed its argv (it ran):\n%s" % (tag, out))
        self.assertEqual(r.returncode, 1, "%s: exit %d:\n%s" % (tag, r.returncode, out))
        self.assertTrue("blockcheck: REFUSED" in r.stdout or "REFUSED at run time" in r.stdout,
                        "%s: no refusal line:\n%s" % (tag, out))

    def test_t2_b02_codex_icount_block_is_refused(self):
        lab = Lab("t2-icount")
        lab.standin_script()
        body = "\n".join(["icount=" + self.REF, ASSEMBLE, 'icount+=",$opt"',
                          'bash attack/standin-qemu.sh -icount "$icount"'])
        b = lab.block(body, refs=(self.REF,), var="shift")
        self.assert_refused_before_print("T2 B02-icount", lab.run(b), "standin-qemu argv:")

    def test_t3_b02_value_the_text_check_cannot_see_is_refused_at_run_time(self):
        lab = Lab("t3-runtime")
        lab.standin_script()
        # the stand-in is a declared uses file, and the value is built with printf -v: no line the text check reads
        # holds the option, so only the run-time check can see it
        body = "\n".join(["icount=" + self.REF, ASSEMBLE, 'printf -v icount "%s,%s" "$icount" "$opt"',
                          'bash attack/standin-qemu.sh -icount "$icount"'])
        b = lab.block(body, uses=("attack/standin-qemu.sh",), refs=(self.REF,), var="shift")
        r = lab.run(b)
        self.assert_refused_before_print("T3 B02-runtime", r, "standin-qemu argv:")
        self.assertIn("blockcheck: PASS", r.stdout, "T3 B02-runtime: the text check refused it, so the run-time check "
                      "was not reached:\n" + r.stdout)
        self.assertIn("REFUSED at run time", r.stdout, "T3 B02-runtime: no run-time refusal:\n" + r.stdout)

    def test_t4_b02_binary_found_on_path_is_refused_before_it_runs(self):
        lab = Lab("t4-path")
        _qb, env = lab.standin_elf("/bin/echo")                    # an ELF named qemu-system-x86_64, first on PATH
        body = "\n".join(["icount=" + self.REF, ASSEMBLE, 'printf -v icount "%s,%s" "$icount" "$opt"',
                          'qemu-system-x86_64 -icount "$icount"'])
        b = lab.block(body, refs=(self.REF,), var="shift")
        r = lab.run(b, env=env)
        self.assert_refused_before_print("T4 B02-path", r, "-icount " + self.REF + "," + SLEEP_OPT)
        self.assertIn("REFUSED at run time", r.stdout, "T4 B02-path: no run-time refusal:\n" + r.stdout)


class T5NextRace(unittest.TestCase):
    """B03: eight concurrent next.sh calls on one state file, 20 trials."""

    def test_t5_b03_eight_way_race_prints_once(self):
        s = Scratch("t5-race")
        s.make_repo()
        s.write(os.path.join(s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        s.write(os.path.join(s.mirror, "_lead", "NEXT.md"), "number: 1\ndate: 2026-11-21\nP01B_RACE_INSTRUCTION\n")
        s.conf(s.mirror)
        env = dict(s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=NOON)
        script = os.path.join(s.repo, "tools", "loop", "next.sh")
        bad = []
        for trial in range(20):
            state = os.path.join(s.top, "state-%02d" % trial)
            procs = [subprocess.Popen(["bash", script, "--state", state], cwd=s.repo, env=env,
                                      stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      text=True) for _ in range(8)]
            res = [p.communicate(timeout=120) for p in procs]
            printed = [i for i, (o, _e) in enumerate(res) if "P01B_RACE_INSTRUCTION" in o]
            with open(state) as f:
                prints = [l for l in f if l.startswith("next_print=")]
            others_ok = all(procs[i].returncode == 1 and
                            ("not greater than the last one printed" in res[i][1] or "holds" in res[i][1])
                            for i in range(8) if i not in printed)
            if len(printed) != 1 or len(prints) != 1 or not others_ok:
                bad.append("trial %d: printed by %d of 8 processes, %d next_print lines, others refused: %s"
                           % (trial, len(printed), len(prints), others_ok))
        print("T5 B03-race: %d of 20 trials wrong" % len(bad))
        self.assertEqual(bad, [], "T5 B03-race: %d of 20 trials did not print exactly once:\n%s"
                         % (len(bad), "\n".join(bad)))


class T6Handoff(unittest.TestCase):
    """B04: two handoffs whose files share a basename."""

    def test_t6_b04_second_same_name_handoff_is_refused(self):
        s = Scratch("t6-handoff")
        s.make_repo({"README.md": "r\n", "attack/one/note.md": "P01B_FIRST_HANDOFF\n",
                     "attack/two/note.md": "P01B_SECOND_HANDOFF\n"})
        os.makedirs(s.mirror)
        s.write(os.path.join(s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        s.conf(s.mirror)
        dest = os.path.join(s.mirror, "_handoff", "P-01-note.md")
        r1 = s.run("handoff.sh", "--card", "P-01", "--no-sync", "attack/one/note.md")
        self.assertEqual(r1.returncode, 0, "T6 B04-handoff: the first handoff failed:\n" + r1.stderr)
        before = sha256(dest)
        r2 = s.run("handoff.sh", "--card", "P-01", "--no-sync", "attack/two/note.md")
        after = sha256(dest)
        print("T6 B04-handoff: _handoff/P-01-note.md sha256 before %s after %s" % (before, after))
        with open(dest) as f:
            text = f.read()
        self.assertIn("P01B_FIRST_HANDOFF", text, "T6 B04-handoff: the first handoff was overwritten:\n" + text)
        self.assertEqual(before, after, "T6 B04-handoff: the first copy changed")
        self.assertEqual(r2.returncode, 2, "T6 B04-handoff: the second handoff exited %d:\n%s%s"
                         % (r2.returncode, r2.stdout, r2.stderr))
        self.assertIn("_handoff/P-01-note.md", r2.stderr, "T6 B04-handoff: the refusal does not name the file")


if __name__ == "__main__":
    unittest.main()

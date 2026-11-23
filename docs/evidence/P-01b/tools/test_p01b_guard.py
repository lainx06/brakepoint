"""P-01b item 2's guard (plan section 2; R237 Q1) and item 4's extras (plan section 4): T9-T11.

T9 shows the guard leaves what host/qemu-run.sh checks unchanged (PATH, the QEMU it resolves and that file's SHA-256):
the real QEMU is hashed, never run. T10 covers the guard's edges: a passing QEMU-named program runs untraced, the
block's timeout still ends it, processes left behind are killed, SIGPIPE keeps its default, and a guard that can't
start tracing runs nothing (fails closed). T11: handoff.sh's --as and two concurrent same-name handoffs.
"""

import os
import re
import shutil
import signal
import subprocess
import time
import unittest

from loopkit import wait_for
from p01bkit import Lab, Scratch, sha256


class T9LockInputsUnchanged(unittest.TestCase):
    def test_t9_path_and_qemu_identity_are_the_same_under_the_guard(self):
        lab = Lab("t9-lock")
        body = 'echo "path=$PATH"\nq=$(type -P qemu-system-x86_64)\necho "qemu=$q"\nsha256sum "$q"'
        b = lab.block(body)
        r = lab.run(b)
        self.assertEqual(r.returncode, 0, "T9: " + r.stdout + r.stderr)
        plain = subprocess.run(["bash", os.path.join(lab.s.repo, b)], cwd=lab.s.repo, env=lab.s.env,
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        want = [l for l in plain.stdout.splitlines() if l]
        self.assertEqual(len(want), 3, "T9: the plain run printed %r" % want)
        self.assertNotEqual(want[1], "qemu=", "T9: no qemu-system-x86_64 on PATH, so nothing was compared")
        for line in want:
            self.assertIn(line + "\n", r.stdout, "T9: %r differs under run-block:\n%s" % (line, r.stdout))


class T10GuardEdges(unittest.TestCase):
    def test_t10_a_passing_qemu_runs_untraced_and_other_programs_stay_traced(self):
        lab = Lab("t10-detach")
        qb, env = lab.standin_elf("/bin/sleep")
        # R239: only the QEMU pinned in locks/host-tools.lock is detached. So this test pins its stand-in in the scratch
        # repository's lock (changed with the R239 fix, for that reason; T12 covers a QEMU-named program not pinned).
        lab.file("locks/host-tools.lock", "qemu-system-x86_64 sha256=%s version=stand-in\n" % sha256(qb))
        body = "\n".join([
            "qemu-system-x86_64 20 & q=$!",
            "sleep 20 & s=$!",
            'for i in $(seq 200); do [ "$(readlink /proc/$q/exe)" = "%s" ] && [ "$(readlink /proc/$s/exe)" = %s ] '
            "&& break; sleep 0.05; done" % (qb, os.path.realpath("/bin/sleep")),
            "echo \"qemu_$(grep TracerPid /proc/$q/status | tr -d ' \\t')\"",
            "echo \"other_$(grep TracerPid /proc/$s/status | tr -d ' \\t')\"",
            'kill "$q" "$s"; wait'])
        r = lab.run(lab.block(body), env=env)
        # P-01c scope 3, option (a) (R244, R258 Q2): the pinned QEMU is no longer detached; it is traced like every
        # program, so its own children are checked. Changed from TracerPid 0 for that reason.
        self.assertRegex(r.stdout, r"qemu_TracerPid:[1-9][0-9]*\n", "T10 (P-01c (a)): the pinned QEMU-named program "
                         "is not traced:\n" + r.stdout)
        self.assertRegex(r.stdout, r"other_TracerPid:[1-9][0-9]*\n", "T10 detach: other programs are not traced "
                         "(no guard ran):\n" + r.stdout)

    def test_t12_only_the_pinned_qemu_runs_untraced(self):
        """R239: a QEMU-named program whose SHA-256 is not the lock's stays traced by the guard (red on 8801c10)."""
        lab = Lab("t12-pinned")
        qb, env = lab.standin_elf("/bin/sleep")
        body = "\n".join([
            'echo "guard=$PPID"',
            "qemu-system-x86_64 20 & q=$!",
            'for i in $(seq 200); do [ "$(readlink /proc/$q/exe)" = "%s" ] && break; sleep 0.05; done' % qb,
            "echo \"qemu_$(grep TracerPid /proc/$q/status | tr -d ' \\t')\"",
            'kill "$q"; wait'])

        def traced_by(name, lock=None):
            if lock is not None:
                lab.file("locks/host-tools.lock", lock)
            r = lab.run(lab.block(body, name=name), env=env)
            g = re.search(r"guard=(\d+)\n", r.stdout)
            t = re.search(r"qemu_TracerPid:(\d+)\n", r.stdout)
            self.assertTrue(g and t, "T12 %s: no guard or TracerPid line:\n%s" % (name, r.stdout + r.stderr))
            return g.group(1), t.group(1), r.stdout

        guard, tracer, out = traced_by("nolock.sh")
        self.assertEqual(tracer, guard, "T12 no lock: the QEMU-named stand-in ran untraced (TracerPid %s, guard %s):"
                         "\n%s" % (tracer, guard, out))
        guard, tracer, out = traced_by("other.sh", "qemu-system-x86_64 sha256=%s version=x\n" % sha256("/bin/true"))
        self.assertEqual(tracer, guard, "T12 other pin: the stand-in ran untraced (TracerPid %s, guard %s):\n%s"
                         % (tracer, guard, out))
        self.assertIn("QEMU-named programs kept traced (not the pinned binary): 1", out, "T12 other pin: not reported")
        # P-01c scope 3, option (a) (R244, R258 Q2): the pinned stand-in is traced by the guard too, and the verdict
        # counts it as the pinned QEMU traced. Changed from TracerPid 0 and "run untraced" for that reason.
        guard, tracer, out = traced_by("pinned.sh", "# lock\nqemu-system-x86_64 sha256=%s version=x\n" % sha256(qb))
        self.assertEqual(tracer, guard, "T12 pinned (P-01c (a)): the pinned stand-in is not traced by the guard "
                         "(TracerPid %s, guard %s):\n%s" % (tracer, guard, out))
        self.assertIn("pinned QEMU programs traced (locks/host-tools.lock): 1", out, "T12 pinned: not reported")

    def test_t10_the_block_timeout_still_ends_the_block(self):
        lab = Lab("t10-timeout")
        t0 = time.monotonic()
        r = lab.run(lab.block("sleep 5", timeout="1"))
        took = time.monotonic() - t0
        self.assertIn("block exit=124", r.stdout, "T10 timeout: " + r.stdout + r.stderr)
        self.assertLess(took, 30, "T10 timeout: took %.1f s (the kill-after grace was needed)" % took)

    def test_t10_a_process_left_behind_is_killed(self):
        lab = Lab("t10-leftover")
        r = lab.run(lab.block('sleep 30 > /dev/null 2>&1 &\necho "bg=$!"'))
        pid = int(r.stdout.split("bg=", 1)[1].split()[0]) if "bg=" in r.stdout else None
        self.assertIsNotNone(pid, "T10 leftover: " + r.stdout)

        def gone():
            try:
                with open("/proc/%d/stat" % pid) as f:
                    return f.read().split(") ", 1)[1].startswith("Z")
            except FileNotFoundError:
                return True
        try:
            self.assertTrue(wait_for(gone, 10), "T10 leftover: the block's background process %d still runs" % pid)
            self.assertIn("killed 1 process", r.stdout, "T10 leftover: not reported:\n" + r.stdout)
        finally:
            if not gone():
                os.kill(pid, signal.SIGTERM)        # by PID (CLAUDE.md), never pkill

    def test_t10_sigpipe_keeps_its_default(self):
        lab = Lab("t10-sigpipe")
        r = lab.run(lab.block('yes | head -n 1 > /dev/null; echo "ps=${PIPESTATUS[*]}"'))
        self.assertIn("ps=141 0\n", r.stdout, "T10 SIGPIPE: the block's programs inherited an ignored SIGPIPE:\n"
                      + r.stdout + r.stderr)

    def test_t10_tracing_that_cannot_start_runs_nothing(self):
        lab = Lab("t10-failclosed")
        guard = "tools/loop/execguard.py"
        if not os.path.isfile(lab.path(guard)):
            self.fail("T10 fail-closed: %s does not exist (no guard)" % guard)
        # A traced process can't be traced a second time, so the inner guard's tracing fails: it must refuse.
        # The outer guard is run directly, not through run-block.sh: declared as a block's uses file, the guard's own
        # source is refused by the text check, which also reads its messages (they spell -icount; the P-01 lesson of
        # R220). Changed with item 2 for that reason; the two assertions are the ones committed in the red commit.
        b = lab.path(lab.block("true", uses=(guard,)))
        cmd = ["python3", "-I", lab.path(guard), "--block", b, "--",
               "python3", "-I", lab.path(guard), "--block", b, "--", "bash", "-c", "echo P01B_INNER_RAN"]
        r = subprocess.run(cmd, cwd=lab.s.repo, env=lab.s.env, stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=120)
        out = r.stdout + r.stderr
        self.assertNotIn("P01B_INNER_RAN", out, "T10 fail-closed: the inner command ran without tracing:\n" + out)
        self.assertIn("tracing could not start", out, "T10 fail-closed: no refusal from the inner guard:\n" + out)

    def test_t10_there_is_no_switch_to_skip_the_guard(self):
        lab = Lab("t10-noswitch")
        for opt in ("--no-guard", "--unguarded", "--no-trace"):
            r = lab.run(opt, lab.block("true", name="n%s.sh" % opt.strip("-")))
            self.assertEqual(r.returncode, 2, "T10 no switch: %s was accepted" % opt)


class T11Handoff(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("t11-handoff")
        self.s.make_repo({"README.md": "r\n", "docs/evidence/P-01/plan.md": "the plan\n",
                          "attack/one/note.md": "P01B_ONE\n", "attack/two/note.md": "P01B_TWO\n"})
        os.makedirs(self.s.mirror)
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.conf(self.s.mirror)
        self.hdir = os.path.join(self.s.mirror, "_handoff")

    def test_t11_as_gives_another_name(self):
        r = self.s.run("handoff.sh", "--no-sync", "docs/evidence/P-01/plan.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.s.run("handoff.sh", "--no-sync", "--as", "plan-2.md", "docs/evidence/P-01/plan.md")
        self.assertEqual(r.returncode, 0, "T11 --as: " + r.stderr)
        with open(os.path.join(self.hdir, "P-01-plan-2.md")) as f:
            head = f.readline()
        self.assertIn(" source=docs/evidence/P-01/plan.md ", head, "T11 --as: the header lost the source path")
        for bad in ("../x", "a/b", ".x", "", "-x"):
            r = self.s.run("handoff.sh", "--no-sync", "--as", bad, "docs/evidence/P-01/plan.md")
            self.assertEqual(r.returncode, 2, "T11 --as: the name %r was accepted" % bad)

    def test_t11_two_concurrent_same_name_handoffs_one_wins(self):
        script = os.path.join(self.s.repo, "tools", "loop", "handoff.sh")
        bad = []
        for trial in range(10):
            if os.path.isdir(self.hdir):
                assert self.hdir.startswith(self.s.top + os.sep)
                shutil.rmtree(self.hdir)
            procs = [subprocess.Popen(["bash", script, "--card", "P-01", "--no-sync", src], cwd=self.s.repo,
                                      env=self.s.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, text=True)
                     for src in ("attack/one/note.md", "attack/two/note.md")]
            for p in procs:
                p.communicate(timeout=120)
            codes = sorted(p.returncode for p in procs)
            with open(os.path.join(self.hdir, "P-01-note.md")) as f:
                body = f.read().partition("\n\n")[2]
            winner = [i for i, p in enumerate(procs) if p.returncode == 0]
            want = ("P01B_ONE\n", "P01B_TWO\n")[winner[0]] if len(winner) == 1 else None
            if codes != [0, 2] or body != want:
                bad.append("trial %d: exit codes %s, file body %r" % (trial, codes, body))
        self.assertEqual(bad, [], "T11 concurrent: %d of 10 trials wrong:\n%s" % (len(bad), "\n".join(bad)))


if __name__ == "__main__":
    unittest.main()

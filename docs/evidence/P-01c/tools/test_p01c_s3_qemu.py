"""P-01c scope 3 (A1, R244; R258 Q2): the pinned QEMU stays traced, so its own children are checked (option (a)).

C3: a stand-in (C, built here with gcc) named qemu-system-x86_64 and pinned in the scratch repository's own
locks/host-tools.lock (never the repository's lock), as P-01b's T10 pins its stand-in. It prints its argv, forks, and
its child runs `bash <argv[1]>`. At 1887d2d the pinned program was detached, so the child ran an undeclared script and
the guard said PASS (the lead's run, R244). Green: refused at run time, the child's script named.
C3s (R258): the verdict line counts the signals the guard passed on to QEMU programs.
Guard tests: SKIPPED where ptrace is refused.
"""

import os
import re
import subprocess
import unittest

from p01ckit import Lab, need_ptrace, sha256

STANDIN_C = r"""
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>
int main(int argc, char **argv) {
    printf("standin-qemu argv:");
    for (int i = 1; i < argc; i++) printf(" <%s>", argv[i]);
    printf("\n");
    fflush(stdout);
    if (argc < 2) return 0;
    pid_t p = fork();
    if (p == 0) { execl("/bin/bash", "bash", argv[1], (char *)0); _exit(127); }
    int st = 0;
    waitpid(p, &st, 0);
    return WIFEXITED(st) ? WEXITSTATUS(st) : 1;
}
"""


class C3PinnedQemuChildren(unittest.TestCase):
    def setUp(self):
        need_ptrace(self)
        self.lab = Lab("c3-qemu")
        self.lab.payload("P01C_QEMU_CHILD_RAN")
        qbin = os.path.join(self.lab.s.home, "qbin")
        os.makedirs(qbin)
        src = os.path.join(self.lab.s.top, "standin.c")
        self.lab.s.write(src, STANDIN_C)
        self.qemu = os.path.join(qbin, "qemu-system-x86_64")
        r = subprocess.run(["gcc", "-O2", "-o", self.qemu, src], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, "C3: the stand-in did not build: " + r.stderr)
        self.lab.file("locks/host-tools.lock", "qemu-system-x86_64 sha256=%s version=stand-in\n" % sha256(self.qemu))
        self.env = dict(self.lab.s.env, PATH=qbin + os.pathsep + self.lab.s.env.get("PATH", ""))

    def test_c3_the_pinned_qemu_child_is_checked(self):
        r = self.lab.run(self.lab.block('qemu-system-x86_64 "$PWD/attack/payload.sh"'), env=self.env)
        out = r.stdout + r.stderr
        self.assertIn("standin-qemu argv:", out, "C3: the stand-in did not start (not the test's point):\n" + out)
        self.assertNotIn("P01C_QEMU_CHILD_RAN", out, "C3 A1: the pinned QEMU's child ran an undeclared script:\n" + out)
        self.assertIn("REFUSED at run time", r.stdout, "C3 A1: no run-time refusal:\n" + out)
        self.assertIn("payload.sh", r.stdout.split("REFUSED at run time", 1)[-1], "C3: the refusal does not name it")
        self.assertEqual(r.returncode, 1, "C3: exit %d" % r.returncode)

    def test_c3s_signals_passed_on_to_qemu_are_counted(self):
        sleeper = os.path.join(os.path.dirname(self.qemu), "qemu-system-x86_64")
        os.unlink(sleeper)
        with open(os.path.realpath("/bin/sleep"), "rb") as f, open(sleeper, "wb") as g:
            g.write(f.read())
        os.chmod(sleeper, 0o755)
        self.lab.file("locks/host-tools.lock", "qemu-system-x86_64 sha256=%s version=stand-in\n" % sha256(sleeper))
        body = "\n".join([
            "qemu-system-x86_64 20 & q=$!",
            'for i in $(seq 200); do [ "$(readlink /proc/$q/exe)" = "%s" ] && break; sleep 0.05; done' % sleeper,
            'kill -TERM "$q"; wait "$q"; echo "qemu_rc=$?"'])
        r = self.lab.run(self.lab.block(body, name="sig.sh"), env=self.env)
        out = r.stdout + r.stderr
        self.assertIn("qemu_rc=143", r.stdout, "C3s: the signal did not reach the QEMU program:\n" + out)
        m = re.search(r"signals passed on to QEMU programs: (\d+)", r.stdout)
        self.assertTrue(m and int(m.group(1)) >= 1, "C3s: the verdict does not count the signal:\n" + out)


if __name__ == "__main__":
    unittest.main()

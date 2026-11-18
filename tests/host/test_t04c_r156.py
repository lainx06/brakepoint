#!/usr/bin/env python3
"""T-04c R156 (b), OI-6: the isolation probe's own Linux descriptor scan (target/controllers/boundary_probe.c),
fixed the way R147 F-4 fixed lab_fd.h: it lists the open descriptors themselves, not up to the soft limit, and a
scan that cannot list them is reported as failed (`fd_scan rc=-1`, which lab_judge.h's lj_i1_fds makes INCONCLUSIVE).
Run through tests/host/probe_fd_limit_host.c, which includes the real probe and judges its report with the real
lab_judge.h. Each red case's assertion message starts with `R156`. Host only; the QNX scan is unchanged
(docs/evidence/T-04c/qnx-path-check.txt)."""

import os
import re
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
CTRL = os.path.join(REPO, "target", "controllers")


class ProbeHighDescriptor(unittest.TestCase):

    def run_probe(self, extra=()):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        exe = os.path.join(t.name, "probe_fd_limit_host")
        p = subprocess.run(["gcc", "-std=c11", "-O2", "-U_FORTIFY_SOURCE", "-Wall", "-Wextra", "-Werror", "-I",
                            INCLUDE, "-I", CTRL] + list(extra) + ["-o", exe, os.path.join(HERE,
                                                                                          "probe_fd_limit_host.c")],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        p = subprocess.run([exe, os.path.join(t.name, "report.txt")], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stderr

    def test_red_a_descriptor_above_the_soft_limit_is_reported(self):
        out = self.run_probe()
        self.assertIn("boundary_probe: fd_open rc=1000 errno=0\n", out,
                      "R156: the probe must report descriptor 1000, inherited above a soft limit of 64:\n" + out)
        self.assertIn("boundary_probe: fd_scan rc=1 errno=0\n", out, "R156: " + out)
        self.assertRegex(out, r"(?m)^VERDICT FAIL.*inherited_descriptor fd=1000",
                         "R156: lj_i1_fds must FAIL I1 on it, never PASS:\n" + out)

    def test_red_a_scan_that_cannot_list_is_a_failed_scan(self):
        out = self.run_probe(['-DPROBE_FD_HOST_DIR="/nonexistent/fd"'])
        self.assertRegex(out, r"(?m)^boundary_probe: fd_scan rc=-1 errno=[1-9][0-9]*$",
                         "R156: a scan that cannot list its descriptors must report fd_scan rc=-1:\n" + out)
        self.assertRegex(out, r"(?m)^VERDICT INCONCLUSIVE.*fd_scan_failed",
                         "R156: lj_i1_fds must make it INCONCLUSIVE:\n" + out)


if __name__ == "__main__":
    unittest.main()

"""T-21 (R426): ./verify.sh --evidence-only in a terminal. Bash's checkwinsize (on by default) sets LINES and COLUMNS
to the terminal's size after each external command when the shell has a terminal; verify.sh kept its run list in an
array named LINES, so in a terminal its first run-list line became the terminal's height and the run exited 2. These
tests run the script on a pseudo-terminal of 57 rows and 200 columns (Python's pty module, standard library; the
card's `script -qec "stty rows 57 cols 200; ..."` does the same), with its output read from the terminal:
- the harness itself: bash on that terminal sets LINES to 57 after an external command (so a green below is not a
  terminal that never set it);
- the whole run: exit 0, the run list read (no "bad line"), the summary's 8 runs, both planted rows EXPECTED.
Red at the card's base (exit 2, `bad line ... "57"`), green after the rename (docs/evidence/T-21/report.md)."""
import fcntl
import os
import pty
import select
import struct
import subprocess
import termios
import time
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
ROWS, COLS = 57, 200


def run_on_terminal(cmd, timeout):
    """Run cmd with stdin, stdout and stderr on a new pseudo-terminal of ROWS x COLS; return (exit code, output)."""
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    p = subprocess.Popen(cmd, cwd=REPO, stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
    os.close(slave)
    out, end = bytearray(), time.monotonic() + timeout
    try:
        while True:
            if time.monotonic() > end:
                p.kill()
                p.wait()
                raise AssertionError("%r did not end within %d s" % (cmd, timeout))
            r, _, _ = select.select([master], [], [], 1.0)
            if not r:
                continue
            try:
                data = os.read(master, 65536)
            except OSError:          # EIO: every holder of the terminal's other side has closed it
                break
            if not data:
                break
            out += data
        rc = p.wait(timeout=60)
    finally:
        os.close(master)
    return rc, out.decode("utf-8", "replace").replace("\r\n", "\n")


class VerifyInTerminal(unittest.TestCase):
    longMessage = False

    def test_the_terminal_sets_lines(self):
        rc, out = run_on_terminal(["bash", "-c", '/bin/true; printf "LINES=%s\\n" "$LINES"'], 60)
        self.assertEqual((rc, out.strip()), (0, "LINES=%d" % ROWS))

    def test_verify_evidence_only_in_a_terminal(self):
        rc, out = run_on_terminal(["./verify.sh", "--evidence-only"], 1800)
        tail = out[-3000:]
        self.assertNotIn("bad line in docs/verify-runs.txt", out, tail)
        self.assertEqual(rc, 0, tail)
        self.assertIn("verify.sh, evidence-only: 8 committed run(s) were checked again on this computer, without QNX.",
                      out, tail)
        self.assertEqual(out.count(" EXPECTED"), 2, tail)


if __name__ == "__main__":
    unittest.main()

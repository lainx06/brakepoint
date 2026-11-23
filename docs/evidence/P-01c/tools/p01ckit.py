"""P-01c: shared helpers for the P-01c loop tests (process tooling, not lab code).

Each test works in a fixed scratch folder build/p01c-tests/<name>/ (removed and remade per test), with HOME pointed at
a scratch home inside it, as P-01b's p01bkit does (imported, unchanged). Two additions (plan section 9):
  P01C_LOOP_FROM=<a tools/loop folder>  the scratch repositories copy that folder instead of this checkout's
                                        tools/loop/: the red runs use 1887d2d's files this way;
  need_ptrace(test)                     the guard tests call it first: where ptrace is refused the test is SKIPPED
                                        with the reason, never a PASS without the guard.
Every word a loop check refuses is built here from pieces at run time and never spelled in this folder (CLAUDE.md, the
P-01 lesson of R220).
"""

import ctypes
import importlib.util
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.realpath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "docs", "evidence", "P-01b", "tools"))
import p01bkit  # noqa: E402  (P-01b's helper, unchanged; it puts P-01's loopkit on the path)
import loopkit  # noqa: E402

from p01bkit import NOON, sha256  # noqa: E402,F401  (re-exported for the tests)

if os.environ.get("P01C_LOOP_FROM"):
    loopkit.LOOP = os.path.realpath(os.environ["P01C_LOOP_FROM"])
LOOP = loopkit.LOOP
SCRATCH_TOP = os.path.join(ROOT, "build", "p01c-tests")

# The words, built from pieces.
SOURCE = "so" + "urce"
EVAL = "ev" + "al"
RCFILE = "--rc" + "file"
INITFILE = "--init" + "-file"
BASH_ENV = "BASH" + "_ENV"
FUNC_PREFIX = "BASH" + "_FUNC_"


class Scratch(loopkit.Scratch):
    """loopkit.Scratch under build/p01c-tests/."""

    def __init__(self, name):  # pylint: disable=super-init-not-called
        assert name and "/" not in name and name not in (".", "..")
        os.makedirs(SCRATCH_TOP, exist_ok=True)
        self.top = os.path.join(SCRATCH_TOP, name)
        assert self.top.startswith(SCRATCH_TOP + os.sep)
        if os.path.lexists(self.top):
            shutil.rmtree(self.top)
        os.makedirs(self.top)
        self.home = os.path.join(self.top, "home")
        self.repo = os.path.join(self.top, "repo")
        self.mirror = os.path.join(self.top, "mirror")
        os.makedirs(self.home)
        os.makedirs(self.repo)
        self.env = loopkit.clean_env(self.home)


class Lab(p01bkit.Lab):
    """p01bkit.Lab (a scratch repository, a mirror with APPROVED.txt, the noon clock) under build/p01c-tests/."""

    def __init__(self, name):  # pylint: disable=super-init-not-called
        self.s = Scratch(name)
        self.s.make_repo()
        os.makedirs(os.path.join(self.s.mirror, "_lead"))
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.conf(self.s.mirror)
        self.approved = os.path.join(self.s.mirror, "_lead", "APPROVED.txt")
        self.s.write(self.approved, "# the lead's list\n")
        self.s.env.update(CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=NOON)

    def payload(self, marker, rel="attack/payload.sh"):
        return self.file(rel, "#!/bin/bash\necho %s\n" % marker, 0o755)


def mirror_scratch(name, files=None):
    """A Scratch with a repository (files) and an empty mirror named in its conf file."""
    s = Scratch(name)
    s.make_repo(files)
    os.makedirs(s.mirror)
    s.write(os.path.join(s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
    s.conf(s.mirror)
    return s


_PTRACE = []


def ptrace_error():
    """None if a child can be traced here (the probe of P-01b's plan, F1), else the reason."""
    if _PTRACE:
        return _PTRACE[0]
    libc = ctypes.CDLL(None, use_errno=True)
    libc.ptrace.restype = ctypes.c_long
    libc.ptrace.argtypes = [ctypes.c_long, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p]
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(r)
        rc = libc.ptrace(0, 0, None, None)
        os.write(w, b"ok" if rc == 0 else b"errno %d" % ctypes.get_errno())
        os._exit(0)
    os.close(w)
    with os.fdopen(r, "rb") as f:
        got = f.read().decode()
    os.waitpid(pid, 0)
    _PTRACE.append(None if got == "ok" else "PTRACE_TRACEME %s" % (got or "gave no answer"))
    return _PTRACE[0]


def need_ptrace(test):
    why = ptrace_error()
    if why:
        test.skipTest("SKIPPED: ptrace refused here (%s): a guard test, run it outside the sandbox" % why)


def blockcheck():
    """The blockcheck module of the loop files under test (LOOP)."""
    spec = importlib.util.spec_from_file_location("blockcheck_p01c", os.path.join(LOOP, "blockcheck.py"))
    bc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bc)
    return bc


def body_of(handoff_file):
    """(header line, the bytes after the header) of a _handoff copy."""
    with open(handoff_file, "rb") as f:
        data = f.read()
    head, _, rest = data.partition(b"\n")
    return head.decode("utf-8", "replace"), rest[1:] if rest.startswith(b"\n") else rest

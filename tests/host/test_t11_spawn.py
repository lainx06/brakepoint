"""T-11 step 3b (docs/evidence/T-11/plan.md Q-P5 "R352 D, the spawn read-back"; R366): lab_spawn_readback compares
the flags exactly and, under an enforced policy, the type id with the id of the type asked for, looked up with
secpol_resolve_name(NULL, name, 0). lab_spawn.h is QNX code: tests/host/t11_spawn_host.c drives it with the
test-only stand-ins tests/host/stub_qnx/spawn.h and secpol/secpol.h first on the include path, and its own dlopen and
dlsym, so each attribute the getters return is planted.

P1 the table below (each row: what the getters return against what was set, and the expected lines). P2 the callers
name the type: runner.c's start_child and start_hog, ham_setup.c's spawn_checked. M5 P2's check fails on planted
copies. Each failure message starts with its tag. The stand-ins cover only the getters the header calls; the QNX
build and the blocks' spawns are the target's check (UNVERIFIED here).
"""

import os
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
STUB = os.path.join(REPO, "tests", "host", "stub_qnx")
DRIVER = os.path.join(REPO, "tests", "host", "t11_spawn_host.c")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
HAM_SETUP = os.path.join(REPO, "target", "runner", "ham_setup.c")
EXE = {}
RES = "RESOLVE name=ctl_t flags=0 handle=null"
INVALID = "0xffffffff"
# (row, argv: XF_SET XF_READ TYPE_WANTED ENFORCED TID RESOLVED LIB [TYPEID_FAILS], expected lines); the stand-in's
# flags: SETPGROUP 0x01, SETSIGMASK 0x02, SETCRED 0x04, SETSCHEDULER 0x08, SETSCHEDPARAM 0x10, SETTYPEID 0x20
TABLE = (
    ("exact flags, no type", ("0x05", "0x05", "0", "0", "0", "0", "0"), ["OK"]),
    ("every attribute's flag, read back equal", ("0x1f", "0x1f", "0", "0", "0", "0", "0"), ["OK"]),
    ("an extra flag read back", ("0x05", "0x07", "0", "0", "0", "0", "0"), ["REFUSED xflags"]),
    ("a flag set but not read back", ("0x05", "0x01", "0", "0", "0", "0", "0"), ["REFUSED xflags"]),
    ("enforced: the id asked for", ("0x05", "0x25", "1", "1", "7", "7", "1"), [RES, "OK"]),
    ("enforced: SETTYPEID in the flags set too", ("0x25", "0x25", "1", "1", "7", "7", "1"), [RES, "OK"]),
    ("enforced: another nonzero id", ("0x05", "0x25", "1", "1", "8", "7", "1"), [RES, "REFUSED typeid"]),
    ("enforced: the name resolves to SECPOL_INVALID_TYPE", ("0x05", "0x25", "1", "1", "7", INVALID, "1"),
     [RES, "REFUSED typeid"]),
    ("enforced: libsecpol does not load", ("0x05", "0x25", "1", "1", "7", "7", "0"), ["REFUSED typeid"]),
    ("enforced: SETTYPEID missing", ("0x05", "0x05", "1", "1", "7", "7", "1"), [RES, "REFUSED typeid"]),
    ("enforced: type id 0", ("0x05", "0x25", "1", "1", "0", "0", "1"), [RES, "REFUSED typeid"]),
    ("enforced: gettypeid fails", ("0x05", "0x25", "1", "1", "7", "7", "1", "1"), [RES, "REFUSED typeid"]),
    ("no type asked for, SETTYPEID read back", ("0x05", "0x25", "0", "1", "7", "7", "1"), ["REFUSED typeid"]),
    ("no type asked for, not enforced, SETTYPEID read back", ("0x05", "0x25", "0", "0", "7", "7", "0"),
     ["REFUSED typeid"]),
    ("a type asked for, not enforced, no SETTYPEID", ("0x05", "0x05", "1", "0", "0", "0", "0"), ["OK"]),
    ("a type asked for, not enforced, SETTYPEID and any id", ("0x05", "0x25", "1", "0", "9", "0", "0"), ["OK"]),
)
CALLERS = (
    ("runner start_child", RUNNER, "    want.type_wanted = restricted && type != NULL;\n"
                                   "    want.type_name = type;   /* T-11 (R352 D) */\n"),
    ("runner start_hog", RUNNER, "    hw.type_wanted = 1;\n    hw.type_name = LAB_HOG_TYPE;   /* T-11 (R352 D) */\n"),
    ("ham_setup spawn_checked", HAM_SETUP, "    want.type_wanted = type != NULL;\n"
                                           "    want.type_name = type;   /* T-11 (R352 D) */\n"),
)


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    out = os.path.join(TMP.name, "t11_spawn_host")
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", STUB, "-I", INCLUDE, "-o",
                        out, DRIVER], capture_output=True, text=True, timeout=120)
    EXE["exe"] = out if r.returncode == 0 else None
    errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
    EXE["err"] = errs[0].replace(REPO + os.sep, "")


def tearDownModule():
    TMP.cleanup()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def caller_problems(texts):
    p = []
    for name, path, line in CALLERS:
        if texts[path].count(line) != 1:
            p.append("P2: %s does not name the type it asks for (want.type_name), once" % name)
    return p


class TestReadback(unittest.TestCase):
    longMessage = False

    def test_p1_table(self):
        self.assertIsNotNone(EXE["exe"], "P1: the driver did not build: %s" % EXE["err"])
        for row, argv, want in TABLE:
            with self.subTest(row=row):
                r = subprocess.run([EXE["exe"]] + list(argv), capture_output=True, text=True, timeout=60)
                self.assertEqual(r.stdout.splitlines(), want, "P1: %s: got %s" % (row, r.stdout.splitlines()))
                self.assertEqual(r.returncode, 0 if want[-1] == "OK" else 1, "P1: %s: exit %d" % (row, r.returncode))

    def test_p2_callers_name_the_type(self):
        texts = {RUNNER: read(RUNNER), HAM_SETUP: read(HAM_SETUP)}
        self.assertEqual(caller_problems(texts), [], "P2: %s" % caller_problems(texts))

    def test_m5_p2_fails_on_planted_copies(self):
        texts = {RUNNER: read(RUNNER), HAM_SETUP: read(HAM_SETUP)}
        for name, path, line in CALLERS:
            with self.subTest(caller=name):
                planted = dict(texts)
                planted[path] = texts[path].replace(line, line.split("\n")[0] + "\n", 1)
                self.assertNotEqual(planted[path], texts[path], "M5: %s: the planted copy changed nothing" % name)
                self.assertTrue(any(name in x for x in caller_problems(planted)), "M5: %s passes P2" % name)


if __name__ == "__main__":
    unittest.main()

"""T-12 step 7, A7 (R384 item 6, R375 T11-03; plan section 6, "Cross-checks"): r7-hash-edit. A row whose RUN line's
scenario_sha256 differs from its SCENARIO line's sha256 is refused by checker8's row gate (checker8/evidence_in.py,
read_row), so every rule of the row is INCONCLUSIVE (checker8/check.py blocked; class Refused of
tests/host/test_t12_independence.py shows a row-gate refusal gives that result, R389 item 1). On both forms: a
committed-form row (row C1 of tests/host/checker_lab.py's made-up lab run) and a 2D row
(target/tests/fixtures2d/d-aisle.scn, its section made by tests/host/sim_section2d_host.c in a made-up one-row run).
Each row is read first as made (the row gate takes it), then with RUN's scenario_sha256 replaced by another committed
fixture's (target/tests/fixtures/f1.scn's), the only change. A7's second part, that no checker, reader or card script
decides a file's admission with scenario_check (R384 item 7), is docs/evidence/T-12/a7_scenario_check.py. Each
failure message starts with its tag (CLAUDE.md, T-04c).
"""

import hashlib
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
HOST = os.path.join(REPO, "host")
CHECKER8 = os.path.join(REPO, "checker8")
FIX2D = os.path.join(REPO, "target", "tests", "fixtures2d")
OTHER = os.path.join(REPO, "target", "tests", "fixtures", "f1.scn")
CONTROLLER_SHA = "c" * 64
SIMD_SHA = "d" * 64
TMP = None
EXE = {}
M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    EXE["section"] = os.path.join(TMP.name, "sim_section2d_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I",
                    os.path.join(REPO, "target", "include"), "-o", EXE["section"],
                    os.path.join(HERE, "sim_section2d_host.c")], check=True, capture_output=True, timeout=120)
    for path in (HOST, HERE):
        if path not in sys.path:
            sys.path.insert(0, path)
    M["v8"] = load("t12_cross_evidence_in", os.path.join(CHECKER8, "evidence_in.py"))
    M["e8"] = load("t12_cross_evidence8", os.path.join(HOST, "evidence8.py"))
    M["cl"] = importlib.import_module("checker_lab")
    M["th"] = M["v8"].load_thresholds()


def tearDownModule():
    TMP.cleanup()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def edit_run(text, label, new_sha):
    """text with runner.<label>'s RUN line's scenario_sha256 value replaced; (text, the old value)."""
    begin = text.index("=== CRASHLAB BEGIN runner.%s\n" % label)
    start = text.index("\nRUN ", begin) + 1
    end = text.index("\n", start)
    tokens = text[start:end].split(" ")
    keys = [t.split("=", 1)[0] for t in tokens]
    assert keys.count("scenario_sha256") == 1, keys
    i = keys.index("scenario_sha256")
    old = tokens[i].split("=", 1)[1]
    tokens[i] = "scenario_sha256=" + new_sha
    return text[:start] + " ".join(tokens) + text[end:], old


def committed_row():
    """(serial.log text, manifest text, label, scenario file) of checker_lab's made-up lab run, row C1."""
    files = M["cl"].lab_run_files()
    return files["serial.log"], files["deploy-manifest.txt"], "C1", None


def made_2d_row():
    """(serial.log text, manifest text, label, scenario file) of a made-up one-row run of d-aisle.scn."""
    scn = os.path.join(FIX2D, "d-aisle.scn")
    ent = os.path.join(TMP.name, "none.ent")
    with open(ent, "w", encoding="ascii") as f:
        f.write("")
    p = subprocess.run([EXE["section"], "section", scn, ent, "R"], capture_output=True, text=True, timeout=300)
    lines = p.stdout.split("\n")[:-1]
    assert lines and lines[0] == "=== CRASHLAB BEGIN simd.R", (p.returncode, p.stderr[:200])
    s = sha(scn)
    text = "\n".join([
        "=== CRASHLAB BEGIN runner.R",
        "RUN scenario=d-aisle.scn scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s "
        "fault=none at_tick=none args=0" % (s, CONTROLLER_SHA, SIMD_SHA),
        "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
        "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0",
        "EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
        "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
        "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0",
        "=== CRASHLAB END runner.R rc=0"] + lines + ["=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/d-aisle.scn\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (s, CONTROLLER_SHA,
                                                                                           SIMD_SHA)
    return text, man, "R", FIX2D


def read(text, man, label, fixtures):
    """("ok", row) or ("refused", reason) from checker8's row gate."""
    v8 = M["v8"]
    try:
        return "ok", v8.read_row(M["e8"].parse(text, test_owner="lab_test"), man, label, M["th"],
                                 fixtures or v8.FIXTURE_DIRS)
    except v8.Refused as e:
        return "refused", str(e)


class HashEdit(unittest.TestCase):
    longMessage = False

    def check(self, form, made):
        text, man, label, fixtures = made
        got = read(text, man, label, fixtures)
        self.assertEqual(got[0], "ok", "T12-A7-r7-hash-edit %s: the row as made is refused: %s" % (form, got[1]))
        row = got[1]
        other = sha(OTHER)
        self.assertNotEqual(other, row["scenario_sha256"], "T12-A7-r7-hash-edit %s: the other fixture is the row's" %
                            form)
        edited, old = edit_run(text, label, other)
        self.assertEqual(old, row["scenario_sha256"], "T12-A7-r7-hash-edit %s: RUN's value was not SCENARIO's" % form)
        got = read(edited, man, label, fixtures)
        want = "runner.%s: RUN names scenario %s (%s), the section ran %s (%s)" % (
            label, row["scenario"], other[:12], row["scenario"], old[:12])
        self.assertEqual(got, ("refused", want), "T12-A7-r7-hash-edit %s: %r, expected the refusal %r" % (
            form, got[1] if got[0] == "refused" else "a row", want))

    def test_r7_hash_edit_committed_form(self):
        self.check("committed form", committed_row())

    def test_r7_hash_edit_2d_form(self):
        self.check("2D form", made_2d_row())


if __name__ == "__main__":
    unittest.main()

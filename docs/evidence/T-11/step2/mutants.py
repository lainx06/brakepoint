#!/usr/bin/env python3
"""T-11 step 2 (plan "Steps after the ruling" 2; Q-P3, Q-P4, D7.4): eighteen mutants of the core's new code (and two of
its contract-4 code), each run against its named tests of tests/host/test_t11_motor.py on a copy under
build/t11/mutants/ (CLAUDE.md lessons T-04c: a mutant counts only if its named test runs; T-07 M2, M3: each change
is anchored on text that occurs once; T-01 M5: every condition a check claims to test is shown failing once). simd.c's
checks have their own mutants inside tests/host/test_t11_simd_source.py (M1, M2). The form is
docs/evidence/T-17/step2/mutants.py's, with T-11's mutants, paths and tags. Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-11/step2/mutants.py

For the control and for each mutant: a fresh copy (target/, tests/host/) under build/t11/mutants/<name> (a fixed
path, emptied first); the mutant's edits, each refused unless its old text occurs exactly once in its file; then each
named test by itself in the copy, `python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t
tests/host -p <module> -k <Class.method>`, environment PATH, HOME and TMPDIR only (the test reads the core at ebb52d2
from git, which finds the repository from the copy's folder). Each test builds its drivers with gcc into a fresh
temporary folder, so every run is a clean build.
  control  every named test, on the unmutated copy: each must run and pass (`... ok`, OK);
  mutant   each of its named tests must run and fail: at least one FAIL block for that method whose AssertionError
           line starts with the named tag; an ERROR (a driver that does not build, a crash) is not a catch.
Prints the copy's mutated file's sha256 and, per run, the command, the result lines, the first FAIL message (cut at
200 characters) and its verdict. Last line: MUTANTS=PASS|FAIL caught=<n>/18 control=ok|FAIL; exit 0 PASS, 1 FAIL."""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t11", "mutants")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), "TMPDIR": os.environ.get("TMPDIR", "")}
CORE = "target/include/sim_core.h"
SCN = "target/include/sim_scenario.h"
M = "test_t11_motor.py"
W1 = (M, "TestWriteOrder.test_w1_1d", "W1")
W2 = (M, "TestWriteOrder.test_w2_2d", "W2")
W5 = (M, "TestWriteOrder.test_w5_accepts", "W5")
S1 = (M, "TestStatus3.test_s1_fields", "S1")
E1 = (M, "TestEvents3.test_e1_yaw_after_each_event_over_a_wrapped_ring", "E1")
E2 = (M, "TestEvents3.test_e2_fewer_than_64", "E2")
C1 = (M, "TestContract4.test_c1_sixteen_bytes_is_size", "C1")
C2 = (M, "TestContract4.test_c2_contract4_bytes_equal_the_old_core", "C2")
N1 = (M, "TestScan.test_n1_header_beam16_and_latency", "N1")
N2 = (M, "TestScan.test_n2_ranges_are_the_reported_scan", "N2")
A1 = (M, "TestRules.test_a1_attached_only_in_a_contract5_2d_run", "A1")
P1 = (M, "TestRules.test_p1_prefix_grammar", "P1")
K1 = (M, "TestRules.test_k1_client_line_for_the_scan", "K1")
K2 = (M, "TestRules.test_k2_launch_prints_the_prefix", "K2")
D1 = (M, "TestRules.test_d1_sizes", "D1")

MUTANTS = (
    ("m-w1", "a contract-5 write of 17 bytes passes the size check", CORE,
     [("    if (nbytes != sizeof(struct sim_motor_cmd) && nbytes != sizeof(struct sim_motor_cmd2)) {",
       "    if (nbytes != sizeof(struct sim_motor_cmd) && nbytes != sizeof(struct sim_motor_cmd2)"
       " && nbytes != 17u) {")],
     [W1, W2]),
    ("m-w2", "a 16-byte command of any version is taken as version 2", CORE,
     [("    c.version = c2->version == SIM_MOTOR_VERSION2 ? (uint16_t)SIM_MOTOR_VERSION : (uint16_t)0;",
       "    c.version = (uint16_t)SIM_MOTOR_VERSION;")], [W1, W2]),
    ("m-w3", "a version-1 command keeps the previous yaw rate", CORE,
     [("    memcpy(&c, buf, sizeof c);\n    return sim_rule_cmd_apply_yaw(s, &c, 0);",
       "    memcpy(&c, buf, sizeof c);\n    return sim_rule_cmd_apply_yaw(s, &c, s->cmd_w_mrad_s);")], [W5]),
    ("m-s1", "status 3's heading is not copied", CORE, [("        out->heading = s->theta;\n", "")], [S1]),
    ("m-s2", "status 3's age_max_ticks is 0", CORE, [("    out->age_max_ticks = s->sc.lidar_latency_ticks;\n", "")],
     [S1]),
    ("m-e1", "events 3 gives each event the yaw rate before it", CORE,
     [("? s->ev_cmd_w[(first + i + 1) % SIM_MOTOR_EVENT_RING] :",
       "? s->ev_cmd_w[(first + i) % SIM_MOTOR_EVENT_RING] :")],
     [E1, E2]),
    ("m-e2", "sim_record keeps no yaw rate", CORE,
     [("    s->ev_cmd_w[s->evlog.total % SIM_MOTOR_EVENT_RING] = s->cmd_w_mrad_s;   /* T-11: for sim_events3_copy */\n",
       "")], [E1, E2]),
    ("m-n1", "the scan reports the true scan", CORE,
     [("s->rec2d != NULL ? s->rec2d[s->tick].rep_mm[i] : SIM_SCAN_MAX_MM;",
       "s->rec2d != NULL ? s->rec2d[s->tick].true_mm[i] : SIM_SCAN_MAX_MM;")], [N1, N2]),
    ("m-n2", "the scan is always valid", CORE, [("        r->valid = t->rep_valid;", "        r->valid = 1u;")], [N1]),
    ("m-a1", "the scan is attached in a contract-5 run of the 1D form", CORE,
     [("    return sc->contract_version == 5u && sc->plant_2d != 0u;",
       "    return sc->contract_version == 5u;")], [A1]),
    ("m-p1", "a prefix part of 17 characters", CORE, [("        if (++len > 16u) {", "        if (++len > 17u) {")],
     [P1]),
    ("m-p2", "a prefix of five parts", CORE,
     [("    return n >= 2 && len > 0 && parts >= 1 && parts <= 4;",
       "    return n >= 2 && len > 0 && parts >= 1 && parts <= 5;")], [P1]),
    ("m-k1", "a CLIENT line for the scan prints device=?", CORE,
     [('e->device == SIM_DEV_LOG ? "log" : e->device == SIM_DEV_SCAN ? "scan" : "?",',
       'e->device == SIM_DEV_LOG ? "log" : "?",')], [K1]),
    ("m-k2", "LAUNCH prints SIM_DEV_PREFIX whatever the prefix", CORE,
     [('"LAUNCH prefix=%s contract=%u plant=%s\\n", s->prefix != NULL ? s->prefix : SIM_DEV_PREFIX,',
       '"LAUNCH prefix=%s contract=%u plant=%s\\n", SIM_DEV_PREFIX,')], [K2]),
    ("m-d1", "a line that starts with contract_version=5 counts as the line", SCN,
     [("        if (end - pos == w && memcmp(buf + pos, want, w) == 0) {",
       "        if (end - pos >= w && memcmp(buf + pos, want, w) == 0) {")], [D1]),
    ("m-d2", "the 16384-byte limit is 32768", SCN,
     [("    if (len > SIM_SCENARIO_V5_MAX_BYTES) {", "    if (len > SIM_SCENARIO_V5_MAX_BYTES * 2u) {")], [D1]),
    ("m-c1", "a contract-4 write of 16 bytes passes the size check (version 4's own rule)", CORE,
     [("    if (nbytes != sizeof(struct sim_motor_cmd)) {",
       "    if (nbytes != sizeof(struct sim_motor_cmd) && nbytes != 16u) {")], [C1, C2]),
    ("m-c2", "the version-2 status's mode moves in a contract-5 run (version 4's own reply)", CORE,
     [("    out->mode = s->mode;", "    out->mode = s->mode + (s->sc.contract_version == 5u);")], [C2]),
)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def copy(name):
    root = os.path.join(OUT, name)
    if os.path.lexists(root):
        shutil.rmtree(root)
    os.makedirs(os.path.join(root, "tests"))
    shutil.copytree(os.path.join(REPO, "target"), os.path.join(root, "target"))
    shutil.copytree(os.path.join(REPO, "tests", "host"), os.path.join(root, "tests", "host"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    return root


def run_test(root, test):
    module, method, tag = test
    cmd = [sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
           "tests/host", "-t", "tests/host", "-p", module, "-k", method]
    p = subprocess.run(cmd, capture_output=True, env=ENV, cwd=root, timeout=3000, stdin=subprocess.DEVNULL)
    text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    print("  $ python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p %s -k %s"
          % (module, method))
    short = method.split(".")[1]
    ran = re.search(r"^Ran (\d+) tests? in", text, re.M)
    passed = re.search(r"^%s \(\S+\) \.\.\. ok$" % re.escape(short), text, re.M) is not None
    fails = re.findall(r"^FAIL: %s \(\S+\)[^\n]*\n-+\n(?:.*\n)*?AssertionError: ([^\n]*)" % re.escape(short), text,
                       re.M)
    errors = re.findall(r"^ERROR: (\S+)", text, re.M)
    print("    exit %d, ran %s, %s, FAIL blocks %d, ERROR blocks %d" % (
        p.returncode, ran.group(1) if ran else "?", "ok" if passed else "not ok", len(fails), len(errors)))
    tagged = [f for f in fails if f.startswith(tag + ":")]
    if fails:
        print("    first FAIL message: %s" % fails[0][:200])
        print("    FAIL blocks with the named tag %r: %d" % (tag, len(tagged)))
    return {"ran": ran is not None and int(ran.group(1)) >= 1, "ok": passed and p.returncode == 0,
            "caught": p.returncode != 0 and not errors and len(tagged) >= 1}


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("mutants: refusing: a GIT_* variable is set (R43)")
        return 2
    if not ENV["TMPDIR"] or not os.path.isdir(ENV["TMPDIR"]):
        print("mutants: refusing: TMPDIR is not a folder")
        return 2
    for p in (CORE, SCN):
        print("mutants: working tree %s sha256 %s" % (p, sha(os.path.join(REPO, p))))
    named = sorted({t for m in MUTANTS for t in m[4]})
    root = copy("control")
    print("control: the unmutated copy, every named test")
    control = all(run_test(root, t)["ok"] for t in named)
    print("control: %s" % ("ok" if control else "FAIL"))
    caught = 0
    for name, what, path, edits, tests in MUTANTS:
        root = copy(name)
        f = os.path.join(root, path)
        text = open(f, encoding="utf-8").read()
        for old, new in edits:
            if text.count(old) != 1:
                print("%s: refusing: its old text occurs %d times in %s: %r" % (name, text.count(old), path, old))
                return 2
            text = text.replace(old, new)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("%s (%s): %s sha256 %s" % (name, what, path, sha(f)))
        res = [run_test(root, t) for t in tests]
        ok = all(r["ran"] and r["caught"] for r in res)
        caught += ok
        print("%s: %s by %s" % (name, "CAUGHT" if ok else "NOT CAUGHT", ", ".join("%s %s" % (t[0][:-3], t[1])
                                                                                  for t in tests)))
    good = control and caught == len(MUTANTS)
    print("MUTANTS=%s caught=%d/%d control=%s" % ("PASS" if good else "FAIL", caught, len(MUTANTS),
                                                  "ok" if control else "FAIL"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""T-11 step 3b (plan Q-P5: the reader, the snapshot, R352 D, R352 E1): thirteen mutants of step 3b's new header
code, each run against its named tests on a copy under build/t11/mutants3b/ (CLAUDE.md lessons T-04c: a mutant counts
only if its named test runs; T-07 M2, M3: each change is anchored on text that occurs once; T-01 M5: every condition a
check claims to test is shown failing once). runner.c's and ham_setup.c's lines have their planted copies inside the
tests (M2-M5). The form is docs/evidence/T-11/step2/mutants.py's, with step 3b's mutants, paths and tags. Throwaway
evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-11/step3b/mutants.py

For the control and for each mutant: a fresh copy (target/, tests/host/) under build/t11/mutants3b/<name> (a fixed
path, emptied first); the mutant's edits, each refused unless its old text occurs exactly once in its file; then each
named test by itself in the copy, `python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t
tests/host -p <module> -k <Class.method>`, environment PATH, HOME and TMPDIR only. Each test builds its driver with
gcc into a fresh temporary folder, so every run is a clean build.
  control  every named test, on the unmutated copy: each must run and pass (`... ok`, OK);
  mutant   each of its named tests must run and fail: at least one FAIL block for that method whose AssertionError
           line starts with the named tag; an ERROR (a driver that does not build, a crash) is not a catch.
Prints the copy's mutated file's sha256 and, per run, the command, the result lines, the first FAIL message (cut at
200 characters) and its verdict. Last line: MUTANTS=PASS|FAIL caught=<n>/13 control=ok|FAIL; exit 0 PASS, 1 FAIL."""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t11", "mutants3b")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), "TMPDIR": os.environ.get("TMPDIR", "")}
SNAP = "target/include/run_snapshot.h"
RF = "target/include/run_faults.h"
SPAWN = "target/include/lab_spawn.h"
LAUNCH = "target/include/run_launch.h"
N1 = ("test_t11_snapshot.py", "TestSnapshot.test_n1_snapshot", "N1")
N3 = ("test_t11_snapshot.py", "TestSnapshot.test_n3_read_back_differs", "N3")
N4 = ("test_t11_snapshot.py", "TestSnapshot.test_n4_read_head", "N4")
R1 = ("test_t11_reader.py", "TestSameReason.test_r1_each_rule_same_reason", "R1")
R2 = ("test_t11_reader.py", "TestSameReason.test_r2_valid_files_accepted", "R2")
R4 = ("test_t11_reader.py", "TestSameReason.test_r4_key_lists", "R4")
P1 = ("test_t11_spawn.py", "TestReadback.test_p1_table", "P1")
E1 = ("test_t11_launch.py", "TestBehaviour.test_e1_63_earlier_new_last", "E1")

MUTANTS = (
    ("m-n1", "the snapshot's folder is 0755", SNAP,
     [("    if (mkdir(dir, 0700) != 0) {", "    if (mkdir(dir, 0755) != 0) {")], [N1]),
    ("m-n2", "the snapshot's file is 0644", SNAP,
     [("O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0400);",
       "O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0644);")], [N1]),
    ("m-n3", "the read-back compares lengths only", SNAP,
     [("    if (got != n || memcmp(back, buf, n) != 0) {", "    if (got != n) {")], [N3]),
    ("m-n4", "run_read_head reads one byte more than max", SNAP,
     [("    b = malloc(max + 1u);", "    b = malloc(max + 2u);"),
      ("    n = fread(b, 1, max, f);", "    n = fread(b, 1, max + 1u, f);")], [N4]),
    ("m-r1", "the reader skips the byte check (F5)", RF,
     [("            if (c < 0x20 || c > 0x7e) {\n                snprintf(err, errlen, \"line %u: byte 0x%02x is not "
       "printable ASCII\", line, c);",
       "            if (0) {\n                snprintf(err, errlen, \"line %u: byte 0x%02x is not printable ASCII\", "
       "line, c);")], [R1]),
    ("m-r2", "the reader's key list names goal goals", RF,
     [('"person_radius_mm", "yaw_accel_mrad_s2", "obstacle", "goal"\n};\n\n/* sim_parse_uint',
       '"person_radius_mm", "yaw_accel_mrad_s2", "obstacle", "goals"\n};\n\n/* sim_parse_uint')], [R4, R2]),
    ("m-r3", "the reader has no OR6 check", RF,
     [("    for (int g = 0; g < 2; g++) {   /* OR6 */", "    for (int g = 0; g < 0; g++) {   /* OR6 */")], [R1]),
    ("m-r4", "the reader lets f8_at_tick equal ticks_total", RF,
     [("    if (line_of[RF_K_F8_AT] != 0 && f8_at >= ticks_total) {",
       "    if (line_of[RF_K_F8_AT] != 0 && f8_at > ticks_total) {")], [R1]),
    ("m-p1", "the read-back accepts extra flags (the old subset test)", SPAWN,
     [("        (xf & ~(uint32_t)POSIX_SPAWN_SETTYPEID) != (w->xflags & ~(uint32_t)POSIX_SPAWN_SETTYPEID)) {",
       "        (xf & w->xflags) != w->xflags) {")], [P1]),
    ("m-p2", "the read-back takes any nonzero type id", SPAWN,
     [("            want_id == SECPOL_INVALID_TYPE || tid != want_id) {",
       "            want_id == SECPOL_INVALID_TYPE) {")], [P1]),
    ("m-p3", "the type is looked up with flags 1", SPAWN,
     [("    return rn != NULL ? rn(NULL, name, 0) : SECPOL_INVALID_TYPE;",
       "    return rn != NULL ? rn(NULL, name, 1) : SECPOL_INVALID_TYPE;")], [P1]),
    ("m-p4", "SETTYPEID without a type asked for is accepted", SPAWN,
     [("    if (!w->type_wanted && (xf & POSIX_SPAWN_SETTYPEID) != 0) {", "    if (0) {")], [P1]),
    ("m-e1", "the overflow is 64 records or more", LAUNCH,
     [("    return nlaunch0 > LAUNCH_MAX || nlaunch1 > LAUNCH_MAX;",
       "    return nlaunch0 >= LAUNCH_MAX || nlaunch1 >= LAUNCH_MAX;")], [E1]),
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
    for p in (SNAP, RF, SPAWN, LAUNCH):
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

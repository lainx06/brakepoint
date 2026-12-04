#!/usr/bin/env python3
"""T-17 plan step 2 (plan.md section 6.5): the plan's fourteen mutants and m-l1 (added: R362 item 6's lost count has a
test new in this step, test_t17_replay's test_a_2d_run_without_the_full_scan_is_incomplete), each run against its
named tests on a copy under
build/t17/mutants/ (NEXT 94 item 2: run again on 4e8752a's core, m-p4 re-anchored, every other mutant unchanged;
step 2's record mutants.txt is this script at eefcd69) (CLAUDE.md lessons T-04c: a mutant counts only if its named test runs; T-07 M2, M3: each change is
anchored on text that occurs once). Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/step2/mutants.py

For the control and for each mutant: a fresh copy (target/, tests/host/, docs/scenario-format.md) under
build/t17/mutants/<name> (a fixed path, emptied first); the mutant's edits, each refused unless its old text occurs
exactly once in its file; then each named test by itself in the copy, `python3 -I -B -W ignore::ResourceWarning -m
unittest discover -v -s tests/host -t tests/host -p <module> -k <Class.method>`, environment PATH and HOME only.
Each test builds its drivers with gcc into a fresh temporary folder, so every run is a clean build.
  control  every named test, on the unmutated copy: each must run and pass (`... ok`, OK);
  mutant   each of its named tests must run and fail: at least one FAIL block for that method whose AssertionError
           line carries the named tag, first (lesson T-04c) or, for a test without longMessage = False
           (test_t07_grammar's TestGrammar), after unittest's own text and " : " (lesson T-01d); an ERROR (a driver
           that does not build, a crash) is not a catch. The tags of every FAIL block are printed.
Prints the copy's mutated file's sha256 and, per run, the command, the result lines, the first FAIL message (cut at
200 characters) and its verdict. Last line: MUTANTS=PASS|FAIL caught=<n>/15 control=ok|FAIL; exit 0 PASS, 1 FAIL."""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t17", "mutants")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
SCN = "target/include/sim_scenario.h"
CORE = "target/include/sim_core.h"
SIMD = "target/sim/simd.c"
A3 = ("test_t17_grammar.py", "TestTable.test_table", "A3-c ")
A3_KEYS = ("test_t17_grammar.py", "TestTable.test_table", "A3-keys ")
# test_t07_grammar.py:145 asserts exit 2 (A2-refuse) before :146 checks the word (A2-reason): a mutant that takes the
# file stops at :145. Run 1 named A2-reason and recorded m-g4 NOT CAUGHT with that test failing as A2-refuse.
T07 = ("test_t07_grammar.py", "TestGrammar.test_every_boundary", "A2-refuse ")
A4 = ("test_t17_sections.py", "TestSections.test_2d_seeds", "A4-2d ")
A4_FIX = ("test_t17_sections.py", "TestSections.test_fixtures", "A4-fixture ")
A5 = ("test_t17_replay.py", "TestReplay.test_2d_seeds", "A5-2d ")
A5_S5 = ("test_t17_replay.py", "TestReplay.test_seeds_are_caught", "A5-S5 ")
NOFULL = ("test_t17_replay.py", "TestReplay.test_a_2d_run_without_the_full_scan_is_incomplete", "A5-nofull ")
WIRING = ("test_t17_simd_source.py", "TestSimdWiring.test_main_wires_the_full_scan_for_2d_runs_only", "T17-wiring: ")

MUTANTS = (
    ("m-g1", "the duplicate check applies to obstacle", SCN,
     (("if (line_of[k] != 0 && k != SIM_K_OBSTACLE) {", "if (line_of[k] != 0) {"),), (A3,)),
    ("m-g2", "a turn test of cross >= 0 is taken (collinear vertices accepted)", SCN,
     (("    if (pos && !neg && !zero) {\n        return 0;", "    if (pos && !neg) {\n        return 0;"),), (A3,)),
    ("m-g3", "OR8's loop not extended to the 2D keys", SCN,
     (("for (int i = SIM_K_F6_AT; i <= SIM_K_GOAL; i++) {", "for (int i = SIM_K_F6_AT; i <= SIM_K_F8_AT; i++) {"),),
     (A3,)),
    ("m-g4", "missing_goal dropped", SCN,
     (("if (sc->plant_2d && line_of[SIM_K_GOAL] == 0) {", "if (0 && sc->plant_2d && line_of[SIM_K_GOAL] == 0) {"),),
     (A3, T07)),
    ("m-g5", "a 17th obstacle accepted (and dropped)", SCN,
     (('why = "is a 17th obstacle; a file has at most 16 (too_many_obstacles, D1.12)";', "ok = 1;"),), (A3,)),
    ("m-p1", "SCENARIO prints the obstacles in reverse order", SCN,
     (("const struct sim_obstacle *o = &sc->obstacle[i];",
       "const struct sim_obstacle *o = &sc->obstacle[sc->n_obstacles - 1u - i];"),), (A3_KEYS, A4)),
    ("m-p2", "LAUNCH prints plant=1d always", CORE,
     (('s->sc.plant_2d ? "2d" : "1d");', '0 ? "2d" : "1d");'),), (A4,)),
    ("m-p3", "TRACE prints the true scan's beams", CORE,
     (('fprintf(f, " %u", t->rep_mm[i]);', 'fprintf(f, " %u", t->true_mm[i]);'),), (A4,)),
    # NEXT 94 item 2: re-anchored on the line that holds the heading since R363's change (4e8752a); the change is the
    # same, a break after the CONTACT line. At eefcd69 its old text was that line's earlier form, with "!= NULL ?".
    ("m-p4", "only the first contact record of a tick printed", CORE,
     (("                            (long long)r->x_um, (long long)s->rec2d[k].y_um, s->rec2d[k].theta);\n",
       "                            (long long)r->x_um, (long long)s->rec2d[k].y_um, s->rec2d[k].theta);\n"
       "                    break;\n"),),
     (A4_FIX,)),
    ("m-p5", "an ACCEPT record's yaw rate not recorded (0)", CORE,
     (("SIM_TREV_ACCEPT_W(&s->trev[n0]) = w;", "SIM_TREV_ACCEPT_W(&s->trev[n0]) = 0;"),), (A4,)),
    ("m-r1", "the replay applies an ACCEPT without its yaw rate", CORE,
     (("r = sim_rule_cmd_apply_yaw(s, &c, SIM_TREV_ACCEPT_W(e));", "r = sim_rule_cmd_apply_yaw(s, &c, 0);"),), (A5,)),
    ("m-r2", "the accept-log parser takes a 4-field ACCEPT in a 2D log", CORE,
     (("} else if (nf == 4u + (plant_2d != 0) && fl[0] == 6", "} else if ((nf == 4u || (plant_2d && nf == 5u)) && fl[0] == 6"),
      ("(!plant_2d || sim_parse_rate(f[4], fl[4], &rate))", "(!plant_2d || nf == 4u || sim_parse_rate(f[4], fl[4], &rate))")),
     (A5_S5,)),
    ("m-l1", "a 2D run without the full scan's records does not count its ticks lost", CORE,
     (("} else if (s->sc.plant_2d) {   /* T-17 (R362 item 6)", "} else if (0) {   /* T-17 (R362 item 6)"),), (NOFULL,)),
    ("m-s1", "simd allocates rec2d for every run", SIMD,
     (("rec2d = sc.plant_2d ? calloc(", "rec2d = 1 ? calloc("),), (WIRING,)),
    ("m-s2", "simd never calls sim_full_scan", SIMD,
     (("        sim_full_scan(&S, rec2d);", "        (void)rec2d;"),), (WIRING,)),
)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def copy(name):
    root = os.path.join(OUT, name)
    if os.path.lexists(root):
        shutil.rmtree(root)
    os.makedirs(os.path.join(root, "tests"))
    os.makedirs(os.path.join(root, "docs"))
    shutil.copytree(os.path.join(REPO, "target"), os.path.join(root, "target"))
    shutil.copytree(os.path.join(REPO, "tests", "host"), os.path.join(root, "tests", "host"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(REPO, "docs", "scenario-format.md"), os.path.join(root, "docs", "scenario-format.md"))
    return root


def tag_of(msg):
    """A failure message's tag: its first word, or the first word after unittest's own text and " : "."""
    m = re.match(r"([A-Z][A-Za-z0-9]*-[A-Za-z0-9-]*)", msg) or re.search(r" : ([A-Z][A-Za-z0-9]*-[A-Za-z0-9-]*)", msg)
    return m.group(1) if m else "?"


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
    tagged = [f for f in fails if f.startswith(tag) or " : " + tag in f]
    if fails:
        print("    first FAIL message: %s" % fails[0][:200])
        print("    FAIL tags: %s; with the named tag %r: %d" % (" ".join(sorted({tag_of(f) for f in fails})), tag,
                                                                    len(tagged)))
    return {"ran": ran is not None and int(ran.group(1)) >= 1, "ok": passed and p.returncode == 0,
            "caught": p.returncode != 0 and not errors and len(tagged) >= 1}


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("mutants: refusing: a GIT_* variable is set (R43)")
        return 2
    for p in (SCN, CORE, SIMD):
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
